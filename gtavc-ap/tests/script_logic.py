"""Plays whole seeds in the script of the patched game and compares every step with the logic of the Archipelago world.

    AP_SOURCE=<Archipelago source folder with the world> GTAVC_FILES=<folder with the disc's DATA/MAIN.SCM> \\
        python tests/script_logic.py <first seed> <seconds> [option=value ...]

The markers' scripts are executed instruction by instruction from the finished MAIN.SCM. With the items the logic has
collected so far, exactly those missions have to start that the logic calls reachable: one more would let the player
run ahead, one less could end the game for good.
"""
import os
import random
import sys
import time
import warnings

HERE = os.path.dirname(os.path.abspath(__file__))
AP = os.environ["AP_SOURCE"]
sys.path[:0] = [AP, os.path.join(os.path.dirname(HERE), "tools")]
os.chdir(AP)
warnings.simplefilter("ignore")
import stress_generate  # noqa: E402

YES = {"IS_PLAYER_PLAYING", "CAN_PLAYER_START_MISSION", "SLIDE_OBJECT", "HAS_MISSION_AUDIO_LOADED", "HAS_MISSION_AUDIO_FINISHED",
       "HAS_MODEL_LOADED", "HAS_SPECIAL_CHARACTER_LOADED", "HAS_CUTSCENE_FINISHED", "HAS_CUTSCENE_LOADED"}
AT_MARKER = {"LOCATE_PLAYER_ON_FOOT_3D", "LOCATE_STOPPED_PLAYER_ON_FOOT_3D", "LOCATE_PLAYER_ANY_MEANS_3D"}
ON_MISSION = 313
BUSINESSES = 1162       # the game counts here how many of them pay
MANSION_DOORS, MANSION_OWNED = 1001, 239      # 2 = open; and what "Rub Out" sets when it is passed
JUMPS = {"GOTO", "GOTO_IF_FALSE", "GOSUB"}


