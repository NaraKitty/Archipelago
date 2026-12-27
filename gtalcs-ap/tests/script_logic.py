"""Plays whole seeds in the script of the patched game and compares every step with the logic of the Archipelago world.

    AP_SOURCE=<Archipelago source folder with the world> GTALCS_FILES=<folder with the disc's DATA/MAIN.SCM> \\
        python tests/script_logic.py <first seed> <seconds> [option=value ...]

The markers' scripts are executed instruction by instruction from the finished MAIN.SCM. With the items the logic has
collected so far, exactly those missions have to start that the logic calls reachable: one more would let the player
run ahead, one less could end the game for good.

The hidden packages are played as well, with saving and loading: see packages().
"""
import os
import random
import sys
import time
import warnings
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
AP = os.environ["AP_SOURCE"]
sys.path[:0] = [AP, os.path.join(os.path.dirname(HERE), "tools")]
os.chdir(AP)
warnings.simplefilter("ignore")
import stress_generate  # noqa: E402

YES = {"IS_PLAYER_PLAYING", "CAN_PLAYER_START_MISSION", "SLIDE_OBJECT", "HAS_MISSION_AUDIO_LOADED", "HAS_MISSION_AUDIO_FINISHED",
       "HAS_MODEL_LOADED", "HAS_SPECIAL_CHARACTER_LOADED", "HAS_CUTSCENE_FINISHED", "HAS_CUTSCENE_LOADED"}
AT_MARKER = {"LOCATE_PLAYER_ON_FOOT_2D", "LOCATE_PLAYER_ON_FOOT_3D"}
ON_MISSION = 560
COUNTERS = {241, 244, 250, 253, 305}        # how far the story is with five of the contacts
# the original's script has no use for these, but the program knows them: their code was read, and they work in the game
KNOWN = {"HAS_PLAYER_BEEN_ARRESTED", "OVERRIDE_NEXT_RESTART", "CANCEL_OVERRIDE_RESTART", "EXPLODE_PLAYER_HEAD"}


