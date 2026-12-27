"""Bodies that act where the original never used them: people from the street in the films, and film actors in the missions.

A body from the street has 32 bones, one of them the jaw (8) and two the eyebrows (6 and 7). A film actor has up to 62: a jaw
with another number (5015), lips, cheeks and eyelids of its own. Two things follow from that.

 - A film moves bones by their number, and says how each one stands in its parent. For somebody else's face that is wrong in two
   ways: another jaw has another number, and it stands at another angle when the mouth is closed. `Films.fit` turns the
   movements of a part into the same movements of another face.
 - Outside the films the game goes by the place of a bone in the list and not by its number, so a film actor's legs would
   follow somebody's arms. `street_body` makes a body with the usual 32 bones out of a film actor: every part of the face
   belongs to the head, the jaw or an eyebrow then.

Matrices are written as in the game's files: rows, and a point is multiplied from the left."""
import math
import struct
from array import array
from random import Random
from typing import Collection, Dict, Iterator, List, NamedTuple, Optional, Sequence, Tuple

Matrix = Tuple[float, ...]      # nine numbers, row by row
Vector = Tuple[float, float, float]
Quat = Tuple[float, float, float, float]

STRUCT, EXTENSION, FRAMES, GEOMETRY, CLUMP, ATOMIC, GEOMETRIES = 1, 3, 0x0E, 0x0F, 0x10, 0x14, 0x1A
SKIN, SKELETON, NATIVE = 0x116, 0x11E, 0x510

HEAD, JAW, LEFT_BROW, RIGHT_BROW = 5, 8, 6, 7
FILM_JAW, FILM_LEFT_BROW, FILM_RIGHT_BROW = 5015, 5004, 5001
STREET_FACE = {JAW: FILM_JAW, LEFT_BROW: FILM_LEFT_BROW, RIGHT_BROW: FILM_RIGHT_BROW}
FILM_FACE = {v: k for k, v in STREET_FACE.items()}
INNER_BROWS = {5003: LEFT_BROW, 5002: RIGHT_BROW}     # they hang on the head, but move with the brows
BREASTS = 301, 302
# Three bones hang on another one from body to body. 201 is the belly, but the hat of four film actors and what three policemen carry
# at the hip. 301 and 302 are the breasts, but Suzie's glasses, and in men of the films they help the shoulders: they follow the upper arm
LOOSE = (201, *BREASTS)
UPPER_ARM = {21: 22, 31: 32}        # by what such a helper hangs on
# Film actors are made with their mouths shut. When people talk outside the films their jaws go nine degrees up and one down, which
# is right for the bodies from the street; so the others keep their mouths open by this many degrees.
MOUTH = 3.5
STREET_BONES = 32


def is_face(bone: int) -> bool:
    return bone >= 5000 or bone in (30, 40) or bone in STREET_FACE      # 30 and 40 are the left half of the lower lip


# ---------------------------------------------------------------- a little arithmetic
def product(a: Matrix, b: Matrix) -> Matrix:
    return tuple(sum(a[3 * r + k] * b[3 * k + c] for k in range(3)) for r in range(3) for c in range(3))


def turned(m: Matrix) -> Matrix:
    """The other way round: rows and columns swapped, which undoes a rotation."""
    return m[0], m[3], m[6], m[1], m[4], m[7], m[2], m[5], m[8]


def moved(v: Sequence[float], m: Matrix) -> Vector:
    return tuple(sum(v[k] * m[3 * k + c] for k in range(3)) for c in range(3))


def about_z(degrees: float) -> Matrix:
    s, c = math.sin(math.radians(degrees)), math.cos(math.radians(degrees))
    return c, s, 0.0, -s, c, 0.0, 0.0, 0.0, 1.0


