"""Builds the changed files of the disc for many random seeds with random options, and writes nothing.

    python tools/stress_build.py <your disc image> <first seed> <seconds> [max] [option=value ...]

Run it in an Archipelago source folder with the world in its worlds folder, see stress_generate.py. max: every seed has every
option on, which needs the most room in the program. Without it, every option is random.
"""
import importlib
import os
import sys
import time

import stress_generate      # sets up Archipelago


def everything(world_type) -> dict:
    """The highest value of every option that randomizes something."""
    import Options
    common = set(Options.CommonOptions.type_hints)
    out = {}
    for name, option in world_type.options_dataclass.type_hints.items():
        if name not in common and issubclass(option, (Options.Toggle, Options.Choice)):
            out[name] = 1 if issubclass(option, Options.Toggle) else max(option.options.values())
    return out


def main() -> int:
    image, first, seconds, *rest = sys.argv[1:]
    from Fill import distribute_items_restrictive
    from worlds.AutoWorld import AutoWorldRegister
    from worlds.gtavc_ps2 import patchfile
    from worlds.gtavc_ps2.patching import build
    iso_patcher = importlib.import_module("worlds.gtavc_ps2.patching.iso_patcher")
    fixed = everything(AutoWorldRegister.world_types[stress_generate.GAME]) if "max" in rest else {}
    fixed.update((k, int(v)) for k, v in (pair.split("=") for pair in rest if pair != "max"))
    stop, count, bad = time.time() + float(seconds), 0, []
    with open(image, "rb") as f:
        disc = iso_patcher.Disc(f, os.path.getsize(image))
        while time.time() < stop and len(bad) < 5:
            seed = int(first) + count
            count += 1
            multiworld = stress_generate.build(seed, 1, fixed, {})
            distribute_items_restrictive(multiworld)
            try:
                build.build(disc.read, patchfile.make_choices(multiworld.worlds[1]), disc.piece)
            except Exception as error:
                bad.append(f"seed {seed}: {type(error).__name__}: {error}")
    print(f"builds={count} failures={len(bad)}", *bad, sep="\n")
    return bool(bad)


if __name__ == "__main__":
    raise SystemExit(main())