class Machine:
    """Enough of the game's script machine for the markers and for the end of a mission."""

    def __init__(self, script, markers) -> None:
        """markers: the name of a marker's script -> its contact."""
        self.script, self.vars = script, {1118: 1, 1119: 1, 1120: 1}       # all islands are open
        self.place = {id(label): (part, i) for part in [script.main] + script.missions for i, o in enumerate(part) for label in o.labels}
        self.launched = None
        self.loaded, self.lies, self.taken = False, set(), set()    # is the city there; packages that lie around, and that were just picked up
        self.money = self.progress = self.shown = 0
        self.texts = []
        self.threads = {}
        for o in script.main:
            if o.name == "START_NEW_SCRIPT":
                part, i = self.place[id(o.args[0].value)]
                name = next((x.args[0].value for x in part[i:i + 3] if x.name == "SCRIPT_NAME"), "")
                if name in markers:
                    self.threads[markers[name]] = (part, i)

    @staticmethod
    def number(arg, local):
        """Which variable this is."""
        from worlds.gtalcs_ps2.patching import scm
        return arg.value[0] + local.get(arg.value[1], 0) if arg.kind == scm.GLOBALS else arg.value

    def value(self, arg, local):
        from worlds.gtalcs_ps2.patching import scm
        if arg.kind == scm.GLOBALS:
            return self.vars.get(self.number(arg, local), 0)
        if arg.kind == scm.GLOBAL:
            return self.vars.get(arg.value, 0)
        return local.get(arg.value, 0) if arg.kind == scm.LOCAL else arg.value

    def holds(self, o, local, at_marker) -> bool:
        name = o.name.removeprefix("NOT ")
        if name.startswith("IS_INT_"):
            a, b = (self.value(x, local) for x in o.args[:2])
            answer = {"IS_INT_VAR_EQUAL_TO_NUMBER": a == b, "IS_INT_LVAR_EQUAL_TO_NUMBER": a == b,
                      "IS_INT_VAR_GREATER_OR_EQUAL_TO_NUMBER": a >= b,
                      "IS_INT_VAR_GREATER_THAN_NUMBER": a > b, "IS_INT_LVAR_GREATER_THAN_NUMBER": a > b,
                      "IS_INT_LVAR_GREATER_OR_EQUAL_TO_NUMBER": a >= b,
                      "IS_INT_LVAR_GREATER_THAN_INT_VAR": a > b}[name]
        elif name == "IS_NUMBER_GREATER_THAN_INT_VAR":
            answer = self.value(o.args[0], local) > self.value(o.args[1], local)
        elif name == "HAS_PICKUP_BEEN_COLLECTED":
            answer = self.number(o.args[0], local) in self.taken
            self.taken.discard(self.number(o.args[0], local))
        elif name in YES or name == "IS_COLLISION_IN_MEMORY" and self.loaded:
            answer = True
        elif name in AT_MARKER:
            answer = at_marker
        else:
            answer = False
        return answer != o.negated

    def run(self, part, i, local, at_marker=False, rounds=1, returns=False):
        """Goes on until the script has waited `rounds` times, ends, or returns."""
        stack, steps, good = [], 0, False
        while True:
            o, steps = part[i], steps + 1
            if steps > 20000:
                raise AssertionError(f"the script never waits: {o}")
            name = o.name
            i += 1
            if name == "WAIT":
                if o.args[0].value >= 200 or returns:
                    rounds -= not returns
                    if rounds < 0:
                        return part, i
            elif name == "SET_VAR_INT":
                self.vars[self.number(o.args[0], local)] = o.args[1].value
            elif name == "SET_VAR_INT_TO_VAR_INT":
                self.vars[o.args[0].value] = self.value(o.args[1], local)
            elif name == "ADD_VAL_TO_INT_LVAR":
                local[o.args[0].value] = local.get(o.args[0].value, 0) + o.args[1].value
            elif name == "ADD_INT_LVAR_TO_INT_LVAR":
                local[o.args[0].value] = local.get(o.args[0].value, 0) + local.get(o.args[1].value, 0)
            elif name == "ADD_SCORE":
                self.money += self.value(o.args[1], local)
            elif name == "PLAYER_MADE_PROGRESS":
                self.progress += o.args[0].value
            elif name == "C05F0":
                self.shown = self.value(o.args[0], local)
            elif name.startswith("PRINT_"):
                self.texts.append(o.args[0].value)
            elif name.startswith("CREATE_PICKUP"):
                self.lies.add(self.number(o.args[-1], local))
            elif name == "ADD_VAL_TO_INT_VAR":
                self.vars[o.args[0].value] = self.vars.get(o.args[0].value, 0) + o.args[1].value
            elif name == "SET_VAR_INT_TO_LVAR_INT":
                self.vars[o.args[0].value] = local.get(o.args[1].value, 0)
            elif name == "SET_LVAR_INT":
                local[o.args[0].value] = o.args[1].value
            elif name == "ANDOR":
                kind = o.args[0].value      # in this game the number of the conditions, plus 20 if one of them is enough
                count = kind if kind < 20 else kind - 20
                assert count > 1, f"{o} with one condition"
                answers = [self.holds(x, local, at_marker) for x in part[i:i + count]]
                good = all(answers) if kind < 20 else any(answers)
                i += count
            elif name == "GOTO" or (name == "GOTO_IF_FALSE" and not good):
                part, i = self.place[id(o.args[0].value)]
            elif name == "GOSUB":
                stack.append((part, i))
                part, i = self.place[id(o.args[0].value)]
            elif name == "RETURN":
                if not stack:
                    return None
                part, i = stack.pop()
            elif name == "TERMINATE_THIS_SCRIPT":
                return None
            elif name == "LOAD_AND_LAUNCH_MISSION_INTERNAL":
                self.launched = o.args[0].value
            elif name.removeprefix("NOT ").startswith(("IS_", "HAS_", "CAN_", "LOCATE_", "GET_FADING")):   # one condition needs no ANDOR here
                good = self.holds(o, local, at_marker)

    def missions_open(self):
        """Walks to every marker once. Contact -> the mission that starts there."""
        out = {}
        for name, (part, i) in self.threads.items():
            for there in (False, True):     # far away first: a marker only works after the player has been away
                self.launched, local = None, {}
                self.vars[ON_MISSION] = 0       # another marker may have started its mission just now
                where = self.run(part, i, local, False, 3)
                if where:
                    shown = local.get(0, 0)
                    self.run(*where, local, there, 1)
                    if there and self.launched is not None:
                        assert shown, f"{name} starts a mission without a marker on the map"
                        out[name] = self.launched
                    if there and shown:
                        assert self.launched is not None, f"the marker of {name} is on the map but nothing starts"
        return out

    def pass_mission(self, number, notes):
        """Runs what the mission calls when it is passed. notes: the variables that say so, one for each slot."""
        calls = [self.place[id(o.args[0].value)] for o in self.script.missions[number] if o.name == "GOSUB"]
        passed = [(part, i) for part, i in calls if part is self.script.main and part[i].name == "SET_VAR_INT"
                  and part[i].args[0].value in notes]
        assert len(passed) == 1, f"mission {number} counts for {len(passed)} markers"
        self.run(*passed[0], {}, returns=True)

    def side_content(self):
        """What the script says about each piece of side content now: how its checks begin -> open."""
        main, out = self.script.main, {}

        def answer(near):       # the question with several conditions in front of or behind an instruction
            i = next(k for k in near if main[k].name == "ANDOR" and any(x.args[0].value in COUNTERS for x in main[k + 1:k + 4]))
            count = main[i].args[0].value % 20
            assert count == 3 and main[i].args[0].value > 20, main[i]
            return any(self.holds(x, {}, False) for x in main[i + 1:i + 1 + count])
        for begins, flag in (("Car Salesman", 266), ("Street Race: L", 1344), ("Street Race: G", 1345)):
            sets, = [i for i, o in enumerate(main) if o.name == "SET_VAR_INT" and [a.value for a in o.args] == [flag, 1]]
            out[begins] = answer(range(sets, 0, -1))
        for begins, thread in (("Avenging Angels", "ANGM"), ("Slash TV", "SLAH"), ("Karmageddon", "FIREM")):
            start, = [i for i, o in enumerate(main) if o.name == "SCRIPT_NAME" and o.args[0].value == thread]
            out[begins] = answer(range(start, len(main)))
        return out


