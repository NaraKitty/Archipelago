"""Read-only ISO9660 + UDF (ISO/UDF bridge) structure parser. Pure standard library.

Everything here only reads. iso_patcher.py builds on it.
"""
import struct
from dataclasses import dataclass, field

SECTOR = 2048


def u16(b, o): return struct.unpack_from('<H', b, o)[0]
def u32(b, o): return struct.unpack_from('<I', b, o)[0]
def u64(b, o): return struct.unpack_from('<Q', b, o)[0]
def u32be(b, o): return struct.unpack_from('>I', b, o)[0]


@dataclass
class DirRecord:
    path: str          # 'GAMETSC/STORY/CHAPTERS.TSC'  ('' = root)
    raw_name: str      # 'CHAPTERS.TSC;1'
    lba: int
    size: int
    flags: int
    rec_off: int       # absolute byte offset of the directory record in the image
    rec_len: int
    parent_lba: int
    be_ok: bool        # little and big endian copies agree
    xar: int = 0
    unit: int = 0
    gap: int = 0
    system_use: bytes = b''

    @property
    def is_dir(self): return bool(self.flags & 2)


@dataclass
class UdfFile:
    path: str
    fe_sector: int             # absolute sector of the File Entry
    fe_tag: int
    size: int                  # information length
    ads: list = field(default_factory=list)  # (len, absolute lba, byte offset of the AD in image, extent type)
    ad_type: int = 0
    is_dir: bool = False
    blocks_recorded: int = 0


class Image:
    def __init__(self, fobj, size):
        self.f = fobj
        self.size = size

    def sectors(self, lba, n=1):
        self.f.seek(lba * SECTOR)
        return self.f.read(n * SECTOR)


# ---------------------------------------------------------------- ISO9660
def volume_descriptors(img):
    out = []
    lba = 16
    while True:
        s = img.sectors(lba)
        if s[1:6] not in (b'CD001', b'BEA01', b'NSR02', b'NSR03', b'TEA01'):
            break
        out.append((lba, s[0], s[1:6].decode()))
        lba += 1
        if lba > 64:
            break
    return out


def parse_pvd(img, lba=16):
    s = img.sectors(lba)
    assert s[0] == 1 and s[1:6] == b'CD001', 'no primary volume descriptor'
    root = s[156:190]
    return {
        'lba': lba,
        'system_id': s[8:40].decode('ascii', 'replace').rstrip(),
        'volume_id': s[40:72].decode('ascii', 'replace').rstrip(),
        'space_size': u32(s, 80), 'space_size_be': u32be(s, 84),
        'block_size': u16(s, 128),
        'path_table_size': u32(s, 132),
        'l_path': u32(s, 140), 'l_path_opt': u32(s, 144),
        'm_path': u32be(s, 148), 'm_path_opt': u32be(s, 152),
        'root_lba': u32(root, 2), 'root_size': u32(root, 10),
        'publisher': s[318:446].decode('ascii', 'replace').rstrip(),
        'application': s[574:702].decode('ascii', 'replace').rstrip(),
        'created': s[813:830].decode('ascii', 'replace'),
        'app_use_nonzero': any(s[883:1395]),
    }


