"""Plays whole seeds in the script of the patched game and compares every step with the logic of the Archipelago world.

    AP_SOURCE=<Archipelago source folder with the world> GTAVCS_FILES=<folder with the disc's MAIN.SCM> \\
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
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
AP = os.environ["AP_SOURCE"]
sys.path[:0] = [AP, os.path.join(os.path.dirname(HERE), "tools")]
os.chdir(AP)
warnings.simplefilter("ignore")
import stress_generate  # noqa: E402

YES = {"IS_CHAR_STILL_ALIVE", "CAN_PLAYER_START_MISSION", "HAS_MODEL_LOADED", "HAS_SPECIAL_CHARACTER_LOADED", "HAS_CUTSCENE_FINISHED",
       "HAS_CUTSCENE_LOADED"}
AT_MARKER = {"LOCATE_CHAR_ON_FOOT_2D"}
ON_MISSION, ACT = 684, 130
# the original's own books: the next mission of every contact, who is done, every mission's state, the act, how many there are
BOOKS = {*range(6, 131), *range(4046, 4058)}
# the original's script has no use for these, but the program knows them: their code was read, and they work in the game
KNOWN = {"HAS_CHAR_BEEN_ARRESTED", "OVERRIDE_NEXT_RESTART", "CANCEL_OVERRIDE_RESTART", "EXPLODE_CHAR_HEAD"}


class Frame:
    """The local variables of a script. A routine that is called gets a part of the same row, `at` places further on."""

    def __init__(self, row=None, at=0) -> None:
        self.row, self.at = {} if row is None else row, at

    def __getitem__(self, i):
        return self.row.get(self.at + i, 0)

    def __setitem__(self, i, value) -> None:
        self.row[self.at + i] = value


class Machine:
    """Enough of the game's script machine for the markers, for the end of a mission and for the original's own counting."""

    def __init__(self, script, markers) -> None:
        """markers: the name of a marker's script -> its contact."""
        self.script, self.vars = script, {}
        self.place = {id(label): (part, i) for part in [script.main] + script.missions for i, o in enumerate(part) for label in o.labels}
        self.launched = None
        self.did = Counter()        # how often each command was carried out
        self.threads = {}
        for part, i in self.places("START_NEW_SCRIPT", 0):
            name = next((x.args[0].value for x in part[i:i + 3] if x.name == "SCRIPT_NAME"), "")
            if name in markers:
                self.threads[markers[name]] = (part, i)
        self.counts = {}
        main = script.main
        # the routine of the original that opens the next act, by what it asks first
        self.acts = next((main, i) for i, o in enumerate(main) if o.name == "IS_INT_EQUAL" and self._is(o, ACT, 0)
                         and main[i + 2].name == "ANDOR" and self._is(main[i + 3], 21, 1))
        self._count_missions()

    def keeps_books(self, start) -> bool:
        """Whether a routine, or one that it calls, has to do with the books. Everything else is left out here."""
        from worlds.gtavcs_ps2.patching import scm
        if start[1] not in self.counts:
            self.counts[start[1]] = False       # for routines that call themselves
            part, todo, seen = start[0], [start[1]], set()
            while todo:
                i = todo.pop()
                if i in seen:
                    continue
                seen.add(i)
                o = part[i]
                if any((a.value if a.kind == scm.GLOBAL else a.value[0] if a.kind == scm.GLOBALS else -1) in BOOKS for a in o.args):
                    self.counts[start[1]] = True
                    break
                if o.name in ("GOTO", "GOTO_IF_FALSE", "GOSUB"):
                    todo.append(self.place[id(o.args[0].value)][1])
                if o.name in ("CALL", "CALL_NOT") and self.keeps_books(self.place[id(o.args[1].value)]):
                    self.counts[start[1]] = True
                    break
                if o.name not in ("GOTO", "RETURN", "TERMINATE_THIS_SCRIPT"):
                    todo.append(i + 1)
        return self.counts[start[1]]

    @staticmethod
    def _is(o, variable, value) -> bool:
        from worlds.gtavcs_ps2.patching import scm
        return o.args[0].kind == scm.GLOBAL and (o.args[0].value, o.args[1].value) == (variable, value)

    def places(self, command, argument):
        return [self.place[id(o.args[argument].value)] for o in self.script.main if o.name == command]

    def _count_missions(self) -> None:
        """The game notes at the start how many missions each contact has in the first act: SET_INT $4046[...], 3 and so on."""
        from worlds.gtavcs_ps2.patching import scm
        main = self.script.main
        first = next(i for i, o in enumerate(main) if o.name == "SET_INT" and o.args[0].kind == scm.GLOBAL and o.args[0].value == 4046)
        self.prepare = next((main, i) for i in range(first, 0, -1) if any(self.place[id(label)] == (main, i) for label in main[i].labels)
                            and any(o.name == "CALL" and self.place[id(o.args[1].value)] == (main, i) for o in main))
        self.call(self.prepare, 0)

    def where(self, arg, local):
        """The list of variables an argument lies in, and its number there."""
        from worlds.gtavcs_ps2.patching import scm
        if arg.kind in (scm.GLOBALS, scm.LOCALS):
            first, index, size = arg.value
            assert 0 <= local[index] < size, f"{arg} with {local[index]}"
            return (self.vars if arg.kind == scm.GLOBALS else local), first + local[index]
        return (self.vars if arg.kind == scm.GLOBAL else local), arg.value

    def value(self, arg, local):
        from worlds.gtavcs_ps2.patching import scm
        if arg.kind in (scm.INT, scm.FLOAT, scm.TEXT):
            return arg.value
        row, i = self.where(arg, local)
        return row.get(i, 0) if row is self.vars else row[i]

    def store(self, arg, local, value) -> None:
        row, i = self.where(arg, local)
        row[i] = value

    def holds(self, o, local, at_marker) -> bool:
        name = o.name
        if name.startswith("IS_INT_"):
            a, b = (self.value(x, local) for x in o.args[:2])
            answer = a >= b if "GREATER_OR_EQUAL" in name else a > b if "GREATER" in name else a == b
        else:
            answer = name in YES or (name in AT_MARKER and at_marker)
        return answer != o.negated

    def call(self, place, *values) -> None:
        local = Frame()
        for i, value in enumerate(values):
            local[i] = value
        self.run(*place, local, returns=True)

    def run(self, part, i, local, at_marker=False, rounds=1, returns=False):
        """Goes on until the script has waited `rounds` times, ends, or returns."""
        from worlds.gtavcs_ps2.patching import scm
        stack, steps, good = [], 0, False
        while True:
            o, steps = part[i], steps + 1
            if steps > 200000:
                raise AssertionError(f"the script never waits: {o}")
            name = o.name
            self.did[name] += 1
            i += 1
            if name == "WAIT":
                if o.args[0].value >= 200 and not returns:
                    rounds -= 1
                    if rounds < 0:
                        return part, i
            elif name in ("SET_INT", "SET_INT_TO_INT", "SET_FLOAT", "SET_VAR_INT_TO_CONSTANT"):
                self.store(o.args[0], local, self.value(o.args[1], local))
            elif name in ("ADD_INT", "ADD_INT_TO_INT", "SUB_INT"):
                more = self.value(o.args[1], local)
                self.store(o.args[0], local, self.value(o.args[0], local) + (-more if name == "SUB_INT" else more))
            elif name == "ANDOR":
                kind = o.args[0].value      # in this game the number of the conditions, plus 20 if one of them is enough
                count = kind if kind < 20 else kind - 20
                assert count > 1, f"{o} with one condition"
                answers = []
                for x in part[i:i + count]:
                    assert x.name != "CALL", "a routine as one of several conditions"
                    answers.append(self.holds(x, local, at_marker))
                good = all(answers) if kind < 20 else any(answers)
                i += count
            elif name == "GOTO" or (name == "GOTO_IF_FALSE" and not good):
                part, i = self.place[id(o.args[0].value)]
            elif name == "GOSUB":
                stack.append((part, i, None, None, False))
                part, i = self.place[id(o.args[0].value)]
            elif name in ("CALL", "CALL_NOT"):
                given, back, frame = o.args[0].value
                if not self.keeps_books(self.place[id(o.args[1].value)]):
                    good = False
                    continue
                values = [self.value(x, local) for x in o.args[2:2 + given]]
                inner = Frame(local.row, local.at + frame)
                for n in list(inner.row):
                    if n >= inner.at:
                        del inner.row[n]        # a routine's own variables begin at 0
                for n, x in enumerate(values):
                    inner[n] = x
                stack.append((part, i, local, o, (name == "CALL_NOT") != o.negated))
                part, i = self.place[id(o.args[1].value)]
                local = inner
            elif name in ("RETURN", "RETURN_TRUE", "RETURN_FALSE"):
                if not stack:
                    return None
                part, i, before, caller, turned = stack.pop()
                if name != "RETURN":
                    good = (name == "RETURN_TRUE") != turned
                if caller:
                    given, back, _ = caller.args[0].value
                    results = [local[given + n] for n in range(back)]
                    local = before
                    for x, result in zip(caller.args[2 + given:], results):
                        self.store(x, local, result)
            elif name == "TERMINATE_THIS_SCRIPT":
                return None
            elif name == "LOAD_AND_LAUNCH_MISSION_INTERNAL":
                self.launched = o.args[0].value
            elif part[i].name == "GOTO_IF_FALSE":       # one condition needs no ANDOR here
                good = self.holds(o, local, at_marker)

    def missions_open(self):
        """Walks to every marker once. Contact -> the mission that starts there."""
        out = {}
        for name, (part, i) in self.threads.items():
            for there in (False, True):     # far away first: a marker only works after the player has been away
                self.launched, local = None, Frame()
                self.vars[ON_MISSION] = 0       # another marker may have started its mission just now
                where = self.run(part, i, local, False, 3)
                if where:
                    shown = local[0]
                    self.run(*where, local, there, 1)
                    if there and self.launched is not None:
                        assert shown, f"{name} starts a mission without a marker on the map"
                        out[name] = self.launched
                    if there and shown:
                        assert self.launched is not None, f"the marker of {name} is on the map but nothing starts"
        return out

    def pass_mission(self, number, notes):
        """Runs what the mission calls when it is passed, and then the original's look at the acts.
        notes: the variables that say so, one for each slot."""
        calls = [self.place[id(o.args[0].value)] for o in self.script.missions[number] if o.name == "GOSUB"]
        passed = [(part, i) for part, i in calls if part is self.script.main and part[i].name == "SET_INT"
                  and part[i].args[0].value in notes]
        assert len({i for _, i in passed}) == 1, f"mission {number} counts for {len(passed)} markers"
        self.run(*passed[0], Frame(), returns=True)
        self.call(self.acts)


    def side_content(self, notes):
        """What the script says about each piece of side content now: how the names of its checks begin -> open."""
        from worlds.gtavcs_ps2 import catalogue
        from worlds.gtavcs_ps2.patching import scm
        main, out = self.script.main, {}

        def asked(o):
            return o.name == "IS_INT_EQUAL" and not o.negated and o.args[0].kind == scm.GLOBAL and o.args[0].value in notes \
                and o.args[1].value == 1

        def answer(i):          # a question right in front of an instruction; without one it always happens
            return not asked(main[i - 2]) or self.holds(main[i - 2], Frame(), False)

        def sets(name, *values):
            return [i for i, o in enumerate(main) if o.name == name and [a.value for a in o.args] == list(values)]
        for begins, variable in (("Swinger's Club", 832), ("Phil's Shooting Range", 834), ("Street Race", 835), ("Watersports", 836)):
            i, = sets("SET_INT", variable, 1)
            out[begins] = answer(i)
        both, = [i for i in sets("SET_INT", 3438, 1) if [a.value for a in main[i + 1].args] == [3439, 1]]
        out["Boat Collection"] = answer(both)
        cars = [i for i in sets("SET_INT", 3438, 1) if i != both]
        out["Car Collection"] = answer(both) or any(answer(i) for i in cars)
        for begins, *threads in (("Mashin' Up The Mall", "BMXMON"), ("Beach Patrol", "BEAMON"), ("Vice Sights", "HELMON"),
                                 ("Fire Copter", "FHELMON"), ("Crims On Wings: Biplane", "AIRMON"), ("Crims On Wings: Skimmer", "AIRMON2"),
                                 ("Land, Sea And Air Ace in Ocean Beach", "MRMON"), ("Land, Sea And Air Ace at the Airport", "MR2MON"),
                                 ("Harbor Hover Race", "HOVMON"), ("Haiti Hover Race", "HOVMON"), ("Crash! on Prawn Island", "CRAMON"),
                                 ("Crash! in Viceport", "CRA2MON"), ("Skywolf", "GYROMON")):
            i, = sets("SCRIPT_NAME", threads[0])
            end = next(k for k in range(i, len(main)) if main[k].name == "LOAD_AND_LAUNCH_MISSION_INTERNAL")
            out[begins] = all(self.holds(o, Frame(), False) for o in main[i:end] if asked(o))
        calls = {}
        for i, o in enumerate(main):
            if o.name == "CALL" and len(o.args) == 3 and o.args[2].kind == scm.INT:
                calls.setdefault(id(o.args[1].value), []).append((i, o.args[2].value))
        numbers = {kind for kind, *_ in catalogue.VEHICLES_FOR_SALE}
        seller, = [row for row in calls.values() if len(row) >= 10 and numbers <= {k for _, k in row}]
        for i, kind in seller:
            if kind in numbers:
                out[catalogue.sale_name(kind)] = answer(i)
        wardrobe = [row for row in calls.values() if set(range(2, 14)) <= {k for _, k in row} <= set(range(14))]
        for number in (3, 4, 5):    # the clothes that come with the story; nobody calls that routine if all hang there at once
            out[catalogue.worn_name(number)] = all(answer(i) for row in wardrobe for i, k in row if k == number)
        return out

    def balloons(self, received, paid):
        """Bursts every red balloon, and then hands out as many. received: only those count. paid: no money comes with a balloon."""
        from worlds.gtavcs_ps2 import catalogue
        main, before = self.script.main, dict(self.vars)
        first = next(i for i, o in enumerate(main) if o.name == "SCRIPT_NAME" and o.args[0].value == "99RED")
        gone = next(i for i in range(first, len(main)) if main[i].name == "DOES_OBJECT_EXIST")
        burst = self.place[id(main[gone + 2].args[0].value)]
        amounts = [c.amount for c in catalogue.CHECKS if c.collects]
        marks = [c.variable for c in catalogue.CHECKS if c.category == catalogue.PACKAGE]

        def rewards():
            return [self.vars.get(1399 + i, 0) for i in range(len(amounts))]
        self.did.clear()
        for n, mark in enumerate(marks):
            local = Frame()
            local[1] = n
            self.run(*burst, local, returns=True)
            assert [self.vars.get(m, 0) for m in marks] == [int(m <= mark) for m in marks], f"balloon {n + 1} has no mark"
            count = 0 if received else n + 1
            assert self.vars.get(catalogue.BURST, 0) == count, f"{self.vars.get(catalogue.BURST)} balloons after bursting {n + 1}"
            assert rewards() == [int(count >= a) for a in amounts], f"the rewards after bursting {n + 1} are {rewards()}"
        total = len(marks)
        assert self.did["ADD_SCORE"] == (0 if paid else total), "the money for the balloons is not right"
        assert self.did["PRINT_WITH_2_NUMBERS_BIG"] + self.did["PRINT_WITH_NUMBER_BIG"] == (0 if received else total)
        assert self.did["PLAYER_MADE_PROGRESS"] == (0 if received else len(amounts))
        ends = [o for o in main[first:gone] if o.name == "TERMINATE_THIS_SCRIPT"]
        assert len(ends) == (not received), "the script of the balloons goes away"
        if received:        # one after the other, and all in one go
            around = next(i for i in range(first, gone) if main[i].name == "WAIT") + 1
            look = self.place[id(main[around].args[0].value)]
            for counts in (range(total + 1), [total] * 2):
                self.did.clear()
                self.vars.update({1399 + i: 0 for i in range(len(amounts))})
                for count in counts:
                    self.vars[catalogue.BURST] = count
                    self.run(*look, Frame(), returns=True)
                    assert rewards() == [int(count >= a) for a in amounts], f"the rewards for {count} received are {rewards()}"
                assert self.did["PLAYER_MADE_PROGRESS"] == len(amounts)
        self.vars = before