def quaternion(m: Matrix) -> Quat:
    """In the same sense as the game's movements: the matrix of a product is the product of the matrices."""
    trace = m[0] + m[4] + m[8]
    if trace > 0:
        s = 2 * math.sqrt(trace + 1)
        q = (m[7] - m[5]) / s, (m[2] - m[6]) / s, (m[3] - m[1]) / s, s / 4
    elif m[0] > m[4] and m[0] > m[8]:
        s = 2 * math.sqrt(1 + m[0] - m[4] - m[8])
        q = s / 4, (m[1] + m[3]) / s, (m[2] + m[6]) / s, (m[7] - m[5]) / s
    elif m[4] > m[8]:
        s = 2 * math.sqrt(1 + m[4] - m[0] - m[8])
        q = (m[1] + m[3]) / s, s / 4, (m[5] + m[7]) / s, (m[2] - m[6]) / s
    else:
        s = 2 * math.sqrt(1 + m[8] - m[0] - m[4])
        q = (m[2] + m[6]) / s, (m[5] + m[7]) / s, s / 4, (m[3] - m[1]) / s
    size = math.sqrt(sum(x * x for x in q))
    return tuple(x / size for x in q)


def times(a: Quat, b: Quat) -> Quat:
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return (aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz)


def _upright(m: Matrix) -> Matrix:
    """The files' matrices are not quite straight; this makes them so."""
    def one(v: Sequence[float]) -> Vector:
        size = math.sqrt(sum(x * x for x in v))
        return tuple(x / size for x in v)
    x = one(m[0:3])
    y = m[3:6]
    along = sum(a * b for a, b in zip(x, y))
    y = one([b - along * a for a, b in zip(x, y)])
    return x + y + (x[1] * y[2] - x[2] * y[1], x[2] * y[0] - x[0] * y[2], x[0] * y[1] - x[1] * y[0])


# ---------------------------------------------------------------- bodies
def chunks(data: bytes, at: int, end: int) -> Iterator[Tuple[int, int, int]]:
    """Kind, start and size of each chunk between these two places."""
    while at + 12 <= end:
        kind, size = struct.unpack_from("<II", data, at)
        if at + 12 + size > end:
            raise ValueError("a body is not what it should be")
        yield kind, at + 12, size
        at += 12 + size


def _inside(data: bytes, at: int, size: int, *kinds: int) -> Tuple[int, int]:
    for kind in kinds:
        at, size = next(((a, s) for k, a, s in chunks(data, at, at + size) if k == kind), (0, 0))
        if not at:
            raise ValueError("a body has a part missing")
    return at, size


class Body:
    """The skeleton of a body: how each bone stands in its parent, and which ones move the skin."""

    def __init__(self, data: bytes):
        self.data = data
        clump, size = _inside(data, 0, _length(data), CLUMP)
        frames, room = _inside(data, clump, size, FRAMES)
        first, _ = _inside(data, frames, room, STRUCT)
        count = struct.unpack_from("<I", data, first)[0]
        self.frames = [struct.unpack_from("<12fii", data, first + 4 + 56 * i) for i in range(count)]
        self.frame_of: Dict[int, int] = {}      # by the number of the bone
        self.order: List[int] = []              # the bones in the order in which the game counts them
        extras = [(a, s) for kind, a, s in chunks(data, frames, frames + room) if kind == EXTENSION]
        for index, (at, length) in enumerate(extras):
            for kind, a, _ in chunks(data, at, at + length):
                if kind == SKELETON:
                    _, bone, bones = struct.unpack_from("<IiI", data, a)
                    self.frame_of[bone] = index
                    if bones:
                        self.order = [struct.unpack_from("<i", data, a + 20 + 12 * i)[0] for i in range(bones)]
        if not self.order or set(self.order) != set(self.frame_of):
            raise ValueError("a body has no proper skeleton")
        bone_of = {frame: bone for bone, frame in self.frame_of.items()}
        self.parent = {bone: bone_of.get(self.frames[frame][12]) for bone, frame in self.frame_of.items()}
        self.turn = {bone: _upright(self.frames[frame][:9]) for bone, frame in self.frame_of.items()}
        self.place = {bone: self.frames[frame][9:12] for bone, frame in self.frame_of.items()}

        skin, size = _inside(data, clump, size, GEOMETRIES, GEOMETRY, EXTENSION, SKIN)
        self.skin, self.skin_size = skin, size
        platform, bones, used, most = struct.unpack_from("<IBBB", data, skin + 12)
        if platform != 4 or bones != len(self.order) or not 0 < most <= 4:
            raise ValueError("a body has an unknown skin")
        self.used = [self.order[i] for i in data[skin + 20:skin + 20 + used]]
        self.inverse = [struct.unpack_from("<16f", data, skin + 20 + used + 64 * i) for i in range(bones)]
        self.after = skin + 20 + used + 64 * bones

    def on_head(self, bone: Optional[int]) -> Matrix:
        """How the bone stands in the head."""
        m = (1.0, 0, 0, 0, 1.0, 0, 0, 0, 1.0)
        while bone != HEAD:
            if bone is None:
                raise ValueError("a part of the face does not belong to the head")
            m, bone = product(m, self.turn[bone]), self.parent[bone]
        return m

    def in_skin(self, bone: int) -> Tuple[Matrix, Vector]:
        """Where the bone is while the body stands as it was made."""
        m = self.inverse[self.order.index(bone)]
        turn = _upright(turned(m[0:3] + m[4:7] + m[8:11]))
        return turn, moved([-x for x in m[12:15]], turn)

    def native(self) -> Tuple[int, int]:
        """The packets for the graphics hardware."""
        clump, size = _inside(self.data, 0, _length(self.data), CLUMP)
        return _inside(self.data, clump, size, GEOMETRIES, GEOMETRY, EXTENSION, NATIVE)


