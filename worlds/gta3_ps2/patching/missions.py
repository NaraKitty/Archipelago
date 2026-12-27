"""Rebuilds the story part of MAIN.SCM: random missions behind the normal markers, gates, an open map.

How it works
  * The intro stays. At its end the whole map is opened and the first marker's mission starts, as in the original.
  * Every contact gets one new script. It looks up the contact's next slot, checks what the slot needs and
    starts the mission the shuffle put there.
  * Every story mission gets a frame around it: "go to where this mission normally begins" before it and
    "come back to the marker" after it.
  * What a mission does when it is passed is split. Its own tidying up stays with it. The progress (passed flag,
    money, statistics) belongs to the slot and is added by `_slot_routines`.
"""
from typing import Dict, List, Sequence, Tuple

if __package__:
    from .. import catalogue, story
    from . import scm
else:
    import catalogue
    import story
    import scm

from_op = scm.op
PLAYER, CHAR, ON_MISSION = scm.variable(132), scm.variable(11), scm.variable(207)
CONTACT_BLIPS = {c.blip_variable for c in story.CONTACTS if c.blip_variable}

HIDEOUT = (883.5, -308.1875, 7.5625)    # where Give Me Liberty goes on once its first half is done

# ---------------------------------------------------------------- the new variables
STATE_FIELDS = (
    # all up to held_... are read or written by the add-on (struct own, runtime/addon.c): keep their order
    ["items", "seed", "goal", "slot", "alive", "dead", "order", "order_value", "order_extra", "order_model", "riot", "layout", "wide", "ride_model", "ride_parked", "held_health", "held_armour", "ending", "started", "return_x", "return_y", "return_z", "return_heading", "return_island",
     "moved", "blip_start", "blip_marty", "blip_maria", "message", "weather_until"]
    + ["gate_story"] + [f"upgrade_{i}" for i in range(len(catalogue.UPGRADES))] + [f"gate_{c.key}" for c in story.CONTACTS]
    + [f"ride_{n}" for n in ("car", "old", "x", "y", "z", "turn", "health", "count")])      # patching/rides.py
# Where the player is after a mission that was passed
AFTER_ENDING, AFTER_MARKER, AFTER_STAY = "original_ending", "marker", "stay"
WAKE_HOSPITAL, WAKE_MARKER, WAKE_NEAREST = "hospital", "marker", "nearest"
GRANTS = 32         # things an item switches on (hideout weapons and the like)
CHECK_WORDS = 24    # bits for things the add-on sees itself (picked up pickups)

NO_FIRST_FILM = (19,)      # missions that start without a film
DUE, PLAYING = 1, 2      # the state "ending": the last marker is passed, the closing cutscene and the credits play
AT_THE_DAM = (-1031.75, 451.75, 22.5)      # where the closing cutscene plays
TRIED = 2                   # in a contact's script: the first mission was begun, and not passed yet



class State:
    """Where our variables are. The add-on and the client use the same numbers."""

    def __init__(self, script: scm.Script) -> None:
        self.base = script.variable_bytes // 4
        self.index: Dict[str, int] = {name: self.base + i for i, name in enumerate(STATE_FIELDS)}
        self.grants = self.base + len(STATE_FIELDS)
        self.checks = self.grants + GRANTS
        self.end = self.checks + CHECK_WORDS
        script.variable_bytes = self.end * 4

    def __getitem__(self, name: str) -> scm.Arg:
        return scm.variable(self.index[name])

    def grant(self, i: int) -> scm.Arg:
        if not 0 <= i < GRANTS:
            raise ValueError(i)
        return scm.variable(self.grants + i)


# ---------------------------------------------------------------- writing script code
class Code:
    """A list of instructions with labels that can be put in front of the next one."""

    def __init__(self, script: scm.Script) -> None:
        self.script, self.ops, self._next = script, [], []

    def add(self, name: str, *args) -> scm.Op:
        made = from_op(name, *args)
        made.labels += self._next
        self._next = []
        self.ops.append(made)
        return made

    def label(self, name: str = "ap") -> scm.Label:
        return self.script.new_label(name)

    def here(self, label: scm.Label) -> scm.Label:
        self._next.append(label)
        return label

    def test(self, conditions: Sequence[tuple], other: scm.Label, any_of: bool = False) -> None:
        """Goes on if all (or any) of the conditions hold, jumps to `other` if not."""
        if not 1 <= len(conditions) <= 8:
            raise ValueError("a test has 1 to 8 conditions")
        self.add("ANDOR", len(conditions) - 1 + (20 if any_of and len(conditions) > 1 else 0))
        for c in conditions:
            self.add(*c)
        self.add("GOTO_IF_FALSE", other)

    def done(self) -> List[scm.Op]:
        if self._next:
            raise ValueError("a label is left over at the end")
        return self.ops


def flag_of(state: State, number: int) -> scm.Arg:
    first = story.SLOT[number].flags[0]
    return state["started"] if first == story.START_FLAG else scm.variable(first)


# ---------------------------------------------------------------- the passed part of a mission
_PROGRESS = {"PLAY_MISSION_PASSED_TUNE", "ADD_SCORE", "CLEAR_WANTED_LEVEL", "REGISTER_MISSION_PASSED", "PLAYER_MADE_PROGRESS",
             "START_NEW_SCRIPT", "SET_THREAT_FOR_PED_TYPE", "SET_GANG_WEAPONS", "INDUSTRIAL_PASSED", "COMMERCIAL_PASSED",
             "SUBURBAN_PASSED"}
_STORY_FLAGS = ({f for s in story.SLOTS for f in s.flags if f > 0}
                | {245, 248, 208, 209, 210, 272, 434, 36, 300})
_ONLY_PROGRESS = {35, 39, 62}   # nothing in these passed parts belongs to the mission itself


