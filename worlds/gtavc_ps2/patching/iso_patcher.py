"""Streaming ISO patcher for PS2 DVD images (ISO9660 + UDF bridge). Pure standard library.

    from iso_patcher import patch_iso, read_file, GTAVC_USA
    text = read_file(src, 'DATA/MAIN.SCM')
    patch_iso(src, dst, {'DATA/MAIN.SCM': new_bytes}, identity=GTAVC_USA)

Rules it follows
  * The source is only ever opened for reading, and the output must be a different file.
  * The output is written as <dst>.part and renamed at the end, so a failed run leaves nothing usable behind.
  * A replacement that fits the sectors the file already owns stays at its LBA (slack is zero filled).
  * A larger one goes to unused space, and the ISO9660 directory record AND the UDF file entry are both updated.
    The image never changes size. Unused are sectors nothing on the disc claims, checked to be all zero, and the
    place of an archive the disc holds more than once (see TWINS).
  * Files are never added, removed or renamed, so directories and path tables keep their size and place.
  * Of the large archives only pieces change: instead of the new contents there is {place in the file: bytes} then.

Command line:  python -I iso_patcher.py SRC.iso DST.iso  DISC/PATH=local_file [DISC/PATH=local_file ...]
               python -I iso_patcher.py --verify SRC.iso DST.iso [DISC/PATH=local_file ...]
"""
import hashlib
import os
import struct
import sys
import time

if __package__:
    from . import isolib as L
else:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import isolib as L

SECTOR = L.SECTOR
CHUNK = 8 << 20
MAX_EXTENT = 0x3FFFF800            # largest single UDF extent

GTAVC_USA = {
    'name': 'Grand Theft Auto: Vice City (USA), SLUS-20552, version 1.40',
    'size': 4667703296,
    'sha1': 'eab96b3bb14079550765df8fe1b8bcc5b22fa2ae',
    'md5': '056dd051c41339ad4edf7a0c11d10003',
    'boot': b'SLUS_205.52',
    'elf': 'SLUS_205.52',
    'elf_sha1': '80d9fc73514308a16683f0b807f75967b67e1c87',
}
# The disc is full, but it holds the same archive seven times, so that one of them is near each radio station. When the room
# is needed, the entry of the last one (which one, and whose place it takes) is pointed at the first.
TWINS = ('MODELS/GTA3_6.IMG', 'MODELS/GTA3.IMG')


class IsoError(Exception):
    pass


# ------------------------------------------------------------------ reading
def _sectors(n):
    return (n + SECTOR - 1) // SECTOR


