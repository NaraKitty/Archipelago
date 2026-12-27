"""Rebuilds the story part of MAIN.SCM: random missions behind the normal markers, gates, an open map.

How it works
  * The opening film stays. When it ends the whole map is open and the first marker's mission starts.
  * Every contact gets one new script for each act it plays a part in. It looks up the contact's next slot, checks what the
    slot needs and starts the mission the shuffle put there. The messages on the pager that led from one to the next are gone.
  * Every story mission gets a frame around it: "go to where this mission normally begins" before it and
    "come back to the marker" after it.
  * What a mission does when it is passed is split. Its own tidying up stays with it. The reward (the text, the money, the
    contact's counter) belongs to the slot and is moved to `_slot_routine`, where the original's own routine for it is called.
  * The original's story script stays in charge of the world. It looks at the contacts' counters after every mission, begins
    a new act when everybody of the old one is done, and puts houses, shops, gangs and cars in the state that belongs to it.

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
PLAYER, ON_MISSION = scm.variable(677), scm.variable(684)       # this title knows the player only as one person of many
CONTACT_NOW, ACT, INSIDE = scm.variable(1492), scm.variable(130), scm.variable(822)
COUNTERS = 6        # the original's number of the next mission of each contact
FRAME = 74          # a routine called from the frame of a mission puts its own variables behind this one
MOST_LOCALS = 96    # a script can name this many variables of its own
LOCALS = 8          # a contact's script has this many
TRIED = 2           # there: the first mission was begun, and not passed yet
PLAYING = (("IS_CHAR_STILL_ALIVE", PLAYER), ("NOT HAS_CHAR_BEEN_ARRESTED", PLAYER))

# Routines of the main script by the places they have in the original
REWARD, ENTER, WORLD, INTERIOR, FILM = "main_2fb30", "main_89e6", "main_22ea0", "main_11131", "main_24137"
PARKED_CAR, EMPIRE_STAGE = "main_a42c", "main_136f0"
CREDITS, COUNT_ON = "main_24dc3", "main_9b00"

# The closing cutscene and the credits follow right after the last marker. The state "ending" says how far that is:
# the last marker is passed and the picture gets black, or it plays.
DUE, PLAYING_IT = 1, 2
CLOSING, ON_THE_ROOF = 55, (-922.38, 1331.29, 85.5)     # the number of the cutscene, and where it plays
MAP_ICONS = ("main_10049", "main_100c7", "main_1014d", "main_101b8", "main_101f1")

# The concert in mission 11 can be watched again for money. The mission is started for that, too, with this variable at 1.
CONCERT, WATCHED = 11, scm.variable(2695)

# The car that stands at a mission's marker when it begins: numbers of the original's own list
PARKED: Dict[int, int] = {
    7: 0, 44: 1, 45: 1, 46: 2, 47: 2, 48: 2, 49: 2, 50: 3, 51: 3, 52: 3, 53: 3, 54: 3, 55: 4, 56: 4, 57: 4, 58: 4, 59: 4, 60: 4, 61: 8,
    62: 9, 63: 10, 64: 9, 65: 9, 66: 5, 67: 5, 68: 5, 69: 5, 70: 6, 71: 7, 72: 7, 84: 12, 85: 12, 86: 12, 87: 12, 88: 12, 89: 12, 90: 12,
    91: 12, 92: 12, 73: 11, 74: 11, 75: 11, 76: 11, 77: 11, 78: 13, 79: 13, 80: 13, 81: 18, 82: 13, 83: 13, 11: 14, 93: 17, 94: 16,
    95: 15, 96: 15, 97: 15, 98: 15, 99: 15, 100: 15}

# ---------------------------------------------------------------- the new variables
# The numbers of variables end at 6399 and the original declares nearly as many. It leaves this row of them unused,
# apart from a menu of its developers that is taken out here.
FREE = (5014, 197)
STATE_FIELDS = (
    # all up to ending are read or written by the add-on (struct own, runtime/addon.c): keep their order
    ["items", "seed", "goal", "slot", "alive", "dead", "order", "order_value", "order_extra", "order_model", "riot", "layout", "waking", "wide", "ride_model", "ride_parked", "shop_gun", "held_health", "held_armour", *(f"held_guns_{i}" for i in range(12)), "ending",
     "return_x", "return_y", "return_z", "return_heading", "wake_x", "wake_y", "wake_z", "wake_heading",
     "cell_x", "cell_y", "cell_z", "cell_heading", "moved", "weather_until", "fresh", "idle", "dress", "dressed", "known"]
    + ["gate_story"] + [f"upgrade_{i}" for i in range(len(catalogue.UPGRADES))] + [f"gate_{c.key}" for c in story.CONTACTS]
    + [f"ride_{n}" for n in ("car", "old", "x", "y", "z", "turn", "health", "count")]       # patching/rides.py
    + [f"passed_{s.number}" for s in story.SLOTS]
    + list(catalogue.OWN_COUNTERS))
# Where the player is after a mission that was passed
AFTER_ENDING, AFTER_MARKER, AFTER_STAY = "original_ending", "marker", "stay"
WAKE_HOSPITAL, WAKE_MARKER, WAKE_NEAREST = "hospital", "marker", "nearest"
GRANTS = 24         # things an item switches on (safe house weapons and the like)
CHECK_WORDS = 24    # bits for things the add-on sees itself (picked up pickups)


class State:
    """Where our variables are. The add-on and the client use the same numbers."""

    def __init__(self, script: scm.Script) -> None:
        self.base, room = FREE
        self.index: Dict[str, int] = {name: self.base + i for i, name in enumerate(STATE_FIELDS)}
        self.grants = self.base + len(STATE_FIELDS)
        self.checks = self.grants + GRANTS
        self.end = self.checks + CHECK_WORDS
        if self.end > self.base + room:
            raise ValueError(f"{self.end - self.base - room} variables too many")
        if set(script.saved) & set(range(self.base, self.end)) or any(script.variables[4 * self.base:4 * self.end]):
            raise ValueError("the row of variables is not free")
        script.saved += range(self.base, self.end)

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
    return "IS_INT_EQUAL", variable, value


def at_least(variable: scm.Arg, value: int) -> tuple:
    return "IS_INT_GREATER_OR_EQUAL", variable, value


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




class Passed(NamedTuple):
    """The instructions of a mission that hand out what it is worth."""
    call: scm.Op
    progress: scm.Op
    frame: int          # where the variables of a routine may begin that is called there


def passed_ops(number: int, mission: List[scm.Op]) -> Passed:
    """Every story mission calls the same routine with its title and money, and counts for the statistics close by."""
    call, = [o for o in mission if o.name == "CALL" and leads_to(o, REWARD)]
    progress, = [o for o in mission if o.name == "PLAYER_MADE_PROGRESS"]
    slot = story.SLOT[number]
    if [a.value for a in call.args[2:]] != [slot.title, slot.money] or not 0 < mission.index(progress) - mission.index(call) < 4:
        raise ValueError(f"mission {number} hands out something else than expected")
    return Passed(call, progress, call.args[0].value[2])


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
        self.story_locks = False                # True: the air ambulances come with the third act, as in the original
        self.gate_mode, self.free_slots, self.seed_key = gate_mode, free_slots, seed_key
        self.state = State(script)
        self._foreign = {id(o): o for o in self._users_of_ours()}
        self.slot_of = {mission: slot for slot, mission in order.items()}
        self.bases = {n: beginning(m) for n, m in enumerate(script.missions)}
        self.routine = {label.name: label for o in script.main for label in o.labels}
        s = script
        self.begin, self.finish, self.outside, self.clean = (s.new_label(n) for n in ("begin", "finish", "outside", "clean"))
        self.fade_dark, self.wait_dark, self.silent = (s.new_label(n) for n in ("fade_dark", "wait_dark", "silent"))
        self.wakes = {place: s.new_label("wake") for place in story.HOSPITALS + story.POLICE}
        self.passed = {n: s.new_label(f"passed{n}") for n in story.SLOT}
        self.frames: Dict[int, int] = {}        # slot -> where the variables of a routine may begin in its mission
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
        self._ending()
        self._story_script()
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
        slot = self.slot_of[number]
        self.frames[slot] = found.frame
        put_before(mission, found.call, [from_op("GOSUB", self.passed[slot])])
        doomed = [found.call, found.progress]
        # `finish` says when the mission is over, not the mission itself: the player may still have to be moved
        doomed += [o for o in mission if o.name == "SET_INT" and _global(o) == ON_MISSION.value and o.args[1].value == 0]
        if number == story.FIRST:       # its film has been shown already, and it does not have to repeat itself
            film = [o for o in mission if leads_to(o, FILM)]
            again = [o for o in mission if o.name == "SET_INT" and _global(o) == 3]
            icons = [o for o in mission if leads_to(o, WORLD, *MAP_ICONS)]
            dress = [o for o in mission if o.name == "SET_INT" and _global(o) == 262]
            if (len(film), len(again), len(icons), len(dress)) != (1, 1, 6, 1) or film[0].args[2].value != 1:
                raise ValueError("the first mission does not begin as expected")
            doomed += film + again + icons + dress
        if number == 58:                # opens the business of the second act. The world's own routine does that at the right time
            stage, = [o for o in mission if leads_to(o, EMPIRE_STAGE)]
            doomed.append(stage)
        drop(mission, doomed)

    def _frame(self, number: int) -> None:
        mission, slot = self.script.missions[number], self.slot_of[number]
        s = self.state
        moved = slot != number and story.spot(slot).where != story.spot(number).where
        spot = story.spot(number)

        before = Code(self.script)
        go = before.label("begin")
        if number == CONCERT:
            before.test([is_(WATCHED, 0)], go)
        before.add("SET_INT", ON_MISSION, 1)
        before.add("SET_INT", s["moved"], int(moved and self.after != AFTER_STAY))
        before.add("GOSUB", self.begin)
        if moved:
            self._go(before, *spot.where, spot.heading)
        before.call(self.routine[PARKED_CAR], PARKED[number], frame=FRAME)
        before.add("GOSUB", self.clean)
        # the taxi that waits after a death drives to the marker the player really came from
        before.add("SET_SHORTCUT_DROPOFF_POINT_FOR_MISSION", *story.ride(slot))

        after = Code(self.script)
        if number == CONCERT:
            story_mission, over = after.label("end"), after.label("end")
            after.test([is_(WATCHED, 1)], story_mission)
            after.add("SET_INT", ON_MISSION, 0)
            after.add("GOTO", over)
            after.here(story_mission)
            after.add("GOSUB", self.finish)
            after.here(over)
            after.add("WAIT", 0)
        else:
            after.add("GOSUB", self.finish)
        ending, = [o for o in mission if o.name == "TERMINATE_THIS_SCRIPT"]
        put_before(mission, ending, after.done())
        first = next(o for o in mission[:5] if o.name == "GOSUB")
        if first.labels:
            raise ValueError(f"mission {number} does not begin as expected")
        if number == CONCERT:
            first.labels.append(go)
        front = before.done()
        i = mission.index(first)
        mission[i:i] = front

    def _ending(self) -> None:
        """The closing cutscene and the credits are for the last marker, whatever is played there; the mission Last Stand itself
        just ends like any other. Its script is started once more for the ending, with the state "ending" at PLAYING_IT."""
        s, mission, base = self.state, self.script.missions[story.LAST], self.bases[story.LAST]
        dark = span(mission, 30732, 30742, base)
        closing = span(mission, 30790, 30849, base)     # the bodies vanish, the street is cleared, the cutscene plays
        if ([o.name for o in dark + closing] != ["CALL", "DELETE_CHAR", "DELETE_CHAR", "CLEAR_AREA", "CALL"]
                or not leads_to(closing[-1], FILM) or closing[-1].args[2].value != CLOSING):
            raise ValueError("the closing cutscene is not where it should be")
        drop(mission, dark + closing)

        show, over, usual, on_foot, placed = (self.script.new_label("ending") for _ in range(5))
        front = Code(self.script)
        front.test([is_(s["ending"], PLAYING_IT)], usual)
        front.add("GOSUB", show)
        front.add("GOTO", over)
        first = next(o for o in mission if o.name == "SET_INT" and _global(o) == ON_MISSION.value)
        front = front.done()
        first.labels.append(usual)
        i = mission.index(first)
        mission[i:i] = front

        end = Code(self.script)
        end.here(show)
        end.add("SET_INT", ON_MISSION, 1)
        end.test(PLAYING, placed)
        end.add("GOSUB", self.outside)
        end.add("DETACH_CHAR_FROM_CAR", PLAYER)     # some missions strap the player to a vehicle; does nothing otherwise
        end.test([("IS_CHAR_IN_ANY_CAR", PLAYER)], on_foot)
        end.add("WARP_CHAR_FROM_CAR_TO_COORD", PLAYER, *ON_THE_ROOF)
        end.here(on_foot)
        self._go(end, *ON_THE_ROOF, 90.0)
        end.here(placed)
        end.call(self.routine[FILM], CLOSING)
        end.call(self.routine[CREDITS])
        end.add("RETURN")
        end.here(over)
        end.add("SET_INT", s["ending"], 0)
        end.add("SET_INT", s["moved"], 0)
        end.add("SET_MUSIC_DOES_FADE", 1)
        end.add("MISSION_HAS_FINISHED")
        end.add("SET_INT", ON_MISSION, 0)
        end.add("TERMINATE_THIS_SCRIPT")
        mission += end.done()

    @staticmethod
    def _go(code: Code, x: float, y: float, z: float, heading: float) -> None:
        code.add("SET_CHAR_COORDINATES", PLAYER, x, y, z)
        code.add("SET_CHAR_HEADING", PLAYER, heading)
        code.add("LOAD_SCENE", x, y, z)

    # ------------------------------------------------------------ the world
    def _story_script(self) -> None:
        """The original's story script no longer puts up markers, and says when it has nothing to do: a mission begins only
        after the world is in order."""
        main, idle = self.script.main, self.state["idle"]
        markers, = [o for o in main if o.name == "CALL" and leads_to(o, "main_a3c8")]
        drop(main, [markers])
        rest = next(o for o in main if any(label.name == "main_2fcbd" for label in o.labels))
        begun = next(o for o in main if any(label.name == "main_2fcf1" for label in o.labels))
        if rest.name != "IS_INT_EQUAL" or _global(rest) != ON_MISSION.value:
            raise ValueError("the story script is not what it should be")
        put_before(main, rest, [from_op("SET_INT", idle, 1)], take_labels=False)
        put_before(main, begun, [from_op("SET_INT", idle, 0)])
        pager, = [o for o in main if o.name == "START_NEW_SCRIPT" and leads_to(o, "main_16e12")]
        drop(main, [pager])
        # the credits do not wait for the last act any more: they follow the closing cutscene, see _ending
        roll = span(main, 195222, 195237)
        if [o.name for o in roll] != ["WAIT", "CALL"] or not leads_to(roll[1], CREDITS):
            raise ValueError("the credits are not where they should be")
        drop(main, roll)

    def _open_world(self) -> None:
        """The game's own routine for the state of the world stays in charge, but the whole map is open from the start: no
        barriers on the bridges, all hospitals and police stations, and the planes, boats and weapons of the third act."""
        main = self.script.main
        at = {o.at: i for i, o in enumerate(main) if o.at >= 0}

        def always(first: int, names: Sequence[str]) -> None:
            """Takes out a question, so that its first answer is the only one."""
            i = at[first]
            found = main[i:i + len(names)]
            if [o.name for o in found] != list(names) or found[0].args[-1].value not in (2, scm.local(2).value):
                raise ValueError(f"the world is put in order in another way than expected at {first}")
            doomed.extend(found)

        doomed: List[scm.Op] = []
        ask, skip = "IS_INT_EQUAL", "GOTO_IF_FALSE"
        always(136992, (ask, skip))         # the barriers
        always(141686, (ask, skip))         # hospitals, police stations and the taxis that wait there
        if self.story_locks:                # two air ambulances
            main[at[139228]].args = scm.op(ask, self.state[f"passed_{catalogue.THIRD_ACT}"], 1).args
        else:
            always(139228, (ask, skip))
        always(139269, (ask, skip))         # planes, helicopters, motorcycles
        old = main[at[139990]:at[140059]]   # boats, helicopters: here the answer "not yet" comes first
        old += main[at[140191]:at[140236]]  # two street weapons
        if any(o.name not in ("IS_NUMBER_GREATER_THAN_INT", skip, "SWITCH_CAR_GENERATOR", "GOTO", ask, "REMOVE_PICKUP", "SET_INT")
               for o in old):
            raise ValueError("the world is put in order in another way than expected")
        doomed.extend(old)
        drop(main, doomed)
        # two missions want the player to own five or seven businesses first; here they can come at any time
        for number, wanted in ((85, 3), (90, 8)):
            mission = self.script.missions[number]
            asked, = [i for i, o in enumerate(mission) if o.name == "CALL" and leads_to(o, "main_1618d")]
            if [a.value for a in mission[asked].args[2:]] != [4, wanted] or mission[asked + 1].name != skip:
                raise ValueError(f"mission {number} asks for something else than expected")
            drop(mission, mission[asked:asked + 2])

    # ------------------------------------------------------------ the start of the game
    def _start_script(self) -> None:
        """A new game shows the opening film, then puts the player on the first marker while the screen is still black, so that
        the first mission begins straight away."""
        s, main = self.state, self.script.main
        menu = span(main, 31221, 31340)         # the developers' menus and tools
        if menu[0].name != "V03FD" or not menu[0].negated or menu[-1].name != "GOTO":
            raise ValueError("the developers' menu is not where it should be")
        # the way round it leads to the instruction behind it
        drop(main, menu)

        old = span(main, 31371, 31539)          # mission 7 until it is passed
        away = next(o for o in main if o.at == 31539)
        if old[0].name != "SET_INT" or old[2].name != "LOAD_AND_LAUNCH_MISSION_INTERNAL" or away.name != "GOTO":
            raise ValueError("the beginning is not what it should be")
        c = Code(self.script)
        c.add("SET_INT", ON_MISSION, 1)
        c.add("SET_INT", CONTACT_NOW, 0)
        c.add("SET_INT", scm.variable(813), 0)      # the original counts the first mission as done here
        for name in MAP_ICONS:
            c.call(self.routine[name])
        c.add("WAIT", 0)
        c.call(self.routine[WORLD])
        c.add("SET_INT", scm.variable(262), 0)
        c.add("LOAD_MISSION_TEXT", "JER_A1")
        c.add("V0401", 0)
        c.call(self.routine[FILM], 1)
        c.add("SET_INT", s["fresh"], 1)
        c.add("SET_INT", s["seed"], self.seed_key)
        for made in self.extra_new:
            c.add(*made)
        self._go(c, *story.spot(story.FIRST).where, story.spot(story.FIRST).heading)
        c.add("CLEAR_WANTED_LEVEL", PLAYER)
        c.add("SET_INT", ON_MISSION, 0)
        replace(main, old, c.done())

        last = next(o for o in main if o.at == 31625)       # both ways into the game come here. From here on the main script
        if last.name != "GOSUB_FILE" or not leads_to(last, "main_2fba8") or last.labels:    # is the story script: it never returns
            raise ValueError("the main script does not end as expected")
        c = Code(self.script)
        for made in self.extra_start:
            c.add(*made)
        c.add("SET_INT", s["idle"], 0)
        for label in list(self.threads.values()) + self.extra_threads:
            c.add("START_NEW_SCRIPT", label)
        put_before(main, last, c.done())

    # ------------------------------------------------------------ routines everybody uses
    def _shared_routines(self, c: Code) -> None:
        s = self.state
        spot = (s["return_x"], s["return_y"], s["return_z"])

        # before a mission: on foot, and where to wake up if it goes wrong
        c.here(self.begin)
        on_foot = c.label()
        c.test([*PLAYING, ("IS_CHAR_IN_ANY_CAR", PLAYER)], on_foot)
        c.add("WARP_CHAR_FROM_CAR_TO_COORD", PLAYER, *spot)
        c.here(on_foot)
        # the add-on takes the order back when `waking` is 0. 1 = an arrest is looked after in the item script, see world.py
        if self.wake_up == WAKE_MARKER:
            c.add("OVERRIDE_NEXT_RESTART", *spot, s["return_heading"])
            c.add("SET_INT", s["waking"], 2)
        elif self.wake_up == WAKE_HOSPITAL:
            c.add("OVERRIDE_NEXT_RESTART", s["wake_x"], s["wake_y"], s["wake_z"], s["wake_heading"])
            c.add("SET_INT", s["waking"], 1)
        c.add("RETURN")

        # a marker was entered: the screen goes dark
        c.here(self.fade_dark)
        c.add("SET_PLAYER_CONTROL", PLAYER, 0)
        c.add("SET_FADING_COLOUR", 0, 0, 1)
        c.add("DO_FADE", 1500, 0)
        c.add("RETURN")
        c.here(self.wait_dark)
        dark = c.label("dark")
        c.test([("GET_FADING_STATUS",)], dark)
        c.add("WAIT", 0)
        c.add("GOTO", self.wait_dark)
        c.here(dark)
        c.add("RETURN")

        # the hospital and the police station that belong to a marker
        for place, label in self.wakes.items():
            c.here(label)
            group = "wake" if place in story.HOSPITALS else "cell"
            for field, value in zip(("x", "y", "z", "heading"), place):
                c.add("SET_FLOAT", s[f"{group}_{field}"], value)
            c.add("RETURN")

        # Some routines count on variables of their own that are 0 at first
        c.here(self.clean)
        for i in range(FRAME, MOST_LOCALS):
            c.add("SET_INT", scm.local(i), 0)
        c.add("RETURN")

        # leaves whatever house the player is in: what the original does behind each of its doors
        c.here(self.outside)
        street = c.label("street")
        c.test([("NOT IS_INT_EQUAL", INSIDE, 0)], street)
        c.add("GOSUB", self.clean)
        c.call(self.routine[INTERIOR], 0, frame=FRAME)
        c.here(street)
        c.add("RETURN")

        # after a mission: to the place the slot routine chose, or back to the marker if the mission went wrong
        c.here(self.finish)
        end, on_foot, placed, still = (c.label("end") for _ in range(4))
        c.add("SET_DEATHARREST_STATE", 0)
        c.add("SET_INT", ON_MISSION, 1)
        # who died or got busted is at the hospital or the police station
        c.test([("NOT HAS_DEATHARREST_BEEN_EXECUTED",), *PLAYING], end)
        c.add("SET_INT", s["waking"], 0)
        c.test([("NOT IS_INT_EQUAL", s["ending"], DUE)], end)       # it stays black until the closing cutscene
        c.add("SET_PLAYER_CONTROL", PLAYER, 1)
        # the first marker starts its mission again by itself until it is passed, and brings the player back for that
        c.test([is_(s[f"passed_{story.FIRST}"], 1), is_(s["moved"], 1)], end)
        c.add("WAIT", 4000)
        c.test(PLAYING, end)
        c.add("SET_PLAYER_CONTROL", PLAYER, 0)
        c.add("SET_POLICE_IGNORE_PLAYER", PLAYER, 1)
        c.add("SET_EVERYONE_IGNORE_PLAYER", PLAYER, 1)
        c.add("SET_FADING_COLOUR", 0, 0, 1)
        c.add("DO_FADE", 1000, 0)
        c.add("GOSUB", self.wait_dark)
        c.test(PLAYING, end)
        c.add("GOSUB", self.outside)
        c.add("DETACH_CHAR_FROM_CAR", PLAYER)       # some missions strap the player to a vehicle; does nothing otherwise
        c.add("FREEZE_CHAR_POSITION", PLAYER, 0)
        c.test([("IS_CHAR_IN_ANY_CAR", PLAYER)], on_foot)
        c.add("WARP_CHAR_FROM_CAR_TO_COORD", PLAYER, *spot)
        c.add("GOTO", placed)
        c.here(on_foot)
        c.add("SET_CHAR_COORDINATES", PLAYER, *spot)
        c.here(placed)
        c.add("SET_CHAR_HEADING", PLAYER, s["return_heading"])
        c.add("LOAD_SCENE", *spot)
        c.test(PLAYING, still)
        c.add("SWITCH_WIDESCREEN", 0)
        c.add("RESTORE_CAMERA_JUMPCUT")
        c.add("SET_CAMERA_BEHIND_PLAYER")
        c.add("SET_POLICE_IGNORE_PLAYER", PLAYER, 0)
        c.add("SET_EVERYONE_IGNORE_PLAYER", PLAYER, 0)
        c.add("SET_PLAYER_CONTROL", PLAYER, 1)
        c.here(still)
        c.add("DO_FADE", 1000, 1)
        c.here(end)
        c.add("SET_INT", ON_MISSION, 0)     # now the story script puts the world in order
        c.add("RETURN")

    # ------------------------------------------------------------ what a marker gives
    def _slot_routine(self, c: Code, number: int) -> None:
        slot, s = story.SLOT[number], self.state
        contact = story.CONTACT[slot.contact]
        c.here(self.passed[number])
        c.add("SET_INT", s[f"passed_{number}"], 1)
        # the original counts on: the acts, the shops, the gangs and the houses look at its counters
        c.add("SET_INT", CONTACT_NOW, contact.game)
        c.add("SET_INT", scm.variable(COUNTERS + contact.game), slot.place)
        money = slot.money if self.pay else 0
        if number == story.LAST:        # nothing is said: the picture gets black, and the closing cutscene begins
            c.add("SET_INT", s["goal"], 1)
            c.add("SET_INT", s["ending"], DUE)
            c.add("SET_INT", s["moved"], 0)
            c.add("GOSUB", self.fade_dark)
            c.call(self.silent, slot.title, money, frame=self.frames[number])
            c.add("PLAYER_MADE_PROGRESS", 1)
            c.add("RETURN")
            self._silent_reward(c, slot.place)
            return
        c.call(self.routine[REWARD], slot.title, money, frame=self.frames[number])
        c.add("PLAYER_MADE_PROGRESS", 1)
        if self.after == AFTER_ENDING and self.order[number] != number:
            # the player comes out where the original mission of this marker would have ended
            for field, value in zip(("return_x", "return_y", "return_z", "return_heading"), story.ENDINGS[number]):
                c.add("SET_FLOAT", s[field], value)
            c.add("SET_INT", s["moved"], 1)
        elif self.order[number] == story.LAST:
            # it ends on a roof without a way down
            if self.after == AFTER_STAY:
                for field, value in zip(("return_x", "return_y", "return_z", "return_heading"), story.ENDINGS[story.LAST]):
                    c.add("SET_FLOAT", s[field], value)
            c.add("SET_INT", s["moved"], 1)
        c.add("RETURN")

    def _silent_reward(self, c: Code, place: int) -> None:
        """What the original's routine for the reward does, without its text and its tune. 0@ is the mission's name, 1@ the money."""
        dead = c.label("silent")
        c.here(self.silent)
        c.add("CLEAR_PRINTS")
        c.add("CLEAR_HELP")
        c.test([("IS_CHAR_STILL_ALIVE", PLAYER)], dead)
        c.add("ADD_SCORE", PLAYER, scm.local(1))
        c.add("CLEAR_WANTED_LEVEL", PLAYER)
        c.here(dead)
        c.add("REGISTER_MISSION_PASSED", scm.local(0))
        c.call(self.routine[COUNT_ON], CONTACT_NOW, place, frame=2)
        c.add("RETURN")

    # ------------------------------------------------------------ the markers
    def _contact_thread(self, c: Code, contact: story.Contact) -> None:
        """First the script finds out which slot is next and whether it may be played, then it looks after the marker.
        Local variables: 0@ the marker is shown, 1@ the player has been away from it, 2@ the "locked" text was shown,
        3@ the slot, 4@ it is locked, 5@ the icon on the map, 6@ the ring on the ground."""
        s = self.state
        shown, away, told, turn, locked, blip, ring = (scm.local(i) for i in range(7))
        top, busy, closed, elsewhere, hide, again, once_more = (c.label(contact.key) for _ in range(7))
        slots = story.contact_slots(contact.key)
        spots = list(dict.fromkeys(story.spot(slot.number) for slot in slots))
        markers = {spot: c.label(contact.key) for spot in spots}
        first = contact.key == story.SLOT[story.FIRST].contact

        c.here(self.threads[contact.key])
        c.add("SCRIPT_NAME", "AP" + contact.key.upper())
        for mine in (shown, away, told):
            c.add("SET_INT", mine, 0)
        if first:                   # the film ends on this marker: start at once
            c.test([is_(s["fresh"], 1)], top)
            c.add("SET_INT", away, 1)
            c.add("SET_INT", s["fresh"], 0)
        c.here(top)
        c.add("WAIT", 200)
        if first:                   # it was begun and went wrong, perhaps because the player died
            fine = c.label(contact.key)
            c.test([is_(told, TRIED), is_(ON_MISSION, 0), is_(s[f"passed_{story.FIRST}"], 0)], fine)
            c.add("GOTO", again)
            c.here(fine)
        c.test([*PLAYING, is_(ON_MISSION, 0), is_(s["idle"], 1)], busy)
        c.test([is_(ACT, contact.act)], closed)
        c.add("SET_INT", locked, 0)

        for i, slot in enumerate(slots):
            following, go = c.label(contact.key), markers[story.spot(slot.number)]
            c.test([is_(s[f"passed_{slot.number}"], 0)], following)
            asked = [is_(s[f"passed_{need}"], 1) for need in slot.needs
                     if not i or need != slots[i - 1].number]    # the one right before is passed already
            if asked:
                c.test(asked, closed)
            c.add("SET_INT", turn, slot.number)
            kind, count = story.gate_need(self.gate_mode, slot.number, self.free_slots)
            if kind:
                c.test([at_least(s[f"gate_{kind}"], count)], self._locked(locked, go))
            c.add("GOTO", go)
            c.here(following)

        # every slot of this contact is done
        c.add("GOSUB", hide)
        if contact.key == story.SLOT[story.LAST].contact:       # the last marker is passed: the closing cutscene and the credits
            over = c.label("ending")
            c.test([is_(s["ending"], DUE)], over)
            c.add("SET_INT", ON_MISSION, 1)
            c.add("SET_INT", s["ending"], PLAYING_IT)
            c.add("GOSUB", self.fade_dark)
            c.call(self.routine[ENTER], frame=LOCALS)
            c.add("GOSUB", self.wait_dark)
            c.add("LOAD_AND_LAUNCH_MISSION_INTERNAL", story.LAST)
            c.add("GOTO", top)
            c.here(over)
        c.add("TERMINATE_THIS_SCRIPT")
        c.ops += self._late
        self._late = []

        for spot in spots:
            is_open, present, start = (c.label(contact.key) for _ in range(3))
            c.here(markers[spot])
            c.test([is_(locked, 1)], is_open)
            c.add("GOSUB", hide)
            c.add("GOTO", present)
            c.here(is_open)
            c.test([is_(shown, 0)], present)
            c.add("ADD_SPRITE_BLIP_FOR_CONTACT_POINT", *spot.where, spot.sprite or contact.sprite, blip)
            c.add("ADD_SPHERE", *spot.where, 3.0, ring)
            c.add("SET_INT", shown, 1)
            c.here(present)
            home = first and spot == story.spot(story.FIRST)
            c.test([("LOCATE_CHAR_ON_FOOT_2D", PLAYER, *spot.where[:2], 3.0, 3.0, 0)], elsewhere)
            c.test([is_(locked, 1)], start)
            c.test([is_(told, 0)], top)
            c.add("PRINT_HELP", "AP_LOCK")
            c.add("SET_INT", told, 1)
            c.add("GOTO", top)

            c.here(start)
            c.test([is_(away, 1), ("CAN_PLAYER_START_MISSION", PLAYER)], top)
            if home:
                c.here(once_more)
            c.add("SET_INT", ON_MISSION, 1)
            for field, value in zip(("return_x", "return_y", "return_z", "return_heading"), (*spot.where, spot.heading)):
                c.add("SET_FLOAT", s[field], value)
            x, y, _ = spot.where
            c.add("GOSUB", self.wakes[story.nearest(story.HOSPITALS, x, y)])
            c.add("GOSUB", self.wakes[story.nearest(story.POLICE, x, y)])
            c.add("SET_INT_TO_INT", s["slot"], turn)
            c.add("SET_INT", away, 0)
            c.add("GOSUB", hide)        # the next marker of this contact may be somewhere else
            c.call(self.routine[ENTER], frame=LOCALS)
            c.add("SET_INT", CONTACT_NOW, contact.game)
            c.add("GOSUB", self.fade_dark)
            here = [slot for slot in slots if story.spot(slot.number) == spot]
            for slot in here:
                other = c.label(contact.key)
                if slot is not here[-1]:
                    c.test([is_(turn, slot.number)], other)
                self._attempts(c, contact.game, slot.place)
                c.add("PRINT_BIG", slot.title, 1500, 2)
                c.add("GOSUB", self.wait_dark)
                if slot.number == story.FIRST:
                    c.add("SET_INT", told, TRIED)
                c.add("LOAD_AND_LAUNCH_MISSION_INTERNAL", self.order[slot.number])
                c.add("GOTO", top)
                if slot is not here[-1]:
                    c.here(other)

        if first:
            self._once_more(c, story.spot(story.FIRST), told, away, again, once_more, top)
        c.here(elsewhere)    # not at the marker
        c.add("SET_INT", away, 1)
        c.add("SET_INT", told, 0)
        c.add("GOTO", top)
        c.here(busy)
        c.test([is_(ON_MISSION, 1)], top)
        c.add("SET_INT", away, 0)
        c.add("GOTO", top)
        c.here(closed)
        c.add("GOSUB", hide)
        c.add("GOTO", top)
        c.here(hide)
        ready = c.label()
        c.test([is_(shown, 1)], ready)
        c.add("REMOVE_SPHERE", ring)
        c.add("REMOVE_BLIP", blip)
        c.add("SET_INT", shown, 0)
        c.here(ready)
        c.add("RETURN")

    def _once_more(self, c: Code, spot: story.Spot, told: scm.Arg, tries: scm.Arg, again: scm.Label, once_more: scm.Label,
                   top: scm.Label) -> None:
        """The first mission went wrong: it begins again by itself, until it is passed. As in the original the picture
        gets black, stays so until somebody who died is back, and the mission begins behind it."""
        dead, dark, gone, back, on_foot, placed, standing = (c.label("again") for _ in range(7))
        c.here(again)
        c.add("CLEAR_HELP")
        c.test([*PLAYING], dead)
        c.add("WAIT", 3000)     # so long can be read what went wrong
        c.test([is_(ON_MISSION, 0), is_(self.state["idle"], 1)], top)
        c.test([*PLAYING], dead)
        c.add("SET_PLAYER_CONTROL", PLAYER, 0)
        c.add("GOTO", dark)
        c.here(dead)
        c.add("WAIT", 1000)
        c.here(dark)
        c.add("SET_FADING_COLOUR", 0, 0, 1)
        c.add("DO_FADE", 1000, 0)
        c.add("GOSUB", self.wait_dark)
        c.here(gone)            # the game brings the player back meanwhile, and wants to show the hospital
        c.add("SET_FADING_COLOUR", 0, 0, 1)
        c.test([*PLAYING, is_(self.state["idle"], 1)], back)
        c.add("DO_FADE", 0, 0)
        c.add("SET_INT", ON_MISSION, 1)     # nobody else may begin something now
        c.add("SET_PLAYER_CONTROL", PLAYER, 0)
        c.add("GOSUB", self.wait_dark)
        c.add("GOSUB", self.outside)
        c.add("DETACH_CHAR_FROM_CAR", PLAYER)
        c.add("FREEZE_CHAR_POSITION", PLAYER, 0)
        c.test([("IS_CHAR_IN_ANY_CAR", PLAYER)], on_foot)
        c.add("WARP_CHAR_FROM_CAR_TO_COORD", PLAYER, *spot.where)
        c.add("GOTO", placed)
        c.here(on_foot)
        c.add("SET_CHAR_COORDINATES", PLAYER, *spot.where)
        c.here(placed)
        c.add("SET_CHAR_HEADING", PLAYER, spot.heading)
        c.add("CLEAR_WANTED_LEVEL", PLAYER)
        c.add("SET_CHAR_HEALTH", PLAYER, 100)
        c.add("LOAD_SCENE", *spot.where)
        c.test(PLAYING, top)
        c.add("SWITCH_WIDESCREEN", 0)
        c.add("RESTORE_CAMERA_JUMPCUT")
        c.add("SET_CAMERA_BEHIND_PLAYER")
        c.add("SET_PLAYER_CONTROL", PLAYER, 1)
        c.add("SET_INT", ON_MISSION, 0)
        c.add("SET_INT", tries, 0)
        c.here(standing)        # the player has to stand on the ground; not longer than two seconds
        c.add("WAIT", 100)
        c.test(PLAYING, top)
        c.test([("NOT CAN_PLAYER_START_MISSION", PLAYER), ("NOT IS_INT_GREATER", tries, 20)], once_more)
        c.add("ADD_INT", tries, 1)
        c.add("GOTO", standing)
        c.here(back)
        c.add("WAIT", 0)
        c.add("GOTO", gone)

    @staticmethod
    def _attempts(c: Code, game: int, place: int) -> None:
        """The original's note of how often the same mission was tried in a row; some missions leave out a film then."""
        who, which, tries = (scm.variable(i) for i in (824, 825, 826))
        same = c.label("again")
        c.test([("NOT IS_INT_EQUAL", who, game), ("NOT IS_INT_EQUAL", which, place)], same, any_of=True)
        c.add("SET_INT", who, game)
        c.add("SET_INT", which, place)
        c.add("SET_INT", tries, 0)
        c.here(same)

    def _locked(self, locked: scm.Arg, go: scm.Label) -> scm.Label:
        """A side way that notes that the marker is locked and goes on to it. It is written behind the slots."""
        key = (id(go),)
        if self._late and self._late_key == key:
            return self._late[-2].labels[0]
        side = Code(self.script)
        label = side.here(side.label("locked"))
        side.add("SET_INT", locked, 1)
        side.add("GOTO", go)
        self._late, self._late_key = self._late + side.done(), key
        return label

    def _users_of_ours(self) -> List[scm.Op]:
        """The instructions of the original that use the variables that are ours. They belong to parts for the developers, which
        are taken out: _check looks for them again."""
        found: List[scm.Op] = []
        for part in [self.script.main] + self.script.missions:
            for o in part:
                for a in o.args:
                    index = a.value if a.kind == scm.GLOBAL else a.value[0] if a.kind == scm.GLOBALS else -1
                    if FREE[0] <= index < self.state.end or a.kind == scm.GLOBALS and index <= FREE[0] < index + a.value[2]:
                        found.append(o)
        return found

    def _check(self) -> None:
        """No old way into a story mission may be left, and every mission has to be started exactly once."""
        started: List[int] = []
        for part in [self.script.main] + self.script.missions:
            started += [o.args[0].value for before, o in zip(part, part[1:])
                        if o.name == "LOAD_AND_LAUNCH_MISSION_INTERNAL" and o.args[0].value in story.SLOT
                        and not (o.args[0].value == CONCERT and _global(before) == WATCHED.value)]
            for o in part:
                if id(o) in self._foreign:
                    raise ValueError(f"one of our variables is used by the original: {o}")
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