def passed_part(mission: List[scm.Op]) -> range:
    """The instructions from the start of the passed routine up to and without its RETURN."""
    at = [i for i, o in enumerate(mission) if o.name == "REGISTER_MISSION_PASSED"]
    if len(at) != 1:
        raise ValueError("a story mission registers exactly one pass")
    first = last = at[0]
    while mission[first - 1].name not in ("RETURN", "TERMINATE_THIS_SCRIPT"):
        first -= 1
    while mission[last].name != "RETURN":
        last += 1
    return range(first, last)


def passed_start(mission: List[scm.Op], main: List[scm.Op]) -> int:
    """For tests, in a patched script: where the passed routine of a story mission begins."""
    where = {id(label): i for i, o in enumerate(main) for label in o.labels}

    def leads_to_register(o: scm.Op) -> bool:
        i = where.get(id(o.args[0].value)) if o.name == "GOSUB" else None
        while i is not None and main[i].name != "RETURN":
            if main[i].name == "REGISTER_MISSION_PASSED":
                return True
            i += 1
        return False
    at, = [i for i, o in enumerate(mission) if leads_to_register(o)]
    while mission[at - 1].name not in ("RETURN", "TERMINATE_THIS_SCRIPT"):
        at -= 1
    return at


def _is_m_pass(o: scm.Op) -> bool:
    return o.name == "PRINT_WITH_NUMBER_BIG" and o.args[0].value == "M_PASS"


def _is_progress(o: scm.Op) -> bool:
    if o.name in _PROGRESS or _is_m_pass(o):
        return True
    if o.name == "SET_VAR_INT" and o.args[0].kind == scm.GLOBAL and o.args[0].value // 4 in _STORY_FLAGS:
        return True
    return _is_contact_blip(o)


def _is_contact_blip(o: scm.Op) -> bool:
    if o.name in ("REMOVE_BLIP", "ADD_SPRITE_BLIP_FOR_CONTACT_POINT", "CHANGE_BLIP_DISPLAY"):
        a = o.args[0] if o.name != "ADD_SPRITE_BLIP_FOR_CONTACT_POINT" else o.args[-1]
        return a.kind == scm.GLOBAL and a.value // 4 in CONTACT_BLIPS | {432, 433}
    return False


def drop(ops: List[scm.Op], doomed: Sequence[scm.Op]) -> None:
    """Takes instructions out; their labels move to the next one that stays."""
    gone, kept, carried = {id(o) for o in doomed}, [], []
    for o in ops:
        if id(o) in gone:
            carried += o.labels
            o.labels = []
        else:
            if carried:
                o.labels = carried + o.labels
                carried = []
            kept.append(o)
    if carried:
        raise ValueError("a label would be left without an instruction")
    ops[:] = kept


# Missions that celebrate somewhere else than in their passed routine: what has to go there.
_EARLY_REWARDS = {19: (1500,), 24: (10000,), 27: (3000,), 31: (10000,)}


def _own_pass_only(number: int, mission: List[scm.Op], after: scm.Label) -> None:
    """Leaves the mission its own tidying up and calls the slot's routine instead of the rest."""
    part = passed_part(mission)
    inside = [mission[i] for i in part]
    ending = mission[part.stop]
    doomed = inside if number in _ONLY_PROGRESS else [o for o in inside if _is_progress(o)]
    early = _EARLY_REWARDS.get(number, ())
    if early:
        outside = [o for i, o in enumerate(mission) if i not in part]
        found = [o for o in outside if o.name == "PLAY_MISSION_PASSED_TUNE" or _is_m_pass(o)
                 or (o.name == "ADD_SCORE" and o.args[1].value in early)]
        if len(found) != 3:
            raise ValueError(f"mission {number}: expected three early reward instructions, found {len(found)}")
        doomed = list(doomed) + found
    call = from_op("GOSUB", after)
    mission.insert(mission.index(ending), call)
    call.labels, ending.labels = ending.labels, []
    drop(mission, doomed)