class Disc:
    """Parsed view of an image: files by path (upper case), UDF entries, and the free sector map."""

    def __init__(self, fobj, size):
        self.f, self.size = fobj, size
        self.img = L.Image(fobj, size)
        if size % SECTOR:
            raise IsoError('image size is not a multiple of 2048; not a plain 2048-byte-per-sector ISO')
        try:
            self.pvd = L.parse_pvd(self.img)
        except (AssertionError, struct.error, IndexError):
            raise IsoError('no ISO9660 volume descriptor; is this a plain .iso (not .bin/.chd/.cso)?')
        self.records = L.walk_iso(self.img, self.pvd)
        self.files = {}
        for r in self.records:
            if not r.is_dir:
                self.files.setdefault(r.path.upper(), []).append(r)
        self.udf = L.udf_info(self.img)
        self.udf_files = {}
        if self.udf:
            for e in L.walk_udf(self.img, self.udf):
                self.udf_files.setdefault(e.path.upper(), []).append(e)

    def read(self, path):
        r = self.files[path.upper()][0]
        self.f.seek(r.lba * SECTOR)
        return self.f.read(r.size)

    def piece(self, path, start, size):
        r = self.files[path.upper()][0]
        if not 0 <= start <= start + size <= _sectors(r.size) * SECTOR:
            raise IsoError('%s has no such piece' % path)
        self.f.seek(r.lba * SECTOR + start)
        return self.f.read(size)

    def claimed(self):
        """Sorted, merged [start, end) sector runs that something on the disc uses."""
        runs = [(0, 32)]                                   # boot area and descriptors
        p = self.pvd
        for a in ('l_path', 'l_path_opt', 'm_path', 'm_path_opt'):
            if p[a]:
                runs.append((p[a], p[a] + _sectors(p['path_table_size'])))
        runs.append((p['root_lba'], p['root_lba'] + _sectors(p['root_size'])))
        for r in self.records:
            runs.append((r.lba, r.lba + max(1, _sectors(r.size))))
        if self.udf:
            u = self.udf
            runs.append((256, 257))
            for a in ('main_vds', 'reserve_vds'):
                runs.append((u[a][0], u[a][0] + _sectors(u[a][1])))
            if u['lvid'][0]:
                runs.append((u['lvid'][1], u['lvid'][1] + _sectors(u['lvid'][0])))
            fs = u['part_start'] + u['fsd'][1]
            runs.append((fs, fs + _sectors(u['fsd'][0])))
            last = self.size // SECTOR
            runs.append((last - 1, last))
            runs.append((last - 257, last - 256))
            for es in self.udf_files.values():
                for e in es:
                    runs.append((e.fe_sector, e.fe_sector + 1))
                    for n, lba, _o, t in e.ads:
                        if t != 3:
                            runs.append((lba, lba + _sectors(n)))
        runs.sort()
        out = [list(runs[0])]
        for a, b in runs[1:]:
            if a <= out[-1][1]:
                out[-1][1] = max(out[-1][1], b)
            else:
                out.append([a, b])
        return out

    def free_runs(self):
        used = self.claimed()
        limit = self.size // SECTOR
        if self.udf:
            limit = min(limit, self.udf['part_start'] + self.udf['part_len'])
        low = self.udf['part_start'] if self.udf else 0    # UDF block numbers cannot be negative
        out, pos = [], low
        for a, b in used:
            if a > pos:
                out.append((pos, min(a, limit)))
            pos = max(pos, b)
        if pos < limit:
            out.append((pos, limit))
        return [(a, b) for a, b in out if b > a]


def read_file(iso, path):
    with open(iso, 'rb') as f:
        return Disc(f, os.path.getsize(iso)).read(path)


# ------------------------------------------------------------------ planning
def _new_data(v):
    if isinstance(v, (bytes, bytearray, memoryview)):
        return bytes(v)
    with open(v, 'rb') as f:
        return f.read()


def _entries(disc, path):
    """The directory records and UDF entries of a file, checked to be of the simple kind that can be changed."""
    recs, ents = disc.files[path], disc.udf_files.get(path, [])
    old = recs[0]
    if not old.size:
        raise IsoError('%s is empty on the disc and has no UDF extent to edit' % path)
    if disc.udf and not ents:
        raise IsoError('%s has no UDF entry; refusing to leave the two file systems different' % path)
    for r in recs:
        if (r.lba, r.size) != (old.lba, old.size) or r.xar or r.unit or r.gap or r.flags & 0x80 or not r.be_ok:
            raise IsoError('%s: unusual directory record, not handled' % path)
    for e in ents:
        if len(e.ads) != 1 or e.ad_type not in (0, 1) or e.ads[0][1] != old.lba or e.size != old.size \
                or e.ads[0][3] != 0:
            raise IsoError('%s: unusual UDF file entry, not handled' % path)
    return recs, ents


