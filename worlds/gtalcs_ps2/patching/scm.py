"""Take the game's compiled mission script (MAIN.SCM) apart and put it back together.

    scm = Script.parse(data)      every instruction as an object, jumps as references to labels
    scm.build() == data           an unchanged script comes out byte for byte the same

Layout of the file:
    0            size of the main part, size of the largest mission. Every address below counts from behind these 8 bytes
    variables    GOTO past the global variables, then the space for them
    saved        GOTO, a zero byte, how many variables a saved game holds, 2 bytes for the place of each,
                 the number of object names, 24 bytes for each
    missions     GOTO, a zero byte, a number of the compiler's, size of the largest mission, number of missions, offsets
    main code    jumps are absolute
    missions     one after the other; jumps inside one are negative, counted from its start

Values are written shorter than in the older games: zeros take one byte, a float leaves out its last bytes when they are zero,
and the type of a variable's value already holds a part of the variable's number.
"""
import json
import pkgutil
import struct
import zlib
from typing import Callable, Dict, List, Optional

TEXT, INT, GLOBAL, LOCAL, FLOAT, TIMER, LOCALS, GLOBALS, COUNTS = range(9)
CONDITION_NOT = 0x8000
FIRST_LOCAL, FIRST_LOCALS, FIRST_GLOBAL, FIRST_GLOBALS = 12, 0x6C, 0xCC, 0xE6
VARIABLE_LIMIT = (FIRST_GLOBALS - FIRST_GLOBAL) << 8


def _table() -> Dict[int, list]:
    raw = pkgutil.get_data(__package__, "opcodes.json") if __package__ else None
    if raw is None:
        import os
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "opcodes.json"), "rb") as f:
            raw = f.read()
    return {int(k): v for k, v in json.loads(raw).items()}


OPS = _table()                  # number -> name, kinds of the values that go in, that come out, whether the original uses it
CODE = {v[0]: k for k, v in OPS.items()}
VARIADIC = {"START_NEW_SCRIPT"}  # its extra values fill the new script's local variables; 0 ends the list
CALLS = {"CALL", "CALL_NOT"}     # three bytes come first: how many values go in, how many come out, where its variables begin


class Label:
    """A place in the script."""
    __slots__ = ("name",)

    def __init__(self, name: str) -> None:
        self.name = name

    def __repr__(self) -> str:
        return f"@{self.name}"


class Arg:
    """A value. GLOBAL and LOCAL hold the number of the variable, GLOBALS and LOCALS (number, index variable, size)."""
    __slots__ = ("kind", "value")

    def __init__(self, kind: int, value) -> None:
        self.kind, self.value = kind, value

    def __repr__(self) -> str:
        v = self.value
        if self.kind == GLOBAL:
            return f"${v}"
        if self.kind == LOCAL:
            return f"{v}@"
        if self.kind == TIMER:
            return f"TIMER{'AB'[v]}"
        if self.kind == LOCALS:
            return f"{v[0]}@[{_index(v[1])}:{v[2]}]"
        if self.kind == GLOBALS:
            return f"${v[0]}[{_index(v[1])}:{v[2]}]"
        if self.kind == TEXT:
            return f"'{v}'"
        return repr(v)

    def __eq__(self, other) -> bool:
        return isinstance(other, Arg) and (self.kind, self.value) == (other.kind, other.value)


def _index(byte: int) -> str:
    return f"{byte}@"


class Op:
    """One instruction. `at` is where it stood in the original file, for reading and for finding things."""
    __slots__ = ("code", "args", "at", "labels", "ended", "junk")

    def __init__(self, code: int, args: Optional[list] = None, at: int = -1, ended: bool = False) -> None:
        self.code, self.args, self.at, self.labels, self.ended = code, args or [], at, [], ended
        self.junk: Dict[int, tuple] = {}    # what stands behind the zero of a short text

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
    return Arg(INT, value)


def real(value: float) -> Arg:
    return Arg(FLOAT, struct.unpack("<f", struct.pack("<f", value))[0])


def variable(index: int) -> Arg:
    return Arg(GLOBAL, index)


def local(index: int) -> Arg:
    return Arg(LOCAL, index)


def text(value: str) -> Arg:
    return Arg(TEXT, value)


def op(name: str, *args) -> Op:
    """op("SET_VAR_INT", variable(5), 1). Plain Python values are turned into arguments."""
    negate = name.startswith("NOT ")
    made = []
    for a in args:
        if isinstance(a, Arg):
            made.append(a)
        elif isinstance(a, Label):
            made.append(Arg(INT, a))
        elif isinstance(a, tuple):
            made.append(Arg(COUNTS, a))
        elif isinstance(a, int):
            made.append(number(int(a)))
        elif isinstance(a, float):
            made.append(real(a))
        else:
            made.append(text(a))
    return Op(CODE[name[4:] if negate else name] | (CONDITION_NOT if negate else 0), made, ended=(name in VARIADIC))