# ---------------------------------------------------------------- everything together
class StoryPatch:
    """order: slot number -> number of the mission that is played there."""

    def __init__(self, script: scm.Script, order: Dict[int, int], gate_mode: int = story.GATE_OFF, free_slots: int = 1,
                 pay: bool = True, after: str = AFTER_ENDING, wake_up: str = WAKE_HOSPITAL,
                 seed_key: int = 0) -> None:
        if sorted(order) != sorted(story.SLOT) or sorted(order.values()) != sorted(story.SLOT):
            raise ValueError("the order has to hold every story mission once")
        if after not in (AFTER_ENDING, AFTER_MARKER, AFTER_STAY):
            raise ValueError(after)
        if wake_up not in (WAKE_HOSPITAL, WAKE_MARKER, WAKE_NEAREST):
            raise ValueError(wake_up)
        self.script, self.order, self.pay, self.after, self.wake_up = script, dict(order), pay, after, wake_up
        self.gate_mode, self.free_slots, self.seed_key = gate_mode, free_slots, seed_key
        self.state = State(script)
        self.slot_of = {mission: slot for slot, mission in order.items()}
        self.streaming_off = self._streaming()
        # Last Requests repairs the bridge and opens the way off Portland when it is passed
        self._bridge = [o.args for o in script.missions[39] if o.name == "SWAP_NEAREST_BUILDING_MODEL"][:12]
        s = script
        self.begin, self.finish, self.gangs = s.new_label("begin"), s.new_label("finish"), s.new_label("gangs")
        self.passed = {n: s.new_label(f"passed{n}") for n in story.SLOT}
        self.threads = {c.key: s.new_label(f"contact_{c.key}") for c in story.CONTACTS}
        self.extra_start: List[tuple] = []      # instructions other modules want in the start script
        self.extra_threads: List[scm.Label] = []

    # ------------------------------------------------------------ reading the original
    def _streaming(self) -> Dict[int, bool]:
        """Missions whose original marker switches streaming off before they start (they switch it on again)."""
        found: Dict[int, bool] = {}
        for i, o in enumerate(self.script.main):
            if o.name == "LOAD_AND_LAUNCH_MISSION_INTERNAL" and o.args[0].value in story.SLOT:
                j = i
                while self.script.main[j].name != "TERMINATE_THIS_SCRIPT":
                    j -= 1
                found[o.args[0].value] = any(x.name == "SWITCH_STREAMING" for x in self.script.main[j:i])
        if sorted(found) != sorted(story.SLOT):
            raise ValueError("not every story mission has a marker script")
        return found

    # ------------------------------------------------------------ the work
    def apply(self) -> State:
        for number in story.SLOT:
            self._frame(number)
        self._start_script()
        self._vigilante()
        self._information()
        code = Code(self.script)
        self._shared_routines(code)
        for number in story.SLOT:
            self._slot_routine(code, number)
        for contact in story.CONTACTS:
            self._contact_thread(code, contact)
        self.script.main += code.done()
        prune(self.script)
        self._check()
        return self.state

    def _frame(self, number: int) -> None:
        mission, slot = self.script.missions[number], self.slot_of[number]
        s = self.state
        _own_pass_only(number, mission, self.passed[slot])
        drop(mission, [o for o in mission if _is_contact_blip(o)])
        # the island of the hospital that belongs to the mission's own marker
        drop(mission, [o for o in mission if o.name in ("OVERRIDE_HOSPITAL_LEVEL", "OVERRIDE_POLICE_STATION_LEVEL")])
        # new goods in the first Ammu-Nation belong to the slot
        stock = {4 * v for goods, sign, _ in catalogue.IN_STOCK for v in (goods, sign)}
        drop(mission, [o for o in mission if o.name in ("CREATE_PICKUP", "REMOVE_PICKUP") and o.args[-1].value in stock])
        home, there = story.CONTACT[story.SLOT[slot].contact], story.CONTACT[story.SLOT[number].contact]
        moved = home.key != there.key
        first = next(i for i, o in enumerate(mission) if o.name == "GOSUB")
        last = next(i for i, o in enumerate(mission) if o.name == "TERMINATE_THIS_SCRIPT")

        before = Code(self.script)
        before.add("SET_VAR_INT", ON_MISSION, 1)
        before.add("SET_VAR_INT", s["moved"], int(moved and self.after != AFTER_STAY))
        before.add("GOSUB", self.begin)
        if number == 19:
            self._liberty(mission, before)
        elif moved:
            self._go(before, there)
        if number == 29:
            before.add("SET_TIME_OF_DAY", 7, 0)
        before.add("SWITCH_STREAMING", 0 if self.streaming_off[number] else 1)
        closing, usual = self._ending(mission) if number == story.LAST else ([], [])
        # what 8-Ball and Catalina ask for is not taken: the money can be anybody's item now
        drop(mission, [o for o in mission if o.name == "ADD_SCORE" and o.args[1].value in (-100000, -500000)])

        after = Code(self.script)
        if number == 19:
            after.add("SET_VAR_INT", scm.variable(245), 1)
        after.add("GOSUB", self.finish)

        ending = mission[last]
        front, back = before.done(), after.done()
        front[0].labels += usual
        front = closing + front
        back[0].labels, ending.labels = ending.labels + back[0].labels, []
        front[0].labels, mission[first].labels = mission[first].labels + front[0].labels, []
        mission[last:last] = back
        mission[first:first] = front

    @staticmethod
    def _routine(mission: List[scm.Op], label: scm.Label) -> List[scm.Op]:
        start = next((i for i, o in enumerate(mission) if label in o.labels), None)
        if start is None:
            return []
        end = start
        while mission[end].name != "RETURN":
            end += 1
        return mission[start:end]

    def _ending(self, mission: List[scm.Op]) -> Tuple[List[scm.Op], List[scm.Label]]:
        """The closing cutscene and the credits are for the last marker, whatever is played there; The Exchange itself just ends like
        any other mission. They stay in its script: it is started once more, and then plays nothing but the ending.
        Returns what comes in front of the mission, and the label of what comes after that."""
        film = next(i for i, o in enumerate(mission) if o.name == "LOAD_CUTSCENE")
        film = next(i for i, o in enumerate(mission) if i > film and o.name == "LOAD_CUTSCENE")
        first = next(i for i in range(film, 0, -1) if mission[i].name == "MAKE_PLAYER_SAFE_FOR_CUTSCENE")
        last = next(i for i, o in enumerate(mission) if i > film and o.name == "GOSUB")
        roll = self._routine(mission, mission[last].args[0].value)
        kill = next(i for i in range(first, last) if mission[i].name == "SET_CHAR_HEALTH")
        kills = mission[kill - 3:kill + 1]
        if mission[last + 1].name != "GOTO" or not any(o.name == "START_CREDITS" for o in roll) or kills[0].name != "ANDOR":
            raise ValueError("the ending is not where it should be")
        closing, passed = [o for o in mission[first:last + 1] if o not in kills], mission[last + 1]
        for o in closing:       # 0, 0, 0 would show one of the game's pictures instead of black
            if o.name == "SET_FADING_COLOUR" and [x.value for x in o.args] == [0, 0, 0]:
                o.args[2] = scm.number(1)

        # the mission: Catalina is dead and the player has passed it
        on = Code(self.script)
        dead = on.label("ending")
        on.test([("NOT IS_CHAR_DEAD", kills[-1].args[0])], dead)
        on.add("SET_CHAR_HEALTH", kills[-1].args[0], 0)
        quick = on.done()
        quick[0].labels, closing[0].labels = closing[0].labels + quick[0].labels, []
        passed.labels.append(dead)
        mission[first:last + 1] = quick
        drop(mission, [o for o in roll if o.name == "ADD_SCORE"])       # the money for passing it

        # the ending
        show, usual, on_foot, placed = (self.script.new_label("ending") for _ in range(4))
        end = Code(self.script)
        end.here(show)
        end.add("SET_POLICE_IGNORE_PLAYER", PLAYER, 1)
        end.add("LOAD_COLLISION", 3)
        end.test([("IS_PLAYER_IN_ANY_CAR", PLAYER)], on_foot)
        end.add("WARP_PLAYER_FROM_CAR_TO_COORD", PLAYER, *AT_THE_DAM)
        end.add("GOTO", placed)
        end.here(on_foot)
        end.add("SET_PLAYER_COORDINATES", PLAYER, *AT_THE_DAM)
        end.here(placed)
        end.add("LOAD_SCENE", *AT_THE_DAM)
        mission += end.done() + closing + [from_op("RETURN")]
        front = Code(self.script)
        front.test([("IS_INT_VAR_EQUAL_TO_NUMBER", self.state["ending"], PLAYING)], usual)
        front.add("SET_VAR_INT", ON_MISSION, 1)
        front.add("GOSUB", show)
        front.add("SET_VAR_INT", self.state["ending"], 0)
        front.add("SET_VAR_INT", self.state["moved"], 0)
        front.add("UNLOAD_SPECIAL_CHARACTER", 1)
        front.add("SET_POLICE_IGNORE_PLAYER", PLAYER, 0)
        front.add("SET_EVERYONE_IGNORE_PLAYER", PLAYER, 0)
        front.add("SWITCH_RUBBISH", 1)
        front.add("MISSION_HAS_FINISHED")
        front.add("GOSUB", self.finish)
        front.add("TERMINATE_THIS_SCRIPT")
        return front.done(), [usual]

    def _go(self, code: Code, contact: story.Contact, where=None) -> None:
        x, y, z = where or contact.where
        code.add("LOAD_COLLISION", contact.island)
        code.add("SET_PLAYER_COORDINATES", PLAYER, x, y, z)
        code.add("SET_PLAYER_HEADING", PLAYER, contact.heading)
        code.add("LOAD_SCENE", x, y, z)

    def _liberty(self, mission: List[scm.Op], before: Code) -> None:
        """Give Me Liberty: starts at the bridge, or at the safehouse once the first half is done ($8)."""
        begin, half, go_on = story.CONTACT["start"], self.script.new_label("half"), self.script.new_label("liberty")
        before.add("SET_VAR_INT", scm.variable(245), 0)     # the safehouse door is the mission's now
        before.test([("IS_INT_VAR_EQUAL_TO_NUMBER", scm.variable(8), 0)], half)
        self._go(before, begin)
        before.add("GOTO", go_on)
        before.here(half)
        self._go(before, begin, HIDEOUT)
        before.add("SET_PLAYER_HEADING", PLAYER, 90.0)
        before.here(go_on)
        doomed = []
        for o in mission:
            values = [a.value // 4 for a in o.args if a.kind == scm.GLOBAL]
            if o.name in ("OVERRIDE_NEXT_RESTART", "RESTART_CRITICAL_MISSION", "CANCEL_OVERRIDE_RESTART", "SWITCH_CAR_GENERATOR",
                          "SWAP_NEAREST_BUILDING_MODEL"):
                doomed.append(o)
            elif o.name in ("CREATE_OBJECT_NO_OFFSET", "DONT_REMOVE_OBJECT", "DELETE_OBJECT") and set(values) & {1118, 1119}:
                doomed.append(o)
        drop(mission, doomed)

    def _start_script(self) -> None:
        """The intro stays as it is. While the screen is still black at its end, the map is opened and the contacts'
        scripts start. The player stands on the first marker then, so the first mission begins straight away."""
        c, v, intro = Code(self.script), scm.variable, self.script.missions[0]
        clothes = [o for o in intro if o.name == "UNDRESS_CHAR"]
        handover = [o for o in intro if o.name == "START_NEW_SCRIPT"]
        if len(clothes) != 3 or len(handover) != 1:
            raise ValueError("the intro is not what it should be")
        clothes[-1].args[1] = scm.text("PLAYER")     # not the prison clothes: the first mission can be any
        generators = sorted({x.args[-1].value // 4 for x in self.script.main if x.name == "CREATE_CAR_GENERATOR"})

        # the whole map: bridge, tunnel, subway, lift bridge
        c.add("INDUSTRIAL_PASSED")
        c.add("COMMERCIAL_PASSED")
        for repair in self._bridge:
            c.add("SWAP_NEAREST_BUILDING_MODEL", *repair)
        for handle in (34, 35, 51):
            gone = c.label()
            c.test([("DOES_OBJECT_EXIST", v(handle))], gone)
            c.add("DELETE_OBJECT", v(handle))
            c.here(gone)
        for corners in ((619.5625, -911.5, 45.0, 834.25, -954.5, 32.0), (659.5625, 200.0, -20.0, 945.75, 147.5, 5.0),
                        (529.5625, 106.5, -30.0, 581.375, 65.6875, 0.0), (496.6875, 75.5, -30.0, 484.0, 44.1875, 0.0),
                        (-46.75, -648.0, 39.0, -69.0625, -614.0, 50.0)):
            c.add("SWITCH_ROADS_ON", *corners)
        for g in generators:
            c.add("SWITCH_CAR_GENERATOR", v(g), 101)

        # things the original only does in the course of the story
        for index, value in ((245, 1), (248, 1), (9, 3), (431, 1), (428, 1), (434, 1), (6, 1), (274, 1), (275, 1), (421, 1),
                             (208, 1), (209, 1)):   # the last two bring the hospitals and police stations of the other islands
            c.add("SET_VAR_INT", v(index), value)
        c.add("SET_VAR_INT", v(108), 1)     # the original's own scripts for the goods in the first Ammu-Nation: see _slot_routine
        c.add("SET_VAR_INT", v(107), 1)

        # the original adds the hospital and the police station of an island when the player comes there for the first time
        waking = [o for o in self.script.main if o.name in ("ADD_HOSPITAL_RESTART", "ADD_POLICE_RESTART")][2:]
        if [story.island_at(o.args[0].value, o.args[1].value) for o in waking] != [2, 2, 3, 3]:
            raise ValueError("the hospitals are not where they should be")
        for o in waking:
            c.add(o.name, *o.args)
        drop(self.script.main, waking)

        c.add("SET_VAR_INT", self.state["seed"], scm.Arg(scm.INT32, self.seed_key))
        for made in self.extra_start:
            c.add(*made)
        for label in list(self.threads.values()) + self.extra_threads:
            c.add("START_NEW_SCRIPT", label)
        i = intro.index(handover[0])
        made = c.done()
        made[0].labels = handover[0].labels
        intro[i:i + 1] = made

    def _vigilante(self) -> None:
        """The criminals of the police missions get heavier weapons on each island. The original goes by how far the
        story is; with the whole map open it has to go by where the player is."""
        tests = [o for o in self.script.missions[13] if o.name == "IS_INT_VAR_EQUAL_TO_NUMBER"
                 and o.args[0].kind == scm.GLOBAL and o.args[0].value // 4 in (208, 209)]
        if [(o.args[0].value // 4, o.args[1].value) for o in tests] != [(208, 0), (208, 1), (209, 1)]:
            raise ValueError("the police missions are not what they should be")
        for island, o in enumerate(tests, 1):
            new = scm.op("IS_COLLISION_IN_MEMORY", island)
            o.code, o.args = new.code, new.args

    def _information(self) -> None:
        """The signs in front of the hospital and the police station, each with a scene of its own, come after the first mission.
        In the original nobody can be there before; here the scene and the mission that begins again were started at once."""
        main = self.script.main
        for pickup, flag in ((729, 731), (730, 732)):
            at = [i for i, o in enumerate(main) if o.name == "CREATE_PICKUP" and o.args[-1].value // 4 == pickup]
            if len(at) != 1:
                raise ValueError("the hospital's sign is not where it should be")
        loop = max(i for i in range(at[0]) if main[i].name == "WAIT" and main[i].args[0].value == 1000)
        o = next(o for o in main[loop:] if o.name == "IS_PLAYER_PLAYING")
        new = scm.op("IS_INT_VAR_EQUAL_TO_NUMBER", flag_of(self.state, story.FIRST), 1)
        o.code, o.args = new.code, new.args

    def _shared_routines(self, c: Code) -> None:
        s, v = self.state, scm.variable
        spot = (s["return_x"], s["return_y"], s["return_z"])

        # before a mission: where to wake up if it goes wrong, and gangs that leave the player alone
        c.here(self.begin)
        if self.wake_up == WAKE_MARKER:
            c.add("OVERRIDE_NEXT_RESTART", *spot, s["return_heading"])
        elif self.wake_up == WAKE_HOSPITAL:     # every island has one hospital and one police station
            c.add("OVERRIDE_HOSPITAL_LEVEL", s["return_island"])
            c.add("OVERRIDE_POLICE_STATION_LEVEL", s["return_island"])
        for gang in (7, 8, 9, 10, 11, 13):
            c.add("CLEAR_THREAT_FOR_PED_TYPE", gang, 1)
        c.add("RETURN")

        # which gangs are hostile follows from the slots that are passed, like in the original
        c.here(self.gangs)
        c.add("SET_THREAT_FOR_PED_TYPE", 12, 1)
        for gang, slot, calm, angry in ((8, 31, (1, 2, 1), (1, 2, 1)), (7, 44, (0, 2, 2), (0, 2, 4)), (9, 64, (2, 1, 0), (2, 1, 0)),
                                        (11, 66, (4, 1, 2), (4, 1, 2)), (0, 79, (5, 2, 3), (5, 3, 5))):
            other, on = c.label(), c.label()
            c.test([("IS_INT_VAR_EQUAL_TO_NUMBER", flag_of(s, slot), 1)], other)
            if gang:
                c.add("SET_THREAT_FOR_PED_TYPE", gang, 1)
            c.add("SET_GANG_WEAPONS", *angry)
            c.add("GOTO", on)
            c.here(other)
            if gang:
                c.add("CLEAR_THREAT_FOR_PED_TYPE", gang, 1)
            c.add("SET_GANG_WEAPONS", *calm)
            c.here(on)
        c.add("RETURN")

        # after a mission: to the place the slot routine chose, or back to the marker if the mission went wrong
        c.here(self.finish)
        end, on_foot, placed, fading, dark = (c.label("end") for _ in range(5))
        c.add("SET_DEATHARREST_STATE", 0)
        c.add("SET_VAR_INT", ON_MISSION, 1)
        c.add("GOSUB", self.gangs)
        c.test([("IS_PLAYER_PLAYING", PLAYER)], end)
        if self.wake_up == WAKE_MARKER:
            c.add("CANCEL_OVERRIDE_RESTART")
        elif self.wake_up == WAKE_HOSPITAL:     # after a death the game does this itself
            c.add("OVERRIDE_HOSPITAL_LEVEL", 0)
            c.add("OVERRIDE_POLICE_STATION_LEVEL", 0)
        c.add("SWITCH_STREAMING", 1)
        c.test([("NOT IS_INT_VAR_EQUAL_TO_NUMBER", s["ending"], DUE)], end)      # it stays black until the closing cutscene
        c.add("SET_PLAYER_CONTROL", PLAYER, 1)
        # the first marker starts its mission again by itself until it is passed, and brings the player back for that
        c.test([("IS_INT_VAR_EQUAL_TO_NUMBER", flag_of(s, story.FIRST), 1)], end)
        # who died or got busted is at the hospital or the police station (Give Me Liberty waits until then)
        c.test([("NOT HAS_DEATHARREST_BEEN_EXECUTED",), ("IS_INT_VAR_EQUAL_TO_NUMBER", s["moved"], 1)], end)
        c.add("WAIT", 4000)
        c.test([("IS_PLAYER_PLAYING", PLAYER)], end)
        # not MAKE_PLAYER_SAFE_FOR_CUTSCENE: without a film after it, the game would wait for the film's end for ever
        # (no hospital after a death, no parked cars)
        c.add("SET_PLAYER_CONTROL", PLAYER, 0)
        c.add("SET_POLICE_IGNORE_PLAYER", PLAYER, 1)
        c.add("SET_EVERYONE_IGNORE_PLAYER", PLAYER, 1)
        c.add("SET_FADING_COLOUR", 0, 0, 1)
        c.add("DO_FADE", 1000, 0)
        c.here(fading)
        c.test([("GET_FADING_STATUS",)], dark)
        c.add("WAIT", 0)
        c.add("GOTO", fading)
        c.here(dark)
        c.add("WAIT", 500)      # until the sign that something is loaded can be seen
        c.test([("IS_PLAYER_PLAYING", PLAYER)], end)
        c.add("LOAD_COLLISION", s["return_island"])
        c.test([("IS_PLAYER_IN_ANY_CAR", PLAYER)], on_foot)
        c.add("WARP_PLAYER_FROM_CAR_TO_COORD", PLAYER, *spot)
        c.add("GOTO", placed)
        c.here(on_foot)
        c.add("SET_PLAYER_COORDINATES", PLAYER, *spot)
        c.here(placed)
        c.add("SET_PLAYER_HEADING", PLAYER, s["return_heading"])
        c.add("LOAD_SCENE", *spot)
        c.add("RESTORE_CAMERA_JUMPCUT")
        c.add("SET_CAMERA_BEHIND_PLAYER")
        c.add("SET_POLICE_IGNORE_PLAYER", PLAYER, 0)
        c.add("SET_EVERYONE_IGNORE_PLAYER", PLAYER, 0)
        c.add("SET_PLAYER_CONTROL", PLAYER, 1)
        c.add("DO_FADE", 1000, 1)
        c.here(end)
        c.add("SET_VAR_INT", ON_MISSION, 0)
        c.add("RETURN")

    def _slot_routine(self, c: Code, number: int) -> None:
        slot = story.SLOT[number]
        c.here(self.passed[number])
        c.add("SET_VAR_INT", flag_of(self.state, number), 1)
        for extra in slot.flags[1:]:
            c.add("SET_VAR_INT", scm.variable(extra), 1)
        if number == story.LAST:        # nothing is said: the picture gets black, and the closing cutscene begins
            c.add("SET_VAR_INT", self.state["ending"], DUE)
            c.add("SET_PLAYER_CONTROL", PLAYER, 0)
            c.add("SET_FADING_COLOUR", 0, 0, 1)
            c.add("DO_FADE", 1500, 0)
        else:
            c.add("PLAY_MISSION_PASSED_TUNE", 1)
            if self.pay and slot.money:
                c.add("PRINT_WITH_NUMBER_BIG", "M_PASS", slot.money, 5000, 1)
            else:
                c.add("PRINT_BIG", "AP_PASS", 5000, 1)
        if self.pay and slot.money:
            c.add("ADD_SCORE", PLAYER, slot.money)
        c.add("CLEAR_WANTED_LEVEL", PLAYER)
        c.add("REGISTER_MISSION_PASSED", slot.record)
        c.add("PLAYER_MADE_PROGRESS", 1)
        for goods, sign, slot in catalogue.IN_STOCK:    # the first Ammu-Nation has something new
            if slot == number:
                model, x, y, z = next(row[1:5] for row in catalogue.SHOP_PICKUPS if row[0] == goods)
                c.add("REMOVE_PICKUP", scm.variable(sign))
                c.add("CREATE_PICKUP", model, 1, x, y, z, scm.variable(goods))
        if number == story.LAST:
            c.add("SET_VAR_INT", self.state["goal"], 1)
            c.add("SET_VAR_INT", self.state["moved"], 0)
        elif self.after == AFTER_ENDING and self.order[number] != number:
            # the player comes out where the original mission of this marker would have ended
            x, y, z, heading = story.ENDINGS[number]
            for field, value in (("return_x", x), ("return_y", y), ("return_z", z), ("return_heading", heading)):
                c.add("SET_VAR_FLOAT", self.state[field], value)
            c.add("SET_VAR_INT", self.state["return_island"], story.island_at(x, y))
            c.add("SET_VAR_INT", self.state["moved"], 1)
        c.add("RETURN")

    def _blip(self, contact: story.Contact) -> scm.Arg:
        return scm.variable(contact.blip_variable) if contact.blip_variable else self.state[f"blip_{contact.key}"]

    def _contact_thread(self, c: Code, contact: story.Contact) -> None:
        """Local variables: 0@ the marker is shown, 1@ the player has been away from it, 2@ the "locked" text was shown."""
        s, shown, away, told = self.state, scm.local(0), scm.local(1), scm.local(2)
        top, busy, closed, locked, launched = (c.label(contact.key) for _ in range(5))
        blip = self._blip(contact)
        phone = scm.variable(contact.phone) if contact.phone else None
        stand = "LOCATE_STOPPED_PLAYER_ON_FOOT_3D" if contact.phone else "LOCATE_PLAYER_ON_FOOT_3D"
        at_marker = [(stand, PLAYER, *contact.where, *contact.reach, 0)]
        if contact.area:
            at_marker.append(("IS_PLAYER_IN_ANGLED_AREA_ON_FOOT_3D", PLAYER, *contact.area, 0))

        again, once_more = c.label("again"), c.label("once_more")

        c.here(self.threads[contact.key])
        c.add("SCRIPT_NAME", "AP" + contact.key[:5].upper())
        c.add("SET_LVAR_INT", shown, 0)
        c.add("SET_LVAR_INT", away, int(contact.key == "start"))    # the intro ends on this marker: start at once
        c.add("SET_LVAR_INT", told, 0)
        c.here(top)
        c.add("WAIT", 200)
        if contact.key == story.SLOT[story.FIRST].contact:      # it was begun and went wrong, perhaps because the player died
            fine = c.label(contact.key)
            c.test([("IS_INT_LVAR_EQUAL_TO_NUMBER", told, TRIED), ("IS_INT_VAR_EQUAL_TO_NUMBER", ON_MISSION, 0),
                    ("IS_INT_VAR_EQUAL_TO_NUMBER", flag_of(s, story.FIRST), 0)], fine)
            c.add("GOTO", again)
            c.here(fine)
        c.test([("IS_PLAYER_PLAYING", PLAYER), ("IS_INT_VAR_EQUAL_TO_NUMBER", ON_MISSION, 0)], busy)

        if contact.key == story.SLOT[story.LAST].contact:       # the last marker is passed: the closing cutscene and the credits
            other, fading, dark = (c.label("ending") for _ in range(3))
            c.test([("IS_INT_VAR_EQUAL_TO_NUMBER", s["ending"], DUE)], other)
            c.add("SET_VAR_INT", s["ending"], PLAYING)
            c.add("MAKE_PLAYER_SAFE_FOR_CUTSCENE", PLAYER)
            c.add("SET_FADING_COLOUR", 0, 0, 1)
            c.add("DO_FADE", 1500, 0)
            c.here(fading)
            c.test([("GET_FADING_STATUS",)], dark)
            c.add("WAIT", 0)
            c.add("GOTO", fading)
            c.here(dark)
            c.add("WAIT", 500)
            c.add("LOAD_AND_LAUNCH_MISSION_INTERNAL", story.LAST)
            c.add("GOTO", top)
            c.here(other)

        slots = story.contact_slots(contact.key)
        for i, slot in enumerate(slots):
            following = c.label(contact.key)
            c.test([("IS_INT_VAR_EQUAL_TO_NUMBER", flag_of(s, slot.number), 0)], following)
            for need in slot.needs:
                if i and need == slots[i - 1].number:
                    continue    # it stands right before this one, so it is passed already
                c.test([("IS_INT_VAR_EQUAL_TO_NUMBER", flag_of(s, need), 1)], closed)
            kind, count = story.gate_need(self.gate_mode, slot.number, self.free_slots)
            if kind:
                c.test([("IS_INT_VAR_GREATER_OR_EQUAL_TO_NUMBER", s[f"gate_{kind}"], count)], locked)

            # the marker is open
            stay, launch, fading, dark, present = (c.label(contact.key) for _ in range(5))
            c.test([("IS_INT_LVAR_EQUAL_TO_NUMBER", shown, 0)], present)
            c.add("ADD_SPRITE_BLIP_FOR_CONTACT_POINT", *contact.blip, contact.sprite, blip)
            c.add("SET_LVAR_INT", shown, 1)
            if phone:
                c.add("TURN_PHONE_ON", phone)
            c.here(present)
            c.test(at_marker, launched, any_of=True)
            c.test([("IS_INT_LVAR_EQUAL_TO_NUMBER", away, 1), ("CAN_PLAYER_START_MISSION", PLAYER)], top)
            if slot.number == story.FIRST:
                c.here(once_more)
            for field, value in zip(("return_x", "return_y", "return_z", "return_heading"), (*contact.where, contact.heading)):
                c.add("SET_VAR_FLOAT", s[field], value)
            c.add("SET_VAR_INT", s["return_island"], contact.island)
            c.add("SET_VAR_INT", s["slot"], slot.number)
            if self.order[slot.number] in NO_FIRST_FILM:
                c.add("SET_PLAYER_CONTROL", PLAYER, 0)
            else:
                c.add("MAKE_PLAYER_SAFE_FOR_CUTSCENE", PLAYER)
            c.add("SET_FADING_COLOUR", 0, 0, 1)
            c.add("DO_FADE", 1500, 0)
            c.add("PRINT_BIG", slot.title, 15000, 2)
            c.here(fading)
            c.test([("GET_FADING_STATUS",)], dark)
            c.add("WAIT", 0)
            c.add("GOTO", fading)
            c.here(dark)
            c.add("WAIT", 500)      # until the sign that something is loaded can be seen
            c.add("SET_LVAR_INT", away, 0)
            if slot.number == story.FIRST:
                c.add("SET_LVAR_INT", told, TRIED)
            c.add("LOAD_AND_LAUNCH_MISSION_INTERNAL", self.order[slot.number])
            c.add("GOTO", top)
            c.here(following)

        # every slot of this contact is done
        c.add("GOSUB", self._hide(c, contact, blip, phone))
        if contact.key == story.SLOT[story.LAST].contact:       # it still has to start the ending
            c.add("GOTO", top)
        else:
            c.add("TERMINATE_THIS_SCRIPT")

        if contact.key == story.SLOT[story.FIRST].contact:
            self._once_more(c, contact, again, once_more, busy)

        c.here(launched)    # not at the marker
        c.add("SET_LVAR_INT", away, 1)
        c.add("SET_LVAR_INT", told, 0)
        c.add("GOTO", top)

        c.here(busy)
        if phone:
            quiet = c.label()
            c.test([("IS_INT_LVAR_EQUAL_TO_NUMBER", shown, 1)], quiet)
            c.add("GOSUB", self._hide_label)
            c.here(quiet)
        c.add("SET_LVAR_INT", away, 0)
        c.add("GOTO", top)

        c.here(closed)
        c.add("GOSUB", self._hide_label)
        c.add("GOTO", top)

        c.here(locked)
        c.add("GOSUB", self._hide_label)
        c.test(at_marker, launched, any_of=True)
        c.test([("IS_INT_LVAR_EQUAL_TO_NUMBER", told, 0)], top)
        c.add("PRINT_HELP", "AP_LOCK")
        c.add("SET_LVAR_INT", told, 1)
        c.add("GOTO", top)

        c.here(self._hide_label)
        ready = c.label()
        c.test([("IS_INT_LVAR_EQUAL_TO_NUMBER", shown, 1)], ready)
        c.add("REMOVE_BLIP", blip)
        c.add("SET_LVAR_INT", shown, 0)
        if phone:
            c.add("TURN_PHONE_OFF", phone)
        c.here(ready)
        c.add("RETURN")

    def _once_more(self, c: Code, contact, again: scm.Label, once_more: scm.Label, busy: scm.Label) -> None:
        """The first mission went wrong: it begins again by itself, until it is passed. As in Vice City Stories the picture
        gets black, stays so until somebody who died is back, and the mission begins behind it."""
        dead, dark, fading, gone, back, on_foot, placed, tries = (c.label("again") for _ in range(8))
        timer = scm.local(16)   # the game itself counts it up, in milliseconds
        c.here(again)
        c.add("CLEAR_HELP")
        c.test([("IS_PLAYER_PLAYING", PLAYER)], dead)
        c.add("WAIT", 3000)     # so long can be read what went wrong
        c.test([("IS_INT_VAR_EQUAL_TO_NUMBER", ON_MISSION, 0)], busy)
        c.test([("IS_PLAYER_PLAYING", PLAYER)], dead)
        c.add("SET_PLAYER_CONTROL", PLAYER, 0)
        c.add("GOTO", dark)
        c.here(dead)
        c.add("WAIT", 1000)
        c.here(dark)
        c.add("SET_FADING_COLOUR", 0, 0, 1)
        c.add("DO_FADE", 1000, 0)
        c.here(fading)
        c.add("WAIT", 0)
        c.test([("NOT GET_FADING_STATUS",)], fading)
        c.here(gone)            # the game brings the player back meanwhile, and wants to show the hospital
        c.add("SET_FADING_COLOUR", 0, 0, 1)
        c.test([("NOT IS_PLAYER_PLAYING", PLAYER)], back)
        c.add("WAIT", 0)
        c.add("GOTO", gone)
        c.here(back)
        c.add("DO_FADE", 0, 0)
        c.add("SET_VAR_INT", ON_MISSION, 1)     # nobody else may begin something now
        c.add("SET_PLAYER_CONTROL", PLAYER, 0)
        c.add("WAIT", 500)      # until the sign that something is loaded can be seen
        c.add("LOAD_COLLISION", contact.island)
        c.test([("IS_PLAYER_IN_ANY_CAR", PLAYER)], on_foot)
        c.add("WARP_PLAYER_FROM_CAR_TO_COORD", PLAYER, *contact.where)
        c.add("GOTO", placed)
        c.here(on_foot)
        c.add("SET_PLAYER_COORDINATES", PLAYER, *contact.where)
        c.here(placed)
        c.add("SET_PLAYER_HEADING", PLAYER, contact.heading)
        c.add("CLEAR_WANTED_LEVEL", PLAYER)
        c.add("SET_PLAYER_HEALTH", PLAYER, 100)
        c.add("LOAD_SCENE", *contact.where)
        c.add("RESTORE_CAMERA_JUMPCUT")
        c.add("SET_CAMERA_BEHIND_PLAYER")
        c.add("SET_PLAYER_CONTROL", PLAYER, 1)
        c.add("SET_VAR_INT", ON_MISSION, 0)
        c.add("SET_LVAR_INT", timer, 0)
        c.here(tries)           # the player has to stand on the ground; not longer than two seconds
        c.add("WAIT", 100)
        c.test([("IS_PLAYER_PLAYING", PLAYER)], busy)
        c.test([("NOT CAN_PLAYER_START_MISSION", PLAYER), ("NOT IS_INT_LVAR_GREATER_THAN_NUMBER", timer, 2000)], once_more)
        c.add("GOTO", tries)

    def _hide(self, c: Code, contact, blip, phone) -> scm.Label:
        self._hide_label = c.label(f"hide_{contact.key}")
        return self._hide_label

    def _check(self) -> None:
        """No old way into a story mission may be left, and every mission has to be started exactly once."""
        started: List[int] = []
        for part in [self.script.main] + self.script.missions:
            started += [o.args[0].value for o in part if o.name == "LOAD_AND_LAUNCH_MISSION_INTERNAL" and o.args[0].value in story.SLOT]
        if sorted(started) != sorted([*story.SLOT, story.LAST]):       # the last one also has the ending
            raise ValueError("some story missions can be started twice or never")


# ---------------------------------------------------------------- taking out what is no longer used
_ENDS = {"GOTO", "RETURN", "TERMINATE_THIS_SCRIPT", "TERMINATE_ALL_SCRIPTS_WITH_THIS_NAME"}


def prune(script: scm.Script) -> int:
    """Removes the parts of the main script nothing leads to any more. Returns how many instructions went."""
    main = script.main
    at = {id(label): i for i, o in enumerate(main) for label in o.labels}
    todo, seen = [0], set()
    for mission in script.missions:
        for o in mission:
            todo += [at[id(a.value)] for a in o.args if isinstance(a.value, scm.Label) and id(a.value) in at]
    while todo:
        i = todo.pop()
        while i < len(main) and i not in seen:
            seen.add(i)
            o = main[i]
            todo += [at[id(a.value)] for a in o.args if isinstance(a.value, scm.Label) and id(a.value) in at]
            if o.name in _ENDS and o.name != "TERMINATE_ALL_SCRIPTS_WITH_THIS_NAME":
                break
            i += 1
    before = len(main)
    script.main = [o for i, o in enumerate(main) if i in seen]
    return before - len(script.main)