def _point(disc, recs, ents, lba, size):
    """The edits that make a file's entries say where it is and how long it is."""
    edits = []
    for r in recs:                                         # both-endian extent and data length
        edits.append((r.rec_off + 2, struct.pack('<I', lba) + struct.pack('>I', lba) +
                      struct.pack('<I', size) + struct.pack('>I', size)))
    for e in ents:
        fe = bytearray(disc.img.sectors(e.fe_sector))
        struct.pack_into('<Q', fe, 56, size)
        struct.pack_into('<Q', fe, 64 if e.fe_tag == 261 else 72, _sectors(size))
        if e.fe_tag == 266:
            struct.pack_into('<Q', fe, 64, size)           # object size of an extended file entry
        struct.pack_into('<II', fe, e.ads[0][2] - e.fe_sector * SECTOR, size, lba - disc.udf['part_start'])
        L.retag(fe)
        edits.append((e.fe_sector * SECTOR, bytes(fe)))
    return edits


def _pieces(disc, path, pieces):
    """The edits that change pieces of a file where it is."""
    old = _entries(disc, path)[0][0]
    if any(r.size and r.lba == old.lba for key, rs in disc.files.items() if key != path for r in rs):
        raise IsoError('%s shares its data with another file' % path)
    if any(at < 0 or at + len(data) > old.size for at, data in pieces.items()):
        raise IsoError('%s is not that long' % path)
    return [(old.lba * SECTOR + at, bytes(data)) for at, data in pieces.items()]


def _with(data, pieces):
    data = bytearray(data)
    for at, new in pieces.items():
        data[at:at + len(new)] = new
    return bytes(data)


def _same(f, one, other, size):
    while size:
        n = min(size, CHUNK)
        f.seek(one)
        a = f.read(n)
        f.seek(other)
        if a != f.read(n) or len(a) != n:
            return False
        one, other, size = one + n, other + n, size - n
    return True


def plan(disc, replacements):
    """Work out every byte that must change. Returns (edits, report); edits = [(offset, bytes)]."""
    edits, report, free = [], [], disc.free_runs()
    spare = None                                           # the run of the twin once it is given up
    for path, value in sorted(replacements.items(), key=lambda x: (isinstance(x[1], dict), x[0])):
        key = path.replace('\\', '/').strip('/').upper()
        if key not in disc.files:
            raise IsoError('%s is not on the disc (files can be replaced, not added)' % path)
        if isinstance(value, dict):
            if not (spare and key == TWINS[0]):            # nobody reads it any more, and its place is in use
                edits += _pieces(disc, key, value)
            continue
        data = _new_data(value)
        if not data or len(data) > MAX_EXTENT:
            raise IsoError('%s: replacement of %d bytes is not supported' % (path, len(data)))
        recs, ents = _entries(disc, key)
        old = recs[0]
        others = [r.path for k, rs in disc.files.items() if k != key for r in rs if r.size and r.lba == old.lba]
        have, need = _sectors(old.size), _sectors(len(data))
        lba = old.lba
        if need > have or others:                          # never write through data another file shares
            fit = [i for i, (a, b) in enumerate(free) if b - a >= need]
            if fit:
                i = max(fit, key=lambda i: free[i][1] - free[i][0])
                a, b = free[i]
                lba = b - need                             # top of the largest hole: right before the game data
                free[i] = (a, lba)
                disc.f.seek(lba * SECTOR)
                if disc.f.read(need * SECTOR).count(0) != need * SECTOR:
                    raise IsoError('%s: sectors %d+%d look free but are not zero' % (path, lba, need))
            else:
                if spare is None:
                    if not all(t in disc.files for t in TWINS):
                        raise IsoError('%s: no free run of %d sectors on the disc' % (path, need))
                    (twin, twin_udf), (keep, _) = (_entries(disc, t) for t in TWINS)
                    twin, keep = twin[0], keep[0]
                    if twin.size != keep.size or twin.lba == keep.lba \
                            or not _same(disc.f, twin.lba * SECTOR, keep.lba * SECTOR, keep.size):
                        raise IsoError('%s and %s are not the same' % TWINS)
                    edits += _point(disc, disc.files[TWINS[0]], twin_udf, keep.lba, keep.size)
                    spare = [twin.lba, twin.lba + _sectors(twin.size)]
                if spare[1] - spare[0] < need:
                    raise IsoError('%s: no room for %d sectors on the disc' % (path, need))
                lba = spare[0]
                spare[0] += need
            pad = need * SECTOR
        else:
            pad = have * SECTOR
        edits.append((lba * SECTOR, data + bytes(pad - len(data))))
        edits += _point(disc, recs, ents, lba, len(data))
        report.append({'path': old.path, 'old_lba': old.lba, 'new_lba': lba, 'old_size': old.size,
                       'new_size': len(data), 'relocated': lba != old.lba,
                       'sha1': hashlib.sha1(data).hexdigest()})
    edits.sort()
    for (o1, d1), (o2, _d2) in zip(edits, edits[1:]):
        if o1 + len(d1) > o2:
            raise IsoError('internal error: overlapping edits at 0x%x' % o2)
    return edits, report