class Machine:
    """Enough of the game's script machine for the markers and for the end of a mission."""

    def __init__(self, script) -> None:
        self.script, self.vars = script, {}
        self.place = {id(label): (part, i) for part in [script.main] + script.missions for i, o in enumerate(part) for label in o.labels}
        self.launched = None
        start = script.missions[0] + script.missions[1]     # what the intro leaves behind
        for o in start:
            if o.name == "SET_VAR_INT":
                self.vars[o.args[0].value // 4] = o.args[1].value
        self.threads = {}
        for o in start:
            if o.name == "START_NEW_SCRIPT":
                part, i = self.place[id(o.args[0].value)]
                name = next((x.args[0].value for x in part[i:i + 3] if x.name == "SCRIPT_NAME"), "")
                if name.upper().startswith("AP") and name.upper() != "APITEMS":
                    self.threads[name.upper()] = (part, i)

    def value(self, arg, local):
        from worlds.gtavc_ps2.patching import scm
        if arg.kind == scm.GLOBAL:
            return self.vars.get(arg.value // 4, 0)
        return local.get(arg.value, 0) if arg.kind == scm.LOCAL else arg.value

    def holds(self, o, local, at_marker) -> bool:
        name = o.name.removeprefix("NOT ")
        if name.startswith("IS_INT_"):
            a, b = (self.value(x, local) for x in o.args[:2])
            answer = {"IS_INT_VAR_EQUAL_TO_NUMBER": a == b, "IS_INT_LVAR_EQUAL_TO_NUMBER": a == b,
                      "IS_INT_VAR_GREATER_OR_EQUAL_TO_NUMBER": a >= b,
                      "IS_INT_VAR_GREATER_THAN_NUMBER": a > b, "IS_INT_LVAR_GREATER_THAN_NUMBER": a > b,
                      "IS_INT_LVAR_GREATER_THAN_INT_VAR": a > b}[name]
        elif name in YES:
            answer = True
        elif name in AT_MARKER:
            answer = at_marker
        else:
            answer = False
        return answer != o.negated

    def run(self, part, i, local, at_marker=False, rounds=1, returns=False):
        """Goes on until the script has waited `rounds` times, ends, or returns."""
        stack, steps = [], 0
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
                self.vars[o.args[0].value // 4] = o.args[1].value
            elif name == "ADD_VAL_TO_INT_VAR":
                self.vars[o.args[0].value // 4] = self.vars.get(o.args[0].value // 4, 0) + o.args[1].value
            elif name == "SET_LVAR_INT":
                local[o.args[0].value] = o.args[1].value
            elif name == "ANDOR":
                kind = o.args[0].value
                count = kind + 1 if kind < 20 else kind - 19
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

    def missions_open(self):
        """Walks to every marker once. Marker script -> the mission that starts there."""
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

    def pass_mission(self, number):
        from worlds.gtavc_ps2.patching import missions
        mission = self.script.missions[number]
        self.run(mission, missions.passed_start(mission, self.script.main), {}, returns=True)

    def leave_mission(self, number):
        """What happens to the mansion when a mission ends, however it ends: `finish` begins with `doors`."""
        start = lambda o: self.place[id(o.args[0].value)]
        ends = {start(o)[1] for o in self.script.missions[number] if o.name == "GOSUB" and start(o)[0] is self.script.main
                and self.script.main[start(o)[1]].name == "SET_DEATHARREST_STATE"}
        assert len(ends) == 1, f"mission {number} does not end like the others"
        doors = self.script.main[ends.pop() + 2]
        assert doors.name == "GOSUB", "finish does not look after the doors"
        self.run(*start(doors), {}, returns=True)


def _commands(script) -> set:
    """Some commands of GTA III were taken out of the program. Only those the original script uses are sure to work."""
    return {o.name.removeprefix("NOT ") for part in [script.main] + script.missions for o in part}


def _not_loaded(script) -> set:
    """(mission, model) of every person, vehicle and weapon a mission brings into the game without asking for the model itself.
    The game stops when somebody appears whose model is not there."""
    from worlds.gtavc_ps2.patching import shuffle
    out = set()
    for number, mission in enumerate(script.missions):
        used = set()
        for o in mission:
            if o.name in shuffle._PED_OPS:
                job, model = (o.args[i] for i in shuffle._PED_OPS[o.name])
                used.update({model.value} if shuffle._is_whole(model) and job.value not in shuffle._SPECIAL_JOBS else ())
            elif o.name == "CREATE_CAR" and shuffle._is_whole(o.args[0]):
                used.add(o.args[0].value)
        out |= {(number, model) for model in used - shuffle._loaded(mission)}
    return out


def play(seed, fixed, original):
    from BaseClasses import CollectionState
    from Fill import distribute_items_restrictive
    from worlds.gtavc_ps2 import catalogue, names, patchfile, story
    from worlds.gtavc_ps2.client import rules
    from worlds.gtavc_ps2.patching import build, scm
    mw = stress_generate.build(seed, 1, fixed, {})
    distribute_items_restrictive(mw)
    world = mw.worlds[1]
    data, state, *_ = build._script(original, patchfile.make_choices(world))
    patched = scm.Script.parse(data)
    if not hasattr(_not_loaded, "before"):
        _not_loaded.before = _not_loaded(scm.Script.parse(original))
    assert not (extra := sorted(_not_loaded(patched) - _not_loaded.before)), f"missions with a model that is not loaded: {extra[:9]}"
    assert not (extra := _commands(patched) - _commands(scm.Script.parse(original))), f"the original never uses {extra}"
    game = Machine(patched)
    assert len(game.threads) == len(story.CONTACTS), "a marker's script is not started"
    checks, _ = build.check_tables(state)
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
    marker_of = {f"AP{c.key[:5].upper()}": c.key for c in story.CONTACTS}
    done, rounds = set(), 0
    shopping = False
    while True:
        rounds += 1
        while True:     # the game: play everything that can be started
            if not shopping and game.vars.get(checks[rules.STORY_BITS[31]][0], 0) >= 1:
                shopping = True     # the player buys everything, and gets the four easy businesses going
                for p in story.PROPERTIES:
                    game.vars[state.index[f"bought_{p.number}"]] = 1
                game.vars[BUSINESSES] = game.vars.get(BUSINESSES, 0) + len(story.EASY_BUSINESSES)
            opened = game.missions_open()
            bits = sum(1 << i for i, (variable, least) in enumerate(checks) if variable and game.vars.get(variable, 0) >= least)
            ready, _ = rules.open_markers(slot, items, bits)
            told = {}
            for n in ready:     # what the client tells the player
                told.setdefault(story.SLOT[n].contact, set()).add(world.mission_order[n])
            assert {marker_of[k]: v for k, v in opened.items()}.keys() == told.keys(), (opened, told)
            assert all(m in told[marker_of[k]] for k, m in opened.items()), (opened, told)
            if not opened:
                break
            for mission in opened.values():
                game.vars[MANSION_DOORS] = 2 if mission in (31, 32, 52) else game.vars.get(MANSION_DOORS, 0)     # open for these
                game.pass_mission(mission)
                game.leave_mission(mission)
                own = game.vars.get(MANSION_OWNED, 0) == 1
                assert game.vars[MANSION_DOORS] == 2 * own, f"after mission {mission} the mansion is {game.vars[MANSION_DOORS]}, owned: {own}"
        passed = {n for n in story.SLOT if game.vars.get(checks[rules.STORY_BITS[n]][0], 0) >= 1}
        logic.sweep_for_advancements(x for x in mw.get_locations(1) if x.address is None)
        reach = {n for n in story.SLOT if logic.can_reach_region(catalogue.story_check(n), 1)}
        assert passed == reach, f"round {rounds}: the game opens {sorted(passed - reach)} more and {sorted(reach - passed)} less"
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
    with open(os.path.join(os.environ["GTAVC_FILES"], "DATA", "MAIN.SCM"), "rb") as f:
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