def _length(data: bytes) -> int:
    """Without the empty rest of the last sector."""
    if len(data) < 12 or struct.unpack_from("<I", data)[0] != CLUMP:
        raise ValueError("this is not a body")
    return 12 + struct.unpack_from("<I", data, 4)[0]


def _weights(data: bytes, at: int, size: int) -> List[Tuple[int, int]]:
    """Start and number of the weight packets. Each part of the skin is a list of packets that point to their data; the weights
    are the fourth kind, or the fifth in a few bodies."""
    found = []
    if struct.unpack_from("<I", data, at + 12)[0] != 4:
        raise ValueError("a body is for another machine")
    here, end = at + 16, at + size
    while here + 8 <= end:
        length = struct.unpack_from("<I", data, here)[0]
        here += 8
        if not length:
            break
        tag = here
        while tag < here + length:
            word, address, _, unpack = struct.unpack_from("<IIII", data, tag)
            kind = word >> 28 & 7
            if kind == 6:
                break
            if kind == 3 and unpack & 0xFF00FFFF in (0x6C008003, 0x6C008004):
                found.append((here + 16 * address, unpack >> 16 & 255))
            elif kind not in (1, 3):
                raise ValueError("a body has unknown packets")
            tag += 16 + (16 * (word & 0xFFFF) if kind == 1 else 0)      # the first kind brings its data along
        here += length
    if not found:
        raise ValueError("a body has no weights")
    return found


def _chunk(kind: int, data: bytes, version: int = 0x1803FFFF) -> bytes:
    return struct.pack("<III", kind, len(data), version) + data


def _replaced(data: bytes, changes: Dict[int, bytes], at: int, end: int) -> bytes:
    """The chunks between these places, with new contents for those that start there."""
    out = []
    for kind, start, size in chunks(data, at, end):
        version = struct.unpack_from("<I", data, start - 4)[0]
        if start in changes:
            new = changes[start]
        elif any(start <= place < start + size for place in changes):
            new = _replaced(data, changes, start, start + size)
        else:
            new = data[start:start + size]
        out.append(_chunk(kind, new, version))
    return b"".join(out)