# ------------------------------------------------------------------ identity
def quick_check(disc, identity):
    """Fast identity test (size, boot line, executable hash)."""
    if disc.size != identity['size']:
        raise IsoError('wrong image: %d bytes, expected %d for %s' % (disc.size, identity['size'], identity['name']))
    if 'SYSTEM.CNF' not in disc.files or identity['boot'] not in disc.read('SYSTEM.CNF'):
        raise IsoError('wrong disc: SYSTEM.CNF does not start %s' % identity['boot'].decode())
    if identity.get('elf_sha1') and hashlib.sha1(disc.read(identity['elf'])).hexdigest() != identity['elf_sha1']:
        raise IsoError('wrong disc: the executable is modified or from another version')


# ------------------------------------------------------------------ writing
def patch_iso(src, dst, replacements, identity=None, full_hash=True, overwrite=False, progress=None):
    """Copy src to dst with files replaced. Returns a report dict. Raises IsoError and leaves no dst on failure.

    full_hash: also compare the SHA-1 of the whole source while it is being copied (needs identity)."""
    src, dst = os.path.abspath(src), os.path.abspath(dst)
    if os.path.normcase(src) == os.path.normcase(dst) or (os.path.exists(dst) and os.path.samefile(src, dst)):
        raise IsoError('the output must not be the original image')
    if os.path.exists(dst) and not overwrite:
        raise IsoError('output already exists: %s' % dst)
    t0 = time.perf_counter()
    size = os.path.getsize(src)
    part = dst + '.part'
    done = False
    try:
        with open(src, 'rb') as f:
            disc = Disc(f, size)
            if identity:
                quick_check(disc, identity)
            edits, files = plan(disc, replacements)
            t1 = time.perf_counter()
            sha = hashlib.sha1() if identity and full_hash else None
            with open(src, 'rb', buffering=0) as i, open(part, 'wb', buffering=0) as o:
                o.truncate(size)                           # fails early when the drive is full
                buf = memoryview(bytearray(CHUNK))
                pos = 0
                while pos < size:
                    n = i.readinto(buf)
                    if not n:
                        raise IsoError('unexpected end of the source image')
                    if sha:
                        sha.update(buf[:n])
                    w = 0
                    while w < n:
                        w += o.write(buf[w:n])
                    pos += n
                    if progress:
                        progress(pos, size)
                if sha and sha.hexdigest() != identity['sha1']:
                    raise IsoError('wrong image: SHA-1 %s, expected %s' % (sha.hexdigest(), identity['sha1']))
                for off, data in edits:
                    o.seek(off)
                    w = 0
                    while w < len(data):
                        w += o.write(data[w:])
                o.flush()
                os.fsync(o.fileno())
        t2 = time.perf_counter()
        os.replace(part, dst)
        done = True
    finally:
        if not done and os.path.exists(part):
            os.remove(part)
    return {'files': files, 'edits': len(edits), 'bytes_changed': sum(len(d) for _, d in edits),
            'size': size, 'plan_seconds': t1 - t0, 'copy_seconds': t2 - t1, 'seconds': t2 - t0}


