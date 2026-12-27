"""Bodies for the missions for the story's characters who only have one for the films.

A body from the street has 24 bones. A film actor has up to 53: lips, cheeks, eyelids and eyebrows of its own, and longer
fingers and toes. Outside the films the game goes by the place of a bone in the list and not by its number, so a film actor's
arms would follow somebody's face. `street_body` makes a body with the usual 24 bones out of a film actor: the whole face
belongs to the head then, and the fingertips to the fingers.

Matrices are written as in the game's files: rows, and a point is multiplied from the left."""
import math
import struct
from typing import Callable, Dict, Iterator, List, Optional, Sequence, Tuple

Matrix = Tuple[float, ...]      # nine numbers, row by row
Vector = Tuple[float, float, float]

STRUCT, EXTENSION, FRAMES, GEOMETRY, CLUMP, GEOMETRIES = 1, 3, 0x0E, 0x0F, 0x10, 0x1A
SKIN, SKELETON, NATIVE = 0x116, 0x11E, 0x510
STREET_BONES = 24
LEFT_FOOT, RIGHT_FOOT = 43, 53
SECTOR = 2048
ENTRY = struct.Struct("<II24s")     # in the list of the archive: first sector, sectors, name

# the small body that is made, and the actor it is made of
MADE = {"IGAVERY": "CSAVERY", "IGBIGM": "CSBIGM", "IGBJ": "CSBJ", "IGCAMJ": "CSCAMJ", "IGDEAL": "CSDEAL", "IGDIREC": "CSDIREC",
        "IGDLOVE": "CSDLOVE", "IGDORIS": "CSDORIS", "IGDWAYN": "CSDWAYN", "IGJETRO": "CSJETRO", "IGKELLY": "CSKELLY", "IGKENT": "CSKENT",
        "IGMAUDE": "CSMAUDE", "IGRICH": "CSRICH", "IGUMBTO": "CSUMBTO"}
# people in the archive whom no film and no mission has a part for. Their place goes to the new bodies
UNUSED = ("CSGANGA", "CSZEPP", "GUESTC", "GUESTD", "CSLANCE", "DIAZ", "CSCOUGR", "CSGANGB", "CSMITCH", "GANGB", "GUESTA", "GUESTB",
          "KGOONB", "CSMIKE", "COUGAR", "CSALSCB")
EXAMPLE = "IGDIAZ"      # a body from the street, whose bones the new ones get


# ---------------------------------------------------------------- a little arithmetic
def product(a: Matrix, b: Matrix) -> Matrix:
    return tuple(sum(a[3 * r + k] * b[3 * k + c] for k in range(3)) for r in range(3) for c in range(3))


def turned(m: Matrix) -> Matrix:
    """The other way round: rows and columns swapped, which undoes a rotation."""
    return m[0], m[3], m[6], m[1], m[4], m[7], m[2], m[5], m[8]


def moved(v: Sequence[float], m: Matrix) -> Vector:
    return tuple(sum(v[k] * m[3 * k + c] for k in range(3)) for c in range(3))


def _upright(m: Matrix) -> Matrix:
    """The files' matrices are not quite straight; this makes them so."""
    def one(v: Sequence[float]) -> Vector:
        size = math.sqrt(sum(x * x for x in v))
        return tuple(x / size for x in v)
    x = one(m[0:3])
    along = sum(a * b for a, b in zip(x, m[3:6]))
    y = one([b - along * a for a, b in zip(x, m[3:6])])
    return x + y + (x[1] * y[2] - x[2] * y[1], x[2] * y[0] - x[0] * y[2], x[0] * y[1] - x[1] * y[0])


# ---------------------------------------------------------------- bodies
def _chunks(data: bytes, at: int, end: int) -> Iterator[Tuple[int, int, int]]:
    """Kind, start and size of each chunk between these two places."""
    while at + 12 <= end:
        kind, size = struct.unpack_from("<II", data, at)
        if at + 12 + size > end:
            raise ValueError("a body is not what it should be")
        yield kind, at + 12, size
        at += 12 + size


def _inside(data: bytes, at: int, size: int, *kinds: int) -> Tuple[int, int]:
    for kind in kinds:
        at, size = next(((a, s) for k, a, s in _chunks(data, at, at + size) if k == kind), (0, 0))
        if not at:
            raise ValueError("a body has a part missing")
    return at, size


def _length(data: bytes) -> int:
    """Without the empty rest of the last sector."""
    if len(data) < 12 or struct.unpack_from("<I", data)[0] != CLUMP:
        raise ValueError("this is not a body")
    return 12 + struct.unpack_from("<I", data, 4)[0]