def _reweighted(data: bytearray, body: Body, new: Dict[int, int], seen: List[int]) -> Dict[int, bytes]:
    """Hang the skin on other bones, both given by their place in the row. Gives back what has changed, and lists the bones in use."""
    changes = {}
    corners = {corner for start, count in _weights(bytes(data), *body.native()) for corner in range(start, start + 16 * count, 16)}
    for corner in sorted(corners):              # packets share corners with their neighbours, and each one changes only once
        sums: Dict[int, float] = {}
        before = data[corner:corner + 16]
        for word in struct.unpack("<4I", before):
            bone = (word & 0x3FC) >> 2
            if bone:
                weight = struct.unpack("<f", struct.pack("<I", word & ~0x3FF))[0]
                sums[new[bone - 1]] = sums.get(new[bone - 1], 0.0) + weight
        words = []
        for bone, weight in sorted(sums.items(), key=lambda x: -x[1]):
            words.append(struct.unpack("<I", struct.pack("<f", weight))[0] & ~0x3FF | (bone + 1) << 2)
            if weight and bone not in seen:
                seen.append(bone)
        after = struct.pack("<4I", *(words + [0] * 4)[:4])
        if after != before:
            data[corner:corner + 16] = changes[corner] = after
    return changes


def plain_shoulders(body: Body) -> Dict[int, bytes]:
    """What changes in a film body whose part does not move the helpers of the shoulders: the upper arms take over."""
    row = {n: n for n in range(len(body.order))}
    for bone in BREASTS:
        arm = UPPER_ARM.get(body.parent.get(bone))
        if arm:
            row[body.order.index(bone)] = body.order.index(arm)
    if all(a == b for a, b in row.items()):
        return {}
    return _reweighted(bytearray(body.data), body, row, [])


def street_body(film: bytes, street: bytes) -> bytes:
    """The film actor with the bones of somebody from the street."""
    actor, person = Body(film), Body(street)
    if len(person.order) != STREET_BONES or not {*STREET_FACE, HEAD} <= set(person.order):
        raise ValueError("the example is nobody from the street")
    data = bytearray(film[:_length(film)])

    # which bone of the new body each of the old ones becomes
    def heir(bone: int) -> int:
        while bone not in new_of:
            above = actor.parent[bone]
            if above is None:
                raise ValueError("a bone has nobody to go to")
            bone = above
        return new_of[bone]
    strange = {bone for bone in LOOSE if actor.parent.get(bone) != person.parent[bone]}
    new_of = {bone: bone for bone in person.order if bone in actor.order and bone not in strange}
    new_of.update({bone: UPPER_ARM[actor.parent[bone]] for bone in strange if actor.parent.get(bone) in UPPER_ARM})
    new_of.update({old: new for old, new in {**FILM_FACE, **INNER_BROWS}.items() if old in actor.order})
    index = [person.order.index(heir(bone)) for bone in actor.order]

    # where the new bones are
    spots = {}
    for bone in person.order:
        if bone in strange:         # nothing hangs on it any more
            base, origin = spots[person.parent[bone]]
            spots[bone] = product(person.turn[bone], base), tuple(a + b for a, b in zip(moved(person.place[bone], base), origin))
            continue
        old = bone if bone in actor.order else STREET_FACE.get(bone)
        if old not in actor.order:
            raise ValueError("the actor lacks a bone")
        spots[bone] = actor.in_skin(old)
        if bone in STREET_FACE or bone in BREASTS:      # these stand in another way in a film actor, and the game goes by the usual one
            turn = person.turn[bone]
            if bone == JAW:
                turn = product(about_z(-MOUTH), turn)
            spots[bone] = product(turn, spots[person.parent[bone]][0]), spots[bone][1]

    # the skeleton: that of the example, with the actor's measures
    clump, size = _inside(data, 0, len(data), CLUMP)
    frames, _ = _inside(data, clump, size, FRAMES)
    there, room = _inside(street, *_inside(street, 0, _length(street), CLUMP), FRAMES)
    skeleton = bytearray(street[there:there + room])
    for bone, frame in person.frame_of.items():
        above = person.parent[bone]
        if above is None:
            continue
        turn, place = spots[bone]
        base, origin = spots[above]
        local = product(turn, turned(base)) + moved([a - b for a, b in zip(place, origin)], turned(base))
        struct.pack_into("<12f", skeleton, 12 + 4 + 56 * frame, *local)

    # the skin: the same weights for other bones
    seen: List[int] = []
    _reweighted(data, actor, dict(enumerate(index)), seen)
    skin = bytearray(data[actor.skin:actor.skin + 12])
    skin += struct.pack("<IBBBB", 4, STREET_BONES, len(seen), 4, 0) + bytes(seen)
    for bone, example in zip(person.order, person.inverse):
        turn, place = spots[bone]
        back = turned(turn)
        shift = moved([-x for x in place], back)
        skin += struct.pack("<16f", *back[0:3], example[3], *back[3:6], example[7], *back[6:9], example[11], *shift, example[15])
    skin += data[actor.after:actor.skin + actor.skin_size]
    struct.pack_into("<I", skin, 4, len(skin) - 12)      # the chunk within

    atomic, _ = _inside(data, clump, size, ATOMIC, STRUCT)
    example_atomic, _ = _inside(street, *_inside(street, 0, _length(street), CLUMP), ATOMIC, STRUCT)
    data[atomic:atomic + 4] = street[example_atomic:example_atomic + 4]
    return _replaced(bytes(data), {frames: bytes(skeleton), actor.skin: bytes(skin)}, 0, len(data))


