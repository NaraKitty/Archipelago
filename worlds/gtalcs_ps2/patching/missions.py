"""Rebuilds the story part of MAIN.SCM: random missions behind the normal markers, gates, an open map.

How it works
  * The intro film stays. When it ends the whole map is opened and the first marker's mission starts.
  * Every contact gets one new script. It looks up the contact's next slot, checks what the slot needs and
    starts the mission the shuffle put there. The telephone calls that led from one to the next are gone.
  * Every story mission gets a frame around it: "go to where this mission normally begins" before it and
    "come back to the marker" after it. The frame also puts the world back in order, so that the missions can be
    played in any order: the game has one routine for that (WORLD), which works everything out from the contacts' counters.
  * What a mission does when it is passed is split. Its own tidying up stays with it. The progress (counters, money)
    belongs to the slot and is moved to `_slot_routine`.

A saved game of this title holds nothing but the saved variables; after loading, the main script runs again from its start.
So everything here is started on both ways, and whatever has to last lies in saved variables.
"""
from typing import Dict, List, NamedTuple, Sequence, Tuple

if __package__:
    from .. import catalogue, story
    from . import scm
else:
    import catalogue
    import story
    import scm

from_op = scm.op
PLAYER, CHAR, ON_MISSION, LOADED = scm.variable(536), scm.variable(540), scm.variable(560), scm.variable(6)
DOOR_NOTE = -189                    # what "Making Toni" begins with: a note on a door
HIDDEN = scm.variable(2299)         # the original hides all its markers while this is 1
CONTACT_BLIPS = {c.blip_variable for c in story.CONTACTS}
FRAME = 60          # a routine called from the frame of a mission puts its own variables behind this one
MOST_LOCALS = 96    # a script can name this many variables of its own
LOCALS = 6          # a contact's script has this many
TRIED = 2           # there: the first mission was begun, and not passed yet

# The original's own notes about a contact: the first of its marks "passed", how many there are, and the counter
ORIGINAL: Dict[str, Tuple[int, int, int]] = {
    "vincenzo": (2304, 7, 241), "jd": (2321, 8, 247), "salvatore": (2312, 8, 244), "ma": (2330, 5, 250), "maria": (2336, 5, 253),
    "salvatore2": (2349, 6, 296), "leon": (2356, 5, 299), "donald": (2361, 7, 302), "ned": (2369, 4, 305),
    "salvatore3": (2376, 5, 446), "donald2": (2382, 6, 449), "toshiko": (2390, 4, 452)}

# Routines of the main script by the places they have in the original
ENTER, WORLD, SHOPS, DISTRICT, BRIDGE = "main_7cad", "main_14679", "main_13605", "main_d83f", "main_d2df"
BLACK, SHOW, ROLL = "main_7b4e", "main_7c2a", "main_17a37"     # fades out; gives picture and control back; the closing cutscenes and the credits
LIGHT = ("main_7b2c", "main_7b6d", SHOW)                        # what fades in
CHANGE, DRESS = "main_1224a", "main_73f4"      # puts other clothes on the player, and tells the films about them
MARKER_FILES = ("main_23012", "main_2678f", "main_23e3d", "main_276be", "main_2567f", "main_28454", "main_28e73")

# ---------------------------------------------------------------- the new variables
STATE_FIELDS = (
    # all up to `ending` are read or written by the add-on (struct own, runtime/addon.c): keep their order
    ["items", "seed", "goal", "slot", "alive", "dead", "order", "order_value", "order_extra", "order_model", "riot", "layout", "wide", "ride_model", "ride_parked", "shop_gun", "held_health", "held_armour", *(f"held_gun_{i}" for i in range(48)), "ending",
     "return_x", "return_y", "return_z", "return_heading", "wake_x", "wake_y", "wake_z", "wake_heading",
     "cell_x", "cell_y", "cell_z", "cell_heading", "waking", "moved", "message", "weather_until", "fresh", "suit", "dress"]
    + ["gate_story"] + [f"upgrade_{i}" for i in range(len(catalogue.UPGRADES))] + [f"gate_{c.key}" for c in story.CONTACTS]
    + [f"ride_{n}" for n in ("car", "old", "x", "y", "z", "turn", "health", "count")]       # patching/rides.py
    + [f"passed_{s.number}" for s in story.SLOTS]
    + list(catalogue.OWN_COUNTERS))
# Where the player is after a mission that was passed
AFTER_ENDING, AFTER_MARKER, AFTER_STAY = "original_ending", "marker", "stay"
WAKE_HOSPITAL, WAKE_MARKER, WAKE_NEAREST = "hospital", "marker", "nearest"
DUE, NOW, PLAYING = 1, 2, 3     # the state "ending": the last marker is passed, its mission is over too, the ending plays
GRANTS = 48         # things an item switches on (safe house weapons and the like)
CHECK_WORDS = 24    # bits for things the add-on sees itself (picked up pickups)

# What a mission destroys or changes has to be whole when it begins: (number of the district, state)
WHOLE: Dict[int, Tuple[int, int]] = {60: (5, 0), 66: (4, 0), 68: (6, 0)}
DATE = 116          # its film waits for the player in evening dress
DEBT = 111          # Donald asks for money and gives the mission up without it


class State:
    """Where our variables are. The add-on and the client use the same numbers."""

    def __init__(self, script: scm.Script) -> None:
        self.base = script.add_variables(len(STATE_FIELDS) + GRANTS + CHECK_WORDS + 1, saved=True)
        self.index: Dict[str, int] = {name: self.base + i for i, name in enumerate(STATE_FIELDS)}
        self.grants = self.base + len(STATE_FIELDS)
        self.checks = self.grants + GRANTS
        self.index["packages"] = self.checks + CHECK_WORDS      # how many hidden packages have come; the add-on counts them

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

    def call(self, label: scm.Label, *values, frame: int = 0) -> scm.Op:
        """Calls a routine that has variables of its own."""
        return self.add("CALL", scm.Arg(scm.COUNTS, (len(values), 0, frame)), label, *values)

    def label(self, name: str = "ap") -> scm.Label:
        return self.script.new_label(name)

    def here(self, label: scm.Label) -> scm.Label:
        self._next.append(label)
        return label

    def test(self, conditions: Sequence[tuple], other: scm.Label, any_of: bool = False) -> None:
        """Goes on if all (or any) of the conditions hold, jumps to `other` if not."""
        if not 1 <= len(conditions) <= 8:
            raise ValueError("a test has 1 to 8 conditions")
        if len(conditions) > 1:
            self.add("ANDOR", len(conditions) + (20 if any_of else 0))
        for c in conditions:
            self.add(*c)
        self.add("GOTO_IF_FALSE", other)

    def done(self) -> List[scm.Op]:
        if self._next:
            raise ValueError("a label is left over at the end")
        return self.ops


