"""Compile runtime/addon.c into gta3_ps2/patching/addon.bin.

Only needed after changing the C code. Needs the "ziglang" Python package, nothing else:
    python -m pip install ziglang
    python tools/build_addon.py
"""
import json
import os
import struct
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUNTIME = os.path.join(ROOT, "runtime")
OUT = os.path.join(ROOT, "..", "worlds", "gta3_ps2", "patching")
BASE = 0x6AF4C0
EXPORTS = ("config", "after_fade", "stop_music", "skip_pad", "draw_logos", "frame", "bar_colour", "font_hook", "menu_box", "look_at_bone", "pad_read", "hud_colour", "blip_colour", "marker_hook", "paint", "ped_voice", "npc_sniper",
           "npc_rocket", "police_weapon", "police_choose", "pickup_update", "shop_goods", "hooks_end", "kind_hook", "disguise_hook", "own_head_hook", "find_person", "place_cleared", "place_taken", "draw_head",
           "wide_camera", "wide_planes", "wide_sprite", "wide_scope", "wide_arrow", "wide_text", "wide_box", "wide_part", "wide_fade",
           "wide_picture", "wide_mask", "wide_map", "cheat_riot", "cheat_hate", "save_time", "trails",
           "save_check", "explosion_corona", "explosion_light", "lamp_corona", "lamp_light", "lamp_ground", "weapon_drop", "rc_car")
FLAGS = ("-target mips64el-freestanding-gnuabin32 -mcpu=mips3 -O2 -G0 -ffreestanding -fno-builtin -fno-pic "
         "-mno-abicalls -msoft-float -fno-stack-protector -fno-sanitize=all -fomit-frame-pointer "
         "-fno-unwind-tables -fno-asynchronous-unwind-tables -Wall -Wextra -Werror "
         # keep the compiler's hands off gp, which holds a fixed address for the whole game
         "-Xclang -target-feature -Xclang +noabicalls -mllvm -mgpopt").split()

# what the game's own code uses of the floating point instructions: the PS2 differs from other processors here
PS2_FLOAT = {16: {0, 1, 2, 3, 4, 5, 6, 7, 0x18, 0x1A, 0x1C, 0x1D, 0x1E, 0x24, 0x32, 0x34, 0x36}, 20: {0x20}}


def check(code: bytes, start: int, by_hand: range) -> list:
    """Things a PS2 processor cannot do, or that would disturb the game. Only the hooks written by hand may calculate
    with floating point numbers; the compiler has its own idea of where they are handed over."""
    problems = []
    words = struct.unpack(f"<{len(code) // 4}I", code)
    for i, w in enumerate(words):
        at, op, rs, rt, rd, fn = start + i * 4, w >> 26, w >> 21 & 31, w >> 16 & 31, w >> 11 & 31, w & 63
        if op == 0 and fn in (0x1C, 0x1D, 0x1E, 0x1F):
            problems.append(f"{at:x}: 64-bit multiply or divide")
        if op in (0x30, 0x34, 0x38, 0x3C):
            problems.append(f"{at:x}: ll/sc instruction")
        if op in (0x31, 0x35, 0x39, 0x3D) and at not in by_hand:
            problems.append(f"{at:x}: floating point instruction")
        # logo.h calculates in five registers that no function has to keep
        used = {rd} if rs in (0, 4) else {rt, rd, w >> 6 & 31}
        if op == 0x11 and at not in by_hand and not used <= {0, 1, 12, 13, 14}:
            problems.append(f"{at:x}: floating point instruction")
        if op == 0x11 and rs in (16, 20) and not (
                fn in PS2_FLOAT[rs] and (fn != 4 or rd == 0)):      # sqrt.s has its source in another place
            problems.append(f"{at:x}: the PS2 calculates this in another way ({w:08x})")
        keeps_gp = op in (0x3F, 0x37) and rs == 29  # saving it on the stack and putting it back is fine
        if op not in (2, 3) and (rs == 28 or rt == 28 or (op == 0 and rd == 28)) and not keeps_gp:
            problems.append(f"{at:x}: uses the game's gp register ({w:08x})")
        branch = op in (4, 5, 6, 7, 0x14, 0x15, 0x16, 0x17) or op == 1
        if branch:
            back = (w & 0xFFFF) - 0x10000 if w & 0x8000 else 0
            # loops of six instructions or fewer can misbehave on a real PS2 unless they end in a nop
            if -5 <= back < 0 and words[i + 1] != 0:
                problems.append(f"{at:x}: loop too short for a real PS2")
    return problems


def main() -> int:
    with tempfile.TemporaryDirectory() as work:
        env = dict(os.environ)
        env.setdefault("ZIG_GLOBAL_CACHE_DIR", os.path.join(work, "cache"))
        env.setdefault("ZIG_LOCAL_CACHE_DIR", os.path.join(work, "local"))
        zig = [sys.executable, "-m", "ziglang"]
        obj, elf = os.path.join(work, "addon.o"), os.path.join(work, "addon.elf")
        done = subprocess.run(zig + ["cc", *FLAGS, "-c", os.path.join(RUNTIME, "addon.c"), "-o", obj],
                              env=env, capture_output=True, text=True)
        noise = [x for x in done.stderr.splitlines() if "small-data accesses" not in x]
        if noise:
            print("\n".join(noise))
        if done.returncode:
            return 1
        subprocess.run(zig + ["ld.lld", "-T", os.path.join(RUNTIME, "addon.ld"), obj, "-o", elf], env=env, check=True)
        with open(elf, "rb") as f:
            data = f.read()
    shoff, = struct.unpack_from("<I", data, 0x20)
    shentsize, shnum, shstr = struct.unpack_from("<HHH", data, 0x2E)
    sections = [struct.unpack_from("<10I", data, shoff + i * shentsize) for i in range(shnum)]
    names = data[sections[shstr][4]:]
    label = lambda s: names[s[0]:names.index(b"\0", s[0])].decode()
    image, code = bytearray(), None
    for s in sections:
        if s[2] & 2 and s[5]:  # loaded into memory
            end = s[3] - BASE + s[5]
            image.extend(bytes(max(0, end - len(image))))
            if s[1] != 8:
                image[s[3] - BASE:end] = data[s[4]:s[4] + s[5]]
            if label(s) == ".text":
                code = (s[3], data[s[4]:s[4] + s[5]])
            print(f"  {label(s):<10} {s[3]:x} {s[5]} bytes")
    symbols = {}
    table = next(s for s in sections if s[1] == 2)
    strings = data[sections[table[6]][4]:]
    for i in range(table[5] // 16):
        name, value = struct.unpack_from("<II", data, table[4] + i * 16)
        text = strings[name:strings.index(b"\0", name)].decode()
        if text in EXPORTS:
            symbols[text] = value
    missing = [e for e in EXPORTS if e not in symbols]
    problems = [] if missing else check(code[1], code[0], range(symbols["marker_hook"], symbols["hooks_end"]))
    if problems or missing:
        print("NOT WRITTEN", *problems, *(f"missing {m}" for m in missing), sep="\n  ")
        return 1
    image.extend(bytes(-len(image) % 16))
    with open(os.path.join(OUT, "addon.bin"), "wb") as f:
        f.write(image)
    with open(os.path.join(OUT, "addon.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump({"base": BASE, "symbols": symbols}, f, indent=1)
    print(f"addon.bin {len(image)} bytes; " + ", ".join(f"{k} {v:x}" for k, v in symbols.items()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