# ---------------------------------------------------------------- archives
class Archive:
    """One of the game's .IMG files, read piece by piece."""
    SECTOR = 2048

    def __init__(self, read):
        """read(start, size) gives a piece of the file."""
        self._read = read
        kind, count = struct.unpack("<4sI", read(0, 8))
        if kind != b"VER2" or count > 40000:
            raise ValueError("an archive is not what it should be")
        table = read(8, 32 * count)
        self.entries: Dict[str, Tuple[int, int, int]] = {}      # sector, sectors, place in the table
        for i in range(count):
            first, length, _, raw = struct.unpack_from("<IHH24s", table, 32 * i)
            self.entries[raw.split(b"\0")[0].decode("latin-1").upper()] = first, length, i

    def __contains__(self, name: str) -> bool:
        return name.upper() in self.entries

    def file(self, name: str) -> bytes:
        first, length, _ = self.entries[name.upper()]
        return self._read(first * self.SECTOR, length * self.SECTOR)


# ---------------------------------------------------------------- the films
class Part(NamedTuple):
    """Somebody in a film. The list of the film names the body and, separately, the movements that belong to the part."""
    line: int
    model: str
    movements: str


class Film:
    """One film: its text file with the cast, and its movements."""

    def __init__(self, text: bytes, movements: bytes):
        self.size = len(text)
        self.lines = text.split(b"\0")[0].decode("latin-1").split("\n")
        self.movements = movements
        self.parts: List[Part] = []
        inside = False
        for n, line in enumerate(self.lines):
            bare = line.strip().lower()
            if bare in ("model", "end"):
                inside = bare == "model"
            elif inside:
                fields = [f.strip() for f in line.split(",")]
                if len(fields) == 3:
                    self.parts.append(Part(n, fields[1].lower(), fields[2].lower()))
        self.bones = dict(self._read())

    def _read(self) -> Iterator[Tuple[str, Dict[int, Tuple[int, int, int, bytes]]]]:
        """For each part the bones that move: where the bone's number stands, where its positions are, how many, and which kind."""
        data = self.movements

        def chunk(at: int, kind: bytes) -> Tuple[int, int]:
            if data[at:at + 4] != kind:
                raise ValueError("a film's movements are not what they should be")
            size = struct.unpack_from("<I", data, at + 4)[0]
            return at + 8, at + 8 + (size + 3 & ~3)
        if data[:4] != b"ANPK":
            raise ValueError("a film has no movements")
        start, at = chunk(8, b"INFO")
        for _ in range(struct.unpack_from("<I", data, start)[0]):
            start, at = chunk(at, b"NAME")
            name = data[start:at].split(b"\0")[0].decode("latin-1").lower()
            at, end = chunk(at, b"DGAN")
            start, at = chunk(at, b"INFO")
            bones: Dict[int, Tuple[int, int, int, bytes]] = {}
            for _ in range(struct.unpack_from("<I", data, start)[0]):
                at, after = chunk(at, b"CPAN")
                start, at = chunk(at, b"ANIM")
                count = struct.unpack_from("<I", data, start + 28)[0]
                if count and at - start >= 44:
                    kind = data[at:at + 4]
                    keys, stop = chunk(at, kind)
                    if kind not in POSITIONS or stop - keys < 4 * POSITIONS[kind] * count:
                        raise ValueError("a film moves in an unknown way")
                    bones[struct.unpack_from("<i", data, start + 40)[0]] = start + 40, keys, count, kind
                at = after
            yield name, bones
            at = end