def is_(variable: scm.Arg, value: int) -> tuple:
    return "IS_INT_VAR_EQUAL_TO_NUMBER", variable, value


def at_least(variable: scm.Arg, value: int) -> tuple:
    return "IS_INT_VAR_GREATER_OR_EQUAL_TO_NUMBER", variable, value


# ---------------------------------------------------------------- finding and moving instructions
def beginning(mission: List[scm.Op]) -> int:
    """Where a mission began in the original file. Instructions that were added to it have no place there."""
    return next(o.at for o in mission if o.at >= 0)


def span(part: List[scm.Op], first: int, end: int, base: int = 0) -> List[scm.Op]:
    """The instructions from one place of the original up to another one."""
    places = {o.at - base for o in part if o.at >= 0}
    if first not in places or end not in places:
        raise ValueError(f"no instruction begins at {first:#x} or {end:#x}")
    return [o for o in part if o.at >= 0 and first <= o.at - base < end]


def copy(ops: Sequence[scm.Op]) -> List[scm.Op]:
    return [scm.Op(o.code, list(o.args), ended=o.ended) for o in ops]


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


def put_before(ops: List[scm.Op], where: scm.Op, made: List[scm.Op], take_labels: bool = True) -> None:
    """Puts new instructions in front of one. With `take_labels` whoever jumped there comes to the new ones first."""
    i = next(i for i, o in enumerate(ops) if o is where)
    if take_labels:
        made[0].labels, where.labels = where.labels + made[0].labels, []
    ops[i:i] = made


def replace(ops: List[scm.Op], old: List[scm.Op], made: List[scm.Op]) -> None:
    """Puts new instructions in the place of old ones that stand together."""
    put_before(ops, old[0], made)
    drop(ops, old)


def leads_to(o: scm.Op, *names: str) -> bool:
    return any(isinstance(a.value, scm.Label) and a.value.name in names for a in o.args)


def _global(o: scm.Op, i: int = 0) -> int:
    return o.args[i].value if -len(o.args) <= i < len(o.args) and o.args[i].kind == scm.GLOBAL else -1


def _is_m_pass(o: scm.Op) -> bool:
    return o.name in ("PRINT_WITH_NUMBER_BIG", "PRINT_BIG") and o.args[0].value in ("M_PASS", "M_PASSN")


def _is_contact_blip(o: scm.Op) -> bool:
    return (o.name.startswith(("ADD_SPRITE_BLIP", "ADD_SHORT_RANGE")) and _global(o, -1) in CONTACT_BLIPS
            or o.name in ("REMOVE_BLIP", "CHANGE_BLIP_DISPLAY") and _global(o) in CONTACT_BLIPS)


class Passed(NamedTuple):
    """The instructions of a mission that hand out what it is worth."""
    register: scm.Op
    others: List[scm.Op]


def passed_ops(number: int, mission: List[scm.Op]) -> Passed:
    """Every story mission has one of each: the text, the money, the tune, the progress, the contact's counter and the entry
    in the statistics. They stand close together, in many different orders."""
    register, = [o for o in mission if o.name == "REGISTER_MISSION_PASSED"]
    at = mission.index(register)
    routine, contact = story.CONTACT[story.SLOT[number].contact].routine
    calls = [o for o in mission if o.name == "CALL" and leads_to(o, "main_274d8", "main_28377", "main_28dc8")]
    place = [s.number for s in story.contact_slots(story.SLOT[number].contact)].index(number) + 1
    if len(calls) != 1 or not leads_to(calls[0], routine) or [a.value for a in calls[0].args[2:]] != [contact, place]:
        raise ValueError(f"mission {number} counts for somebody else")
    others = calls + [o for o in mission if o.name == "PLAYER_MADE_PROGRESS"]
    near = mission[max(0, at - 12):at + 7]
    text = [o for o in near if _is_m_pass(o)]
    tune = [o for o in near if o.name == "PLAY_MISSION_PASSED_TUNE"]
    if number == DEBT:                      # it has neither: Donald only takes the player's money
        if text or tune:
            raise ValueError("there is a reward after all")
    elif len(text) != 1 or len(tune) != 1:
        raise ValueError(f"mission {number} celebrates in another way than expected")
    others += text + tune
    if text and text[0].name == "PRINT_WITH_NUMBER_BIG":
        after = near[near.index(text[0]):]
        paid = next(o for o in after if o.name == "ADD_SCORE")
        if repr(paid.args[1]) != repr(text[0].args[1]):
            raise ValueError(f"mission {number} pays something else than it says")
        others.append(paid)
    if len(others) != 5 + (text != [] and text[0].name == "PRINT_WITH_NUMBER_BIG") - 1 - 2 * (number == DEBT):
        raise ValueError(f"mission {number} hands out something unknown: {others}")
    if any(abs(mission.index(o) - at) > 12 for o in others):
        raise ValueError(f"mission {number}: the parts of the reward are not together")
    return Passed(register, others)


