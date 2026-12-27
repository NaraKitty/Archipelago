"""Plays whole seeds in the script of the patched game and compares every step with the logic of the Archipelago world.

    AP_SOURCE=<Archipelago source folder with the world> GTASA_FILES=<folder with the disc's DATA folder> \\
        python tests/script_logic.py <first seed> <seconds> [option=value ...]

The markers' script is executed instruction by instruction from the finished MAIN.SCM. With the items the logic has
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

YES = {"IS_PLAYER_PLAYING", "CAN_PLAYER_START_MISSION", "HAS_MODEL_LOADED", "HAS_ANIMATION_LOADED", "HAS_CUTSCENE_LOADED",
       "HAS_CUTSCENE_FINISHED", "HAS_SPECIAL_CHARACTER_LOADED"}
AT_MARKER = {"LOCATE_CHAR_ON_FOOT_3D", "LOCATE_CHAR_ANY_MEANS_3D"}
ON_MISSION, CHUTE = 409, 1513


class Machine:
    """Enough of the game's script machine for the markers and for the end of a mission."""

    def __init__(self, script, state) -> None:
        self.script, self.state, self.vars, self.passes = script, state, {}, None
        self.place = {id(label): (part, i) for part in [script.main] + script.missions for i, o in enumerate(part) for label in o.labels}
        self.launched = None
        self.stats, self.cutscenes = {}, []     # CJ's statistics, and what was played
        # He falls, he is held where he is, the game's parachute script runs; the places he was moved to and the fixed cameras
        self.falling, self.frozen, self.chute, self.moves, self.weapon, self.z = False, False, 0, [], 0, 0.0
        self.doors, self.threads = {}, {}       # the doors by name, and the scripts that were started
        start = script.missions[0] + script.missions[2]     # what the intro leaves behind
        for o in start:
            if o.name == "SET_VAR_INT" and isinstance(o.args[0].value, int):
                self.vars[o.args[0].value // 4] = o.args[1].value
        self.markers = None
        for o in start:
            if o.name == "START_NEW_SCRIPT":
                part, i = self.place[id(o.args[0].value)]
                if any(x.name == "SCRIPT_NAME" and x.args[0].value == "APMARKS" for x in part[i:i + 3]):
                    self.markers = part, i
                    self.markers_wait = next(x for x in part[i:] if x.name == "WAIT")   # one round of the markers begins here
        assert self.markers, "the markers' script is not started"
        for i, o in enumerate(script.main):     # the game's own main script starts its scripts all in one go
            if all(x.name == "START_NEW_SCRIPT" for x in script.main[i:i + 10]):
                start = script.main[i:i + 20] + start
                break
        for o in start:
            if o.name in ("SWITCH_ENTRY_EXIT", "START_NEW_SCRIPT", "SET_GLOBAL_VAR_BIT_CONST"):
                self.side(o)
            elif o.name == "GOSUB" and self.place[id(o.args[0].value)][0] is script.main:
                part, i = self.place[id(o.args[0].value)]
                self.run(part, i, {}, returns=True)

    def side(self, o) -> None:
        """What opens side content."""
        if o.name == "SWITCH_ENTRY_EXIT" and isinstance(o.args[0].value, str):
            self.doors[o.args[0].value] = o.args[1].value
        elif o.name == "START_NEW_SCRIPT":
            part, i = self.place[id(o.args[0].value)]
            self.threads[next((x.args[0].value for x in part[i:i + 3] if x.name == "SCRIPT_NAME"), "")] = part, i
        elif o.name == "SET_GLOBAL_VAR_BIT_CONST":
            index = o.args[0].value // 4
            self.vars[index] = self.vars.get(index, 0) | 1 << o.args[1].value

    def ask(self, name, *wanted) -> bool:
        """The answer to a question of the main script that asks for a certain variable."""
        found = [o for o in self.script.main if o.name == name and any(a.value == v * 4 for a in o.args for v in wanted)]
        assert found, f"nobody asks {name} for {wanted}"
        return all(self.holds(o, {}, None) for o in found)

    def side_content(self):
        """What is open now: how the names of the checks begin -> open. A school that is open can be passed."""
        self.vars[25] = 3       # the parts of the state that are open; the game's main loop reads it
        school = "TRACE" in self.threads and self.ask("IS_INT_VAR_GREATER_THAN_NUMBER", 541)
        pilot = self.ask("IS_INT_VAR_GREATER_THAN_NUMBER", 593)
        self.vars[86], self.vars[87] = int(school), int(pilot)
        self.vars[ON_MISSION] = 0
        self.vars[self.state.index["doors"]] = 1        # the end of every mission says so
        for name in ("APLOCKS", "APLOCKS", "OPENUP"):     # a licence may open doors
            if name in self.threads:
                part, i = self.threads[name]
                self.run(part, i, {}, waits=1)
        out = {"Barber:": self.doors.get("BARBERS"), "Tattoo Parlor:": self.doors.get("TATTOO"), "Cluckin' Bell:": self.doors.get("FDCHICK"),
               "Well Stacked Pizza:": self.doors.get("FDPIZA"), "Burger Shot:": self.doors.get("FDBURG"),
               "Ganton Gym": self.vars.get(1348) and self.doors.get("GYM1"), "Cobra Martial Arts": self.vars.get(1348) and self.doors.get("GYM2"),
               "Below the Belt Gym": self.vars.get(1348) and self.doors.get("GYM3"),
               "Binco:": self.doors.get("CSCHP"), "ProLaps:": self.doors.get("CSSPRT"), "Sub Urban:": self.doors.get("LACS1"),
               "Ammu-Nation:": self.doors.get("AMMUN1"), "Shooting Range": self.doors.get("AMMUN5"), "Zip:": self.doors.get("CLOTHGP"),
               "Victim:": self.doors.get("CSDESGN"), "Didier Sachs:": self.doors.get("CSEXL"),
               "Girlfriend: Denise": self.vars.get(406, 0) & 1,
               "Girlfriend: Helena": not self.ask("IS_NUMBER_GREATER_THAN_INT_VAR", 458), "Girlfriend: Katie": True,
               "Trucking": "TRUCKS" in self.threads, "Quarry": "QUARRYS" in self.threads, "Valet Parking": self.vars.get(1872),
               "Bought: Queens": self.vars.get(171), "Bought: Prickle Pine": self.vars.get(172), "Bought: Fort Carson": self.vars.get(173),
               "Bought: Dillimore": self.vars.get(170), "Bought: Zero's": "BUY2" in self.threads, "Bought: Wang Cars": "BUY1" in self.threads,
               "Bought: Verdant Meadows": "BUY3" in self.threads, "Driving School:": school, "Bike School:": "BIKES" in self.threads,
               "Boat School:": "BSCHOO" in self.threads, "Pilot School:": pilot, "Race: ": self.vars.get(1398), "Export List": self.vars.get(1909)}
        return {name: bool(is_open) for name, is_open in out.items()}

    def value(self, arg, local):
        from worlds.gtasa_ps2.patching import scm
        if arg.kind == scm.GLOBAL:
            return self.vars.get(arg.value // 4, 0)
        if arg.kind in scm.LISTS:
            return 0
        return local.get(arg.value, 0) if arg.kind == scm.LOCAL else arg.value

    def holds(self, o, local, here) -> bool:
        name = o.name.removeprefix("NOT ")
        if name.startswith("IS_INT_"):
            a, b = (self.value(x, local) for x in o.args[:2])
            answer = {"IS_INT_VAR_EQUAL_TO_NUMBER": a == b, "IS_INT_LVAR_EQUAL_TO_NUMBER": a == b,
                      "IS_INT_VAR_GREATER_OR_EQUAL_TO_NUMBER": a >= b, "IS_INT_VAR_GREATER_THAN_NUMBER": a > b,
                      "IS_INT_LVAR_GREATER_THAN_NUMBER": a > b, "IS_INT_VAR_GREATER_THAN_INT_LVAR": a > b, "IS_INT_LVAR_EQUAL_TO_INT_VAR": a == b}.get(name, False)
        elif name == "IS_NUMBER_GREATER_THAN_INT_VAR":
            answer = self.value(o.args[0], local) > self.value(o.args[1], local)
        elif name == "IS_NUMBER_GREATER_OR_EQUAL_TO_INT_VAR":
            answer = self.value(o.args[0], local) >= self.value(o.args[1], local)
        elif name in ("IS_FLOAT_VAR_GREATER_THAN_NUMBER", "IS_FLOAT_VAR_GREATER_THAN_FLOAT_VAR"):
            answer = self.value(o.args[0], local) > self.value(o.args[1], local)
        elif name in YES:
            answer = True
        elif name == "IS_CHAR_IN_AIR":
            answer = self.falling
        elif name in AT_MARKER:
            answer = here is not None and all(abs(x.value - y) < 0.01 for x, y in zip(o.args[1:4], here))
        else:
            answer = False
        return answer != o.negated

    def run(self, part, i, local, here=None, rounds=1, straight=False, returns=False, waits=-1, moved=False):
        """Goes on until the script has begun `rounds` more rounds or ends. straight: only up to the first jump. returns: until it
        comes back. waits: until it waits once more than that. moved: until the player is put somewhere."""
        from worlds.gtasa_ps2.patching import scm
        from worlds.gtasa_ps2.patching.missions import CHAR
        stack, steps = [], 0
        while True:
            o, steps = part[i], steps + 1
            if steps > 40000:
                raise AssertionError(f"the script never waits: {o}")
            name = o.name
            # one condition alone may stand without the word ANDOR (see scm.Script.shorten)
            alone = i + 1 < len(part) and part[i + 1].name == "GOTO_IF_FALSE" and name not in ("ANDOR", "GOSUB")
            if straight and not stack and (alone or name in ("ANDOR", "GOTO", "GOTO_IF_FALSE", "RETURN", "WAIT")):
                return None
            i += 1
            if o is self.markers_wait:
                rounds -= 1
                if rounds < 0:
                    return part, i - 1
            elif alone:
                good = self.holds(o, local, here)
            elif name == "WAIT":
                if self.chute and self.vars.get(CHUTE) == 6:    # the game's parachute script takes it off and ends
                    self.chute = self.vars[CHUTE] = 0
                waits -= 1
                if waits == -1:
                    return None
            elif name in ("SWITCH_ENTRY_EXIT", "START_NEW_SCRIPT", "SET_GLOBAL_VAR_BIT_CONST"):
                self.side(o)
            elif name == "GET_AREA_VISIBLE":
                self.vars[o.args[0].value // 4] = 0
            elif name in ("SET_VAR_INT", "SET_VAR_FLOAT", "ADD_VAL_TO_INT_VAR", "SET_VAR_INT_TO_LVAR_INT") and isinstance(o.args[0].value, int):
                index = o.args[0].value // 4        # places in a list do not matter for the story
                before = self.vars.get(index, 0) if name.startswith("ADD") else 0
                self.vars[index] = before + self.value(o.args[1], local)
            elif name == "SET_LVAR_INT":
                local[o.args[0].value] = o.args[1].value
            elif name == "GET_INT_STAT":
                into, value = o.args[1], self.stats.get(o.args[0].value, 0)
                if into.kind == scm.GLOBAL:
                    self.vars[into.value // 4] = value
                else:
                    local[into.value] = value
            elif name == "SET_INT_STAT":
                self.stats[o.args[0].value] = self.value(o.args[1], local)
            elif name == "LOAD_CUTSCENE":
                self.cutscenes.append(o.args[0].value)
            elif name == "GET_NUMBER_OF_INSTANCES_OF_STREAMED_SCRIPT":
                self.vars[o.args[1].value // 4] = self.chute if o.args[0].value == 0 else 0
            elif name in ("SET_VAR_FLOAT_TO_VAR_FLOAT", "ADD_VAL_TO_FLOAT_VAR"):
                index = o.args[0].value // 4
                self.vars[index] = self.value(o.args[1], local) + (self.vars.get(index, 0) if name.startswith("ADD") else 0)
            elif name in ("GET_CURRENT_CHAR_WEAPON", "GET_CHAR_HEIGHT_ABOVE_GROUND") and o.args[0].value == CHAR.value and o.args[1].kind == scm.GLOBAL:
                self.vars[o.args[1].value // 4] = self.weapon if "WEAPON" in name else self.z
            elif name in ("GET_CHAR_COORDINATES", "GET_CHAR_VELOCITY") and o.args[0].value == CHAR.value and o.args[1].kind == scm.GLOBAL:
                for x, value in zip(o.args[1:], (0.0, 0.0, -50.0 if "VEL" in name else self.z)):
                    self.vars[x.value // 4] = value
            elif name == "SET_CHAR_VELOCITY" and o.args[0].value == CHAR.value:
                self.falling = any(self.value(x, local) for x in o.args[1:])
            elif name == "FREEZE_CHAR_POSITION" and o.args[0].value == CHAR.value:
                self.frozen = bool(o.args[1].value)
            elif name == "SET_CHAR_COORDINATES" and o.args[0].value == CHAR.value:
                to = tuple(self.value(x, local) for x in o.args[1:4])
                keeps = self.weapon == 46 and self.z > 100 and to[2] == self.z      # moved with the parachute in his hands
                assert not self.frozen and (keeps or not (self.falling or self.vars.get(CHUTE))), f"moved while he falls: {o}"
                self.moves.append(to)
                self.falling = False
                if moved:
                    return None
            elif name == "SET_FIXED_CAMERA_POSITION":
                self.moves.append(name)
            elif name == "ANDOR":
                kind = o.args[0].value
                count = kind + 1 if kind < 20 else kind - 19
                answers = [self.holds(x, local, here) for x in part[i:i + count]]
                good = all(answers) if kind < 20 else any(answers)
                i += count
            elif name == "GOTO" or (name == "GOTO_IF_FALSE" and not good):
                part, i = self.place[id(o.args[0].value)]
            elif name == "GOSUB":
                stack.append((part, i))
                part, i = self.place[id(o.args[0].value)]
            elif name == "RETURN":
                if returns and not stack:
                    return None
                part, i = stack.pop()
            elif name == "TERMINATE_THIS_SCRIPT":
                return None
            elif name == "LOAD_AND_LAUNCH_MISSION_INTERNAL":
                self.launched = o.args[0].value

    def missions_open(self):
        """Walks to every marker once. Place of the marker -> (its slot, the mission that starts there)."""
        from worlds.gtasa_ps2 import story
        out, local = {}, {}
        self.vars[ON_MISSION], self.launched = 0, None
        where = self.run(*self.markers, local, None, 3)     # far away first: a marker only works after the player has been away
        assert where and self.launched is None, "a mission starts without anybody at a marker"
        away = dict(self.vars)
        shown = [c.key for c in story.CONTACTS if away.get(self.state.index[f"shown_{c.key}"])]
        for here in dict.fromkeys(story.spot(n).where for n in story.SLOT):
            self.vars, self.launched = dict(away), None
            self.run(*where, dict(local), here, 1)
            if self.launched is not None:
                slot = self.vars[self.state.index["slot"]]
                assert story.SLOT[slot].contact in shown, f"{slot} starts a mission without a marker on the map"
                out[here] = slot, self.launched
        self.vars = away
        return out

    def pass_mission(self, slot, mission):
        """Runs what the mission does when it notes the pass, which stands in the race for the mission that ends with one."""
        from worlds.gtasa_ps2.patching import missions
        flag = self.state.index[f"passed_{slot}"] * 4
        if self.passes is None:
            flags, self.passes = {i * 4 for name, i in self.state.index.items() if name.startswith("passed_")}, {}
            for n, part in enumerate(self.script.missions):
                for i, o in enumerate(part):
                    if len(o.args) == 2 and o.args[0].value in flags and o.name == "SET_VAR_INT" and o.args[1].value == 1:
                        self.passes.setdefault(o.args[0].value, []).append((n, i))
        found = self.passes.get(flag, [])
        assert len(found) == 1, f"the pass of {slot} is noted {len(found)} times"
        assert found[0][0] in (mission, missions.RACE if mission == 36 else mission), f"{slot} starts {mission}, but {found[0][0]} passes it"
        self.run(self.script.missions[found[0][0]], found[0][1], {}, straight=True)


def finale(game, order) -> None:
    """Every marker but the last three is passed and all items are there: the three follow each other, but only when the add-on
    lets them, and only once."""
    from worlds.gtasa_ps2 import story
    index, before, there = game.state.index, dict(game.vars), story.spot(110).where

    def walk(here, rested):
        game.vars[ON_MISSION], game.vars[index["rested"]], game.launched = 0, rested, None
        local = {}
        where = game.run(*game.markers, local, None, 2)
        if game.launched is None:
            game.run(*where, local, here, 1)
        return game.launched
    for slot in (110, 111, 112):
        game.vars[index[f"passed_{slot}"]] = 0
    for slot in (110, 111, 112):
        mission, after = story.mission_of(order[slot]), story.FOLLOWED.get(slot, 0)
        if slot > 110:
            assert walk(None, 0) is None, f"{slot} does not wait for the autosave"
            assert walk(None, 1) == mission, f"{slot} does not follow by itself"
            assert game.vars[index["follow"]] == after
        assert walk(None, 1) is None, f"{slot} begins again by itself after it was failed"
        assert walk(there, 1) == mission, f"{slot} does not begin at its marker"
        assert game.vars[index["slot"]] == slot and game.vars[index["follow"]] == after
        game.vars[index[f"passed_{slot}"]] = 1
    game.vars = before


def moves(game, order, after) -> None:
    """Between the parts of the finale nobody moves the player: the next mission begins wherever he is. When the randomizer does
    move him, he has stopped falling and has no parachute any more, but who falls with the parachute in his hands keeps his height."""
    from worlds.gtasa_ps2 import story
    from worlds.gtasa_ps2.patching.missions import AFTER_ENDING, AFTER_MARKER, LEFT_IN_THE_DARK
    index, before, main = game.state.index, dict(game.vars), game.script.main
    finish = next(i for i, o in enumerate(main) if o.name == "SET_DEATHARREST_STATE" and main[i + 1].name == "SET_VAR_INT"
                  and main[i + 1].args[0].value == ON_MISSION * 4)

    def in_the_air(weapon=0, z=500.0, state=3):
        game.falling, game.frozen, game.chute, game.vars[CHUTE], game.moves = True, False, 1, state, []
        game.weapon, game.z = weapon, z

    def close(a, b):
        return len(a) == 3 and all(abs(x - y) < 0.01 for x, y in zip(a, b))
    for slot, played in order.items():
        if slot == story.LAST:
            continue
        home, there = story.spot(slot), story.spot(played)
        for weapon, z, state in ((0, 500.0, 3), (46, 500.0, 3), (46, 500.0, 1), (46, 90.0, 1), (46, 20.0, 3)):
            game.vars[index["moved"]] = int(home != there and after != "stay")      # so the mission has begun
            for name, value in zip(("return_x", "return_y", "return_z"), story.outside_of(home)):
                game.vars[index[name]] = value
            game.vars[ON_MISSION] = 1
            in_the_air(weapon, z, state)
            game.pass_mission(slot, story.mission_of(played))
            game.vars[index["riot"]] = 1
            game.run(main, finish, {}, returns=True)
            dark = played in LEFT_IN_THE_DARK
            if slot in story.FOLLOWED:
                goes = story.ENDINGS[played][:3] if dark else None
            elif after == AFTER_ENDING:
                goes = story.ENDINGS[slot][:3] if dark or played != slot else None
            elif after == AFTER_MARKER:
                goes = story.outside_of(home)[:3] if dark or home != there else None
            else:
                goes = story.ENDINGS[played][:3] if dark else None
            keeps = weapon == 46 and z == 500.0
            if goes and keeps:
                goes = (*goes[:2], z)
            assert len(game.moves) == bool(goes) and (not goes or close(game.moves[0], goes)), (slot, played, after, game.moves, goes)
            assert not game.frozen
            if goes:
                assert (game.falling, game.vars[CHUTE]) == ((True, state) if keeps else (False, 0)), (slot, played, weapon, z, state)
    # the start by itself, out of the air
    for slot in story.FOLLOWED.values():
        game.vars = dict(before)
        for n in story.SLOT:
            game.vars[index[f"passed_{n}"]] = int(n != slot and n != story.LAST or n < slot)
        game.vars.update({ON_MISSION: 0, index["follow"]: slot, index["rested"]: 1})
        game.launched, played = None, order[slot]
        in_the_air()
        game.run(*game.markers, {}, None, 2)
        assert game.launched == story.mission_of(played) and not game.moves and not game.falling, (slot, game.moves)
        if played != 36:            # that one may go straight on to its race
            game.run(game.script.missions[game.launched], 0, {}, waits=3, moved=True)
            assert game.moves and close(game.moves[0], story.spot(played).where), (slot, played, game.moves)
    game.vars, game.falling, game.frozen, game.chute, game.weapon, game.z = before, False, False, 0, 0, 0.0


def ending(game, order) -> None:
    """The closing cutscenes and the credits: they follow the last marker at once, without a word and only one time, and nothing of
    them belongs to the last mission itself."""
    from worlds.gtasa_ps2 import story
    from worlds.gtasa_ps2.patching.missions import DUE, PLAYING, RACE
    index, before, script = game.state.index, dict(game.vars), game.script
    state = index["ending"]
    game.vars[state] = 0

    def far_away():
        game.vars[ON_MISSION], game.launched = 0, None
        game.run(*game.markers, {}, None, 2)
        return game.launched
    game.pass_mission(story.LAST, story.mission_of(order[story.LAST]))
    assert game.vars[state] == DUE and game.vars[index["goal"]] == 1 and not game.vars[index["moved"]]
    assert far_away() == story.LAST and game.vars[state] == PLAYING and game.vars[ON_MISSION] == 1
    game.vars[state] = 0
    assert far_away() is None, "the ending comes again"
    game.vars = before

    part = script.missions[story.LAST]

    def names(start) -> set:
        """The commands that can be reached from there."""
        seen, todo = set(), [start]
        while todo:
            i = todo.pop()
            while i not in seen:
                seen.add(i)
                o = part[i]
                todo += [place[id(a.value)] for a in o.args if id(a.value) in place]
                if o.name in ("GOTO", "RETURN", "TERMINATE_THIS_SCRIPT"):
                    break
                i += 1
        return {part[i].name for i in seen}

    place = {id(label): i for i, o in enumerate(part) for label in o.labels}
    jump = next(i for i, o in enumerate(part) if o.name == "GOTO_IF_FALSE")
    assert part[jump - 1].args[0].value == state * 4 and part[jump - 1].args[1].value == PLAYING
    first = next(o for o in part[jump:] if o.name == "TERMINATE_THIS_SCRIPT")
    show = names(place[id(next(o for o in part[jump:part.index(first)] if o.name == "GOSUB").args[0].value)])
    usual = names(place[id(part[jump].args[0].value)])
    assert {"LOAD_CUTSCENE", "START_CREDITS", "STOP_CREDITS"} <= show and not {"ADD_SCORE", "GIVE_WEAPON_TO_CHAR"} & show
    assert "START_CREDITS" not in usual and "REGISTER_MISSION_PASSED" in usual

    # the mission at the last marker says nothing when it is passed, and nothing of it brings the picture back
    played = order[story.LAST]
    for number in {story.mission_of(played)} | ({RACE} if played == 36 else set()):
        part = script.missions[number]
        for i, o in enumerate(part):
            if o.name in ("DO_FADE", "SET_PLAYER_CONTROL") and o.args[1].value == 1 or o.name == "PLAY_MISSION_PASSED_TUNE":
                asked = [x for x in part[i - 3:i] if x.negated and x.name == "IS_INT_VAR_EQUAL_TO_NUMBER"]
                assert asked and asked[-1].args[0].value == state * 4 and asked[-1].args[1].value == DUE, f"{number} {o}"
    flag = index[f"passed_{story.LAST}"] * 4
    part, i = next((p, i) for p in script.missions for i, o in enumerate(p)
                   if o.name == "SET_VAR_INT" and o.args[0].value == flag and o.args[1].value == 1)
    said = []
    while part[i].name not in ("RETURN", "GOTO", "TERMINATE_THIS_SCRIPT", "LOAD_CUTSCENE"):
        said.append(part[i].name)
        i += 1
    assert "DO_FADE" in said and not {"PRINT_BIG", "PRINT_WITH_NUMBER_BIG", "PLAY_MISSION_PASSED_TUNE"} & set(said), said


def body(game, order) -> None:
    """Being fat locks no mission. Without trained lungs "Amphibious Assault" sends the player away: he is free, the marker is
    back, and nothing begins by itself, not even in the finale."""
    from worlds.gtasa_ps2 import story
    from worlds.gtasa_ps2.patching.missions import FAT, LUNGS
    index, before, slot_of = game.state.index, dict(game.vars), {mission: slot for slot, mission in order.items()}

    def begins(mission, here, **stats):
        """Walks to the marker and plays until the first cutscene is over. The cutscenes, and whether the mission is over."""
        game.vars[ON_MISSION], game.launched, game.cutscenes = 0, None, []
        local = {}
        where = game.run(*game.markers, local, None, 2)
        assert game.launched is None, f"{mission} begins without anybody at the marker"
        game.run(*where, local, here, 1)
        assert game.launched == story.mission_of(mission), f"{mission} does not begin at its marker"
        game.stats = {FAT: stats.get("fat", 0), LUNGS: stats.get("lungs", 0)}
        assert game.vars[ON_MISSION] == 1
        game.run(game.script.missions[game.launched], 0, {}, waits=12)
        return game.cutscenes, game.vars[ON_MISSION] == 0
    for mission, cutscene, stats in ((81, "DESERT8", dict(fat=1000)), (82, "DES_10A", dict(fat=1000)), (56, "WOOZIE2", dict(lungs=51))):
        game.vars = dict(before)
        slot = slot_of[mission]
        game.vars[index[f"passed_{slot}"]] = 0
        played, over = begins(mission, story.spot(slot).where, **stats)
        assert played[:1] == [cutscene] and not over, (mission, played, over)
    for _ in range(2):          # sent away, and once more
        game.vars[index["follow"]] = story.FOLLOWED.get(slot, 0)
        played, over = begins(56, story.spot(slot).where, lungs=50)
        assert played == ["W2_ALT"] and over and not game.vars[index[f"passed_{slot}"]], (played, over)
        assert game.stats[LUNGS] == 50 and game.vars[index["moved"]] == (story.spot(slot) != story.spot(56))
    game.vars, game.stats = before, {}
    for number in {story.mission_of(mission) for mission in order.values()}:
        part = game.script.missions[number]
        for i, o in enumerate(part):
            if o.name == "GET_INT_STAT" and o.args[0].value == FAT:
                asks = next(x for x in part[i + 1:] if x.name != "ANDOR")
                assert asks.name == "IS_INT_LVAR_GREATER_THAN_NUMBER" and asks.args[1].value > 1000, f"{number} is locked for a fat CJ"


class Files:
    """The disc's files, each read once."""

    def __init__(self) -> None:
        self.read, self.commands = {}, None

    def __call__(self, name: str) -> bytes:
        if name not in self.read:
            with open(os.path.join(os.environ["GTASA_FILES"], *name.split("/")), "rb") as f:
                self.read[name] = f.read()
        return self.read[name]


def _commands(script) -> set:
    """Some commands of the older games were taken out of the program. Only those the original script uses are sure to work."""
    return {o.name.removeprefix("NOT ") for part in [script.main] + script.missions for o in part}


def _not_loaded(script) -> set:
    """(mission, model) of every person, vehicle and weapon a mission brings into the game without asking for the model itself.
    The game stops when somebody appears whose model is not there."""
    from worlds.gtasa_ps2.patching import shuffle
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
    from worlds.gtasa_ps2 import catalogue, names, patchfile, story
    from worlds.gtasa_ps2.client import rules
    from worlds.gtasa_ps2.patching import build, scm
    mw = stress_generate.build(seed, 1, fixed, {})
    distribute_items_restrictive(mw)
    world = mw.worlds[1]
    data, image, state, *_ = build._script(original, patchfile.make_choices(world))
    patched = scm.Script.parse(data, image)
    if not hasattr(_not_loaded, "before"):
        _not_loaded.before = _not_loaded(scm.Script.parse(original(build.SCRIPT), original(build.STREAMS)))
    assert not (extra := sorted(_not_loaded(patched) - _not_loaded.before)), f"missions with a model that is not loaded: {extra[:9]}"
    if original.commands is None:
        original.commands = _commands(scm.Script.parse(original(build.SCRIPT), original(build.STREAMS)))
    assert not (extra := _commands(patched) - original.commands), f"the original never uses {extra}"
    game = Machine(patched, state)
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
    for p in story.PROPERTIES:      # money can always be earned
        game.vars[p.flag] = 1
    done, rounds = set(), 0
    while True:
        rounds += 1
        while True:     # the game: play everything that can be started
            opened = game.missions_open()
            bits = sum(1 << i for i, (variable, least) in enumerate(checks) if variable and game.vars.get(variable, 0) >= least)
            ready, _ = rules.open_markers(slot, items, bits)
            told = {}
            for n in ready:     # what the client tells the player. Some contacts share a marker; one comes after the other
                told.setdefault(story.spot(n).where, {})[n] = story.mission_of(world.mission_order[n])
            assert opened.keys() == told.keys(), (opened, told)
            assert all(told[where].get(n) == mission for where, (n, mission) in opened.items()), (opened, told)
            if not opened:
                break
            for n, mission in opened.values():
                game.pass_mission(n, mission)
                game.vars[state.index["ending"]] = 0        # it was seen
        passed = {n for n in story.SLOT if game.vars.get(checks[rules.STORY_BITS[n]][0], 0) >= 1}
        logic.sweep_for_advancements(x for x in mw.get_locations(1) if x.address is None)
        reach = {n for n in story.SLOT if logic.can_reach_region(catalogue.story_check(n), 1)}
        assert passed == reach, f"round {rounds}: the game opens {sorted(passed - reach)} more and {sorted(reach - passed)} less"
        for begins, is_open in game.side_content().items():
            theirs = [x for x in spots if x.name.startswith(begins)]
            assert all(x.can_reach(logic) == is_open or is_open and catalogue.CHECK_BY_NAME[x.name].after for x in theirs), \
                f"round {rounds}: {begins} is {'open' if is_open else 'closed'}"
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
    if len(done) == len(story.SLOT):
        finale(game, world.mission_order)
        moves(game, world.mission_order, patchfile.make_choices(world).after_mission)
        ending(game, world.mission_order)
        body(game, world.mission_order)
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
    original = Files()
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