def parse_dir_records(img, lba, size):
    """Yield (name, lba, size, flags, abs_off, rec_len, be_ok, xar, unit, gap, su)"""
    data = img.sectors(lba, (size + SECTOR - 1) // SECTOR)
    p = 0
    while p < size:
        rl = data[p]
        if rl == 0:                                   # records never cross a sector
            p = (p // SECTOR + 1) * SECTOR
            continue
        r = data[p:p + rl]
        nl = r[32]
        name = r[33:33 + nl]
        su = r[33 + nl + (1 - nl % 2):]
        be_ok = u32(r, 2) == u32be(r, 6) and u32(r, 10) == u32be(r, 14)
        yield (name, u32(r, 2), u32(r, 10), r[25], lba * SECTOR + p, rl, be_ok, r[1], r[26], r[27], su)
        p += rl


def walk_iso(img, pvd=None):
    """Return list of DirRecord for every real entry ('.' and '..' excluded)."""
    pvd = pvd or parse_pvd(img)
    out = []

    def rec(path, lba, size):
        for (name, l, s, fl, off, rl, ok, xar, un, gp, su) in parse_dir_records(img, lba, size):
            if name in (b'\0', b'\1'):
                continue
            nm = name.decode('ascii', 'replace')
            clean = nm.split(';')[0]
            p = (path + '/' if path else '') + clean
            d = DirRecord(p, nm, l, s, fl, off, rl, lba, ok, xar, un, gp, su)
            out.append(d)
            if d.is_dir:
                rec(p, l, s)
    rec('', pvd['root_lba'], pvd['root_size'])
    return out


def path_table(img, lba, size, big=False):
    data = img.sectors(lba, (size + SECTOR - 1) // SECTOR)[:size]
    out, p = [], 0
    while p < size:
        nl = data[p]
        e = '>' if big else '<'
        ext, par = struct.unpack_from(e + 'IH', data, p + 2)
        out.append((data[p + 8:p + 8 + nl].decode('ascii', 'replace'), ext, par))
        p += 8 + nl + (nl & 1)
    return out


# ---------------------------------------------------------------- UDF
def crc16(data):
    c = 0
    for b in data:
        c ^= b << 8
        for _ in range(8):
            c = ((c << 1) ^ 0x1021) & 0xFFFF if c & 0x8000 else (c << 1) & 0xFFFF
    return c


def tag(s):
    """(ident, checksum ok, crc ok, tag location) of a UDF descriptor"""
    ident, ver, cks, _r, serial, crc, crclen, loc = struct.unpack_from('<HHBBHHHI', s, 0)
    ok = (sum(s[0:4]) + sum(s[5:16])) & 0xFF == cks
    crcok = 16 + crclen <= len(s) and crc16(s[16:16 + crclen]) == crc
    return ident, ok, crcok, loc


def retag(buf):
    """Recompute CRC and checksum of a UDF descriptor held in a bytearray."""
    crclen = u16(buf, 10)
    struct.pack_into('<H', buf, 8, crc16(bytes(buf[16:16 + crclen])))
    buf[4] = (sum(buf[0:4]) + sum(buf[5:16])) & 0xFF


def udf_info(img):
    """Parse the UDF side of a bridge disc. Returns None when there is no anchor."""
    s = img.sectors(256)
    if len(s) < 2048 or tag(s)[0] != 2:
        return None
    info = {'anchor': tag(s)}
    mlen, mloc, rlen, rloc = struct.unpack_from('<IIII', s, 16)
    info['main_vds'] = (mloc, mlen)
    info['reserve_vds'] = (rloc, rlen)
    info['descriptors'] = []
    part_start = part_len = None
    fsd = None
    lvid = None
    for base, ln in ((mloc, mlen), (rloc, rlen)):
        for i in range(ln // SECTOR):
            d = img.sectors(base + i)
            t = tag(d)
            if t[0] == 0:
                break
            info['descriptors'].append((base + i, t))
            if t[0] == 5:
                part_start, part_len = u32(d, 188), u32(d, 192)
            if t[0] == 6:
                fsd = struct.unpack_from('<IIH', d, 248)     # long_ad: len, block, partref
                lvid = struct.unpack_from('<II', d, 432)     # integrity sequence extent
            if t[0] == 8:
                break
    info.update(part_start=part_start, part_len=part_len, fsd=fsd, lvid=lvid)
    last = img.size // SECTOR - 1
    info['trailing_anchor'] = {}
    for l in (last, last - 256):
        t = tag(img.sectors(l))
        info['trailing_anchor'][l] = t if t[0] == 2 else None
    return info


def _udf_file_entry(img, sector, part_start, path):
    d = img.sectors(sector)
    t = tag(d)
    if t[0] == 261:
        base_ea, base = 168, 176
    elif t[0] == 266:
        base_ea, base = 208, 216
    else:
        raise ValueError('sector %d: tag %d is not a file entry (%s)' % (sector, t[0], path))
    ftype = d[16 + 11]
    icbflags = u16(d, 16 + 18)
    size = u64(d, 56)
    l_ea, l_ad = u32(d, base_ea), u32(d, base_ea + 4)
    e = UdfFile(path, sector, t[0], size, ad_type=icbflags & 7, is_dir=(ftype == 4),
                blocks_recorded=u64(d, 64 if t[0] == 261 else 72))
    p = base + l_ea
    end = p + l_ad
    if e.ad_type == 0:
        while p < end:
            ln, pos = struct.unpack_from('<II', d, p)
            if ln & 0x3FFFFFFF:
                e.ads.append((ln & 0x3FFFFFFF, part_start + pos, sector * SECTOR + p, ln >> 30))
            p += 8
    elif e.ad_type == 1:
        while p < end:
            ln, pos, _ref = struct.unpack_from('<IIH', d, p)
            if ln & 0x3FFFFFFF:
                e.ads.append((ln & 0x3FFFFFFF, part_start + pos, sector * SECTOR + p, ln >> 30))
            p += 16
    elif e.ad_type == 3:                                    # data embedded in the ICB
        e.ads.append((l_ad, sector, sector * SECTOR + p, 3))
    return e


def walk_udf(img, info):
    ps = info['part_start']
    fsd = img.sectors(ps + info['fsd'][1])
    assert tag(fsd)[0] == 256, 'no file set descriptor'
    root = struct.unpack_from('<IIH', fsd, 400)
    out = []

    def rec(path, sector):
        e = _udf_file_entry(img, sector, ps, path)
        out.append(e)
        if not e.is_dir:
            return
        if e.ad_type == 3:
            ln, _l, off, _ = e.ads[0]
            img.f.seek(off)
            data = img.f.read(ln)
        else:
            data = b''.join(img.sectors(l, (n + SECTOR - 1) // SECTOR)[:n] for n, l, _, _ in e.ads)
        p = 0
        while p + 38 <= len(data):
            if u16(data, p) != 257:
                break
            chars = data[p + 18]
            l_fi = data[p + 19]
            icb_block = u32(data, p + 24)
            l_iu = u16(data, p + 36)
            fi = data[p + 38 + l_iu:p + 38 + l_iu + l_fi]
            if not chars & 0x08:                            # not the parent entry
                nm = fi[1:].decode('utf-16-be' if fi[:1] == b'\x10' else 'latin-1')
                rec((path + '/' if path else '') + nm, ps + icb_block)
            p += (38 + l_iu + l_fi + 3) & ~3
    rec('', ps + root[1])
    return out