def _commands(script) -> set:
    """Some commands were taken out of the program or never finished. Only those the original script uses are sure to work."""
    return {o.name.removeprefix("NOT ") for part in [script.main] + script.missions for o in part}


def play(seed, fixed, original):
    from BaseClasses import CollectionState
    from Fill import distribute_items_restrictive
    from worlds.gtavcs_ps2 import catalogue, names, patchfile, story
    from worlds.gtavcs_ps2.client import rules
    from worlds.gtavcs_ps2.patching import build, scm
    mw = stress_generate.build(seed, 1, fixed, {})
    distribute_items_restrictive(mw)
    world = mw.worlds[1]
    choices = patchfile.make_choices(world)
    data, state, *_ = build._script(original, choices)
    patched = scm.Script.parse(data)
    assert not (extra := _commands(patched) - _commands(scm.Script.parse(original)) - KNOWN), f"the original never uses {extra}"
    game = Machine(patched, {"AP" + c.key.upper(): c.key for c in story.CONTACTS})
    assert len(game.threads) == len(story.CONTACTS), "a marker's script is not started"
    checks, _ = build.check_tables(state)
    game.vars[state.index["idle"]] = 1
    game.balloons(catalogue.PACKAGE in choices.collectible_items, catalogue.PACKAGE in choices.paid_categories)
    slot = world.fill_slot_data()
    logic, items, seen = CollectionState(mw), [], set()

    def give(item):
        items.append(item.code)
        order = rules.item_order(item.code, state.base)
        if order.kind == names.ADD:
            game.vars[order.value] = game.vars.get(order.value, 0) + 1
        elif order.kind == names.SET:
            game.vars[order.value] = 1
        elif order.kind == names.COLLECT:       # collect() in the add-on
            game.vars[catalogue.BURST] = min(game.vars.get(catalogue.BURST, 0) + 1, order.extra)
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
        for begins, is_open in game.side_content(notes).items():
            theirs = [x for x in spots if x.name.startswith(begins)]
            assert all(x.can_reach(logic) == is_open or (is_open and catalogue.CHECK_BY_NAME[x.name].needs_item) for x in theirs), \
                f"round {rounds}: {begins} is {'open' if is_open else 'closed'}"
        if world.collectibles:
            for x in spots:
                variable, least = checks[catalogue.BIT[x.name]]
                if catalogue.CHECK_BY_NAME[x.name].collects:
                    assert x.can_reach(logic) == (game.vars.get(variable, 0) >= least), f"round {rounds}: {x.name}"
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
    with open(os.path.join(os.environ["GTAVCS_FILES"], "MAIN.SCM"), "rb") as f:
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