class Reader:
    def __init__(self, data: bytes, at: int) -> None:
        self.data, self.at = data, at

    def take(self, form: str):
        value, = struct.unpack_from("<" + form, self.data, self.at)
        self.at += struct.calcsize(form)
        return value

    def arg(self) -> Optional[Arg]:
        kind = self.take("B")
        if kind == 0:
            return None
        if kind == 1:
            return Arg(INT, 0)
        if kind == 2:
            return Arg(FLOAT, 0.0)
        if kind < 6:
            size = kind - 2
            self.at += size
            return Arg(FLOAT, struct.unpack("<f", bytes(4 - size) + self.data[self.at - size:self.at])[0])
        if kind < 10:
            return Arg(FLOAT if kind == 9 else INT, self.take("ibhf"[kind - 6]))
        if kind < FIRST_LOCAL:
            return Arg(TIMER, kind - 10)
        if kind < FIRST_LOCALS:
            return Arg(LOCAL, kind - FIRST_LOCAL)
        if kind < FIRST_GLOBAL:
            return Arg(LOCALS, (kind - FIRST_LOCALS, self.take("B"), self.take("B")))
        if kind < FIRST_GLOBALS:
            return Arg(GLOBAL, (kind - FIRST_GLOBAL) << 8 | self.take("B"))
        return Arg(GLOBALS, ((kind - FIRST_GLOBALS) << 8 | self.take("B"), self.take("B"), self.take("B")))

    def word(self) -> Arg:
        self.at += 8
        return Arg(TEXT, self.data[self.at - 8:self.at])


def _read_ops(data: bytes, start: int, end: int) -> List[Op]:
    r, found = Reader(data, start), []
    while r.at < end:
        at = r.at
        code = r.take("H")
        known = OPS.get(code & 0x7FFF)
        if known is None:
            raise ValueError(f"unknown instruction {code:04x} at {at:#x} after {found[-3:]}")
        this = Op(code, at=at)
        kinds = known[1] + known[2]
        if known[0] in VARIADIC:
            this.ended = True
            while (a := r.arg()) is not None:
                this.args.append(a)
            kinds = []
        elif known[0] in CALLS:
            counts = (r.take("B"), r.take("B"), r.take("B"))
            this.args.append(Arg(COUNTS, counts))
            kinds = ["label"] + ["any"] * (counts[0] + counts[1])
        for kind in kinds:
            a = r.word() if kind == "string" else r.arg()
            if a is None:
                raise ValueError(f"early end in {known[0]} at {at:#x}")
            this.args.append(a)
        for i, a in enumerate(this.args):
            if a.kind == TEXT:
                word, _, rest = a.value.partition(b"\0")
                a.value = word.decode("latin1")
                if rest.strip(b"\0"):
                    this.junk[i] = (a.value, rest)
        found.append(this)
    if r.at != end:
        raise ValueError(f"the code runs {r.at - end} bytes over its end {end:#x}")
    return found


def _arg_bytes(this: Op, i: int, a: Arg, place: Callable[[Label], int]) -> bytes:
    kind, value = a.kind, a.value
    if kind == TEXT:
        raw = value.encode("latin1")
        if len(raw) > 8 or not raw:
            raise ValueError(f"bad text {value!r}")
        if len(raw) < 8:
            kept = this.junk.get(i)
            raw += b"\0" + (kept[1] if kept and kept[0] == value else bytes(7 - len(raw)))
        return raw
    if kind == COUNTS:
        return bytes(value)
    if kind == INT:
        if isinstance(value, Label):
            return struct.pack("<Bi", 6, place(value))
        if value == 0:
            return b"\1"
        if -128 <= value < 128:
            return struct.pack("<Bb", 7, value)
        return struct.pack("<Bh", 8, value) if -32768 <= value < 32768 else struct.pack("<Bi", 6, value)
    if kind == FLOAT:
        raw = struct.pack("<f", value)
        kept = raw.lstrip(b"\0")
        return bytes([9]) + raw if len(kept) == 4 else bytes([2 + len(kept)]) + kept
    if kind == TIMER:
        return bytes([10 + value])
    if kind == LOCAL:
        if not 0 <= value < FIRST_LOCALS - FIRST_LOCAL:
            raise ValueError(f"there is no local variable {value}")
        return bytes([FIRST_LOCAL + value])
    if kind == LOCALS:
        return bytes([FIRST_LOCALS + value[0], value[1], value[2]])
    index = value if kind == GLOBAL else value[0]
    if not 0 <= index < VARIABLE_LIMIT:
        raise ValueError(f"there is no variable {index}")
    head = bytes([(FIRST_GLOBAL if kind == GLOBAL else FIRST_GLOBALS) + (index >> 8), index & 255])
    return head if kind == GLOBAL else head + bytes(value[1:])


def label_places(this: Op) -> List[int]:
    """Which of its values are places in the script."""
    if this.name in CALLS:
        return [1]
    return [i for i, kind in enumerate(OPS[this.code & 0x7FFF][1]) if kind == "label" and i < len(this.args)]


def _size(o: Op) -> int:
    return 2 + sum(len(_arg_bytes(o, i, a, lambda _label: 0)) for i, a in enumerate(o.args)) + o.ended


