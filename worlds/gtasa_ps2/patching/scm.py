"""Take the game's compiled mission script (MAIN.SCM and SCRIPT.IMG) apart and put it back together.

    scm = Script.parse(main, image)      every instruction as an object, jumps as references to labels
    scm.build() == (main, image)         an unchanged script comes out byte for byte the same

Layout of MAIN.SCM:
    0            GOTO past the variables, the letter s, then the space for the global variables (it is part of every save)
    objects      GOTO, 0, the number of object names, 24 bytes for each
    missions     GOTO, 1, size of the main part, size of the largest mission, number of missions, most local variables, offsets
    streams      GOTO, 2, size of the largest streamed script, number of them, 28 bytes for each
    two more     GOTO, 3 and GOTO, 4
    main code    jumps are absolute
    missions     one after the other; jumps inside one are negative, counted from its start
SCRIPT.IMG holds the streamed scripts, small ones that are loaded when they are needed. Jumps like in a mission.
"""
import json
import pkgutil
import struct
import zlib
from typing import Dict, List, Optional, Sequence, Tuple

INT32, GLOBAL, LOCAL, INT8, INT16, FLOAT, GLOBAL_LIST, LOCAL_LIST, TEXT, GLOBAL_TEXT, LOCAL_TEXT = range(1, 12)
GLOBAL_TEXTS, LOCAL_TEXTS, ANY_TEXT, TEXT16, GLOBAL_TEXT16, LOCAL_TEXT16, GLOBAL_TEXTS16, LOCAL_TEXTS16 = range(12, 20)
RAW = 0                  # 128 bytes for the makers' debug file
LISTS = (GLOBAL_LIST, LOCAL_LIST, GLOBAL_TEXTS, LOCAL_TEXTS, GLOBAL_TEXTS16, LOCAL_TEXTS16)
SIMPLE = {INT32: "i", GLOBAL: "H", LOCAL: "H", INT8: "b", INT16: "h", FLOAT: "f", GLOBAL_TEXT: "H", LOCAL_TEXT: "H",
          GLOBAL_TEXT16: "H", LOCAL_TEXT16: "H"}
MISSION_SPACE = 200000   # the main part has to end before this address; the running mission is loaded there
MISSION_LIMIT = 69000
CONDITION_NOT = 0x8000
SECTOR = 2048


def _table() -> Dict[int, list]:
    raw = pkgutil.get_data(__package__, "opcodes.json") if __package__ else None
    if raw is None:
        import os
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "opcodes.json"), "rb") as f:
            raw = f.read()
    return {int(k): v for k, v in json.loads(raw).items()}


OPS = _table()           # number: name and what follows: i a value, o a result, v a variable, t a text, l a jump, r, *
CODE = {v[0]: k for k, v in OPS.items()}
VARIADIC = {v[0] for v in OPS.values() if v[1].endswith("*")}  # the extra values fill the new script's variables; 0 ends the list


class Label:
    """A place in the script."""
    __slots__ = ("name",)

    def __init__(self, name: str) -> None:
        self.name = name

    def __repr__(self) -> str:
        return f"@{self.name}"


