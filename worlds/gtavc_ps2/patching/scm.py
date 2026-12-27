"""Take the game's compiled mission script (MAIN.SCM) apart and put it back together.

    scm = Script.parse(data)      every instruction as an object, jumps as references to labels
    scm.build() == data           an unchanged script comes out byte for byte the same

Layout of the file:
    0            GOTO past the variables, then the space for the global variables (it is part of every save)
    objects      GOTO, a zero byte, the number of object names, 24 bytes for each
    missions     GOTO, a one byte, size of the main part, size of the largest mission, number of missions, offsets
    main code    jumps are absolute
    missions     one after the other; jumps inside one are negative, counted from its start
"""
import json
import pkgutil
import struct
import zlib
from typing import Dict, List, Optional

INT32, GLOBAL, LOCAL, INT8, INT16, FLOAT = 1, 2, 3, 4, 5, 6
MISSION_SPACE = 205000   # the main part has to end before this address; the running mission is loaded there
MISSION_LIMIT = 35000
CONDITION_NOT = 0x8000


def _table() -> Dict[int, list]:
    raw = pkgutil.get_data(__package__, "opcodes.json") if __package__ else None
    if raw is None:
        import os
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "opcodes.json"), "rb") as f:
            raw = f.read()
    return {int(k): v for k, v in json.loads(raw).items()}


OPS = _table()
CODE = {v[0]: k for k, v in OPS.items()}
VARIADIC = {"START_NEW_SCRIPT"}  # its extra values fill the new script's local variables; 0 ends the list


class Label:
    """A place in the script. `code` is None for a jump that points at nothing we know (none in the original)."""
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
        if self.kind == GLOBAL:
            return f"${self.value // 4}" if self.value % 4 == 0 else f"$?{self.value}"
        if self.kind == LOCAL:
            return f"{self.value}@"
        if self.kind == 0:
            return f"'{self.value}'"
        return repr(self.value)

    def __eq__(self, other) -> bool:
        return isinstance(other, Arg) and (self.kind, self.value) == (other.kind, other.value)


class Op:
    """One instruction. `at` is where it stood in the original file, for reading and for finding things."""
    __slots__ = ("code", "args", "at", "labels", "ended", "junk")

    def __init__(self, code: int, args: Optional[list] = None, at: int = -1, ended: bool = False) -> None:
        self.code, self.args, self.at, self.labels, self.ended = code, args or [], at, [], ended
        self.junk = {}  # what stands behind the zero of a short text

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
    return Arg(0, value)


def op(name: str, *args) -> Op:
    """op("SET_VAR_INT", variable(5), 1). Plain Python values are turned into arguments."""
    negate = name.startswith("NOT ")
    made = []
    for a in args:
        if isinstance(a, (Arg, Label)):
            made.append(a if isinstance(a, Arg) else Arg(INT32, a))
        elif isinstance(a, bool) or isinstance(a, int):
            made.append(number(int(a)))
        elif isinstance(a, float):
            made.append(real(a))
        else:
            made.append(text(a))
    return Op(CODE[name[4:] if negate else name] | (CONDITION_NOT if negate else 0), made,
              ended=(name in VARIADIC))


class Reader:
    def __init__(self, data: bytes, at: int) -> None:
        self.data, self.at = data, at

    def take(self, form: str):
        value, = struct.unpack_from("<" + form, self.data, self.at)
        self.at += struct.calcsize(form)
        return value

    def arg(self) -> Optional[Arg]:
        kind = self.data[self.at]
        if kind > FLOAT:
            raw = self.data[self.at:self.at + 8]
            self.at += 8
            return Arg(0, raw)
        self.at += 1
        if kind == 0:
            return None
        if kind == FLOAT:
            return Arg(kind, self.take("f"))
        return Arg(kind, self.take({INT32: "i", GLOBAL: "H", LOCAL: "H", INT8: "b", INT16: "h"}[kind]))


def _read_ops(data: bytes, start: int, end: int) -> List[Op]:
    r, found = Reader(data, start), []
    while r.at < end:
        at = r.at
        code = r.take("H")
        known = OPS.get(code & 0x7FFF)
        if known is None:
            raise ValueError(f"unknown instruction {code:04x} at {at:#x} after {found[-3:]}")
        this = Op(code, at=at)
        if known[0] in VARIADIC:
            this.ended = True
            while (a := r.arg()) is not None:
                this.args.append(a)
        else:
            for _ in range(len(known[1]) + len(known[2])):
                a = r.arg()
                if a is None:
                    raise ValueError(f"early end in {known[0]} at {at:#x}")
                this.args.append(a)
        for i, a in enumerate(this.args):
            if a.kind == 0 and isinstance(a.value, bytes):
                word, _, rest = a.value.partition(b"\0")
                a.value = word.decode("ascii")
                if rest.strip(b"\0"):
                    this.junk[i] = (a.value, rest)
        found.append(this)
    if r.at != end:
        raise ValueError(f"the code runs {r.at - end} bytes over its end {end:#x}")
    return found


def _arg_bytes(this: Op, i: int, a: Arg, place) -> bytes:
    if a.kind == 0:
        raw = a.value.encode("ascii")
        if len(raw) > 8 or not raw or raw[0] <= FLOAT:
            raise ValueError(f"bad text {a.value!r}")
        if len(raw) < 8:
            kept = this.junk.get(i)
            raw += b"\0" + (kept[1] if kept and kept[0] == a.value else bytes(7 - len(raw)))
        return raw
    value = a.value
    if isinstance(value, Label):
        value = place(value)
    if a.kind == FLOAT:
        return struct.pack("<Bf", FLOAT, value)
    return struct.pack("<B" + {INT32: "i", GLOBAL: "H", LOCAL: "H", INT8: "b", INT16: "h"}[a.kind], a.kind, value)


