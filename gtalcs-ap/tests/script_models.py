"""Checks that every person, vehicle and weapon a mission of the patched script brings into the game was loaded by it before.

    GTALCS_FILES=<folder with the disc's DATA/MAIN.SCM> python tests/script_models.py <first seed> <how many>

The game crashes when somebody appears whose model is not there. What the original does not load by number either, for
example because it comes from a list, is left out.
"""
import os
import random
import sys
import types

HERE = os.path.dirname(os.path.abspath(__file__))
package = types.ModuleType("gtalcs_ps2")
package.__path__ = [os.path.join(os.path.dirname(HERE), "..", "worlds", "gtalcs_ps2")]
sys.modules["gtalcs_ps2"] = package
from gtalcs_ps2.patching import build, missions, scm, shuffle  # noqa: E402

LOADER = "REQUEST_MODEL 0@"     # how the routine begins that loads the model it is given


def _number(arg):
    return arg.value if arg.kind == scm.INT and isinstance(arg.value, int) else None


def missing(script) -> dict:
    """Mission -> the models it uses and does not load."""
    ops = {id(label): o for part in [script.main] + script.missions for o in part for label in o.labels}
    out, handed = {}, shuffle._handed_on(script)
    for number, mission in enumerate(script.missions):
        loaded, used = set(), {m for m in handed[number] if m in shuffle.PEDS or 130 <= m < 215}
        for o in mission:
            if o.name == "REQUEST_MODEL":
                loaded.add(_number(o.args[0]))
            elif o.name == "CALL" and len(o.args) == 3 and str(ops[id(o.args[1].value)]).endswith(LOADER):
                loaded.add(_number(o.args[2]))
            elif o.name in shuffle._PED_OPS:
                job, model = (o.args[i] for i in shuffle._PED_OPS[o.name])
                if _number(job) not in shuffle._SPECIAL_JOBS:
                    used.add(_number(model))
            elif o.name == "CREATE_CAR":
                used.add(_number(o.args[0]))
            elif o.name == "GIVE_WEAPON_TO_CHAR":
                used.add(shuffle.WEAPON_MODEL.get(_number(o.args[1])))
        specials = set(range(109, 130))     # these are loaded by name
        out[number] = used - loaded - specials - {None}
    return out


def main() -> int:
    first, count = int(sys.argv[1]), int(sys.argv[2])
    with open(os.path.join(os.environ["GTALCS_FILES"], "DATA", "MAIN.SCM"), "rb") as f:
        original = f.read()
    known, bad = missing(scm.Script.parse(original)), []
    for seed in range(first, first + count):
        rng = random.Random(seed)
        slots = sorted(missions.story.SLOT)
        settings = build.Settings(
            seed=f"s{seed}", seed_mark=1, random_seed=seed, order=dict(zip(slots, rng.sample(slots, len(slots)))),
            mission_cars=True, mission_peds=True, mission_weapons=rng.choice(("guns", "anything")), gang_weapons="anything",
            rampage_weapons=True, parked_cars=True, player_model="every_mission", voice_lines=True)
        patched = missing(scm.Script.parse(build._script(original, settings)[0]))
        bad += [f"seed {seed} mission {n}: {sorted(models - known[n])}" for n, models in patched.items() if models - known[n]]
    print(f"{count} seeds, {len(bad)} missions with somebody who is not loaded", *bad[:20], sep="\n")
    return bool(bad)


if __name__ == "__main__":
    raise SystemExit(main())
