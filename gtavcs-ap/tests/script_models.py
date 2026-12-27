"""Checks that every person, vehicle and weapon a mission of the patched script brings into the game was loaded by it before.

    GTAVCS_FILES=<folder with the disc's MAIN.SCM> python tests/script_models.py <first seed> <how many>

The game crashes when somebody appears whose model is not there. What the original does not load by number either, for
example because it comes from a list, is left out.
"""
import os
import random
import sys
import types

HERE = os.path.dirname(os.path.abspath(__file__))
package = types.ModuleType("gtavcs_ps2")
package.__path__ = [os.path.join(os.path.dirname(HERE), "..", "worlds", "gtavcs_ps2")]
sys.modules["gtavcs_ps2"] = package
from gtavcs_ps2.patching import build, missions, scm, shuffle  # noqa: E402

MODEL_AT = dict(shuffle._MODEL_AT)


def _models(script, commands) -> list:
    """For each mission the models that reach one of these commands: directly, through a variable or through a routine; and the
    numbers the shuffler never touches there."""
    shuffle._MODEL_AT = {name: at for name, at in MODEL_AT.items() if name in commands}
    try:
        find, out = shuffle._Finder(script), []
        for number in range(len(script.missions)):
            places, keep = find.mission(number)
            out.append(({o.args[i].value for o, i in places if not (
                o.name in shuffle._JOB_AT and o.args[shuffle._JOB_AT[o.name]].value in shuffle._SPECIAL_JOBS)}, keep))
        return out
    finally:
        shuffle._MODEL_AT = MODEL_AT


def missing(script) -> dict:
    """Mission -> the models it uses and does not load."""
    loaded = [models | keep for models, keep in _models(script, {"REQUEST_MODEL"})]
    used = [models for models, _ in _models(script, set(MODEL_AT) - {"REQUEST_MODEL", "MARK_MODEL_AS_NO_LONGER_NEEDED"})]
    for number, mission in enumerate(script.missions):
        for o in mission:
            if o.name == "GIVE_WEAPON_TO_CHAR" and shuffle._is_whole(o.args[1]):
                used[number].add(shuffle.WEAPON_MODEL.get(o.args[1].value))
    return {n: used[n] - loaded[n] - {None} for n in range(len(script.missions))}


def main() -> int:
    first, count = int(sys.argv[1]), int(sys.argv[2])
    with open(os.path.join(os.environ["GTAVCS_FILES"], "MAIN.SCM"), "rb") as f:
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