class Body:
    """The skeleton of a body: how each bone hangs on its parent, and where it is in the skin."""

    def __init__(self, data: bytes):
        self.data = data = data[:_length(data)]
        self.clump = clump, size = _inside(data, 0, len(data), CLUMP)
        self.frames = _inside(data, clump, size, FRAMES)
        first, _ = _inside(data, *self.frames, STRUCT)
        frames = [struct.unpack_from("<12fii", data, first + 4 + 56 * i) for i in range(struct.unpack_from("<I", data, first)[0])]
        self.frame_of: Dict[int, int] = {}      # by the number of the bone
        self.order: List[int] = []              # the bones in the order in which the game counts them
        extras = [(a, s) for kind, a, s in _chunks(data, self.frames[0], sum(self.frames)) if kind == EXTENSION]
        for index, (at, length) in enumerate(extras):
            for kind, a, _ in _chunks(data, at, at + length):
                if kind == SKELETON:
                    _, bone, bones = struct.unpack_from("<IiI", data, a)
                    if bone >= 0:
                        self.frame_of[bone] = index
                    if bones:
                        self.order = [struct.unpack_from("<i", data, a + 20 + 12 * i)[0] for i in range(bones)]
        if not self.order or set(self.order) != set(self.frame_of):
            raise ValueError("a body has no proper skeleton")
        bone_of = {frame: bone for bone, frame in self.frame_of.items()}
        self.parent: Dict[int, Optional[int]] = {bone: bone_of.get(frames[frame][12]) for bone, frame in self.frame_of.items()}

        self.skin, self.skin_size = _inside(data, clump, size, GEOMETRIES, GEOMETRY, EXTENSION, SKIN)
        platform, bones = struct.unpack_from("<II", data, self.skin + 12)
        if platform != 4 or bones != len(self.order) or self.skin_size != 20 + 64 * bones:
            raise ValueError("a body has an unknown skin")
        self.inverse = [struct.unpack_from("<16f", data, self.skin + 20 + 64 * i) for i in range(bones)]

    def in_skin(self, bone: int) -> Tuple[Matrix, Vector]:
        """Where the bone is while the body stands as it was made."""
        m = self.inverse[self.order.index(bone)]
        turn = _upright(turned(m[0:3] + m[4:7] + m[8:11]))
        return turn, moved([-x for x in m[12:15]], turn)

    def below(self, bone: int) -> int:
        """The toes have no number of their own."""
        return next(b for b in self.order if self.parent[b] == bone)

    def weights(self) -> List[int]:
        """The places of all weights: four words for each corner of the skin. Each part of the skin is a list of packets for the
        graphics hardware that point to their data, and the weights are the fifth kind. Packets share corners with their
        neighbours."""
        data = self.data
        at, size = _inside(data, *self.clump, GEOMETRIES, GEOMETRY, EXTENSION, NATIVE)
        if struct.unpack_from("<I", data, at + 12)[0] != 4:
            raise ValueError("a body is for another machine")
        found, here, end = set(), at + 16, at + size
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
                if kind not in (1, 3):
                    raise ValueError("a body has unknown packets")
                if kind == 3 and unpack & 0xFF00FFFF == 0x6C008004:
                    start = here + 16 * address
                    found.update(range(start, start + 16 * (unpack >> 16 & 255), 16))
                tag += 16 + (16 * (word & 0xFFFF) if kind == 1 else 0)      # the first kind brings its data along
            here += length
        if not found:
            raise ValueError("a body has no weights")
        return sorted(found)


def _replaced(data: bytes, changes: Dict[int, bytes], at: int, end: int) -> bytes:
    """The chunks between these places, with new contents for those that start there."""
    out = []
    for kind, start, size in _chunks(data, at, end):
        if start in changes:
            new = changes[start]
        elif any(start <= place < start + size for place in changes):
            new = _replaced(data, changes, start, start + size)
        else:
            new = data[start:start + size]
        out.append(struct.pack("<II", kind, len(new)) + data[start - 4:start] + new)
    return b"".join(out)