POSITIONS = {b"KR00": 5, b"KRT0": 8}        # numbers for each position: four of the rotation, three of the place, the time


def same_bone(bone: int, bones: Collection[int]) -> Optional[int]:
    """This part of the face in another body."""
    return next((b for b in (bone, FILM_FACE.get(bone), STREET_FACE.get(bone)) if b in bones), None)


def fits(body: Body, bones: Collection[int]) -> bool:
    """Whether these movements move every part of the face. One that is not moved would stand in a wrong way."""
    needed = {b for b in body.used if is_face(b)}
    for bone in list(needed):
        while body.parent[bone] != HEAD:
            bone = body.parent[bone]
            needed.add(bone)
    return all(same_bone(b, bones) is not None for b in needed)


def helps(body: Body, bone: int) -> bool:
    """Whether this bone helps the shoulder."""
    return bone in BREASTS and body.parent.get(bone) in UPPER_ARM


def fit(film: Film, movements: str, old: Body, new: Body) -> Dict[int, bytes]:
    """What changes in the movements when another body plays the part. All other bones do as before."""
    changes: Dict[int, bytes] = {}
    for bone, (number_at, keys, count, kind) in film.bones[movements].items():
        if bone in LOOSE and bone in new.order and not (helps(old, bone) and helps(new, bone)):
            width = POSITIONS[kind]             # something else hangs there: it stays where it belongs
            values = array("f", film.movements[keys:keys + 4 * width * count])
            for i, number in enumerate((*quaternion(new.turn[bone]), *new.place[bone])[:width - 1]):
                values[i::width] = array("f", [number] * count)
            changes[keys] = values.tobytes()
            continue
        target = same_bone(bone, new.order)
        if not is_face(bone) or target is None or bone not in old.order:
            continue
        above_old, above_new = old.on_head(old.parent[bone]), new.on_head(new.parent[target])
        before = quaternion(product(product(new.turn[target], above_new), turned(product(old.turn[bone], above_old))))
        between = product(above_old, turned(above_new))
        after = quaternion(between)
        if target != bone:
            changes[number_at] = struct.pack("<i", target)
        width = POSITIONS[kind]
        values = array("f", film.movements[keys:keys + 4 * width * count])
        turns = [values[i::width] for i in range(4)]
        # what one number of the old rotation adds to each number of the new one
        shares = [times(times(before, tuple(float(i == j) for j in range(4))), after) for i in range(4)]
        for i in range(4):
            a, b, c, d = (share[i] for share in shares)
            values[i::width] = array("f", [a * x + b * y + c * z + d * w for x, y, z, w in zip(*turns)])
        if kind == b"KRT0":
            places = [values[i::width] for i in range(4, 7)]
            start = moved(old.place[bone], between)
            for i in range(3):
                a, b, c = between[i], between[3 + i], between[6 + i]
                shift = new.place[target][i] - start[i]
                values[4 + i::width] = array("f", [a * x + b * y + c * z + shift for x, y, z in zip(*places)])
        changes[keys] = values.tobytes()
    return changes