class Arg:
    __slots__ = ("kind", "value")

    def __init__(self, kind: int, value) -> None:
        self.kind, self.value = kind, value

    def __repr__(self) -> str:
        k, v = self.kind, self.value
        if k in (GLOBAL, GLOBAL_TEXT, GLOBAL_TEXT16):
            return {GLOBAL: "$", GLOBAL_TEXT: "s$", GLOBAL_TEXT16: "v$"}[k] + (str(v // 4) if v % 4 == 0 else f"?{v}")
        if k in (LOCAL, LOCAL_TEXT, LOCAL_TEXT16):
            return f"{v}@" + {LOCAL: "", LOCAL_TEXT: "s", LOCAL_TEXT16: "v"}[k]
        if k in LISTS:
            base, index, size, how = v
            first = f"${base // 4}" if k in (GLOBAL_LIST, GLOBAL_TEXTS, GLOBAL_TEXTS16) else f"{base}@"
            return f"{first}[{f'${index // 4}' if how & 0x80 else f'{index}@'}:{size}{'ifsv'[how & 3]}]" + ("" if k < TEXT else "s")
        if k in (TEXT, ANY_TEXT, TEXT16):
            return f"'{v}'"
        return repr(v)

    def __eq__(self, other) -> bool:
        return isinstance(other, Arg) and (self.kind, self.value) == (other.kind, other.value)


class Op:
    """One instruction. `at` is where it stood in the original file, for reading and for finding things."""
    __slots__ = ("code", "args", "at", "labels", "ended", "junk")

    def __init__(self, code: int, args: Optional[list] = None, at: int = -1, ended: bool = False) -> None:
        self.code, self.args, self.at, self.labels, self.ended = code, args or [], at, [], ended
        self.junk = None  # what stands behind the zero of a short text

    @property
    def name(self) -> str:
        known = OPS.get(self.code & 0x7FFF)
        return known[0] if known else f"OP_{self.code & 0x7FFF:04X}"

    @property
    def negated(self) -> bool:
        return bool(self.code & CONDITION_NOT)

    def __repr__(self) -> str:
        return ("NOT " if self.negated else "") + self.name + " " + ", ".join(map(repr, self.args))

    def values(self) -> list:
        return [a.value for a in self.args]


def number(value: int) -> Arg:
    """A whole number in the shortest form, like the original compiler writes it."""
    return Arg(INT8 if -128 <= value < 128 else INT16 if -32768 <= value < 32768 else INT32, value)


def real(value: float) -> Arg:
    return Arg(FLOAT, struct.unpack("<f", struct.pack("<f", value))[0])


def variable(index: int) -> Arg:
    return Arg(GLOBAL, index * 4)


def local(index: int) -> Arg:
    return Arg(LOCAL, index)


def text(value: str) -> Arg:
    return Arg(TEXT if len(value) < 8 else ANY_TEXT, value)


def op(name: str, *args) -> Op:
    """op("SET_VAR_INT", variable(5), 1). Plain Python values are turned into arguments."""
    negate = name.startswith("NOT ")
    made = []
    for a in args:
        if isinstance(a, (Arg, Label)):
            made.append(a if isinstance(a, Arg) else Arg(INT32, a))
        elif isinstance(a, int):
            made.append(number(int(a)))
        elif isinstance(a, float):
            made.append(real(a))
        else:
            made.append(text(a))
    code = CODE[name[4:] if negate else name]
    wanted = OPS[code][1]
    if len(made) != len(wanted) and not (wanted.endswith("*") and len(made) >= len(wanted) - 1):
        raise ValueError(f"{name} takes {len(wanted)} values, not {len(made)}")
    return Op(code | (CONDITION_NOT if negate else 0), made, ended=wanted.endswith("*"))


class Reader:
    def __init__(self, data: bytes, at: int) -> None:
        self.data, self.at = data, at

    def take(self, form: str):
        value, = struct.unpack_from("<" + form, self.data, self.at)
        self.at += struct.calcsize("<" + form)
        return value

    def arg(self) -> Optional[Arg]:
        kind = self.take("B")
        if kind == 0:
            return None
        if kind in SIMPLE:
            return Arg(kind, self.take(SIMPLE[kind]))
        if kind in LISTS:
            return Arg(kind, (self.take("H"), self.take("H"), self.take("B"), self.take("B")))
        if kind in (TEXT, ANY_TEXT, TEXT16):
            size = 8 if kind == TEXT else 16 if kind == TEXT16 else self.take("B")
            self.at += size
            return Arg(kind, self.data[self.at - size:self.at])
        raise ValueError(f"a value of kind {kind} at {self.at - 1:#x}")


def _read_ops(data: bytes, start: int, end: int) -> List[Op]:
    r, found = Reader(data, start), []
    while r.at < end:
        at = r.at
        code = r.take("H")
        known = OPS.get(code & 0x7FFF)
        if known is None:
            raise ValueError(f"unknown instruction {code:04x} at {at:#x} after {found[-3:]}")
        this = Op(code, at=at)
        for letter in known[1]:
            if letter == "*":
                this.ended = True
                while (a := r.arg()) is not None:
                    this.args.append(a)
            elif letter == "r":
                this.args.append(Arg(RAW, data[r.at:r.at + 128]))
                r.at += 128
            else:
                a = r.arg()
                if a is None:
                    raise ValueError(f"early end in {known[0]} at {at:#x}")
                this.args.append(a)
        for i, a in enumerate(this.args):
            if a.kind in (TEXT, ANY_TEXT, TEXT16):
                word, _, rest = a.value.partition(b"\0")
                full = len(a.value)
                a.value = word.decode("ascii")
                if a.kind == ANY_TEXT and len(word) != full:
                    raise ValueError(f"a text with a zero at {at:#x}")
                if rest.strip(b"\0"):
                    this.junk = dict(this.junk or {}, **{str(i): (a.value, rest)})
        found.append(this)
    if r.at != end:
        raise ValueError(f"the code runs {r.at - end} bytes over its end {end:#x}")
    return found


def _arg_bytes(this: Op, i: int, a: Arg, place) -> bytes:
    k, value = a.kind, a.value
    if isinstance(value, Label):
        value = place(value)
    if k in SIMPLE:
        return struct.pack("<B" + SIMPLE[k], k, value)
    if k in LISTS:
        return struct.pack("<BHHBB", k, *value)
    if k == RAW:
        return value
    raw = value.encode("ascii")
    if k == ANY_TEXT:
        return struct.pack("<BB", k, len(raw)) + raw
    size = 8 if k == TEXT else 16
    if len(raw) > size:
        raise ValueError(f"bad text {value!r}")
    if len(raw) < size:
        kept = this.junk.get(str(i)) if this.junk else None
        raw += b"\0" + (kept[1] if kept and kept[0] == value else bytes(size - 1 - len(raw)))
    return bytes([k]) + raw


def length(part: Sequence[Op]) -> int:
    return sum(map(_size, part))


def _size(this: Op, _zero=lambda _label: 0) -> int:
    n = 2 + this.ended
    for i, a in enumerate(this.args):
        k = a.kind
        if k in SIMPLE:
            n += {"i": 5, "f": 5, "H": 3, "h": 3, "b": 2}[SIMPLE[k]]
        elif k in LISTS:
            n += 7
        else:
            n += len(_arg_bytes(this, i, a, _zero))
    return n


class Script:
    def __init__(self) -> None:
        self.variable_bytes = 0
        self.variables = b""
        self.letter = 0
        self.objects: List[bytes] = []
        self.tail: List[bytes] = []         # what the last two parts of the header hold
        self.locals = 0                     # the most local variables a mission has
        self.exclusive = 0
        self.main: List[Op] = []
        self.missions: List[List[Op]] = []
        self.streams: List[List[Op]] = []
        self.stream_names: List[str] = []
        self.stream_order: List[int] = []   # in which order they lie in SCRIPT.IMG
        self.empty: Dict[int, bytes] = {}   # a streamed script that holds no code (there is one, AAA)
        self._count = 0

    # ---------------------------------------------------------------- reading
    @classmethod
    def parse(cls, data: bytes, image: bytes) -> "Script":
        s, places, at = cls(), [], 0
        for i in range(6):
            code, kind, following, letter = struct.unpack_from("<HBiB", data, at)
            if (code, kind) != (2, 1) or i and letter != i - 1:
                raise ValueError("this is not a mission script of San Andreas")
            if not i:
                s.letter = letter
            places.append((at + 8, following))
            at = following
        s.variable_bytes, s.variables = places[0][1], data[8:places[0][1]]
        a, b = places[1]
        s.objects = [data[i:i + 24] for i in range(a + 4, b, 24)]
        size, _largest, count, s.exclusive, s.locals = struct.unpack_from("<iiHHi", data, places[2][0])
        offsets = list(struct.unpack_from(f"<{count}i", data, places[2][0] + 16))
        if len(s.objects) != struct.unpack_from("<i", data, a)[0] or offsets[0] != size or places[2][0] + 16 + 4 * count != places[2][1]:
            raise ValueError("unexpected header")
        _big, streams = struct.unpack_from("<ii", data, places[3][0])
        entries = [struct.unpack_from("<20sii", data, places[3][0] + 8 + 28 * i) for i in range(streams)]
        s.tail = [data[a:b] for a, b in places[4:]]
        s.main = _read_ops(data, places[5][1], size)
        s.missions = [_read_ops(data, a, b) for a, b in zip(offsets, offsets[1:] + [len(data)])]
        if image[:4] != b"VER2":
            raise ValueError("unexpected SCRIPT.IMG")
        inside = {}
        for i in range(struct.unpack_from("<i", image, 4)[0]):
            sector, sectors, name = struct.unpack_from("<II24s", image, 8 + 32 * i)
            inside[name.split(b"\0")[0].decode("ascii").upper()] = (sector, sectors, name)
        order = []
        for i, (name, _at, length) in enumerate(entries):
            word = name.split(b"\0")[0].decode("ascii")
            sector, _sectors, _name = inside[word.upper() + ".SCM"]
            s.stream_names.append(word)
            code = image[sector * SECTOR:sector * SECTOR + length]
            if length <= 8:
                s.empty[i] = code
            s.streams.append([] if length <= 8 else _read_ops(code, 0, length))
            order.append((sector, i))
        s.stream_order = [i for _, i in sorted(order)]
        s._names_in_image = [inside[n.upper() + ".SCM"][2] for n in s.stream_names]
        main_at = {o.at: o for o in s.main}
        parts = [(s.main, 0, "main")] + [(m, a, f"m{i}") for i, (m, a) in enumerate(zip(s.missions, offsets))]
        parts += [(m, 0, f"s{i}") for i, m in enumerate(s.streams)]
        for part, base, name in parts:
            here = {o.at - base: o for o in part} if part is not s.main else main_at
            for o in part:
                letters = OPS[o.code & 0x7FFF][1]
                if "l" not in letters:
                    continue
                spare = letters.startswith(("iiil", "il"))      # the unused places of a SWITCH
                for i, a in enumerate(o.args):
                    if i < len(letters) and letters[i] == "l":
                        if a.kind != INT32:
                            if spare and a.value == 0 or o.name == "LAUNCH_MISSION":
                                continue
                            raise ValueError(f"a jump of kind {a.kind} at {name} {o.at - base:#x}")
                        target = (main_at if a.value >= 0 else here).get(abs(a.value))
                        if target is None:
                            if spare and a.value == 0:
                                continue
                            raise ValueError(f"the jump at {name} {o.at - base:#x} to {a.value} points into the middle of something")
                        if not target.labels:
                            target.labels.append(Label(f"{'main' if a.value >= 0 else name}_{abs(a.value):x}"))
                        a.value = target.labels[0]
        return s

    def shorten(self, mission: List[Op]) -> None:
        """Leaves out the words that say "one condition follows": that is how the game takes it anyway."""
        kept: List[Op] = []
        waiting: List[Label] = []
        for o in mission:
            if o.name == "ANDOR" and o.args[0].value == 0 and not o.ended:
                waiting += o.labels
                continue
            o.labels[:0] = waiting
            waiting = []
            kept.append(o)
        if waiting:
            raise ValueError("a condition is missing at the end")
        mission[:] = kept

    # ---------------------------------------------------------------- writing
    def build(self) -> Tuple[bytes, bytes]:
        header = [self.variable_bytes]
        header.append(header[-1] + 8 + 4 + 24 * len(self.objects))
        header.append(header[-1] + 8 + 16 + 4 * len(self.missions))
        header.append(header[-1] + 8 + 8 + 28 * len(self.streams))
        for piece in self.tail:
            header.append(header[-1] + 8 + len(piece))
        parts = [self.main] + self.missions + self.streams
        places: Dict[int, int] = {}
        owner: Dict[int, int] = {}
        at, sizes = header[-1], []
        for n, part in enumerate(parts):
            if n > len(self.missions):
                at = 0                      # every streamed script counts from its own start
            begin = at
            for o in part:
                for mark in o.labels:
                    if id(mark) in places:
                        raise ValueError(f"the label {mark} stands at two places")
                    places[id(mark)], owner[id(mark)] = at, n
                at += _size(o)
            sizes.append((begin, at))
        if sizes[0][1] > MISSION_SPACE:
            raise ValueError(f"the main part is {sizes[0][1] - MISSION_SPACE} bytes too long")
        first_stream = 1 + len(self.missions)
        largest = max(b - a for a, b in sizes[1:first_stream])
        if largest > MISSION_LIMIT:
            raise ValueError(f"a mission is {largest - MISSION_LIMIT} bytes too long")
        lengths = [len(self.empty.get(i, b"")) or b - a for i, (a, b) in enumerate(sizes[first_stream:])]

        out = bytearray(struct.pack("<HBiB", 2, 1, header[0], self.letter))
        out += self.variables[:self.variable_bytes - 8].ljust(self.variable_bytes - 8, b"\0")
        out += struct.pack("<HBiBi", 2, 1, header[1], 0, len(self.objects)) + b"".join(self.objects)
        out += struct.pack("<HBiBiiHHi", 2, 1, header[2], 1, sizes[0][1], largest, len(self.missions), self.exclusive, self.locals)
        out += b"".join(struct.pack("<i", a) for a, _ in sizes[1:first_stream])
        out += struct.pack("<HBiBii", 2, 1, header[3], 2, max(lengths), len(lengths))
        behind = sizes[first_stream - 1][1]
        for i, (name, length) in enumerate(zip(self.stream_names, lengths)):
            out += struct.pack("<20sii", name.encode("ascii"), 0 if i in self.empty else behind, length)
            behind += length
        tail = list(self.tail)
        tail[1] = struct.pack("<i", self.variable_bytes - 8) + tail[1][4:]
        for i, piece in enumerate(tail):
            out += struct.pack("<HBiB", 2, 1, header[4 + i], 3 + i) + piece

        def write(n: int) -> bytes:
            base, found = sizes[n][0], []

            def place(mark: Label) -> int:
                if id(mark) not in places:
                    raise ValueError(f"the label {mark} is used but stands nowhere")
                if owner[id(mark)] == 0:
                    return places[id(mark)]
                if owner[id(mark)] != n:
                    raise ValueError(f"{mark} is inside another mission")
                return base - places[id(mark)]
            for o in parts[n]:
                found.append(struct.pack("<H", o.code))
                found += [_arg_bytes(o, i, a, place) for i, a in enumerate(o.args)]
                if o.ended:
                    found.append(b"\0")
            return b"".join(found)

        for n in range(first_stream):
            out += write(n)
        return bytes(out), self._image([self.empty.get(i) or write(first_stream + i) for i in range(len(self.streams))])

    def _image(self, codes: List[bytes]) -> bytes:
        sector = (8 + 32 * len(codes) + SECTOR - 1) // SECTOR
        head, body = {}, b""
        for i in self.stream_order:
            sectors = (len(codes[i]) + SECTOR - 1) // SECTOR
            head[i] = struct.pack("<II24s", sector, sectors, self._names_in_image[i])
            body += codes[i].ljust(sectors * SECTOR, b"\0")
            sector += sectors
        out = struct.pack("<4si", b"VER2", len(codes)) + b"".join(head[i] for i in self.stream_order)
        return out.ljust(-(-len(out) // SECTOR) * SECTOR, b"\0") + body

    # ---------------------------------------------------------------- editing
    def new_label(self, name: str = "new") -> Label:
        self._count += 1
        return Label(f"{name}_{self._count}")

    @staticmethod
    def mark(o: Op, label: Optional[Label] = None) -> Label:
        """The label of an instruction, made if there is none."""
        if label is not None:
            o.labels.append(label)
            return label
        if not o.labels:
            o.labels.append(Label(f"at_{o.at:x}_{id(o):x}"))
        return o.labels[0]

    def add_stream(self, name: str, code: List[Op]) -> int:
        self.stream_order.append(len(self.streams))
        self.stream_names.append(name)
        self._names_in_image.append((name + ".scm").encode("ascii"))
        self.streams.append(code)
        return len(self.streams) - 1

    def listing(self) -> str:
        lines = [f"variables {self.variable_bytes // 4}"]
        for i, name in enumerate(self.objects):
            lines.append(f"object {-i} {name.split(bytes(1))[0].decode('latin1')}")
        parts = [("MAIN", self.main)] + [(f"MISSION {i}", m) for i, m in enumerate(self.missions)]
        parts += [(f"STREAM {i} {n}", m) for i, (n, m) in enumerate(zip(self.stream_names, self.streams))]
        for title, part in parts:
            lines.append(f"\n======== {title} ========")
            base = part[0].at if title.startswith("MISSION") else 0
            for o in part:
                lines += [f":{mark.name}" for mark in o.labels]
                lines.append(f"{o.at - base:6d}  {o!r}")
        return "\n".join(lines) + "\n"


def layout(data: bytes) -> int:
    """A number for where everything lies in a built script. A saved game remembers places in the script."""
    variables, = struct.unpack_from("<i", data, 3)
    missions, = struct.unpack_from("<i", data, variables + 3)
    code, = struct.unpack_from("<i", data, missions + 3)
    return zlib.crc32(data[missions:code], variables) >> 2 | 1 << 30