def packages(patched, state, are_items, paid, weapons, rng):
    """Hidden packages in the finished script: what lies at their places is picked up, received ones come, and the game is saved
    and loaded in between. are_items: only the received ones count. paid: categories whose money is an item. weapons: the
    rewards in the safe houses are items too."""
    from worlds.gtalcs_ps2 import catalogue
    counter, mine, handles, flags, rewards = 561, state.index["packages"], range(562, 662), range(11, 111), range(111, 121)
    every, each = (0 if c in paid else money for c, money in ((catalogue.PACKAGE_REWARD, 50000), (catalogue.PACKAGE, 250)))
    game = Machine(patched, {})
    game.loaded = True
    visited, received, where = set(), 0, None

    def start():        # a new game, or one that was loaded: only the saved variables are left, and the script begins again
        nonlocal where
        game.vars, game.lies, game.taken = {k: v for k, v in game.vars.items() if k in patched.saved}, set(), set()
        assert game.run(patched.missions[1], 0, {}) is None
        i, = [i for i, o in enumerate(patched.main) if o.name == "SCRIPT_NAME" and o.args[0].value == "H_PACKS"]
        where = patched.main, i, {}
        wait(1)
        assert game.lies == {h for i, h in enumerate(handles) if i not in visited}, "the wrong packages lie in the city"
        compare()

    def wait(rounds):
        nonlocal where
        for _ in range(rounds):
            if where:
                then = game.run(where[0], where[1], where[2], rounds=0)
                where = then and (*then, where[2])

    def compare():
        have = received if are_items else len(visited)
        done = [f for f in rewards if game.vars.get(f)]
        if are_items or game.vars.get(rewards[-1]) != 1:    # with all of them the original does not count after loading
            assert game.vars.get(counter, 0) == have, (game.vars.get(counter), have)
        assert game.shown == have, f"the statistics say {game.shown} of {have}"
        assert done == list(rewards[:have // 10]) and game.progress == have // 10, (done, have, game.progress)
        assert {i for i, f in enumerate(flags) if game.vars.get(f)} == visited
        assert game.money == each * len(visited) + every * (have == 100), (game.money, have, len(visited))

    def visit(i):
        game.taken.add(handles[i])
        game.lies.discard(handles[i])
        visited.add(i)
        wait(1)
        if where and are_items:
            assert game.vars.get(counter, 0) == received, "a place counts"

    def receive(count):     # what collect() in addon.c does
        nonlocal received
        received += count
        game.vars[mine] = game.vars[counter] = game.shown = received
    places = rng.sample(range(100), 100)
    start()
    early, late = rng.randrange(1, 99), rng.randrange(1, 90)
    for i in places[:early]:
        visit(i)
    wait(1)
    compare()
    if are_items:
        assert game.texts == [], game.texts
        for _ in range(late):
            receive(1)
            wait(1)
            compare()
        start()
        receive(100 - late)         # a lot in one go
        wait(12)
        compare()
        start()                     # all of them are there, and there are places left
        assert game.lies, "nothing is left to find"
    else:
        assert game.texts.count("CO_ONE") == early
        start()
    for i in places[early:]:
        visit(i)
    wait(2)
    compare()
    start()
    said = Counter(game.texts)
    assert (said["CO_ONE"], said["CO_ALL"]) == ((0, 0) if are_items else (99, 1)), said
    assert said["PAGEB10"] == (not are_items or every > 0) and sum(said[f"PAGEB{n}"] for n in range(1, 10)) == 9 * (not weapons), said


def _commands(script) -> set:
    """Some commands were taken out of the program or never finished. Only those the original script uses are sure to work."""
    return {o.name.removeprefix("NOT ") for part in [script.main] + script.missions for o in part}


def play(seed, fixed, original):
    from BaseClasses import CollectionState
    from Fill import distribute_items_restrictive
    from worlds.gtalcs_ps2 import catalogue, names, patchfile, story
    from worlds.gtalcs_ps2.client import rules
    from worlds.gtalcs_ps2.patching import build, scm
    mw = stress_generate.build(seed, 1, fixed, {})
    distribute_items_restrictive(mw)
    world = mw.worlds[1]
    data, state, *_ = build._script(original, patchfile.make_choices(world))
    patched = scm.Script.parse(data)
    assert not (extra := _commands(patched) - _commands(scm.Script.parse(original)) - KNOWN), f"the original never uses {extra}"
    game = Machine(patched, {"AP" + c.key[:3].upper() + c.key[-1].upper(): c.key for c in story.CONTACTS})
    assert len(game.threads) == len(story.CONTACTS), "a marker's script is not started"
    checks, _ = build.check_tables(state)
    packages(patched, state, bool(world.collectibles), world.paid_categories, bool(world.options.randomize_safe_house_rewards), random.Random(seed))
    slot = world.fill_slot_data()
    logic, items, seen = CollectionState(mw), [], set()

    def give(item):
        items.append(item.code)
        order = rules.item_order(item.code, state.base)
        if order.kind == names.ADD:
            game.vars[order.value] = game.vars.get(order.value, 0) + 1
        elif order.kind == names.SET:
            game.vars[order.value] = 1
    for item in mw.precollected_items[1]:
        give(item)
    spots = [x for x in mw.get_locations(1) if x.address is not None]
    notes = {state.index[f"passed_{n}"] for n in story.SLOT}
    done, rounds = set(), 0
    while True:
        rounds += 1
        while True:     # the game: play everything that can be started
            opened = game.missions_open()
            bits = sum(1 << i for i, (variable, least) in enumerate(checks) if variable and game.vars.get(variable, 0) >= least)
            ready, _ = rules.open_markers(slot, items, bits)
            told = {}
            for n in ready:     # what the client tells the player
                told.setdefault(story.SLOT[n].contact, set()).add(world.mission_order[n])
            assert opened.keys() == told.keys(), (opened, told)
            assert all(m in told[k] for k, m in opened.items()), (opened, told)
            if not opened:
                break
            for mission in opened.values():
                game.pass_mission(mission, notes)
        passed = {n for n in story.SLOT if game.vars.get(checks[rules.STORY_BITS[n]][0], 0) >= 1}
        logic.sweep_for_advancements(x for x in mw.get_locations(1) if x.address is None)
        reach = {n for n in story.SLOT if logic.can_reach_region(catalogue.story_check(n), 1)}
        assert passed == reach, f"round {rounds}: the game opens {sorted(passed - reach)} more and {sorted(reach - passed)} less"
        for begins, is_open in game.side_content().items():
            theirs = [x for x in spots if x.name.startswith(begins)]
            assert all(x.can_reach(logic) == is_open for x in theirs), f"round {rounds}: {begins} is {'open' if is_open else 'closed'}"
        new = [x for x in spots if x not in seen and x.can_reach(logic)]
        for spot in new:
            seen.add(spot)
            logic.collect(spot.item, True)
            give(spot.item)
        done = passed
        if not new:
            break
    assert mw.has_beaten_game(logic), "the logic never finishes"
    if world.options.accessibility != "minimal":
        assert len(done) == len(story.SLOT) and game.vars.get(state.index["goal"]) == 1, "the game never finishes"
        # the closing cutscenes and the credits: once, when the last mission is over, and never by themselves
        begin, ending, plays = game.threads[story.SLOT[story.LAST].contact], state.index["ending"], []
        assert game.vars.get(ending) == 1, "the last marker does not ask for the ending"
        for value in range(4):
            game.launched, game.vars[ON_MISSION], game.vars[ending] = None, 0, value
            game.run(*begin, {}, False, 3)
            plays.append(game.launched)
        assert plays == [None, None, story.LAST, None], f"the ending starts at {plays}"
    assert rules.goal_reached(slot, sum(1 << rules.STORY_BITS[n] for n in done)), "the client does not see the goal"
    return rounds


def main() -> int:
    first, seconds = int(sys.argv[1]), float(sys.argv[2])
    fixed = {k: int(v) for k, v in (pair.split("=") for pair in sys.argv[3:])}
    import logging
    logging.disable(logging.CRITICAL)
    import worlds
    if worlds.failed_world_loads:
        raise SystemExit(str(worlds.failed_world_loads))
    with open(os.path.join(os.environ["GTALCS_FILES"], "DATA", "MAIN.SCM"), "rb") as f:
        original = f.read()
    stop, count, bad, most = time.time() + seconds, 0, [], 0
    while time.time() < stop and len(bad) < 5:
        try:
            most = max(most, play(first + count, fixed, original))
        except Exception as e:
            bad.append(f"seed {first + count}: {type(e).__name__}: {str(e)[:400]}")
        count += 1
    print(f"{fixed} seeds={count} failures={len(bad)} longest={most} rounds", *bad, sep="\n")
    return bool(bad)


if __name__ == "__main__":
    raise SystemExit(main())
