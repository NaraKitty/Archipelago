"""Rebuilds the story part of MAIN.SCM: random missions behind the normal markers, gates, an open map.

How it works
  * The intro stays as it is: the films and the ride to the hotel. Before the ride the whole map is opened. The marker in
    the hotel is the first one that starts a random mission; "An Old Friend", the film there, is a mission like all others.
  * Every contact gets one new script. It looks up the contact's next slot, checks what the slot needs and
    starts the mission the shuffle put there. The telephone calls that led from one to the next are gone.
  * Every story mission gets a frame around it: "go to where this mission normally begins" before it and
    "come back to the marker" after it. The frame also repairs what a mission leaves behind (the yacht, the
    mansion's doors), so that the others can be played in any order.
  * What a mission does when it is passed is split. Its own tidying up stays with it. The progress (passed flag,
    money, new shops, parked cars, clothes) belongs to the slot and is moved to `_slot_routine`.
"""
from typing import Dict, List, Sequence, Set, Tuple

if __package__:
    from .. import catalogue, story
    from . import scm
else:
    import catalogue
    import story
    import scm

from_op = scm.op
PLAYER, CHAR, ON_MISSION = scm.variable(2), scm.variable(3), scm.variable(313)
CONTACT_BLIPS = {c.blip_variable for c in story.CONTACTS}

# ---------------------------------------------------------------- the new variables
STATE_FIELDS = (
    # all up to held_... are read or written by the add-on (struct own, runtime/addon.c): keep their order
    ["items", "seed", "goal", "slot", "alive", "dead", "order", "order_value", "order_extra", "order_model", "riot", "layout", "wide", "ride_tool", "ride_model", "ride_parked", "shop_gun", "look", "held_health", "held_armour", *(f"held_gun_{i}" for i in range(48)), "ending",
     "return_x", "return_y", "return_z", "return_heading", "wake_x", "wake_y", "wake_z", "wake_heading",
     "cell_x", "cell_y", "cell_z", "cell_heading", "waking", "moved", "dark", "message", "weather_until", "dress"]
    + ["gate_story"] + [f"upgrade_{i}" for i in range(len(catalogue.UPGRADES))] + [f"gate_{c.key}" for c in story.CONTACTS]
    + [f"ride_{n}" for n in ("car", "old", "x", "y", "z", "turn", "health", "count")]       # patching/rides.py
    + [f"bought_{p.number}" for p in story.PROPERTIES]
    + list(catalogue.OWN_COUNTERS))
# Where the player is after a mission that was passed
AFTER_ENDING, AFTER_MARKER, AFTER_STAY = "original_ending", "marker", "stay"
WAKE_HOSPITAL, WAKE_MARKER, WAKE_NEAREST = "hospital", "marker", "nearest"
GRANTS = 48         # things an item switches on (hideout weapons and the like)
CHECK_WORDS = 24    # bits for things the add-on sees itself (picked up pickups)

DUE, PLAYING = 1, 2      # the state "ending": the last marker is passed, the closing cutscene and the credits play
NO_FIRST_FILM = {67, 68, 69, 70, 71, 72, 73, 74}    # missions that start without a film
CAB_MISSIONS = {72, 73, 74}
CAB = 216
INSIDE_MANSION = {31, 32, 52}       # missions that go on in rooms the player only gets with the mansion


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


def flag_of(_state: State, number: int) -> scm.Arg:
    return scm.variable(story.SLOT[number].flag)


# ---------------------------------------------------------------- taking a mission's passed part to pieces
_PROGRESS = {"PLAY_MISSION_PASSED_TUNE", "ADD_SCORE", "CLEAR_WANTED_LEVEL", "REGISTER_MISSION_PASSED", "PLAYER_MADE_PROGRESS",
             "ADD_NUMBER_OF_ASSASSINATIONS", "SET_MAX_WANTED_LEVEL"}
_REWARDS = {"SET_ZONE_CIVILIAN_CAR_INFO", "SET_ZONE_PED_INFO", "SET_ZONE_CAR_INFO", "CREATE_CLOTHES_PICKUP", "SWITCH_CAR_GENERATOR",
            "CHANGE_GARAGE_TYPE", "CREATE_PICKUP", "CREATE_PICKUP_WITH_AMMO", "CREATE_PROTECTION_PICKUP", "ADD_PORN_LEAFLET_TO_RUBBISH",
            "SET_PLAYER_HAS_MET_DEBBIE_HARRY", "START_NEW_SCRIPT", "SET_THREAT_FOR_PED_TYPE", "CLEAR_THREAT_FOR_PED_TYPE",
            "SET_ALLOW_HURRICANES", "ADD_VAL_TO_INT_VAR"}
_STOCK = {867, 868, 874, 847, 848, 855, 856, 902, 903, 904, 905, 906, 907,      # what the weapon and tool shops sell
          1252, 1253, 1254, 1255, 1256, 1257, 1259, 1263, 1264, 1265,           # clothes that lie ready
          633, 623, 642}                                                        # businesses that pay
_STORY_FLAGS = {s.flag for s in story.SLOTS}
_DOORS = {1774, 1775, 1776, 1001}       # the mansion: roof gate, closed door, open door, who may go in
_OLD_THREADS = {"LAW1", "LAW2", "LAW3", "LAW4", "GEN1", "GEN2", "GEN3", "GEN4", "GEN5", "BAR1", "BAR2", "BAR3", "BAR4", "BAR5", "KEN1",
                "SER1", "SER2", "SER3", "BANK1", "BANK2", "BANK3", "BANK4", "PHI1", "PHI2", "PORN1", "PORN2", "PORN3", "PORN4", "PRO1",
                "PRO2", "PRO3", "COU1", "COU2", "FIN1", "FIN2", "BIK1", "BIK2", "BIK3", "CUB1", "CUB2", "CUB3", "CUB4", "HAT1", "HAT2",
                "HAT3", "ROC1", "ROC2", "ROC3", "ASSIN_1", "ASSIN_2", "ASSIN_3", "ASSIN_4", "ASSIN_5", "TWAR1", "TWAR2", "TWAR3",
                "HOT", "CELL"}

# Parts that go: films about what the player has won (somebody else may have won it). The credits: see `_ending`.
# The numbers count from the start of the mission. At both ends of each part the screen is dark or nothing has changed.
_CUTS = {16: (0x2f25, 0x2f38), 24: (0x5b54, 0x5cea), 26: (0x190f, 0x1a65), 30: (0x2805, 0x2922), 31: (0x16da, 0x1b06),
         33: (0x2b72, 0x2c5f), 74: (0x130a, 0x1462)}
_FOR_SALE = (0x16da, 0x18c2)        # in "Shakedown": the businesses are offered
_KEEPS = {13: (), 52: ("CLEAR_THREAT_FOR_PED_TYPE",)}       # rewards by name that belong to the mission itself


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


def beginning(mission: List[scm.Op]) -> int:
    """Where a mission began in the original file. Instructions that were added to it have no place there."""
    return next(o.at for o in mission if o.at >= 0)