# ---------------------------------------------------------------- everything together
class StoryPatch:
    """order: slot number -> number of the mission that is played there."""

    def __init__(self, script: scm.Script, order: Dict[int, int], gate_mode: int = story.GATE_OFF, free_slots: int = 1,
                 pay: bool = True, after: str = AFTER_ENDING, wake_up: str = WAKE_HOSPITAL, seed_key: int = 0) -> None:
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
        self.bases = {n: beginning(m) for n, m in enumerate(script.missions)}
        self.routine = {label.name: label for o in script.main for label in o.labels}
        s = script
        self.begin, self.finish, self.outside, self.refresh = (s.new_label(n) for n in ("begin", "finish", "outside", "refresh"))
        self.clean = s.new_label("clean")
        self.fade_dark, self.wait_dark, self.level = (s.new_label(n) for n in ("fade_dark", "wait_dark", "level"))
        self.wakes = {place: s.new_label("wake") for place in story.HOSPITALS + story.POLICE}
        self.passed = {n: s.new_label(f"passed{n}") for n in story.SLOT}
        self.threads = {c.key: s.new_label(f"contact_{c.key}") for c in story.CONTACTS}
        self.extra_new: List[tuple] = []        # instructions other modules want when a new game starts,
        self.extra_start: List[tuple] = []      # and whenever the script starts
        self.extra_threads: List[scm.Label] = []
        self._late: List[scm.Op] = []
        self._late_key: tuple = ()

    # ------------------------------------------------------------ the work
    def apply(self) -> State:
        for number in story.SLOT:
            self._split(number)
        for number in story.SLOT:
            self._frame(number)
        self._open_world()
        self._start_script()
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

    # ------------------------------------------------------------ the missions
    def _split(self, number: int) -> None:
        """Leaves the mission its own tidying up. The rest is what the marker is worth."""
        mission = self.script.missions[number]
        found = passed_ops(number, mission)
        call = from_op("GOSUB", self.passed[self.slot_of[number]])
        put_before(mission, found.register, [call])
        doomed = [found.register, *found.others]
        if number == story.FIRST:       # the original plays its first mission until it is passed; here it is one like the others
            again = [o for o in mission if o.name == "RESTART_CRITICAL_MISSION" or o.name == "SET_VAR_INT" and _global(o) == 5]
            if len(again) != 2:
                raise ValueError("the first mission does not repeat itself as expected")
            doomed += again
        if number == story.LAST:        # the closing cutscenes and the credits belong to the last marker: see _ending
            start = next(i for i, o in enumerate(mission) if leads_to(o, "main_17a37"))
            first = next(i for i in range(start, 0, -1) if mission[i].name == "IS_INT_VAR_EQUAL_TO_NUMBER" and _global(mission[i]) == 3934)
            film = mission[first:start]
            if [o.name for o in film] != ["IS_INT_VAR_EQUAL_TO_NUMBER", "GOTO_IF_FALSE", "IS_PLAYER_PLAYING", "GOTO_IF_FALSE",
                                          "SET_PLAYER_CONTROL", "WAIT"]:
                raise ValueError("the credits do not begin as expected")
            doomed += film[2:] + [mission[start]]
            if self.slot_of[number] != number:
                self._come_down(mission)
        drop(mission, doomed)

    def _come_down(self, mission: List[scm.Op]) -> None:
        """The Sicilian Gambit fades to black at its end, because the closing cutscenes follow. On another marker it just ends: the
        player is put in front of the lighthouse, as when the mission goes wrong up there, and the picture comes back."""
        at = [i for i, o in enumerate(mission) if o.name == "SET_VAR_INT" and _global(o) == 3934 and o.args[1].value == 1]
        if len(at) != 2 or any(mission[i + 1].name != "WAIT" or not leads_to(mission[i + 2], "main_7b0b") for i in at):
            raise ValueError("The Sicilian Gambit ends in another way than expected")
        frame = mission[at[0] + 2].args[0].value[2]
        down, on_foot, placed, show = (self.script.new_label("down") for _ in range(4))
        c = Code(self.script)
        c.here(down)
        c.test([is_(scm.variable(4178), 1), ("IS_PLAYER_PLAYING", PLAYER), ("NOT IS_CHAR_IN_WATER", scm.variable(540))], show)
        c.call(self.routine[BLACK], 500, frame=frame)
        x, y, z, heading = story.ENDINGS[story.LAST]
        c.test([("IS_PLAYER_IN_ANY_CAR", PLAYER)], on_foot)
        c.add("WARP_PLAYER_FROM_CAR_TO_COORD", PLAYER, x, y, z)
        c.add("GOTO", placed)
        c.here(on_foot)
        c.add("SET_PLAYER_COORDINATES", PLAYER, x, y, z)
        c.here(placed)
        c.add("SET_PLAYER_HEADING", PLAYER, heading)
        c.here(show)
        c.call(self.routine[SHOW], 1000, frame=frame)
        c.add("RETURN")
        for i in at:
            made = from_op("GOSUB", down)
            made.labels, mission[i + 2].labels = mission[i + 2].labels, []
            mission[i + 2] = made
        mission += c.done()

    def _stay_dark(self, mission: List[scm.Op]) -> None:
        """Some missions bring the picture back behind their pass. On the last marker it stays black for the closing cutscenes."""
        light = [o for o in mission if o.name == "DO_FADE" and o.args[1].value == 1 or any(leads_to(o, name) for name in LIGHT)]
        for o in light:
            dark = self.script.new_label("dark")
            c = Code(self.script)
            c.test([is_(self.state["ending"], 0)], dark)
            put_before(mission, o, c.done())
            mission[mission.index(o) + 1].labels.append(dark)

    def _ending(self, mission: List[scm.Op]) -> None:
        """The closing cutscenes and the credits are for the last marker, whatever is played there. The original's last mission is
        started once more for them, because it knows the texts, and then plays nothing else."""
        usual, on_foot, placed = (self.script.new_label("ending") for _ in range(3))
        given = next(o for o in mission if o.name == "REGISTER_MISSION_GIVEN")
        s, there = self.state, story.CREDITS
        c = Code(self.script)
        c.test([is_(s["ending"], PLAYING)], usual)
        c.add("SET_VAR_INT", ON_MISSION, 1)
        c.add("GOSUB", self.outside)
        c.test([("IS_PLAYER_IN_ANY_CAR", PLAYER)], on_foot)
        c.add("WARP_PLAYER_FROM_CAR_TO_COORD", PLAYER, *there[:3])
        c.add("GOTO", placed)
        c.here(on_foot)
        c.add("SET_PLAYER_COORDINATES", PLAYER, *there[:3])
        c.here(placed)
        c.add("SET_PLAYER_HEADING", PLAYER, there[3])
        c.add("LOAD_SCENE", *there[:3])
        c.add("GOSUB", self.routine[ROLL])
        c.add("SET_VAR_INT", s["ending"], 0)
        c.add("SET_VAR_INT", s["moved"], 0)
        c.add("SET_PLAYER_VISIBLE", PLAYER, 1)
        c.add("SET_CAR_DENSITY_MULTIPLIER", 1.0)
        c.add("MISSION_HAS_FINISHED")
        c.add("GOSUB", self.finish)
        c.add("TERMINATE_THIS_SCRIPT")
        given.labels.append(usual)
        i = mission.index(given)
        mission[i:i] = c.done()

    def _frame(self, number: int) -> None:
        mission, slot = self.script.missions[number], self.slot_of[number]
        s = self.state
        moved = slot != number and story.spot(slot) != story.spot(number)
        ride = story.ride(slot)
        drop(mission, [o for o in mission if _is_contact_blip(o)])
        # the taxi that waits after a death drives to the marker the player really came from
        for o in mission:
            if o.name == "SET_SHORTCUT_DROPOFF_POINT_FOR_MISSION":
                o.args = [scm.real(v) for v in ride]

        before = Code(self.script)
        before.add("SET_VAR_INT", ON_MISSION, 1)
        before.add("SET_VAR_INT", s["moved"], int(moved and self.after != AFTER_STAY))
        before.add("GOSUB", self.begin)
        if number in WHOLE:
            before.call(self.routine[DISTRICT], *WHOLE[number], frame=FRAME)
        if moved or number == story.FIRST:
            self._go(before, *story.STARTS[number])
        if number == DEBT:
            rich = before.label()
            before.test([("NOT IS_SCORE_GREATER", PLAYER, 19999)], rich)
            before.add("ADD_SCORE", PLAYER, 20000)
            before.here(rich)
        if number == DATE:      # evening dress, whether the player owns it or not; `finish` changes back
            before.add("SET_VAR_INT_TO_VAR_INT", s["suit"], scm.variable(533))
            before.add("ADD_VAL_TO_INT_VAR", s["suit"], 1)
            before.call(self.routine[CHANGE], 6, 0, frame=FRAME)
            before.call(self.routine[DRESS], frame=FRAME)
        before.add("SET_SHORTCUT_DROPOFF_POINT_FOR_MISSION", *ride)

        after = Code(self.script)
        after.add("GOSUB", self.finish)
        ending, = [o for o in mission if o.name == "TERMINATE_THIS_SCRIPT"]
        put_before(mission, ending, after.done())
        first = next((o for o in mission[:8] if o.name == "GOSUB"), None)
        if first is None:       # only number 111: it has no routines, its body begins behind its name
            if number != DEBT:
                raise ValueError(f"mission {number} begins in another way than expected")
            first = mission[1]
        front = before.done()
        i = mission.index(first)
        front[0].labels, first.labels = first.labels + front[0].labels, []
        mission[i:i] = front
        if slot == story.LAST:
            self._stay_dark(mission)
        if number == story.LAST:
            self._ending(mission)

    @staticmethod
    def _go(code: Code, x: float, y: float, z: float, heading: float) -> None:
        code.add("SET_PLAYER_COORDINATES", PLAYER, x, y, z)
        code.add("SET_PLAYER_HEADING", PLAYER, heading)
        code.add("LOAD_SCENE", x, y, z)

    # ------------------------------------------------------------ the world
    def _open_world(self) -> None:
        """The game's own routine for the state of the world stays in charge, with two differences: all the bridges and
        tunnels are open, and Fort Staunton is never in ruins, because there are things to find in it."""
        main = self.script.main
        start = next(i for i, o in enumerate(main) if any(label.name == WORLD for label in o.labels))
        end = next(i for i in range(start, len(main)) if main[i].name == "RETURN")
        bridges = forts = 0
        for o in main[start:end]:
            if o.name != "CALL" or not leads_to(o, BRIDGE, DISTRICT):
                continue
            which, how = o.args[2], o.args[3]
            if leads_to(o, BRIDGE) and which.value != 5:
                o.args[3] = scm.number(1)
                bridges += 1
            elif leads_to(o, DISTRICT) and which.value == 7:
                o.args[3] = scm.number(0)
                forts += 1
            elif how.kind != scm.INT:
                raise ValueError("a district is set in another way than expected")
        if (bridges, forts) != (8, 2):
            raise ValueError(f"the world is put in order in another way than expected: {bridges} bridges, {forts} forts")

    # ------------------------------------------------------------ the start of the game
    def _start_script(self) -> None:
        """The intro film stays as it is. Behind it, while the screen is still black, the player is put on the first
        marker, so that the first mission begins straight away. The main script's loop that opened one island after the
        other is replaced: everything is open from the start."""
        s, v, main = self.state, scm.variable, self.script.main

        # the developers' menu goes; it can only be reached with a machine of theirs
        debug = span(main, 26878, 26980)
        if [o.name for o in debug[:2]] != ["C0669", "GOTO_IF_FALSE"] or main[main.index(debug[-1]) + 1].name != "SET_VAR_INT":
            raise ValueError("the developers' menu is not where it should be")
        drop(main, debug)

        film = span(main, 27155, 27291)         # mission 9 until it is passed
        if film[0].name != "LOAD_AND_LAUNCH_MISSION_INTERNAL" or film[-1].name != "GOTO":
            raise ValueError("the intro is not what it should be")
        c = Code(self.script)
        c.add("RELEASE_WEATHER")
        c.add("C066E", 0)
        c.add("SET_VAR_INT", s["fresh"], 1)
        c.add("SET_VAR_INT", s["seed"], self.seed_key)
        for made in self.extra_new:
            c.add(*made)
        self._go(c, *story.CONTACT["vincenzo"].spot.where, 0.0)
        c.add("SET_PLAYER_CONTROL", PLAYER, 1)
        c.add("GOTO", film[-1].args[0])
        replace(main, film, c.done())

        old = span(main, 27310, 27556)
        if old[0].name != "IS_INT_VAR_EQUAL_TO_NUMBER" or _global(old[0]) != 1118 or _global(old[-1]) != 1134:
            raise ValueError("the main loop is not what it should be")
        drop(main, old)
        wait = next(o for o in main if o.at == 27307)
        entry, = wait.labels                    # both ways into the game come here
        c = Code(self.script)
        c.add("INDUSTRIAL_PASSED", 1)
        c.add("COMMERCIAL_PASSED", 1)
        for index in (1118, 1119, 1120, 1134):
            c.add("SET_VAR_INT", v(index), 1)
        # the original adds the hospital and the police station of an island when the player comes there for the first time;
        # the first island's stay as they are, the police station's height is only known once the ground is loaded
        waking = [o for o in main if o.name in ("ADD_HOSPITAL_RESTART", "ADD_POLICE_RESTART")][2:]
        if [story.island_at(o.args[0].value, o.args[1].value) for o in waking] != [2, 2, 3, 3]:
            raise ValueError("the hospitals are not where they should be")
        for o in waking:
            c.add(o.name, *o.args)
        drop(main, waking)
        for made in self.extra_start:
            c.add(*made)
        c.add("GOSUB", self.refresh)
        c.add("GOSUB", self.level)
        for label in list(self.threads.values()) + self.extra_threads:
            c.add("START_NEW_SCRIPT", label)
        put_before(main, wait, c.done())
        again = self.script.new_label("loop")
        wait.labels.append(again)
        back = [o for o in main if o.name == "GOTO" and o.args[0].value is entry]
        if len(back) != 2:
            raise ValueError("the main loop has more ways in than expected")
        back[1].args = [scm.number(again)]
        if back[1].at != 27719:
            raise ValueError(f"the main loop ends at {back[1].at}")

    # ------------------------------------------------------------ routines everybody uses
    def _shared_routines(self, c: Code) -> None:
        s, v = self.state, scm.variable
        spot = (s["return_x"], s["return_y"], s["return_z"])

        # before a mission: on foot, and where to wake up if it goes wrong
        c.here(self.begin)
        on_foot = c.label()
        c.test([("IS_PLAYER_PLAYING", PLAYER), ("IS_PLAYER_IN_ANY_CAR", PLAYER)], on_foot)
        c.add("WARP_PLAYER_FROM_CAR_TO_COORD", PLAYER, *spot)
        c.here(on_foot)
        if self.wake_up == WAKE_MARKER:
            c.add("OVERRIDE_NEXT_RESTART", *spot, s["return_heading"])
        elif self.wake_up == WAKE_HOSPITAL:     # an arrest is looked after in the item script, see world.py
            c.add("OVERRIDE_NEXT_RESTART", s["wake_x"], s["wake_y"], s["wake_z"], s["wake_heading"])
            c.add("SET_VAR_INT", s["waking"], 1)
        c.add("RETURN")

        # a marker was entered: the screen goes dark
        c.here(self.fade_dark)
        c.add("SET_PLAYER_CONTROL", PLAYER, 0)
        c.add("SET_FADING_COLOUR", 0, 0, 0)
        c.add("DO_FADE", 1500, 0)
        c.add("RETURN")
        c.here(self.wait_dark)
        dark = c.label("dark")
        c.test([("GET_FADING_STATUS",)], dark)
        c.add("WAIT", 0)
        c.add("GOTO", self.wait_dark)
        c.here(dark)
        c.add("WAIT", 500)      # until the sign that something is loaded can be seen
        c.add("RETURN")

        # the hospital and the police station that belong to a marker
        for place, label in self.wakes.items():
            c.here(label)
            group = "wake" if place in story.HOSPITALS else "cell"
            for field, value in zip(("x", "y", "z", "heading"), place):
                c.add("SET_VAR_FLOAT", s[f"{group}_{field}"], value)
            c.add("RETURN")

        # Some routines count on variables of their own that are 0 at first. A mission that is over leaves its values there
        c.here(self.clean)
        for i in range(FRAME, MOST_LOCALS):
            c.add("SET_LVAR_INT", scm.local(i), 0)
        c.add("RETURN")

        # leaves whatever house the player is in: what the original does behind each of its doors
        c.here(self.outside)
        c.add("GOSUB", self.clean)
        c.add("SET_VAR_INT", v(1116), 0)
        for house in (1, 2, 3):
            c.call(self.routine[DISTRICT], house, 0, frame=FRAME)
        c.call(self.routine["main_d7a5"], frame=FRAME)
        c.add("RETURN")

        # puts every island in the state that belongs to the counters: bridges, gangs, houses, shops
        c.here(self.refresh)
        c.add("GOSUB", self.clean)
        for island in story.ISLANDS:
            c.call(self.routine[WORLD], island, frame=FRAME)
        c.add("RETURN")

        # how much the police may do: as in the original it depends on the last marker of the first two islands
        c.here(self.level)
        five, six = c.label(), c.label()
        c.test([is_(s["passed_98"], 0)], six)
        c.test([is_(s["passed_61"], 0)], five)
        c.add("SET_MAX_WANTED_LEVEL", 4)
        c.add("RETURN")
        c.here(five)
        c.add("SET_MAX_WANTED_LEVEL", 5)
        c.add("RETURN")
        c.here(six)
        c.add("SET_MAX_WANTED_LEVEL", 6)
        c.add("RETURN")

        # after a mission: to the place the slot routine chose, or back to the marker if the mission went wrong
        c.here(self.finish)
        end, on_foot, placed, dressed, still = (c.label("end") for _ in range(5))
        c.add("SET_DEATHARREST_STATE", 0)
        c.add("SET_VAR_INT", ON_MISSION, 1)
        c.add("GOSUB", self.level)
        c.test([at_least(s["suit"], 1), ("IS_PLAYER_PLAYING", PLAYER)], dressed)
        c.add("SUB_VAL_FROM_INT_VAR", s["suit"], 1)
        c.add("GOSUB", self.clean)
        c.call(self.routine[CHANGE], s["suit"], 0, frame=FRAME)
        c.add("SET_VAR_INT", s["suit"], 0)
        c.call(self.routine[DRESS], frame=FRAME)
        c.here(dressed)
        c.test([("IS_PLAYER_PLAYING", PLAYER)], end)
        if self.wake_up != WAKE_NEAREST:
            c.add("CANCEL_OVERRIDE_RESTART")
            c.add("SET_VAR_INT", s["waking"], 0)
        shown = c.label("shown")
        c.test([is_(s["ending"], DUE)], shown)          # the last marker: the picture stays black for the closing cutscenes
        c.add("CLEAR_PRINTS")
        c.add("CLEAR_HELP")
        c.add("GOSUB", self.fade_dark)
        c.add("GOTO", end)
        c.here(shown)
        c.add("SET_PLAYER_CONTROL", PLAYER, 1)
        # the first marker starts its mission again by itself until it is passed, and brings the player back for that
        c.test([is_(s[f"passed_{story.FIRST}"], 1)], end)
        # who died or got busted is at the hospital or the police station
        c.test([("NOT HAS_DEATHARREST_BEEN_EXECUTED",), is_(s["moved"], 1)], end)
        c.add("WAIT", 4000)
        c.test([("IS_PLAYER_PLAYING", PLAYER)], end)
        c.add("SET_PLAYER_CONTROL", PLAYER, 0)
        c.add("SET_POLICE_IGNORE_PLAYER", PLAYER, 1)
        c.add("SET_EVERYONE_IGNORE_PLAYER", PLAYER, 1)
        c.add("SET_FADING_COLOUR", 0, 0, 0)
        c.add("DO_FADE", 1000, 0)
        c.add("GOSUB", self.wait_dark)
        c.test([("IS_PLAYER_PLAYING", PLAYER)], end)
        c.add("GOSUB", self.outside)
        c.test([("IS_PLAYER_IN_ANY_CAR", PLAYER)], on_foot)
        c.add("WARP_PLAYER_FROM_CAR_TO_COORD", PLAYER, *spot)
        c.add("GOTO", placed)
        c.here(on_foot)
        c.add("SET_PLAYER_COORDINATES", PLAYER, *spot)
        c.here(placed)
        c.add("SET_PLAYER_HEADING", PLAYER, s["return_heading"])
        c.add("LOAD_SCENE", *spot)
        c.add("GOSUB", self.refresh)
        c.test([("IS_PLAYER_PLAYING", PLAYER)], still)
        c.add("SWITCH_WIDESCREEN", 0)
        c.add("RESTORE_CAMERA_JUMPCUT")
        c.add("SET_CAMERA_BEHIND_PLAYER")
        c.add("SET_POLICE_IGNORE_PLAYER", PLAYER, 0)
        c.add("SET_EVERYONE_IGNORE_PLAYER", PLAYER, 0)
        c.add("SET_PLAYER_CONTROL", PLAYER, 1)
        c.here(still)
        c.add("DO_FADE", 1000, 1)
        c.add("SET_VAR_INT", ON_MISSION, 0)
        c.add("RETURN")
        c.here(end)
        c.add("GOSUB", self.refresh)
        over = c.label("over")
        c.test([is_(s["ending"], DUE)], over)
        c.add("SET_VAR_INT", s["ending"], NOW)
        c.here(over)
        c.add("SET_VAR_INT", ON_MISSION, 0)
        c.add("RETURN")

    # ------------------------------------------------------------ what a marker gives
    def _slot_routine(self, c: Code, number: int) -> None:
        slot, s, v = story.SLOT[number], self.state, scm.variable
        contact = story.CONTACT[slot.contact]
        row = [x.number for x in story.contact_slots(slot.contact)]
        marks, size, counter = ORIGINAL[slot.contact]
        place = row.index(number) + 1
        last = number == story.LAST
        c.here(self.passed[number])
        c.add("SET_VAR_INT", s[f"passed_{number}"], 1)
        if last:        # no "mission passed" here: it gets dark, and the closing cutscenes begin
            c.add("SET_VAR_INT", ON_MISSION, 1)
            c.add("SET_VAR_INT", s["ending"], DUE)
            c.add("SET_VAR_INT", s["moved"], 0)
            c.add("SET_POLICE_IGNORE_PLAYER", PLAYER, 1)
            c.add("SET_EVERYONE_IGNORE_PLAYER", PLAYER, 1)
            c.add("GOSUB", self.fade_dark)
        # the original counts on: the shops, the gangs and the houses look at these
        if place < size:
            c.add("SET_VAR_INT", v(marks + place), 1)
        c.add("SET_VAR_INT", v(counter), place + 1)
        if number == row[-1]:
            c.add("SET_VAR_INT", v(contact.done), 1)
        if not last:
            c.add("PLAY_MISSION_PASSED_TUNE", 1)
        if last:
            if self.pay and slot.money:
                c.add("ADD_SCORE", PLAYER, slot.money)
        elif self.pay and slot.money:
            c.add("PRINT_WITH_NUMBER_BIG", "M_PASS", slot.money, 1000, 1)
            c.add("ADD_SCORE", PLAYER, slot.money)
        else:
            c.add("PRINT_BIG", "M_PASSN", 1000, 1)
        c.add("CLEAR_WANTED_LEVEL", PLAYER)
        c.add("REGISTER_MISSION_PASSED", slot.title)
        c.add("PLAYER_MADE_PROGRESS", 1)
        if last:
            c.add("SET_VAR_INT", s["goal"], 1)
            c.add("GOSUB", self.wait_dark)
        elif self.after == AFTER_ENDING and self.order[number] != number:
            # the player comes out where the original mission of this marker would have ended
            for field, value in zip(("return_x", "return_y", "return_z", "return_heading"), story.ENDINGS[number]):
                c.add("SET_VAR_FLOAT", s[field], value)
            c.add("SET_VAR_INT", s["moved"], 1)
        c.add("RETURN")

    # ------------------------------------------------------------ the markers
    def _contact_thread(self, c: Code, contact: story.Contact) -> None:
        """First the script finds out which slot is next and whether it may be played, then it looks after the marker.
        Local variables: 0@ the marker is shown, 1@ the player has been away from it, 2@ the "locked" text was shown,
        3@ the slot, 4@ it is locked, 5@ the note on the door."""
        s = self.state
        shown, away, told, turn, locked, note = (scm.local(i) for i in range(LOCALS))
        top, busy, closed, elsewhere, hide, again, once_more = (c.label(contact.key) for _ in range(7))
        blip, slots = scm.variable(contact.blip_variable), story.contact_slots(contact.key)
        spots = list(dict.fromkeys(story.spot(slot.number) for slot in slots))
        markers = {spot: c.label(contact.key) for spot in spots}
        first = contact.key == story.SLOT[story.FIRST].contact

        c.here(self.threads[contact.key])
        c.add("SCRIPT_NAME", "AP" + contact.key[:3].upper() + contact.key[-1].upper())
        c.add("SET_LVAR_INT", shown, 0)
        c.add("SET_LVAR_INT", away, 0)
        c.add("SET_LVAR_INT", told, 0)
        c.add("SET_VAR_INT", blip, 0)
        if any(spot.note for spot in spots):
            c.add("SET_LVAR_INT", note, 0)
        if first:                   # the intro ends on this marker: start at once
            c.test([is_(s["fresh"], 1)], top)
            c.add("SET_LVAR_INT", away, 1)
            c.add("SET_VAR_INT", s["fresh"], 0)
        c.here(top)
        c.add("WAIT", 200)
        if first:                   # it was begun and went wrong, perhaps because the player died
            fine = c.label(contact.key)
            c.test([("IS_INT_LVAR_EQUAL_TO_NUMBER", told, TRIED), is_(ON_MISSION, 0), is_(s[f"passed_{story.FIRST}"], 0)], fine)
            c.add("GOTO", again)
            c.here(fine)
        c.test([("IS_PLAYER_PLAYING", PLAYER), is_(ON_MISSION, 0)], busy)
        if contact.key == story.SLOT[story.LAST].contact:       # the last marker is passed: the closing cutscenes and the credits
            other = c.label("ending")
            c.test([is_(s["ending"], NOW)], other)
            c.add("SET_VAR_INT", ON_MISSION, 1)
            c.add("SET_VAR_INT", s["ending"], PLAYING)
            c.add("CLEAR_TAXI_SHORTCUT")
            c.call(self.routine[ENTER], frame=LOCALS)
            c.add("GOSUB", self.fade_dark)
            c.add("GOSUB", self.wait_dark)
            c.add("LOAD_AND_LAUNCH_MISSION_INTERNAL", story.LAST)
            c.add("GOTO", top)
            c.here(other)
        c.test([is_(HIDDEN, 0)], top)       # a phone call: it goes on afterwards, also for somebody who stands there already
        c.add("SET_LVAR_INT", locked, 0)

        for i, slot in enumerate(slots):
            following, go = c.label(contact.key), markers[story.spot(slot.number)]
            c.test([is_(s[f"passed_{slot.number}"], 0)], following)
            asked = [is_(s[f"passed_{need}"], 1) for need in slot.needs
                     if not i or need != slots[i - 1].number]    # the one right before is passed already
            if asked:
                c.test(asked, closed)
            c.add("SET_LVAR_INT", turn, slot.number)
            kind, count = story.gate_need(self.gate_mode, slot.number, self.free_slots)
            if kind:
                c.test([at_least(s[f"gate_{kind}"], count)], self._locked(locked, go))
            c.add("GOTO", go)
            c.here(following)

        # every slot of this contact is done
        c.add("GOSUB", hide)
        c.add("TERMINATE_THIS_SCRIPT")
        c.ops += self._late
        self._late = []

        for spot in spots:
            phone = scm.variable(spot.phone) if spot.phone else None
            is_open, present, start = (c.label(contact.key) for _ in range(3))
            c.here(markers[spot])
            c.test([("IS_INT_LVAR_EQUAL_TO_NUMBER", locked, 1)], is_open)
            c.add("GOSUB", hide)
            if phone:
                c.add("TURN_PHONE_OFF", phone)
            c.add("GOTO", present)
            c.here(is_open)
            c.test([("IS_INT_LVAR_EQUAL_TO_NUMBER", shown, 0)], present)
            if spot.blip:
                c.add("ADD_SPRITE_BLIP_FOR_COORD", *spot.blip, contact.sprite, blip)
            else:
                c.add("ADD_SPRITE_BLIP_FOR_CONTACT_POINT", *spot.where, contact.sprite, blip)
            c.add("SET_LVAR_INT", shown, 1)
            if spot.ring:
                c.add("ADD_SPHERE", *spot.where, 1.2, scm.variable(2347))
            if phone:
                c.add("TURN_PHONE_ON", phone)
            if spot.note:
                c.add("CREATE_OBJECT", DOOR_NOTE, *spot.note, note)
            c.here(present)
            home = first and spot == story.spot(story.FIRST)
            stand = "LOCATE_PLAYER_ON_FOOT_3D" if len(spot.reach) == 3 else "LOCATE_PLAYER_ON_FOOT_2D"
            c.test([(stand, PLAYER, *spot.where[:len(spot.reach)], *spot.reach, 0)], elsewhere)
            c.test([("IS_INT_LVAR_EQUAL_TO_NUMBER", locked, 1)], start)
            c.test([("IS_INT_LVAR_EQUAL_TO_NUMBER", told, 0)], top)
            c.add("PRINT_HELP", "AP_LOCK")
            c.add("SET_LVAR_INT", told, 1)
            c.add("GOTO", top)

            c.here(start)
            c.test([("IS_INT_LVAR_EQUAL_TO_NUMBER", away, 1), ("CAN_PLAYER_START_MISSION", PLAYER)], top)
            if home:
                c.here(once_more)
            c.add("SET_VAR_INT", ON_MISSION, 1)
            for field, value in zip(("return_x", "return_y", "return_z", "return_heading"), (*spot.where, self._heading(spot))):
                c.add("SET_VAR_FLOAT", s[field], value)
            x, y, _ = spot.where
            c.add("GOSUB", self.wakes[story.nearest(story.HOSPITALS, x, y)])
            c.add("GOSUB", self.wakes[story.nearest(story.POLICE, x, y)])
            c.add("SET_VAR_INT_TO_LVAR_INT", s["slot"], turn)
            c.add("SET_LVAR_INT", away, 0)
            c.add("GOSUB", hide)        # the next marker of this contact may be somewhere else
            if phone:
                c.add("TURN_PHONE_OFF", phone)
            c.add("CLEAR_TAXI_SHORTCUT")
            c.call(self.routine[ENTER], frame=LOCALS)
            c.add("GOSUB", self.fade_dark)
            here = [slot for slot in slots if story.spot(slot.number) == spot]
            for slot in here:
                other = c.label(contact.key)
                if slot is not here[-1]:
                    c.test([("IS_INT_LVAR_EQUAL_TO_NUMBER", turn, slot.number)], other)
                c.add("PRINT_BIG", slot.title, 1500, 2)
                c.add("GOSUB", self.wait_dark)
                if slot.number == story.FIRST:
                    c.add("SET_LVAR_INT", told, TRIED)
                c.add("LOAD_AND_LAUNCH_MISSION_INTERNAL", self.order[slot.number])
                c.add("GOTO", top)
                if slot is not here[-1]:
                    c.here(other)

        if first:
            self._once_more(c, story.spot(story.FIRST), told, away, again, once_more, top)
        c.here(elsewhere)    # not at the marker
        c.add("SET_LVAR_INT", away, 1)
        c.add("SET_LVAR_INT", told, 0)
        c.add("GOTO", top)
        c.here(busy)
        c.add("SET_LVAR_INT", away, 0)
        c.add("GOTO", top)
        c.here(closed)
        c.add("GOSUB", hide)
        c.add("GOTO", top)
        c.here(hide)
        ready = c.label()
        c.test([("IS_INT_LVAR_EQUAL_TO_NUMBER", shown, 1)], ready)
        c.add("REMOVE_BLIP", blip)
        c.add("SET_VAR_INT", blip, 0)
        if any(spot.ring for spot in spots):
            whole = c.label()
            c.test([("NOT IS_INT_VAR_EQUAL_TO_NUMBER", scm.variable(2347), 0)], whole)
            c.add("REMOVE_SPHERE", scm.variable(2347))
            c.add("SET_VAR_INT", scm.variable(2347), 0)
            c.here(whole)
        if any(spot.note for spot in spots):
            whole = c.label()
            c.test([("NOT IS_INT_LVAR_EQUAL_TO_NUMBER", note, 0)], whole)
            c.add("DELETE_OBJECT", note)
            c.add("SET_LVAR_INT", note, 0)
            c.here(whole)
        c.add("SET_LVAR_INT", shown, 0)
        c.here(ready)
        c.add("RETURN")

    def _once_more(self, c: Code, spot: story.Spot, told: scm.Arg, tries: scm.Arg, again: scm.Label, once_more: scm.Label,
                   top: scm.Label) -> None:
        """The first mission went wrong: it begins again by itself, until it is passed. As in Vice City Stories the picture
        gets black, stays so until somebody who died is back, and the mission begins behind it."""
        dead, dark, gone, back, on_foot, placed, standing = (c.label("again") for _ in range(7))
        c.here(again)
        c.add("CLEAR_HELP")
        c.test([("IS_PLAYER_PLAYING", PLAYER)], dead)
        c.add("WAIT", 3000)     # so long can be read what went wrong
        c.test([is_(ON_MISSION, 0)], top)
        c.test([("IS_PLAYER_PLAYING", PLAYER)], dead)
        c.add("SET_PLAYER_CONTROL", PLAYER, 0)
        c.add("GOTO", dark)
        c.here(dead)
        c.add("WAIT", 1000)
        c.here(dark)
        c.add("SET_FADING_COLOUR", 0, 0, 0)
        c.add("DO_FADE", 1000, 0)
        c.add("GOSUB", self.wait_dark)
        c.here(gone)            # the game brings the player back meanwhile, and wants to show the hospital
        c.add("SET_FADING_COLOUR", 0, 0, 0)
        c.test([("IS_PLAYER_PLAYING", PLAYER)], back)
        c.add("DO_FADE", 0, 0)
        c.add("SET_VAR_INT", ON_MISSION, 1)     # nobody else may begin something now
        c.add("SET_PLAYER_CONTROL", PLAYER, 0)
        c.add("GOSUB", self.wait_dark)
        c.add("GOSUB", self.outside)
        c.test([("IS_PLAYER_IN_ANY_CAR", PLAYER)], on_foot)
        c.add("WARP_PLAYER_FROM_CAR_TO_COORD", PLAYER, *spot.where)
        c.add("GOTO", placed)
        c.here(on_foot)
        c.add("SET_PLAYER_COORDINATES", PLAYER, *spot.where)
        c.here(placed)
        c.add("SET_PLAYER_HEADING", PLAYER, self._heading(spot))
        c.add("CLEAR_WANTED_LEVEL", PLAYER)
        c.add("SET_PLAYER_HEALTH", PLAYER, 100)
        c.add("LOAD_SCENE", *spot.where)
        c.add("GOSUB", self.refresh)
        c.test([("IS_PLAYER_PLAYING", PLAYER)], top)
        c.add("SWITCH_WIDESCREEN", 0)
        c.add("RESTORE_CAMERA_JUMPCUT")
        c.add("SET_CAMERA_BEHIND_PLAYER")
        c.add("SET_PLAYER_CONTROL", PLAYER, 1)
        c.add("SET_VAR_INT", ON_MISSION, 0)
        c.add("SET_LVAR_INT", tries, 0)
        c.here(standing)        # the player has to stand on the ground; not longer than two seconds
        c.add("WAIT", 100)
        c.test([("IS_PLAYER_PLAYING", PLAYER)], top)
        c.test([("NOT CAN_PLAYER_START_MISSION", PLAYER), ("NOT IS_INT_LVAR_GREATER_THAN_NUMBER", tries, 20)], once_more)
        c.add("ADD_VAL_TO_INT_LVAR", tries, 1)
        c.add("GOTO", standing)
        c.here(back)
        c.add("WAIT", 0)
        c.add("GOTO", gone)

    def _locked(self, locked: scm.Arg, go: scm.Label) -> scm.Label:
        """A side way that notes that the marker is locked and goes on to it. It is written behind the slots."""
        key = (id(go),)
        if self._late and self._late_key == key:
            return self._late[-2].labels[0]
        side = Code(self.script)
        label = side.here(side.label("locked"))
        side.add("SET_LVAR_INT", locked, 1)
        side.add("GOTO", go)
        self._late, self._late_key = self._late + side.done(), key
        return label

    @staticmethod
    def _heading(spot: story.Spot) -> float:
        """The way the original's own missions at a marker leave the player: with the back to the door."""
        return next(story.STARTS[n][3] for n in story.SLOT if story.spot(n) == spot and n != story.FIRST)

    def _check(self) -> None:
        """No old way into a story mission may be left, and every mission has to be started exactly once."""
        started: List[int] = []
        for part in [self.script.main] + self.script.missions:
            started += [o.args[0].value for o in part if o.name == "LOAD_AND_LAUNCH_MISSION_INTERNAL" and o.args[0].value in story.SLOT]
        if sorted(started) != sorted([*story.SLOT, story.LAST]):       # the last one also has the ending
            raise ValueError("some story missions can be started twice or never")


# ---------------------------------------------------------------- taking out what is no longer used
_ENDS = {"GOTO", "RETURN", "RETURN_TRUE", "RETURN_FALSE", "TERMINATE_THIS_SCRIPT"}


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
            if o.name in _ENDS:
                break
            i += 1
    before = len(main)
    script.main = [o for i, o in enumerate(main) if i in seen]
    return before - len(script.main)