# ------------------------------------------------------------------ checking
def _hash_run(f, off, n):
    h = hashlib.sha1()
    f.seek(off)
    while n:
        b = f.read(min(n, CHUNK))
        if not b:
            raise IsoError('image ends inside a file')
        h.update(b)
        n -= len(b)
    return h.hexdigest()


def verify(src_disc, dst_disc, replacements, hash_files=True):
    """Re-parse both images. Every file must be byte identical except the replaced ones. Returns a report."""
    a, b = src_disc, dst_disc
    want = {k.replace('\\', '/').strip('/').upper(): v if isinstance(v, dict) else _new_data(v) for k, v in replacements.items()}
    bad = []
    if a.size != b.size:
        bad.append('image size changed')
    if [(r.path, r.is_dir, r.flags) for r in a.records] != [(r.path, r.is_dir, r.flags) for r in b.records]:
        bad.append('ISO9660 tree changed')
    if sorted(a.udf_files) != sorted(b.udf_files):
        bad.append('UDF tree changed')
    if any(not r.be_ok for r in b.records):
        bad.append('little/big endian copies differ')
    same = 0
    for key, recs in b.files.items():
        r, o = recs[0], a.files[key][0]
        for e in b.udf_files.get(key, []):
            t = L.tag(b.img.sectors(e.fe_sector))
            if not (t[1] and t[2]):
                bad.append('%s: UDF entry checksum/CRC wrong' % r.path)
            if e.size != r.size or (e.ads and e.ads[0][:2] != (r.size, r.lba)) or e.blocks_recorded != _sectors(r.size):
                bad.append('%s: UDF and ISO9660 disagree' % r.path)
        if key in want:
            b.f.seek(r.lba * SECTOR)
            new = want[key]
            if b.f.read(r.size) != (_with(a.read(key), new) if isinstance(new, dict) else new):
                bad.append('%s: replacement did not read back' % r.path)
        else:
            keep = a.files[TWINS[1]][0] if key == TWINS[0] else o
            if (r.lba, r.size) not in ((o.lba, o.size), (keep.lba, keep.size)):
                bad.append('%s: moved' % r.path)
            if hash_files and _hash_run(b.f, r.lba * SECTOR, r.size) != _hash_run(a.f, o.lba * SECTOR, o.size):
                bad.append('%s: content changed' % r.path)
            same += 1
    ext = sorted((r.lba, r.lba + _sectors(r.size), r.path) for rs in b.files.values() for r in rs if r.size)
    for x, y in zip(ext, ext[1:]):
        if x[1] > y[0] and (x[:2] != y[:2] or {x[2], y[2]} != set(TWINS)):
            bad.append('%s overlaps %s' % (x[2], y[2]))
    if ext[0][0] < 1 + max(e.fe_sector for es in b.udf_files.values() for e in es):
        bad.append('a file overlaps the metadata')
    return {'ok': not bad, 'problems': bad, 'unchanged_files': same, 'replaced_files': len(want)}


def main(argv):
    check = argv[:1] == ['--verify']
    argv = argv[1:] if check else argv
    if len(argv) < 2 or (len(argv) < 3 and not check):
        print(__doc__)
        return 2
    src, dst = argv[:2]
    rep = dict(a.split('=', 1) for a in argv[2:])
    if check:
        with open(src, 'rb') as f, open(dst, 'rb') as g:
            r = verify(Disc(f, os.path.getsize(src)), Disc(g, os.path.getsize(dst)), rep)
    else:
        r = patch_iso(src, dst, rep, identity=GTAVC_USA)
    print(r)
    return 0 if r.get('ok', True) else 1


if __name__ == '__main__':
    try:
        sys.exit(main(sys.argv[1:]))
    except IsoError as e:
        sys.exit('error: %s' % e)