def span(mission: List[scm.Op], ends: Sequence[int], base: int = -1) -> List[scm.Op]:
    """The instructions from one place of the original up to another one, counted from the start of the mission."""
    base = beginning(mission) if base < 0 else base
    places = {o.at - base for o in mission}
    if not set(ends) <= places:
        raise ValueError(f"no instruction begins at {[hex(e) for e in ends if e not in places]}")
    return [o for o in mission if ends[0] <= o.at - base < ends[1]]


def _global(o: scm.Op, i: int = 0) -> int:
    return o.args[i].value // 4 if 0 <= i < len(o.args) and o.args[i].kind == scm.GLOBAL else -1


def _is_m_pass(o: scm.Op) -> bool:
    return o.name in ("PRINT_WITH_NUMBER_BIG", "PRINT_BIG") and o.args[0].value in ("M_PASS", "M_PASSN")


def _is_contact_blip(o: scm.Op) -> bool:
    return (o.name.startswith(("ADD_SPRITE_BLIP", "ADD_SHORT_RANGE")) and _global(o, len(o.args) - 1) in CONTACT_BLIPS
            or o.name in ("REMOVE_BLIP", "CHANGE_BLIP_DISPLAY") and _global(o) in CONTACT_BLIPS)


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


def _names(main: List[scm.Op]) -> Dict[int, str]:
    """For every label of the main script the name the script gives itself there."""
    found: Dict[int, str] = {}
    waiting: List[scm.Label] = []
    for o in main:
        waiting += o.labels
        if o.name == "SCRIPT_NAME":
            found.update({id(label): o.args[0].value for label in waiting})
        if o.name in ("SCRIPT_NAME", "RETURN", "TERMINATE_THIS_SCRIPT", "GOTO"):
            waiting = []
    return found


