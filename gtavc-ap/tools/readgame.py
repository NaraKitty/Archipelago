"""Read functions of the game's program with their original names.

    python tools/readgame.py SLUS_205.52 Update__7CPickupFP10CPlayerPedP8CVehiclei      one function, by (part of) its name
    python tools/readgame.py SLUS_205.52 0x306b80                                       the function at an address
    python tools/readgame.py SLUS_205.52 --refs GenerateNewOne__8CPickups               who uses it
    python tools/readgame.py SLUS_205.52 --names CHud                                   list names
"""
import bisect
import re
import struct
import sys

import capstone


class Game:
    def __init__(self, path):
        self.e = e = open(path, "rb").read()
        shoff, = struct.unpack_from("<I", e, 0x20)
        n, sx = struct.unpack_from("<HH", e, 0x30)
        secs = [struct.unpack_from("<10I", e, shoff + 40 * i) for i in range(n)]
        names = e[secs[sx][4]:]
        s = {names[x[0]:names.index(b"\0", x[0])].decode(): x for x in secs}
        st, sy, rl, mn = e[s[".strtab"][4]:][:s[".strtab"][5]], s[".symtab"], s[".relmain"], s["main"]
        self.base, self.off, self.size = mn[3], mn[4], mn[5]
        self.syms, self.sizes = {}, {}
        table = []
        for i in range(sy[5] // 16):
            nm, v, size, info, _, sec = struct.unpack_from("<IIIBBH", e, sy[4] + i * 16)
            name = st[nm:st.index(b"\0", nm)].decode("latin1")
            table.append((name, v))
            if name and v >= 0x100000 and (info & 15) in (1, 2):
                self.syms.setdefault(name, v)
                self.sizes.setdefault(v, size)
        self.at = {}
        for k, v in self.syms.items():
            self.at.setdefault(v, k)
        self.order = sorted(self.at)
        self.rel = [struct.unpack_from("<II", e, rl[4] + i * 8) for i in range(rl[5] // 8)]
        self.table = table

    def word(self, a):
        return struct.unpack_from("<I", self.e, a - self.base + self.off)[0]

    def data(self, a, n):
        return self.e[a - self.base + self.off:][:n]

    def where(self, a):
        i = bisect.bisect_right(self.order, a) - 1
        if i < 0:
            return hex(a)
        b = self.order[i]
        return self.at[b] + (f"+{a - b:x}" if a != b else "")

    def find(self, key):
        if re.fullmatch(r"0x[0-9a-fA-F]+", key):
            a = int(key, 16)
            return [self.order[bisect.bisect_right(self.order, a) - 1]]
        if key in self.syms:
            return [self.syms[key]]
        return [v for k, v in sorted(self.syms.items()) if key in k and self.sizes[v]]


GP = 0x41AE70  # the value of register gp all through the game
EE = {0x1E: "lq", 0x1F: "sq"}
R = "zero at v0 v1 a0 a1 a2 a3 t0 t1 t2 t3 t4 t5 t6 t7 s0 s1 s2 s3 s4 s5 s6 s7 t8 t9 k0 k1 gp sp fp ra".split()
CS = capstone.Cs(capstone.CS_ARCH_MIPS, capstone.CS_MODE_MIPS64 | capstone.CS_MODE_LITTLE_ENDIAN)


def line(g, a, w, hi):
    op, rs, rt, rd, im = w >> 26, w >> 21 & 31, w >> 16 & 31, w >> 11 & 31, w & 0xFFFF
    s = im - 0x10000 if im & 0x8000 else im
    if op in EE:
        return f"{EE[op]:8}{R[rt]}, {s:#x}({R[rs]})"
    if op in (2, 3):
        t = (w & 0x3FFFFFF) << 2
        return f"{'jal' if op == 3 else 'j':8}{g.where(t)}  <{t:x}>"
    if op == 0x1C and w & 63 == 0x18:
        return f"mult1   {R[rd]}, {R[rs]}, {R[rt]}"
    d = next(CS.disasm(struct.pack("<I", w), a), None)
    t = f"{d.mnemonic:8}{d.op_str}".replace("$", "") if d else f".word   {w:08x}"
    if op == 0 and w & 63 == 0x18 and rd:
        t = f"mult    {R[rd]}, {R[rs]}, {R[rt]}"
    note = ""
    if op == 0x0F:
        hi[rt] = im << 16
    elif op == 9 and rs in hi:
        v = hi[rs] + s & 0xFFFFFFFF
        note = v
        hi[rt] = v
    elif op >= 0x20 and rs in hi:
        note = hi[rs] + s & 0xFFFFFFFF
    elif op == 0 and rd in hi and w:
        hi.pop(rd, None)
    elif op in (8, 0xD, 0xC) and rt in hi:
        if op == 0xD and rs == rt:
            note = hi[rt] | im
        hi.pop(rt, None)
    if note != "" and note >= 0x100000:
        t += f"   ; {g.where(note)} <{note:x}>"
        raw = g.data(note, 24) if note < g.base + g.size else b""
        word = raw.split(b"\0")[0]
        if len(word) > 3 and all(32 <= c < 127 for c in word):
            t += f" '{word.decode()}'"
        elif len(raw) >= 4 and op == 0x31:
            t += f" ={struct.unpack('<f', raw[:4])[0]:g}"
    return t


def show(g, a, end=None):
    end = end or a + g.sizes.get(a, 0x40)
    print(f"---- {g.at.get(a, hex(a))} <{a:x}> size {end - a:x}")
    hi, targets = {}, set()
    for p in range(a, end, 4):
        w = g.word(p)
        op = w >> 26
        if op in (1, 4, 5, 6, 7, 20, 21, 22, 23) or (op == 17 and w >> 21 & 31 == 8):
            targets.add(p + 4 + (((w & 0xFFFF) ^ 0x8000) - 0x8000) * 4)
    for p in range(a, end, 4):
        print(f"{'>' if p in targets else ' '}{p:x}  {line(g, p, g.word(p), hi)}")


def refs(g, a):
    """Every use of an address, from the relocations: calls, address halves, pointers in data."""
    out = []
    for o, info in g.rel:
        kind = info & 255
        w = g.word(o)
        if kind == 4 and (w & 0x3FFFFFF) << 2 == a:
            out.append((o, "call" if w >> 26 == 3 else "jump"))
        elif kind == 2 and w == a:
            out.append((o, "pointer"))
        elif kind == 6:
            s = ((w & 0xFFFF) ^ 0x8000) - 0x8000
            for back in range(4, 200, 4):
                h = g.word(o - back) if o - back >= g.base else 0
                if h >> 26 == 0x0F and (h >> 16 & 31) == (w >> 21 & 31):
                    if ((h & 0xFFFF) << 16) + s == a:
                        out.append((o, "address"))
                    break
        elif kind == 7:
            s = ((w & 0xFFFF) ^ 0x8000) - 0x8000
            if GP + s == a:
                out.append((o, "gp"))
    return out


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf8", errors="replace")
    g = Game(sys.argv[1])
    a = sys.argv[2:]
    if a[0] == "--names":
        for k, v in sorted(g.syms.items(), key=lambda x: x[1]):
            if re.search(a[1], k):
                print(f"{v:x} {g.sizes[v]:6x} {k}")
    elif a[0] == "--refs":
        for v in g.find(a[1]):
            print(g.at[v])
            for o, k in refs(g, v):
                print(f"   {o:x} {k:8} {g.where(o)}")
    else:
        for key in a:
            if ":" in key:  # 0x100008:c0 = that many bytes from there
                start, size = (int(x, 16) for x in key.split(":"))
                show(g, start, start + size)
                continue
            for v in g.find(key)[:6]:
                show(g, v)