class Script:
    def __init__(self) -> None:
        self.variables = b""            # their values at the start
        self.saved: List[int] = []      # numbers of the variables a saved game holds
        self.objects: List[bytes] = []
        self.main: List[Op] = []
        self.missions: List[List[Op]] = []
        self.heads: List[int] = []
        self._count = 0

    @property
    def variable_count(self) -> int:
        return len(self.variables) // 4

    def add_variables(self, count: int, saved: bool = True) -> int:
        """Space for new variables, which begin as 0. Returns the number of the first."""
        first = self.variable_count
        self.variables += bytes(4 * count)
        if saved:
            self.saved += range(first, first + count)
        return first

    # ---------------------------------------------------------------- reading
    @classmethod
    def parse(cls, data: bytes) -> "Script":
        s = cls()
        size, largest = struct.unpack_from("<II", data, 0)
        data = data[8:]
        r = Reader(data, 0)

        def jump() -> int:
            if r.take("H") != 2:
                raise ValueError("this is not a mission script")
            return r.arg().value
        first = jump()
        s.heads.append(r.take("B"))
        s.variables = bytes(r.at) + data[r.at:first]        # the first two variables lie under the jump
        r.at = first
        second = jump()
        s.heads.append(r.take("B"))
        s.saved = [r.take("H") // 4 for _ in range(r.take("I"))]
        count = r.take("I")
        s.objects = [data[r.at + i * 24:r.at + 24 + i * 24] for i in range(count)]
        r.at += 24 * count
        s.heads.append(second - r.at)
        r.at = second
        start = jump()
        s.heads.append(r.take("B"))
        s.heads.append(r.take("I"))
        if r.take("I") != largest:
            raise ValueError("unexpected header")
        count = r.take("H")
        s.heads.append(r.take("H"))
        offsets = [r.take("I") for _ in range(count)]
        s.heads.append(start - r.at)
        if offsets and offsets[0] != size:
            raise ValueError("unexpected header")
        s.main = _read_ops(data, start, size)
        s.missions = [_read_ops(data, a, b) for a, b in zip(offsets, offsets[1:] + [len(data)])]
        main_at = {o.at: o for o in s.main}
        for n, (part, base) in enumerate([(s.main, 0)] + list(zip(s.missions, offsets))):
            here = {o.at - base: o for o in part} if n else main_at
            for o in part:
                for i in label_places(o):
                    a = o.args[i]
                    target = (main_at if a.value >= 0 else here).get(abs(a.value))
                    if a.kind != INT or target is None:
                        raise ValueError(f"the jump at {o.at:#x} to {a.value} points into the middle of something")
                    if not target.labels:
                        target.labels.append(Label(f"{'main' if a.value >= 0 else f'm{n - 1}'}_{abs(a.value):x}"))
                    a.value = target.labels[0]
        return s

    # ---------------------------------------------------------------- writing
    def build(self) -> bytes:
        jump = lambda target, extra: struct.pack("<HBiB", 2, 6, target, extra)
        first = len(self.variables)
        second = first + 8 + 4 + 2 * len(self.saved) + 4 + 24 * len(self.objects) + self.heads[2]
        start = second + 8 + 8 + 4 + 4 * len(self.missions) + self.heads[6]
        places: Dict[int, int] = {}
        owner: Dict[int, int] = {}
        at, sizes = start, []
        for n, part in enumerate([self.main] + self.missions):
            begin = at
            for o in part:
                for mark in o.labels:
                    if id(mark) in places:
                        raise ValueError(f"the label {mark} stands at two places")
                    places[id(mark)], owner[id(mark)] = at, n
                at += _size(o)
            sizes.append((begin, at))
        largest = max((b - a for a, b in sizes[1:]), default=0)
        out = bytearray(struct.pack("<II", sizes[0][1], largest))
        out += jump(first, self.heads[0]) + self.variables[8:]
        out += jump(second, self.heads[1]) + struct.pack(f"<I{len(self.saved)}H", len(self.saved), *(4 * i for i in self.saved))
        out += struct.pack("<I", len(self.objects)) + b"".join(self.objects) + bytes(self.heads[2])
        out += jump(start, self.heads[3]) + struct.pack("<IIHH", self.heads[4], largest, len(self.missions), self.heads[5])
        out += b"".join(struct.pack("<I", a) for a, _ in sizes[1:]) + bytes(self.heads[6])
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
        lines = [f"variables {self.variable_count}, saved {len(self.saved)}"]
        for i, name in enumerate(self.objects):
            lines.append(f"object {-i} {name.split(bytes(1))[0].decode('latin1')}")
        for n, part in enumerate([self.main] + self.missions):
            lines.append(f"\n======== {'MAIN' if n == 0 else f'MISSION {n - 1}'} ========")
            base = 0 if n == 0 else part[0].at
            for o in part:
                lines += [f":{mark.name}" for mark in o.labels]
                lines.append(f"{o.at - base:6d}  {o!r}")
        return "\n".join(lines) + "\n"


def layout(data: bytes) -> int:
    """A number for where everything lies in a built script. A saved game remembers places in the script."""
    return zlib.crc32(data[:8]) & 0x7FFFFFFF