def street_body(film: bytes, street: bytes) -> bytes:
    """The film actor with the bones of somebody from the street."""
    actor, person = Body(film), Body(street)
    if len(person.order) != STREET_BONES:
        raise ValueError("the example is nobody from the street")
    toes = {person.below(foot): actor.below(foot) for foot in (LEFT_FOOT, RIGHT_FOOT)}
    old_of = {bone: toes.get(bone, bone) for bone in person.order}
    if not set(old_of.values()) <= set(actor.order):
        raise ValueError("the actor lacks a bone")
    new_of = {old: new for new, old in old_of.items()}

    def heir(bone: Optional[int]) -> int:
        """Which bone of the new body this one becomes: itself, or the next one above that is still there."""
        while bone not in new_of:
            if bone is None:
                raise ValueError("a bone has nobody to go to")
            bone = actor.parent[bone]
        return new_of[bone]
    index = [person.order.index(heir(bone)) for bone in actor.order]
    spots = {bone: actor.in_skin(old_of[bone]) for bone in person.order}

    # the skeleton: that of the example, with the actor's measures
    start, room = person.frames
    skeleton = bytearray(person.data[start:start + room])
    for bone, frame in person.frame_of.items():
        above = person.parent[bone]
        if above is not None:
            (turn, place), (base, origin) = spots[bone], spots[above]
            local = product(turn, turned(base)) + moved([a - b for a, b in zip(place, origin)], turned(base))
            struct.pack_into("<12f", skeleton, 12 + 4 + 56 * frame, *local)

    # the skin: the same weights for other bones
    data = bytearray(actor.data)
    for corner in actor.weights():
        sums: Dict[int, float] = {}
        for word in struct.unpack_from("<4I", data, corner):
            bone = (word & 0x3FC) >> 2
            if bone:
                weight = struct.unpack("<f", struct.pack("<I", word & ~0x3FF))[0]
                sums[index[bone - 1]] = sums.get(index[bone - 1], 0.0) + weight
        words = [struct.unpack("<I", struct.pack("<f", weight))[0] & ~0x3FF | (bone + 1) << 2
                 for bone, weight in sorted(sums.items(), key=lambda x: -x[1])]
        struct.pack_into("<4I", data, corner, *(words + [0] * 4)[:4])
    skin = bytearray(data[actor.skin:actor.skin + 12]) + struct.pack("<II", 4, STREET_BONES)
    struct.pack_into("<I", skin, 4, 8 + 64 * STREET_BONES)
    for bone, example in zip(person.order, person.inverse):
        turn, place = spots[bone]
        back = turned(turn)
        shift = moved([-x for x in place], back)
        skin += struct.pack("<16f", *back[0:3], example[3], *back[3:6], example[7], *back[6:9], example[11], *shift, example[15])
    return _replaced(bytes(data), {actor.frames[0]: bytes(skeleton), actor.skin: bytes(skin)}, 0, len(data))


# ---------------------------------------------------------------- the archive
def new_bodies(listing: bytes, piece: Callable[[int, int], bytes]) -> Tuple[bytes, Dict[int, bytes]]:
    """The list of the archive with the new bodies, and what changes in the archive itself, by where it stands. piece(start, size)
    reads from the archive.

    The game reads neighbours in one go when it wants both, so nothing that stays may move: a new body takes the entry and
    the place of an old one. Its clothes are a copy, in the place of the old ones'."""
    entries = {}
    for at in range(0, len(listing) - ENTRY.size + 1, ENTRY.size):
        first, length, raw = ENTRY.unpack_from(listing, at)
        entries[raw.split(b"\0")[0].decode("latin-1").upper()] = first, length, at

    def file(name: str) -> bytes:
        first, length, _ = entries[name]
        return piece(first * SECTOR, length * SECTOR)
    if any(name + ".DFF" in entries for name in MADE):
        raise ValueError("the archive has these bodies already")
    example = file(EXAMPLE + ".DFF")
    bodies = {}
    for name, actor in MADE.items():
        body = street_body(file(actor + ".DFF"), example)
        bodies[name] = body + bytes(-len(body) % SECTOR)
    new, pieces = bytearray(listing), {}
    free = list(UNUSED)
    for name, body in sorted(bodies.items(), key=lambda x: -len(x[1])):
        clothes = file(MADE[name] + ".TXD")
        old = min((o for o in free if entries[o + ".DFF"][1] * SECTOR >= len(body) and entries[o + ".TXD"][1] * SECTOR >= len(clothes)),
                  key=lambda o: entries[o + ".DFF"][1], default=None)
        if old is None:
            raise ValueError("there is no room for the new bodies")
        free.remove(old)
        first, _, at = entries[old + ".DFF"]
        ENTRY.pack_into(new, at, first, len(body) // SECTOR, (name + ".DFF").encode("latin-1"))
        pieces[first * SECTOR] = body
        first, length, at = entries[old + ".TXD"]
        ENTRY.pack_into(new, at, first, length, (name + ".TXD").encode("latin-1"))
        pieces[first * SECTOR] = clothes
    return bytes(new), pieces