# ---------------------------------------------------------------- everything together
class StoryPatch:
    """order: slot number -> number of the mission that is played there."""

    def __init__(self, script: scm.Script, order: Dict[int, int], gate_mode: int = story.GATE_OFF, free_slots: int = 1,
                 pay: bool = True, after: str = AFTER_ENDING, wake_up: str = WAKE_HOSPITAL,
                 seed_key: int = 0, new_looks: bool = False) -> None:
        if sorted(order) != sorted(story.SLOT) or sorted(order.values()) != sorted(story.SLOT):
            raise ValueError("the order has to hold every story mission once")
        if after not in (AFTER_ENDING, AFTER_MARKER, AFTER_STAY):
            raise ValueError(after)
        if wake_up not in (WAKE_HOSPITAL, WAKE_MARKER, WAKE_NEAREST):
            raise ValueError(wake_up)
        self.script, self.order, self.pay, self.after, self.wake_up = script, dict(order), pay, after, wake_up
        self.gate_mode, self.free_slots, self.seed_key, self.new_looks = gate_mode, free_slots, seed_key, new_looks
        self.state = State(script)
        self.slot_of = {mission: slot for slot, mission in order.items()}
        self.threads_named = _names(script.main)
        self.bases = {n: beginning(m) for n, m in enumerate(script.missions)}
        s = script
        self.begin, self.finish, self.outside = s.new_label("begin"), s.new_label("finish"), s.new_label("outside")
        self.doors, self.open, self.shut, self.yacht = (s.new_label(n) for n in ("doors", "open", "shut", "yacht"))
        self.fade, self.wait_dark = (s.new_label(n) for n in ("fade", "wait_dark"))
        self.wakes = {place: s.new_label("wake") for place in story.HOSPITALS + story.POLICE}
        self.passed = {n: s.new_label(f"passed{n}") for n in story.SLOT}
        self.threads = {c.key: s.new_label(f"contact_{c.key}") for c in story.CONTACTS}
        self.rewards: Dict[int, List[scm.Op]] = {n: [] for n in story.SLOT}
        self.extra_start: List[tuple] = []      # instructions other modules want in the start script
        self.extra_threads: List[scm.Label] = []
        self._late: List[scm.Op] = []
        self._late_key: tuple = ()

    # ------------------------------------------------------------ the work
    def apply(self) -> State:
        self._opening = self._open_map()
        self._forget_the_storm()
        self._yacht_ops = [scm.Op(o.code, list(o.args), ended=o.ended) for o in span(self.script.main, (0xac94, 0xad61), 0)]
        self._hotel()
        self._guide()
        for number in story.SLOT:
            if number != 2:
                self._split(number)
        for number in story.SLOT:
            self._frame(number)
        self._old_ways()
        self._purchases()
        self._start_script()
        code = Code(self.script)
        self._shared_routines(code)
        for number in story.SLOT:
            self._slot_routine(code, number)
        for contact in story.CONTACTS:
            self._contact_thread(code, contact)
        self.script.main += code.done()
        prune(self.script)
        self._wait_for_the_film()
        self._check()
        return self.state

    # ------------------------------------------------------------ the missions
    def _is_old_thread(self, o: scm.Op) -> bool:
        return o.name == "START_NEW_SCRIPT" and self.threads_named.get(id(o.args[0].value)) in _OLD_THREADS

    def _split(self, number: int) -> None:
        """Leaves the mission its own tidying up. What the player earns goes to self.rewards."""
        mission, slot = self.script.missions[number], story.SLOT[number]
        part = passed_part(mission)
        inside, ending = [mission[i] for i in part], mission[part.stop]
        doomed: List[scm.Op] = []
        rewards = self.rewards[number]
        if number in _CUTS:
            doomed += span(mission, _CUTS[number])
        if number == 31:
            rewards += span(mission, _FOR_SALE)
        if number == 35:        # nothing but the film about the print works
            rewards += [o for o in inside if o.name in ("CREATE_PROTECTION_PICKUP", "ADD_VAL_TO_INT_VAR")]
            doomed += inside
        elif number == 51:
            doomed += [o for o in inside if o.name in ("REMOVE_PICKUP", "CREATE_PROTECTION_PICKUP")]
        elif number == 52:      # the helicopter: worked out again in `_slot_routine`
            first = next(i for i, o in enumerate(inside) if _global(o) == 2084) - 1
            doomed += inside[first:]
        elif number == 59:      # the same for the big gun behind the factory
            first = next(i for i, o in enumerate(inside) if _global(o) == 5685) - 1
            doomed += inside[first:]
        elif number == 13:      # the way to the mainland opens at the start of the game now
            first = next(i for i, o in enumerate(inside) if o.name == "SET_ALLOW_HURRICANES")
            doomed += inside[first:]
        for i, o in enumerate(inside):
            if o.name == "IS_GERMAN_GAME":      # two versions of the next marker
                doomed += inside[i - 1:i + 5]
            elif (o.name in _PROGRESS or _is_m_pass(o) or self._is_old_thread(o)
                  or o.name == "SET_VAR_INT" and _global(o) in _STORY_FLAGS):
                doomed.append(o)
            elif _global(o, len(o.args) - 1) in _DOORS or _global(o) in _DOORS:
                doomed.append(o)
        gone = {id(o) for o in doomed}
        cut = span(mission, _CUTS[number]) if number in _CUTS and number != 31 else []
        for o in [o for o in cut if o not in inside] + inside:
            if id(o) in gone and o not in cut:
                continue
            wanted = o.name in _REWARDS and o.name not in _KEEPS.get(number, ()) or o.name == "SET_VAR_INT" and _global(o) in _STOCK
            if o.name == "ADD_VAL_TO_INT_VAR" and _global(o) != 1162:
                raise ValueError(f"mission {number} counts something unknown")
            if wanted and not self._is_old_thread(o):
                rewards.append(o)
        known = {id(o) for o in rewards}
        doomed += [o for o in inside if id(o) in known]
        rewards[:] = [scm.Op(o.code, list(o.args), ended=o.ended) for o in {id(o): o for o in rewards}.values()]

        call = from_op("GOSUB", self.passed[self.slot_of[number]])
        mission.insert(mission.index(ending), call)
        call.labels, ending.labels = ending.labels, []
        drop(mission, doomed)
        early = [o for o in mission if o.name in ("PLAY_MISSION_PASSED_TUNE", "SET_MAX_WANTED_LEVEL") and
                 (o.name[0] == "P" or o.args[0].value > 4) or _is_m_pass(o)]
        if [o for o in early if o.name != "SET_MAX_WANTED_LEVEL"] or not slot:
            raise ValueError(f"mission {number} still celebrates: {early}")

    def _frame(self, number: int) -> None:
        mission, slot = self.script.missions[number], self.slot_of[number]
        s, number_base = self.state, self.bases[number]
        home, there = story.spot(slot), story.spot(number)
        contact = story.CONTACT[story.SLOT[slot].contact]
        moved = home != there
        if number == 16:        # a while inside the mansion, then the text about it is gone
            pause = next(o for o in mission if o.at - number_base == 0x2f38)
            pause.args = [scm.number(1500)]
        if number == 51:
            self._collector(mission, number_base)
        drop(mission, [o for o in mission if _is_contact_blip(o)])

        # the taxi that waits after a death drives to the marker the player really came from
        rides = [o for o in mission if o.name == "SET_SHORTCUT_DROPOFF_POINT_FOR_MISSION"]
        for o in rides:
            if contact.ride:
                o.args = [scm.real(v) for v in contact.ride]
        if not contact.ride:
            drop(mission, rides)

        first = next(i for i, o in enumerate(mission) if o.name == "GOSUB")
        last = next(i for i, o in enumerate(mission) if o.name == "TERMINATE_THIS_SCRIPT")
        before = Code(self.script)
        before.add("SET_VAR_INT", ON_MISSION, 1)
        before.add("SET_VAR_INT", s["moved"], int(moved and (self.after != AFTER_STAY or number == 16)))
        before.add("GOSUB", self.begin)
        if number == 16:
            before.add("GOSUB", self.shut)
        elif number in INSIDE_MANSION:
            before.add("GOSUB", self.open)
        if moved:
            self._go(before, there)
        if contact.ride and not rides:
            before.add("SET_SHORTCUT_DROPOFF_POINT_FOR_MISSION", *contact.ride)
        if number == 52:        # Sonny's men come for the money; without any the mission is lost at once
            rich = before.label()
            before.test([("NOT IS_SCORE_GREATER", PLAYER, 9999)], rich)
            before.add("ADD_SCORE", PLAYER, 10000)
            before.here(rich)
        if number in (57, 58):  # the factory "Trojan Voodoo" blows up
            whole = before.label()
            before.test([("IS_INT_VAR_EQUAL_TO_NUMBER", flag_of(s, self.slot_of[59]), 1)], whole)
            for o in self.script.missions[59]:
                if o.name == "SWAP_NEAREST_BUILDING_MODEL":
                    *where, was, now = o.args
                    before.add(o.name, *where, now, was)
            before.here(whole)
        if number in CAB_MISSIONS:
            self._cab(before)
        elif number not in NO_FIRST_FILM:
            before.add("SWITCH_STREAMING", 0)

        after = Code(self.script)
        if number == 11:
            after.add("GOSUB", self.yacht)
        after.add("GOSUB", self.finish)

        ending = mission[last]
        front, back = before.done(), after.done()
        if number == story.LAST:
            closing, usual = self._ending(mission)
            front[0].labels.append(usual)
            front = closing + front
        back[0].labels, ending.labels = ending.labels + back[0].labels, []
        front[0].labels, mission[first].labels = mission[first].labels + front[0].labels, []
        mission[last:last] = back
        mission[first:first] = front

    def _ending(self, mission: List[scm.Op]) -> Tuple[List[scm.Op], scm.Label]:
        """The closing cutscene and the credits are for the last marker, whatever is played there; "Keep your Friends Close..." itself
        just ends like any other mission. They stay in its script: it is started once more, and then plays nothing but the ending.
        Returns what comes in front of the mission, and the label of what comes after that."""
        def copy(ops: Sequence[scm.Op]) -> List[scm.Op]:
            if any(o.labels for o in ops) or any(isinstance(a.value, scm.Label) for o in ops for a in o.args):
                raise ValueError("the ending is not what it should be")
            return [scm.Op(o.code, list(o.args), ended=o.ended) for o in ops]

        closing, tidy = span(mission, (0x5966, 0x69e6)), span(mission, (0x692c, 0x69e6))
        people = [o for o in span(mission, (0x59b9, 0x5a27)) if o.name == "DELETE_CHAR"]
        first, last = mission.index(closing[0]), mission.index(closing[-1])
        if (closing[0].name != "MAKE_PLAYER_SAFE_FOR_CUTSCENE" or mission[last + 1].name != "GOTO" or len(people) != 22
                or tidy[0].name != "SWITCH_WIDESCREEN" or sum(o.name == "START_CREDITS" for o in closing) != 1
                or sum(o.name == "LOAD_CUTSCENE" for o in closing) != 1):
            raise ValueError("the ending is not where it should be")

        # the mission: Sonny is dead, the player leaves the house and has passed it
        on = Code(self.script)
        on.add("SET_EVERYONE_IGNORE_PLAYER", PLAYER, 1)
        on.add("GOSUB", self.fade)
        on.add("GOSUB", self.wait_dark)
        slot = self.slot_of[story.LAST]
        stays = self.after == AFTER_STAY or self.after == AFTER_MARKER and story.spot(slot) == story.spot(story.LAST)
        if slot == story.LAST or not stays:     # it stays black: the ending or the way back follows at once, see `finish` and `outside`
            tidy = [o for o in tidy if o.name not in (
                "DO_FADE", "SET_FADING_COLOUR", "SET_PLAYER_CONTROL", "SET_PLAYER_COORDINATES", "SET_PLAYER_HEADING", "LOAD_SCENE",
                "SET_AREA_VISIBLE", "SET_VAR_INT", "SWITCH_RUBBISH", "CLEAR_EXTRA_COLOURS")]
        if slot != story.LAST and not stays:
            tidy.append(scm.op("SET_VAR_INT", self.state["dark"], 1))
        quick = on.done() + copy(span(mission, (0x59a1, 0x59b9))) + people + copy(span(mission, (0x5a27, 0x5a37))) + copy(tidy)
        closing = [o for o in closing if o not in people]
        quick[0].labels, closing[0].labels = closing[0].labels + quick[0].labels, []
        mission[first:last + 1] = quick

        # the ending, in the house
        show, usual, on_foot = (self.script.new_label("ending") for _ in range(3))
        end = Code(self.script)
        end.here(show)
        end.add("LOAD_MISSION_TEXT", "FINALE")
        end.add("SET_POLICE_IGNORE_PLAYER", PLAYER, 1)
        end.test([("IS_PLAYER_IN_ANY_CAR", PLAYER)], on_foot)
        end.add("WARP_PLAYER_FROM_CAR_TO_COORD", PLAYER, *story.ENDINGS[story.LAST][:3])
        end.here(on_foot)
        end.add("GOSUB", self.outside)
        end.add("GOSUB", self.open)
        self._go(end, story.spot(story.LAST))
        for variable, value in ((5012, -1), (5024, 0)):     # the one who stands where the credits look, and the picture they show
            end.add("SET_VAR_INT", scm.variable(variable), value)
        mission += end.done() + closing + [from_op("RETURN")]
        front = Code(self.script)
        front.test([("IS_INT_VAR_EQUAL_TO_NUMBER", self.state["ending"], PLAYING)], usual)
        front.add("SET_VAR_INT", ON_MISSION, 1)
        front.add("GOSUB", show)
        front.add("SET_VAR_INT", self.state["ending"], 0)
        front.add("SET_VAR_INT", self.state["moved"], 0)
        front.add("SET_POLICE_IGNORE_PLAYER", PLAYER, 0)
        front.add("MISSION_HAS_FINISHED")
        for o in mission[:next(i for i, o in enumerate(mission) if o.name == "TERMINATE_THIS_SCRIPT")]:
            if o.name == "MARK_MODEL_AS_NO_LONGER_NEEDED":      # weapons that are loaded in front of the mission, see shuffle.py
                front.add(o.name, *o.args)
        front.add("GOSUB", self.finish)
        front.add("TERMINATE_THIS_SCRIPT")
        return front.done(), usual

    def _go(self, code: Code, spot: story.Spot) -> None:
        x, y, z = spot.where
        if spot.inside == story.MALIBU:
            code.add("SET_VAR_INT", scm.variable(986), 1)
            code.add("SET_AREA_VISIBLE", story.MALIBU)
            code.add("SET_EXTRA_COLOURS", 1, 0)
        elif spot.inside == story.MANSION:
            code.add("SET_VAR_INT", scm.variable(991), 1)
            code.add("SET_AREA_VISIBLE", story.MANSION)
            code.add("SET_EXTRA_COLOURS", 8, 0)
        elif spot.inside == story.HOTEL:
            code.add("SET_VAR_INT", scm.variable(1076), 1)
            code.add("SET_AREA_VISIBLE", story.HOTEL)
            code.add("SET_EXTRA_COLOURS", 3, 0)
        code.add("SET_PLAYER_COORDINATES", PLAYER, x, y, z)
        code.add("SET_PLAYER_HEADING", PLAYER, spot.heading)
        code.add("LOAD_SCENE", x, y, z)

    def _cab(self, code: Code) -> None:
        """The missions of the taxi company begin in one of its cabs, with a talk outside the office."""
        cab, wait, ready = scm.variable(311), code.label("cab"), code.label("cab")
        x, y, z = story.CONTACT["cabs"].spot.where
        code.add("REQUEST_MODEL", CAB)
        code.here(wait)
        code.test([("NOT HAS_MODEL_LOADED", CAB)], ready)
        code.add("WAIT", 0)
        code.add("GOTO", wait)
        code.here(ready)
        code.add("SET_PLAYER_COORDINATES", PLAYER, x + 4.0, y - 4.0, z)
        code.add("CLEAR_AREA", x, y, z, 6.0, 1)
        code.add("CREATE_CAR", CAB, x, y, z, cab)
        code.add("SET_CAR_HEADING", cab, story.CONTACT["cabs"].spot.heading)
        code.add("WARP_PLAYER_INTO_CAR", PLAYER, cab)
        code.add("MARK_CAR_AS_NO_LONGER_NEEDED", cab)
        code.add("MARK_MODEL_AS_NO_LONGER_NEEDED", CAB)
        code.add("SET_VAR_INT", scm.variable(370), 1)
        code.add("SET_PLAYER_CONTROL", PLAYER, 0)
        code.add("SWITCH_WIDESCREEN", 1)
        code.add("SET_FIXED_CAMERA_POSITION", -994.919, 210.472, 15.758, 0.0, 0.0, 0.0)
        code.add("POINT_CAMERA_AT_POINT", -995.722, 210.02, 15.37, 2)
        code.add("DO_FADE", 1000, 1)

    def _collector(self, mission: List[scm.Op], base: int) -> None:
        """Cap the Collector: the original only sends the collectors to businesses that pay already. Here none of them
        may, so they go to all six, but only a business that pays gets its cash back afterwards."""
        pays = {4914: 612, 4915: 623, 4916: 607, 4917: 642, 4918: 628, 4919: 633}
        start = [o for o in mission if o.name == "IS_INT_VAR_EQUAL_TO_NUMBER" and _global(o) in pays.values() and o.at - base < 0x926]
        if len(start) != 6:
            raise ValueError("the collectors' places are not where they should be")
        for o in start:
            o.args = [ON_MISSION, scm.number(1)]
        tests = [i for i, o in enumerate(mission) if o.name == "IS_INT_VAR_EQUAL_TO_NUMBER" and _global(o) in pays
                 and 0x2441 <= o.at - base < 0x2543]
        if len(tests) != 6 or any(mission[i - 1].name != "ANDOR" or mission[i - 1].args[0].value for i in tests):
            raise ValueError("the collectors' cash is not where it should be")
        for i in reversed(tests):
            mission[i - 1].args = [scm.number(1)]
            mission.insert(i, scm.op("IS_INT_VAR_EQUAL_TO_NUMBER", scm.variable(pays[_global(mission[i])]), 1))
        # the print works belong to the passed part in the original
        own = Code(self.script)
        skip = own.label()
        own.test([("IS_INT_VAR_EQUAL_TO_NUMBER", scm.variable(273), 1)], skip)
        own.add("REMOVE_PICKUP", scm.variable(637))
        own.add("CREATE_PROTECTION_PICKUP", *(scm.variable(v) for v in (549, 550, 551, 636, 636, 637)))
        own.here(skip)
        call = mission[passed_part_of_patched(mission, self.passed[self.slot_of[51]])]
        i = mission.index(call)
        made = own.ops
        made[0].labels, call.labels = call.labels, [skip]
        mission[i:i] = made

    # ------------------------------------------------------------ the old ways into the missions
    def _old_ways(self) -> None:
        """No old marker script starts any more, and nobody rings."""
        main = self.script.main
        drop(main, [o for o in main if self._is_old_thread(o)])
        for number, mission in enumerate(self.script.missions):
            if number not in story.SLOT:
                drop(mission, [o for o in mission if self._is_old_thread(o)])

    def _hotel(self) -> None:
        """"An Old Friend" is one long film and has none of the parts other missions have. It gets them here."""
        hotel, number = self.script.missions[2], 2
        start, name = hotel[:2]
        ending = hotel[-3:]
        if [o.name for o in (start, name, *ending)] != ["SET_VAR_INT", "SCRIPT_NAME", "MISSION_HAS_FINISHED", "TERMINATE_THIS_SCRIPT",
                                                        "RETURN"] or ending[1].labels:
            raise ValueError("the hotel is not what it should be")
        doomed = [o for o in hotel if self._is_old_thread(o) or o.name in ("TERMINATE_ALL_SCRIPTS_WITH_THIS_NAME", "PLAYER_MADE_PROGRESS")
                  or o.name == "SET_VAR_INT" and _global(o) in _STORY_FLAGS]
        if len(doomed) != 4:
            raise ValueError("the hotel does not lead to the lawyer as it should")
        drop(hotel, doomed)
        done = next(o for o in hotel[2:] if o.name == "SET_VAR_INT" and _global(o) == 313)
        hotel.insert(hotel.index(done), from_op("GOSUB", self.passed[self.slot_of[number]]))
        play = self.script.new_label("play")
        hotel.remove(ending[1])
        hotel[2].labels.append(play)
        hotel[2:2] = [from_op("GOSUB", play), ending[1]]

    def _guide(self) -> None:
        """The help at the start of the game leads to the hotel. What it says after the first mission waits for its end."""
        main = self.script.main
        at, = [i for i, o in enumerate(main) if o.name == "IS_INT_VAR_EQUAL_TO_NUMBER" and _global(o) == 46 and o.args[1].value == 0]
        if main[at - 1].name != "ANDOR" or main[at - 1].args[0].value or main[at + 1].name != "GOTO_IF_FALSE":
            raise ValueError("the help is not what it should be")
        main[at - 1].args = [scm.number(1)]
        main.insert(at + 1, scm.op("IS_INT_VAR_EQUAL_TO_NUMBER", ON_MISSION, 0))

    def _purchases(self) -> None:
        for p in story.PROPERTIES:
            mission = self.script.missions[p.number]
            drop(mission, [o for o in mission if _is_contact_blip(o)])
            i = next(i for i, o in enumerate(mission) if o.name == "SCRIPT_NAME")
            mission.insert(i + 1, scm.op("SET_VAR_INT", self.state[f"bought_{p.number}"], 1))
        self._ice_cream_factory()

    def _ice_cream_factory(self) -> None:
        """Saving at Cherry Popper is known to damage a save now and then in this version of the game. Nobody has written down
        why. Two things are only there: buying it leaves the factory's door lying about as an object that belongs to nobody,
        and saving throws such objects away; and the player is saved in the middle of the building. So the door is deleted at
        once, and the player is taken to where the game puts them afterwards before the save is written."""
        mission = self.script.missions[39]
        doors = [o for o in mission if o.name == "MARK_OBJECT_AS_NO_LONGER_NEEDED"]
        main = self.script.main
        start = next(i for i, o in enumerate(main) if o.name == "SCRIPT_NAME" and o.args[0].value == "PSAVE7")
        save = next(i for i in range(start, start + 40) if main[i].name == "GOSUB")
        leave = [o for o in main[save:save + 9] if o.name in ("CLEAR_AREA", "SET_PLAYER_COORDINATES")]
        if len(doors) != 1 or [o.name for o in leave] != ["CLEAR_AREA", "SET_PLAYER_COORDINATES"]:
            raise ValueError("the ice cream factory is not what it should be")
        new = scm.op("DELETE_OBJECT", doors[0].args[0])
        doors[0].code, doors[0].args, doors[0].junk = new.code, new.args, {}
        first, labels = main[save], main[save].labels
        early = [scm.op(o.name, *o.args) for o in leave]
        early[0].labels, first.labels = labels, early[0].labels
        main[save:save] = early

    def _wait_for_the_film(self) -> None:
        """MAKE_PLAYER_SAFE_FOR_CUTSCENE tells the game that a film is on, long before one is loaded. Until it ends, no
        animations are loaded. A random van, bike or bather brings some of its own, so a script that waits for one before its
        film would wait for ever. Loading a film does all the rest of that command, and its end gives the controls back."""
        found = [o for part in (self.script.main, *self.script.missions) for o in part if o.name == "MAKE_PLAYER_SAFE_FOR_CUTSCENE"]
        if not 10 < len(found) < 21:
            raise ValueError(f"the films start in another way than expected ({len(found)})")
        for o in found:
            new = scm.op("SET_PLAYER_CONTROL", o.args[0], 0)
            o.code, o.args, o.junk = new.code, new.args, {}

    # ------------------------------------------------------------ the start of the game
    def _open_map(self) -> List[scm.Op]:
        """What the original does when the mainland opens ("Phnom Penh '86") and when Starfish Island does."""
        mission = self.script.missions[13]
        part = [mission[i] for i in passed_part(mission)]
        first = next(i for i, o in enumerate(part) if o.name == "SET_ALLOW_HURRICANES")
        names = ("SET_ALLOW_HURRICANES", "ADD_HOSPITAL_RESTART", "ADD_POLICE_RESTART", "SWITCH_PED_ROADS_ON", "SWITCH_ROADS_ON",
                 "DELETE_OBJECT", "CREATE_OBJECT_NO_OFFSET", "DONT_REMOVE_OBJECT", "SWITCH_CAR_GENERATOR")
        found = [o for o in part[first:] if o.name in names]
        island = span(self.script.main, (0x23e8d, 0x23eed), 0)
        if len(found) != 29 or [o.name for o in island] != ["SWITCH_PED_ROADS_ON", "SWITCH_ROADS_ON", "DELETE_OBJECT",
                                                            "CREATE_OBJECT_NO_OFFSET", "DONT_REMOVE_OBJECT"]:
            raise ValueError(f"the map does not open as it should ({len(found)})")
        waking = [tuple(round(a.value, 1) for a in o.args) for o in found if o.name.endswith("_RESTART")]
        if sorted(waking) != sorted(story.HOSPITALS[2:] + story.POLICE[2:]):
            raise ValueError("the hospitals are not where they should be")
        return [scm.Op(o.code, list(o.args)) for o in island + found]

    def _forget_the_storm(self) -> None:
        """In the original the bridges are closed until "Phnom Penh '86" is passed. Until then the ambulance, the fire
        engine and the police only drive on the beach side. Here the bridges are open, so nothing may ask for that."""
        asked = [o for part in (self.script.main, *(self.script.missions[n] for n in (76, 77, 78))) for o in part
                 if o.name == "IS_INT_VAR_EQUAL_TO_NUMBER" and _global(o, 0) == 236 and o.args[1].value == 0]
        news = [o for o in self.script.main if o.name == "PRINT_HELP" and o.args[0].value == "BRID_OP"]
        if len(asked) != 6 or len(news) != 1:
            raise ValueError("the bridges are looked after in another way than expected")
        for o in asked:
            o.args[1] = scm.number(-1)          # never
        drop(self.script.main, news)

    def _open_gates(self) -> List[scm.Op]:
        """The film studio's gates open when it is bought, the golf club's in "Four Iron". There are things to find behind
        both, so here they are open from the start."""
        studio = self.script.missions[38]
        gates = [o for o in studio if _global(o, len(o.args) - 1) in (261, 262, 263, 264, 1797, 1798)]
        club = [o for o in self.script.missions[18] if _global(o, len(o.args) - 1) == 1808]
        if [o.name for o in gates] != ["DELETE_OBJECT", "DELETE_OBJECT", "CREATE_OBJECT_NO_OFFSET", "DONT_REMOVE_OBJECT",
                                       "CREATE_OBJECT_NO_OFFSET", "DONT_REMOVE_OBJECT", "DELETE_OBJECT", "CREATE_OBJECT_NO_OFFSET",
                                       "DONT_REMOVE_OBJECT"] or [o.name for o in club] != [
                                           "DELETE_OBJECT", "CREATE_OBJECT_NO_OFFSET", "DONT_REMOVE_OBJECT"]:
            raise ValueError("the gates do not open as they should")
        copies = [scm.Op(o.code, list(o.args)) for o in gates + club]
        drop(studio, gates)
        return copies

    def _start_script(self) -> None:
        """The intro stays as it is. Between its films and the ride to the hotel the screen is black: there the map is opened,
        and the scripts start that look after items."""
        c, v, intro = Code(self.script), scm.variable, self.script.missions[1]
        ride = span(intro, (0x2e22, 0x386b))
        if ride[0].name != "WAIT" or ride[-1].name != "RETURN" or ride[-2].name != "TERMINATE_THIS_SCRIPT":
            raise ValueError("the intro is not what it should be")
        c.ops += self._opening
        c.add("DELETE_OBJECT", v(1772))         # the gate of the taxi company
        c.ops += self._open_gates()
        c.add("SET_VAR_INT", v(85), 1)          # nobody warns of the storm
        c.add("SET_VAR_INT", self.state["seed"], scm.Arg(scm.INT32, self.seed_key))
        for made in self.extra_start:
            c.add(*made)
        for label in list(self.threads.values()) + self.extra_threads:
            c.add("START_NEW_SCRIPT", label)
        i = intro.index(ride[0]) + 1            # nothing jumps to what follows
        if ride[1].labels:
            raise ValueError("the intro is not what it should be")
        intro[i:i] = c.done()

    # ------------------------------------------------------------ routines everybody uses
    def _shared_routines(self, c: Code) -> None:
        s, v = self.state, scm.variable
        spot = (s["return_x"], s["return_y"], s["return_z"])

        # before a mission: out of the car and out of the house, and where to wake up if it goes wrong
        c.here(self.begin)
        on_foot, stay = c.label(), c.label()
        c.test([("IS_PLAYER_PLAYING", PLAYER), ("IS_PLAYER_IN_ANY_CAR", PLAYER)], on_foot)
        c.add("WARP_PLAYER_FROM_CAR_TO_COORD", PLAYER, *spot)
        c.here(on_foot)
        c.test([("IS_INT_VAR_EQUAL_TO_NUMBER", s["moved"], 1)], stay)
        c.add("GOSUB", self.outside)
        c.here(stay)
        if self.wake_up == WAKE_MARKER:
            c.add("OVERRIDE_NEXT_RESTART", *spot, s["return_heading"])
        elif self.wake_up == WAKE_HOSPITAL:     # an arrest is looked after in the item script, see world.py
            c.add("OVERRIDE_NEXT_RESTART", s["wake_x"], s["wake_y"], s["wake_z"], s["wake_heading"])
            c.add("SET_VAR_INT", s["waking"], 1)
        c.add("RETURN")

        # a marker was entered: the screen goes dark
        c.here(self.fade)
        c.add("SET_PLAYER_CONTROL", PLAYER, 0)      # see _wait_for_the_film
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

        # leaves whatever house the player is in
        c.here(self.outside)
        for flag in (985, 986, 987, 988, 989, 990, 991, 1002, 1003, 1076):
            c.add("SET_VAR_INT", v(flag), 0)
        c.add("SET_AREA_VISIBLE", 0)
        c.add("CLEAR_EXTRA_COLOURS", 0)
        c.add("SET_CAR_DENSITY_MULTIPLIER", 1.0)
        c.add("SET_PED_DENSITY_MULTIPLIER", 1.0)
        c.add("SWITCH_RUBBISH", 1)
        c.add("RETURN")

        # the mansion is open for the player who has passed Diaz' last marker
        closed = {1775: next(o for o in self.script.missions[0] if o.name == "CREATE_OBJECT_NO_OFFSET" and _global(o, 4) == 1775),
                  1774: next(o for o in self.script.missions[0] if o.name == "CREATE_OBJECT_NO_OFFSET" and _global(o, 4) == 1774)}

        def gone(handle: int) -> None:
            on = c.label()
            c.test([("DOES_OBJECT_EXIST", v(handle))], on)
            c.add("DELETE_OBJECT", v(handle))
            c.here(on)

        def there(handle: int, *how) -> None:
            on = c.label()
            c.test([("NOT DOES_OBJECT_EXIST", v(handle))], on)
            c.add("CREATE_OBJECT_NO_OFFSET", *how, v(handle))
            c.add("DONT_REMOVE_OBJECT", v(handle))
            c.here(on)
        c.here(self.doors)
        c.test([("IS_INT_VAR_EQUAL_TO_NUMBER", flag_of(s, 16), 1)], self.shut)
        c.here(self.open)
        c.add("SET_VAR_INT", v(1001), 2)
        gone(1774)
        gone(1775)
        there(1776, -122, -378.542, -554.006, 21.96)
        c.add("RETURN")
        c.here(self.shut)
        c.add("SET_VAR_INT", v(1001), 0)
        gone(1776)
        for handle, o in closed.items():
            there(handle, *o.args[:4])
        c.add("RETURN")

        # the yacht sails away in "All Hands On Deck!", but Cortez' marker is on it
        c.here(self.yacht)
        afloat = c.label()
        c.test([("NOT DOES_OBJECT_EXIST", v(714))], afloat)
        c.ops += self._yacht_ops
        c.add("GET_OBJECT_COORDINATES", v(714), v(448), v(449), v(450))
        for model, handle in ((-13, 721), (-14, 720)):
            there(handle, model, v(448), v(449), v(450))
        c.here(afloat)
        c.add("RETURN")

        # after a mission: to the place the slot routine chose, or back to the marker if the mission went wrong
        c.here(self.finish)
        end, on_foot, placed, five, set_level, at_once, free = (c.label("end") for _ in range(7))
        c.add("SET_DEATHARREST_STATE", 0)
        c.add("SET_VAR_INT", ON_MISSION, 1)
        c.add("GOSUB", self.doors)
        c.test([("IS_INT_VAR_EQUAL_TO_NUMBER", flag_of(s, 16), 1)], five)
        c.add("SET_MAX_WANTED_LEVEL", 6)
        c.add("GOTO", set_level)
        c.here(five)
        four = c.label()
        c.test([("IS_INT_VAR_EQUAL_TO_NUMBER", flag_of(s, 9), 1)], four)
        c.add("SET_MAX_WANTED_LEVEL", 5)
        c.add("GOTO", set_level)
        c.here(four)
        c.add("SET_MAX_WANTED_LEVEL", 4)
        c.here(set_level)
        c.test([("IS_PLAYER_PLAYING", PLAYER)], end)
        if self.wake_up != WAKE_NEAREST:
            c.add("CANCEL_OVERRIDE_RESTART")
            c.add("SET_VAR_INT", s["waking"], 0)
        # nobody stays behind the closed doors of the mansion
        c.test([("IS_INT_VAR_EQUAL_TO_NUMBER", flag_of(s, 16), 0), ("IS_INT_VAR_EQUAL_TO_NUMBER", v(991), 1),
                ("IS_INT_VAR_EQUAL_TO_NUMBER", s["moved"], 0)], free)
        for field, value in zip(("return_x", "return_y", "return_z", "return_heading"), story.DOORS[story.MANSION]):
            c.add("SET_VAR_FLOAT", s[field], value)
        c.add("SET_VAR_INT", s["moved"], 1)
        c.here(free)
        c.add("SWITCH_STREAMING", 1)
        c.test([("NOT IS_INT_VAR_EQUAL_TO_NUMBER", s["ending"], DUE)], end)      # it stays black until the closing cutscene
        c.test([("IS_INT_VAR_EQUAL_TO_NUMBER", s["dark"], 0)], at_once)
        c.add("SET_PLAYER_CONTROL", PLAYER, 1)
        # who died or got busted is at the hospital or the police station
        c.test([("NOT HAS_DEATHARREST_BEEN_EXECUTED",), ("IS_INT_VAR_EQUAL_TO_NUMBER", s["moved"], 1)], end)
        c.add("WAIT", 4000)
        c.test([("IS_PLAYER_PLAYING", PLAYER)], end)
        c.here(at_once)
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
        c.add("SWITCH_WIDESCREEN", 0)
        c.add("RESTORE_CAMERA_JUMPCUT")
        c.add("SET_CAMERA_BEHIND_PLAYER")
        c.add("SET_POLICE_IGNORE_PLAYER", PLAYER, 0)
        c.add("SET_EVERYONE_IGNORE_PLAYER", PLAYER, 0)
        c.add("SET_PLAYER_CONTROL", PLAYER, 1)
        c.add("DO_FADE", 1000, 1)
        c.here(end)
        c.add("SET_VAR_INT", s["dark"], 0)
        c.add("SET_VAR_INT", ON_MISSION, 0)
        c.add("RETURN")

    # ------------------------------------------------------------ what a marker gives
    def _slot_routine(self, c: Code, number: int) -> None:
        slot, s, v = story.SLOT[number], self.state, scm.variable
        c.here(self.passed[number])
        c.add("SET_VAR_INT", v(slot.flag), 1)
        if number == story.LAST:        # nothing is said: the picture gets black, and the closing cutscene begins
            c.add("SET_VAR_INT", s["ending"], DUE)
            c.add("SET_VAR_INT", s["moved"], 0)
            c.add("GOSUB", self.fade)
        else:
            c.add("PLAY_MISSION_PASSED_TUNE", 1)
            if self.pay and slot.money:
                c.add("PRINT_WITH_NUMBER_BIG", "M_PASS", slot.money, 5000, 1)
            else:
                c.add("PRINT_BIG", "AP_PASS", 5000, 1)
        if self.pay and slot.money:
            c.add("ADD_SCORE", PLAYER, slot.money)
        c.add("CLEAR_WANTED_LEVEL", PLAYER)
        c.add("REGISTER_MISSION_PASSED", slot.title)
        c.add("PLAYER_MADE_PROGRESS", 1)
        if slot.contact == "phones":
            c.add("ADD_NUMBER_OF_ASSASSINATIONS", 1)
        c.ops += self.rewards[number]
        if number == 59:
            there = c.label()
            c.test([("IS_INT_VAR_EQUAL_TO_NUMBER", v(5685), 0)], there)
            c.add("CREATE_PICKUP_WITH_AMMO", 290, 15, 100, -1184.17, 102.62, 17.5, v(5656))
            c.add("SET_VAR_INT", v(5685), 1)
            c.here(there)
        if number == story.LAST:        # the Hunter at the barracks, or the Apache if the packages brought that already
            other, on = c.label(), c.label()
            c.test([("IS_INT_VAR_EQUAL_TO_NUMBER", v(2084), 0)], other)
            c.add("SWITCH_CAR_GENERATOR", v(1966), 101)
            c.add("SET_VAR_INT", v(2084), 1)
            c.add("GOTO", on)
            c.here(other)
            c.add("SWITCH_CAR_GENERATOR", v(2085), 101)
            c.here(on)
            c.add("SET_VAR_INT", s["goal"], 1)
        elif self.after == AFTER_ENDING and self.order[number] != number or self.after == AFTER_STAY and self.order[number] == 16:
            # the player comes out where the original mission of this marker would have ended
            for field, value in zip(("return_x", "return_y", "return_z", "return_heading"),
                                    story.ENDINGS[number if self.after == AFTER_ENDING else 16]):
                c.add("SET_VAR_FLOAT", s[field], value)
            c.add("SET_VAR_INT", s["moved"], 1)
        c.add("RETURN")

    # ------------------------------------------------------------ the markers
    def _contact_thread(self, c: Code, contact: story.Contact) -> None:
        """First the script finds out which slot is next and whether it may be played, then it looks after the marker.
        Local variables: 0@ the marker is shown, 1@ the player has been away from it, 2@ the "locked" text was shown,
        3@ the slot, 4@ it is locked."""
        s = self.state
        shown, away, told, turn, locked = (scm.local(i) for i in range(5))
        top, busy, closed, elsewhere, hide = (c.label(contact.key) for _ in range(5))
        blip, slots = scm.variable(contact.blip_variable), story.contact_slots(contact.key)
        spots = list(dict.fromkeys(story.spot(slot.number) for slot in slots))
        markers = {spot: c.label(contact.key) for spot in spots}

        c.here(self.threads[contact.key])
        c.add("SCRIPT_NAME", "AP" + contact.key[:5].upper())
        c.add("SET_LVAR_INT", shown, 0)
        c.add("SET_LVAR_INT", away, 0)
        c.add("SET_LVAR_INT", told, 0)
        c.here(top)
        c.add("WAIT", 200)
        c.test([("IS_PLAYER_PLAYING", PLAYER), ("IS_INT_VAR_EQUAL_TO_NUMBER", ON_MISSION, 0)], busy)
        c.add("SET_LVAR_INT", locked, 0)

        for i, slot in enumerate(slots):
            following, go = c.label(contact.key), markers[story.spot(slot.number)]
            c.test([("IS_INT_VAR_EQUAL_TO_NUMBER", flag_of(s, slot.number), 0)], following)
            asked = [("IS_INT_VAR_EQUAL_TO_NUMBER", flag_of(s, need), 1) for need in slot.needs
                     if not i or need != slots[i - 1].number]    # the one right before is passed already
            if slot.buy:
                asked.append(("IS_INT_VAR_EQUAL_TO_NUMBER", s[f"bought_{slot.buy}"], 1))
            if slot.number == story.COLLECTOR:
                asked.append(("IS_INT_VAR_GREATER_OR_EQUAL_TO_NUMBER", scm.variable(1162), story.BUSINESSES_NEEDED))
            if asked:
                c.test(asked, closed)
            c.add("SET_LVAR_INT", turn, slot.number)
            kind, count = story.gate_need(self.gate_mode, slot.number, self.free_slots)
            if kind:
                c.test([("IS_INT_VAR_GREATER_OR_EQUAL_TO_NUMBER", s[f"gate_{kind}"], count)], self._locked(c, locked, go))
            c.add("GOTO", go)
            c.here(following)

        # every slot of this contact is done
        c.add("GOSUB", hide)
        if contact.key in ("malibu", "film", "print", "cabs", "estate"):    # the business stays on the map
            c.add("ADD_SHORT_RANGE_SPRITE_BLIP_FOR_COORD", *contact.spot.where, contact.sprite, blip)
        if contact.key == story.SLOT[story.LAST].contact:       # the last marker is passed: the closing cutscene and the credits
            rest = c.here(c.label("ending"))
            c.add("WAIT", 200)
            c.test([("IS_INT_VAR_EQUAL_TO_NUMBER", s["ending"], DUE), ("IS_PLAYER_PLAYING", PLAYER),
                    ("IS_INT_VAR_EQUAL_TO_NUMBER", ON_MISSION, 0)], rest)
            c.add("SET_VAR_INT", ON_MISSION, 1)
            c.add("SET_VAR_INT", s["ending"], PLAYING)
            c.add("GOSUB", self.fade)
            c.add("GOSUB", self.wait_dark)
            c.add("LOAD_AND_LAUNCH_MISSION_INTERNAL", story.LAST)
            c.add("GOTO", rest)
        else:
            c.add("TERMINATE_THIS_SCRIPT")
        c.ops += self._late
        self._late = []

        for spot in spots:
            phone = scm.variable(spot.phone) if spot.phone else None
            stand = ("LOCATE_STOPPED_PLAYER_ON_FOOT_3D" if phone else
                     "LOCATE_PLAYER_ANY_MEANS_3D" if contact.key in story.BY_CAR else "LOCATE_PLAYER_ON_FOOT_3D")
            is_open, present, start = (c.label(contact.key) for _ in range(3))
            c.here(markers[spot])
            c.test([("IS_INT_LVAR_EQUAL_TO_NUMBER", locked, 1)], is_open)
            c.add("GOSUB", hide)
            if phone:
                c.add("TURN_PHONE_OFF", phone)
            c.add("GOTO", present)
            c.here(is_open)
            c.test([("IS_INT_LVAR_EQUAL_TO_NUMBER", shown, 0)], present)
            c.add("ADD_SPRITE_BLIP_FOR_CONTACT_POINT", *spot.where, contact.sprite, blip)
            c.add("SET_LVAR_INT", shown, 1)
            if contact.key == "kent":       # his marker is the Malibu's door: it stays shut as long as he waits there
                c.add("SET_VAR_INT", scm.variable(996), 1)
            if phone:
                c.add("TURN_PHONE_ON", phone)
            c.here(present)
            c.test([(stand, PLAYER, *spot.where, *spot.reach, 0)], elsewhere)
            c.test([("IS_INT_LVAR_EQUAL_TO_NUMBER", locked, 1)], start)
            c.test([("IS_INT_LVAR_EQUAL_TO_NUMBER", told, 0)], top)
            c.add("PRINT_HELP", "AP_LOCK")
            c.add("SET_LVAR_INT", told, 1)
            c.add("GOTO", top)

            c.here(start)
            c.test([("IS_INT_LVAR_EQUAL_TO_NUMBER", away, 1), ("CAN_PLAYER_START_MISSION", PLAYER)], top)
            c.add("SET_VAR_INT", ON_MISSION, 1)
            for field, value in zip(("return_x", "return_y", "return_z", "return_heading"), self.back(contact, spot)):
                c.add("SET_VAR_FLOAT", s[field], value)
            x, y, _ = spot.where
            c.add("GOSUB", self.wakes[story.nearest(story.HOSPITALS, x, y)])
            c.add("GOSUB", self.wakes[story.nearest(story.POLICE, x, y)])
            c.add("SET_VAR_INT_TO_LVAR_INT", s["slot"], turn)
            if self.new_looks:
                c.add("SET_VAR_INT_TO_LVAR_INT", s["look"], turn)
            c.add("SET_LVAR_INT", away, 0)
            c.add("GOSUB", hide)        # the next marker of this contact may be somewhere else
            if contact.key == "hotel":      # the help at the start of the game has a blip of its own for the hotel
                c.add("REMOVE_BLIP", scm.variable(66))
            if phone:
                c.add("TURN_PHONE_OFF", phone)
            here = [slot for slot in slots if story.spot(slot.number) == spot]
            for slot in here:
                other = c.label(contact.key)
                if slot is not here[-1]:
                    c.test([("IS_INT_LVAR_EQUAL_TO_NUMBER", turn, slot.number)], other)
                c.add("GOSUB", self.fade)
                c.add("PRINT_BIG", slot.title, 15000, 2)
                c.add("GOSUB", self.wait_dark)
                c.add("LOAD_AND_LAUNCH_MISSION_INTERNAL", self.order[slot.number])
                c.add("GOTO", top)
                if slot is not here[-1]:
                    c.here(other)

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
        c.add("SET_LVAR_INT", shown, 0)
        if contact.key == "kent":
            c.add("SET_VAR_INT", scm.variable(996), 0)
        c.here(ready)
        c.add("RETURN")

    def _locked(self, c: Code, locked: scm.Arg, go: scm.Label) -> scm.Label:
        """A side way that notes that the marker is locked and goes on to it. It is written behind the slots."""
        key = (id(go),)
        if self._late and self._late_key == key:
            return self._late[-2].labels[0]
        side = Code(self.script)
        label = side.here(c.label("locked"))
        side.add("SET_LVAR_INT", locked, 1)
        side.add("GOTO", go)
        self._late, self._late_key = self._late + side.done(), key
        return label

    @staticmethod
    def back(contact: story.Contact, spot: story.Spot) -> Sequence[float]:
        """Where the player stands after a mission that went wrong: at the marker, or outside the house it is in."""
        if spot.inside:
            return story.DOORS[spot.inside]
        if contact.key in story.BY_CAR:
            return contact.ride
        return (*spot.where, spot.heading)

    def _check(self) -> None:
        """No old way into a story mission may be left, and every mission has to be started exactly once."""
        started: List[int] = []
        for part in [self.script.main] + self.script.missions:
            started += [o.args[0].value for o in part if o.name == "LOAD_AND_LAUNCH_MISSION_INTERNAL" and o.args[0].value in story.SLOT]
        if sorted(started) != sorted([*story.SLOT, story.LAST]):       # the last one also has the ending
            raise ValueError("some story missions can be started twice or never")


def passed_part_of_patched(mission: List[scm.Op], label: scm.Label) -> int:
    """The place of the call that hands over to the marker's routine."""
    at, = [i for i, o in enumerate(mission) if o.name == "GOSUB" and o.args[0].value is label]
    return at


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