# the leading parts of the films, each with a body of its own; the player is put together from his clothes and stays
ACTORS = ("cssweet", "cswoozie", "cscesar", "cstenpenny", "cssmoke", "cskendl", "csryder", "cstriada", "cspulaski", "csmaccer", "cstruth",
          "cskentpaul", "csrosenberg", "cszero", "cshernandez", "csmadddogg", "cstorino", "cstriada2", "csjethro", "cscatalina", "csjizzy",
          "csdwayne", "csjanitor", "csogloc", "cstbone", "csclaude", "cssalvatore", "csfarlie", "csbogman", "csoglocburger", "csdope", "csmaria",
          "cssuzie", "csslut", "csbdup", "csbigbearthin", "csburger1", "cslilbil", "cssilverman", "cssindacco", "cssmokevest", "csemmet",
          "csjose", "csbettina", "csmafgoon1_maffa", "csmafgoon2_maffb", "csgrove1", "csheckler1", "csheckler2", "csblue2", "csstew", "csbmydj",
          "cspunter1", "csdancea")

# those of them who exist only in the films. In the missions they need a body from the street, under a name of up to seven letters
ONLY_IN_FILMS = {"FCLAUDE": "csclaude", "FSALVAT": "cssalvatore", "FFARLIE": "csfarlie", "FBOGMAN": "csbogman", "FBURGER": "csoglocburger",
                 "FDOPE": "csdope", "FMARIA": "csmaria", "FSUZIE": "cssuzie", "FSLUT": "csslut", "FBDUP": "csbdup", "FBEAR": "csbigbearthin",
                 "FCLERK": "csburger1", "FLILBIL": "cslilbil", "FSILVER": "cssilverman", "FJOSE": "csjose", "FBETTIN": "csbettina",
                 "FTRIADA": "cstriada", "FTRIADB": "cstriada2", "FGOONA": "csmafgoon1_maffa", "FGOONB": "csmafgoon2_maffb", "FGROVE": "csgrove1",
                 "FHECKLA": "csheckler1", "FHECKLB": "csheckler2", "FBLUE": "csblue2", "FBMYDJ": "csbmydj", "FPUNTER": "cspunter1",
                 "FDANCE": "csdancea"}

# people in the archive of the films whom no film and no mission has a part for. Their place goes to the new bodies
UNUSED = ("CSBFYST", "CSBIGBEAR", "CSBIGBEAR2", "CSBLUE2_2", "CSBLUE2_3", "CSBLUE2_4", "CSBLUE2_5", "CSBLUE3", "CSBLUE4", "CSBMYBU", "CSBPACK",
          "CSBURGER2", "CSCONBOSS", "CSDANCEB", "CSDRUG1", "CSGFPROX", "CSHELPER1", "CSHELPER2", "CSHO", "CSOM2", "CSOMOST", "CSPLAS1", "CSPRO1",
          "CSPUNTER2", "CSSUIT2", "CSTEXAN", "CSTEXAN2", "CSTRIADA3", "CSTRIBOSS")
EXAMPLE = "SWEET"       # a body from the street, whose bones the new ones get

Pieces = Dict[int, bytes]       # what changes in a file, by where it stands

FILM_MODULE = "CUTSCENE.NM"     # the part of the program that is loaded for a film
_WAITING, _FIRST_AWAITED = 0x1230, 300


def film_module(module: bytes) -> bytes:
    """A film begins once its actors are loaded, but the original only waits for the ones with a number from 300 on, the bodies
    made for films. With people from the street in it a film could begin before they are there, and that stops the game. So it
    waits for all of them (7 is the first number of an ordinary person)."""
    test = struct.pack("<I", 0x28C30000 | _FIRST_AWAITED)       # slti v1, a2, 300
    if module[_WAITING:_WAITING + 8] != struct.pack("<I", 0x8D060000) + test or module.count(test) != 1:
        raise ValueError("the part of the program for the films is not what it should be")
    changed = bytearray(module)
    struct.pack_into("<H", changed, _WAITING + 4, 7)
    return bytes(changed)


