"""Fill many seeds with random options and check that each one can be finished.

Usage, from an Archipelago source folder: python <this file> <first seed> <seconds> [key=value ...]
  key=value     keep an option fixed, such as starting_missions=1
  --players 3   players per seed, all of them this game (default 1)
  --workers 4   processes, 6 at most (default 4)
"""
import argparse
import logging
import multiprocessing
import os
import random
import sys
import time
import unittest  # noqa: F401  Archipelago ignores AP_TEST_WORLDS unless this is loaded
import warnings
from argparse import Namespace

os.environ.setdefault("AP_TEST_WORLDS", "gtalcs_ps2")  # leave the other games out: faster to start
sys.path.insert(0, os.getcwd())
GAME = "Grand Theft Auto Liberty City Stories PS2"
SHOWN = ("accessibility", "goal", "mission_gates", "starting_missions", "spare_progressive_missions")
STEPS = ("generate_early", "create_regions", "create_items", "set_rules", "connect_entrances", "generate_basic", "pre_fill")


def roll(rng, name, option):
    """A random value for one option of the world."""
    from Options import Choice, OptionSet, Range, Toggle
    if name == "accessibility":
        return rng.choice((0, 2))
    if issubclass(option, (Toggle, Choice)):
        return rng.choice(sorted(option.name_lookup))
    if issubclass(option, OptionSet) and option.valid_keys:
        return [k for k in sorted(option.valid_keys) if rng.random() < 0.5]
    if issubclass(option, Range) and name != "progression_balancing":
        return rng.randint(option.range_start, option.range_end)
    return option.default


def build(seed, players, fixed, picked):
    from BaseClasses import CollectionState, MultiWorld
    from Options import PerGameCommonOptions
    from worlds.AutoWorld import AutoWorldRegister, call_all
    rng, hints = random.Random(seed), AutoWorldRegister.world_types[GAME].options_dataclass.type_hints
    common = set(PerGameCommonOptions.type_hints) - {"accessibility"}
    for p in range(1, players + 1):
        picked[p] = {k: fixed[k] if k in fixed else option.default if k in common else roll(rng, k, option) for k, option in hints.items()}
        picked[p]["start_inventory_from_pool"] = {}
    mw = MultiWorld(players)
    mw.game = {p: GAME for p in mw.player_ids}
    mw.player_name = {p: f"P{p}" for p in mw.player_ids}
    mw.set_seed(seed)
    mw.seed_name = str(seed)
    args = Namespace()
    for key, option in hints.items():
        setattr(args, key, {p: option.from_any(picked[p][key]) for p in mw.player_ids})
    mw.set_options(args)
    mw.state = CollectionState(mw)
    for step in STEPS:
        call_all(mw, step)
    return mw


def check(mw):
    from BaseClasses import CollectionState
    from Fill import balance_multiworld_progression, distribute_items_restrictive
    from worlds.gtalcs_ps2 import patchfile
    distribute_items_restrictive(mw)
    balance_multiworld_progression(mw)
    assert mw.can_beat_game(), "not beatable"
    assert not mw.get_unfilled_locations(), "unfilled locations"
    state = CollectionState(mw)
    state.sweep_for_advancements()
    for p in mw.player_ids:
        world = mw.worlds[p]
        if world.options.accessibility != "minimal":
            assert all(loc.can_reach(state) for loc in mw.get_locations(p)), "a location can never be reached"
        world.fill_slot_data()
        choices = patchfile.make_choices(world)
        assert patchfile.Settings.from_json(choices.to_json()) == choices, "the choices change on the way"


def work(job):
    seed, step, seconds, players, fixed = job
    logging.disable(logging.CRITICAL)
    warnings.simplefilter("ignore")
    import worlds  # before Fill, which would load the worlds half way through its own import
    if worlds.failed_world_loads:
        return 0, [str(worlds.failed_world_loads)[-600:]]
    stop, done, bad = time.time() + seconds, 0, []
    while time.time() < stop:
        picked = {}
        try:
            check(build(seed, players, fixed, picked))
        except Exception as e:
            shown = {k: v for p in picked for k, v in picked[p].items() if k in SHOWN}
            bad.append(f"seed {seed}: {type(e).__name__}: {str(e)[:300]} | {shown}")
        seed += step
        done += 1
    return done, bad


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("first", type=int)
    parser.add_argument("seconds", type=float)
    parser.add_argument("fixed", nargs="*")
    parser.add_argument("--players", type=int, default=1)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    fixed = {key: int(value) for key, value in (pair.split("=") for pair in args.fixed)}
    workers = max(1, min(args.workers, 6))
    jobs = [(args.first + i, workers, args.seconds, args.players, fixed) for i in range(workers)]
    with multiprocessing.Pool(workers) as pool:
        results = pool.map(work, jobs)
    bad = [line for _, lines in results for line in lines]
    print(f"players={args.players} fixed={fixed} seeds={sum(done for done, _ in results)} failures={len(bad)}")
    print("\n".join(bad[:8]))
    sys.exit(bool(bad))


if __name__ == "__main__":
    main()