class Script:
    def __init__(self) -> None:
        self.variable_bytes = 0
        self.variables = b""
        self.heads: List[int] = []
        self.objects: List[bytes] = []
        self.main: List[Op] = []
        self.missions: List[List[Op]] = []
        self._count = 0

    # ---------------------------------------------------------------- reading
    @classmethod
    def parse(cls, data: bytes) -> "Script":
        s = cls()
        code, kind, first = struct.unpack_from("<HBi", data, 0)
        if (code, kind) != (2, 1):
            raise ValueError("this is not a mission script")
        s.heads.append(data[7])
        s.variable_bytes, s.variables = first, data[8:first]
        r = Reader(data, first)
        r.at += 3
        second = r.take("i")
        s.heads.append(r.take("B"))
        s.objects = [data[r.at + 4 + i * 24:r.at + 28 + i * 24] for i in range(struct.unpack_from("<i", data, r.at)[0])]
        r.at = second + 3
        start = r.take("i")
        s.heads.append(r.take("B"))
        size, _largest, count = r.take("i"), r.take("i"), r.take("H")
        s.heads.append(r.take("H"))
        offsets = [r.take("i") for _ in range(count)]
        if r.at != start or (offsets and offsets[0] != size):
            raise ValueError("unexpected header")
        s.main = _read_ops(data, start, size)
        ends = offsets[1:] + [len(data)]
        s.missions = [_read_ops(data, a, b) for a, b in zip(offsets, ends)]
        main_at = {o.at: o for o in s.main}
        for n, (part, base) in enumerate([(s.main, 0)] + list(zip(s.missions, offsets))):
            here = {o.at - base: o for o in part} if n else main_at
            for o in part:
                kinds = OPS[o.code & 0x7FFF][1]
                for i, a in enumerate(o.args):
                    if i < len(kinds) and kinds[i] == "label":
                        if a.kind not in (INT32,):
                            raise ValueError(f"a jump of kind {a.kind} at {o.at:#x}")
                        target = (main_at if a.value >= 0 else here).get(abs(a.value))
                        if target is None:
                            raise ValueError(f"the jump at {o.at:#x} to {a.value} points into the middle of something")
                        if not target.labels:
                            target.labels.append(Label(f"{'main' if a.value >= 0 else f'm{n - 1}'}_{abs(a.value):x}"))
                        a.value = target.labels[0]
        return s

    # ---------------------------------------------------------------- writing
    def build(self) -> bytes:
        head = self.variable_bytes + 8 + 4 + 24 * len(self.objects)
        start = head + 8 + 12 + 4 * len(self.missions)
        places: Dict[int, int] = {}
        owner: Dict[int, int] = {}
        zero = lambda _label: 0
        at, sizes = start, []
        for n, part in enumerate([self.main] + self.missions):
            begin = at
            for o in part:
                for mark in o.labels:
                    if id(mark) in places:
                        raise ValueError(f"the label {mark} stands at two places")
                    places[id(mark)], owner[id(mark)] = at, n
                at += 2 + sum(len(_arg_bytes(o, i, a, zero)) for i, a in enumerate(o.args)) + o.ended
            sizes.append((begin, at))
        if sizes[0][1] > MISSION_SPACE:
            raise ValueError(f"the main part is {sizes[0][1] - MISSION_SPACE} bytes too long")
        largest = max((b - a for a, b in sizes[1:]), default=0)
        if largest > MISSION_LIMIT:
            raise ValueError(f"a mission is {largest - MISSION_LIMIT} bytes too long")
        out = bytearray(struct.pack("<HBiB", 2, 1, self.variable_bytes, self.heads[0]))
        out += self.variables[:self.variable_bytes - 8].ljust(self.variable_bytes - 8, b"\0")
        out += struct.pack("<HBiBi", 2, 1, head, self.heads[1], len(self.objects)) + b"".join(self.objects)
        out += struct.pack("<HBiBiiHH", 2, 1, start, self.heads[2], sizes[0][1], largest, len(self.missions), self.heads[3])
        out += b"".join(struct.pack("<i", a) for a, _ in sizes[1:])
        for n, part in enumerate([self.main] + self.missions):
            base = sizes[n][0]

            def place(mark: Label) -> int:
                if id(mark) not in places:
                    raise ValueError(f"the label {mark} is used but stands nowhere")
                if owner[id(mark)] == 0:
                    return places[id(mark)]
                if owner[id(mark)] != n:
                    raise ValueError(f"{mark} is inside another mission")
                return base - places[id(mark)]

            for o in part:
                out += struct.pack("<H", o.code)
                for i, a in enumerate(o.args):
                    out += _arg_bytes(o, i, a, place)
                if o.ended:
                    out += b"\0"
        return bytes(out)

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

    def listing(self) -> str:
        lines = [f"variables {self.variable_bytes // 4}"]
        for i, name in enumerate(self.objects):
            lines.append(f"object {-i} {name.rstrip(bytes(1)).decode('latin1')}")
        for n, part in enumerate([self.main] + self.missions):
            lines.append(f"\n======== {'MAIN' if n == 0 else f'MISSION {n - 1}'} ========")
            base = 0 if n == 0 else part[0].at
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