def cast(films: Archive, actors: Archive, street: Archive, people: Sequence[str], rng: Random) -> Tuple[Pieces, Pieces]:
    """Somebody else for every part in the films, the same one everywhere: another film actor or, half of the time, somebody from
    the street. Their faces move as the films want it. Gives what changes in the films and in the bodies of the actors."""
    plays: Dict[str, List[Tuple[str, Film, Part]]] = {}
    for name in films.entries:
        if name.endswith(".CUT") and name[:-4] + ".IFP" in films:
            film = Film(films.file(name), films.file(name[:-4] + ".IFP"))
            for part in film.parts:
                if part.model in ACTORS and part.movements in film.bones:
                    plays.setdefault(part.model, []).append((name, film, part))
    if len(plays) != len(ACTORS):
        raise ValueError("the films have other actors than they should have")
    bodies = {name: Body(actors.file(name + ".DFF")) for name in ACTORS}
    free, others = rng.sample(ACTORS, len(ACTORS)), rng.sample(sorted(people), len(people))

    pieces: Pieces = {}
    dressed: Pieces = {}
    texts: Dict[str, Film] = {}
    for model in rng.sample(ACTORS, len(ACTORS)):
        moving = [film.bones[part.movements] for _, film, part in plays[model]]
        new = next((name for name in free if name != model and all(fits(bodies[name], bones) for bones in moving)), None)
        if new is None or rng.random() < 0.5:
            body = Body(street.file(others[-1] + ".DFF"))
            while JAW not in body.used:         # a few cannot open their mouths
                others.pop()
                body = Body(street.file(others[-1] + ".DFF"))
            new = others.pop()
            if not all(fits(body, bones) for bones in moving):
                raise ValueError("somebody from the street does not fit into a film")
        else:
            free.remove(new)
            body = bodies[new]
            if not all(helps(bodies[model], bone) for bone in BREASTS):
                first = actors.entries[new.upper() + ".DFF"][0] * Archive.SECTOR
                dressed.update({first + at: data for at, data in plain_shoulders(body).items()})
        for name, film, part in plays[model]:
            first = films.entries[name[:-4] + ".IFP"][0] * Archive.SECTOR
            for at, data in fit(film, part.movements, bodies[model], body).items():
                pieces[first + at] = data
            fields = [f.strip() for f in film.lines[part.line].split(",")]
            film.lines[part.line] = f"{fields[0]}, {new.lower()}, {fields[2]}" + ("\r" if film.lines[part.line].endswith("\r") else "")
            texts[name] = film
    for name, film in texts.items():
        text = "\n".join(film.lines).encode("latin-1")
        if len(text) >= film.size:
            raise ValueError("a film has no room for other actors")
        pieces[films.entries[name][0] * Archive.SECTOR] = text + bytes(film.size - len(text))
    return pieces, dressed


def film_actors_on_the_street(actors: Archive, street: Archive) -> Pieces:
    """Bodies for the missions for those who were only in the films. They take the place of people nobody ever sees."""
    room: List[List[int]] = []      # first sector and end of each free stretch
    slots = []
    for name in UNUSED:
        for kind in (".DFF", ".TXD"):
            first, length, slot = actors.entries[name + kind]
            room.append([first, first + length])
            slots.append((kind, slot))
    room.sort()
    joined = room[:1]
    for first, end in room[1:]:
        if first == joined[-1][1]:
            joined[-1][1] = end
        else:
            joined.append([first, end])
    pieces: Pieces = {}
    example = street.file(EXAMPLE + ".DFF")

    def enter(kind: str, name: str, first: int, length: int) -> None:
        slot = next(s for s in slots if s[0] == kind)
        slots.remove(slot)
        pieces[8 + 32 * slot[1]] = struct.pack("<IHH24s", first, length, 0, (name + kind).encode("latin-1"))
    made = []
    for name, actor in ONLY_IN_FILMS.items():
        body = street_body(actors.file(actor + ".DFF"), example)
        made.append((body + bytes(-len(body) % Archive.SECTOR), name, actor))
    for body, name, actor in sorted(made, key=lambda x: -len(x[0])):
        length = len(body) // Archive.SECTOR
        place = min((r for r in joined if r[1] - r[0] >= length), key=lambda r: r[1] - r[0], default=None)
        if place is None:
            raise ValueError("there is no room for the film actors")
        pieces[place[0] * Archive.SECTOR] = body
        enter(".DFF", name, place[0], length)
        enter(".TXD", name, *actors.entries[(actor + ".TXD").upper()][:2])      # the clothes are the same
        place[0] += length
    return pieces
