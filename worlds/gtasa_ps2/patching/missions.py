"""Rebuilds the story part of MAIN.SCM: random missions behind the normal markers, gates, an open map.

How it works
  * The intro films stay. When they end the whole map is opened and the first marker's mission starts.
  * Every contact gets one new script. It looks up the contact's next slot, checks what the slot needs and
    starts the mission the shuffle put there. The telephone calls that led from one to the next are gone.
  * Every story mission gets a frame around it: "go to where this mission normally begins" before it and
    "come back to the marker" after it. The frame also repairs what a mission leaves behind.
  * What a mission does when it is passed is split. Its own tidying up stays with it. The progress (passed flag, money,
    respect, reward pickups, parked cars) belongs to the slot and is written into the mission that is played there.
    What opens a part of the game for everybody (shops, garages, places to save) happens at the start of the game.
  * Some missions of the original are chains: a film or a drive, then a race, then a film. A small script of its own
    (`_chain`) starts the next part. The player is "on a mission" all the time.
"""
from typing import Dict, List, Sequence

if __package__:
    from .. import catalogue, story
    from . import scm
else:
    import catalogue
    import story
    import scm

from_op = scm.op
PLAYER, CHAR, ON_MISSION = scm.variable(2), scm.variable(3), scm.variable(409)
CONTACT_BLIPS = {c.blip_variable for c in story.CONTACTS} | {484, 485, 486, 532, 581, 584, 583}
COUNTERS = {s.counter for s in story.SLOTS} - {0}

# ---------------------------------------------------------------- the new variables
STATE_FIELDS = (
    # all up to guise are read or written by the add-on (struct own, runtime/addon.c): keep their order
    ["items", "seed", "goal", "slot", "alive", "dead", "order", "order_value", "order_extra", "order_model", "riot", "layout", "wide", "ride_model", "ride_parked", "held_health", "held_armour", *(f"held_gun_{i}" for i in range(48)),
     "follow", "rested",                        # the slot that begins by itself, and whether the add-on lets it: see story.FOLLOWED
     "ending",                                  # DUE or PLAYING: the closing cutscenes and the credits
     "guise", "guise_name", "guise_name_2",     # who the player looks like: see world.look_thread
     "return_x", "return_y", "return_z", "return_heading", "wake_x", "wake_y", "wake_z", "wake_heading",
     "cell_x", "cell_y", "cell_z", "cell_heading", "waking", "moved", "message", "weather_until",
     "next", "racing", "raced", "kept", "spare", "height", "speed_x", "speed_y", "speed_z", "jetpacks", "dress", "doors", "car_shop"]
    + [f"{what}_{c.key}" for what in ("shown", "away", "told") for c in story.CONTACTS]
    + ["gate_story"] + [f"upgrade_{i}" for i in range(len(catalogue.UPGRADES))] + [f"gate_{c.key}" for c in story.CONTACTS]
    + [f"ride_{n}" for n in ("car", "old", "x", "y", "z", "turn", "health", "count")]       # patching/rides.py
    + [f"passed_{s.number}" for s in story.SLOTS]
    + list(catalogue.OWN_COUNTERS))
# Where the player is after a mission that was passed
AFTER_ENDING, AFTER_MARKER, AFTER_STAY = "original_ending", "marker", "stay"
WAKE_HOSPITAL, WAKE_MARKER, WAKE_NEAREST = "hospital", "marker", "nearest"
GIRLFRIENDS = 406   # the game's variable with a bit for each one the player has met
GRANTS = 48         # things an item switches on
CHECK_WORDS = 48    # bits for things the add-on sees itself (picked up pickups)

RACE, WU_ZI_MU = 35, 48
FAT, LUNGS = 21, 225                # statistics
TOO_FAT = {81: 0x44, 82: 0x4d}      # where the airstrip missions turn a fat CJ away
NO_BREATH = 0xeb                    # where "Amphibious Assault" has turned CJ away, whose lungs are not trained
RACES = {36: 1, 48: 2, 148: 4}      # the first part of a chain: the number of its race in `next`
CATALINA = 64                       # the counter that Catalina's missions read to choose their films
# The hour a mission is made for. In the original its marker only works at that time.
HOURS = {20: 12, 24: 18, 31: 22, 33: 13, 34: 21, 56: 21, 61: 21, 81: 21, 100: 21}
RECRUITS = {20, 109}                # the player needs two people of his gang
RIOTING = {109, 110, 111, 112}      # these play while the city burns
DUE, PLAYING = 1, 2                 # the state "ending": the last marker is passed, the closing cutscenes and the credits play
BY_THE_BRIDGE = (2422.97, -1607.87, 25.55)      # where the original has the player during its closing cutscenes
LEFT_IN_THE_DARK = {110, 111}       # end with a black screen, because the next part followed at once
CHUTE, CHUTE_FOLD, CHUTE_SCRIPT = 1513, 6, 0    # the state of the game's parachute script: 0 is unused, 6 makes it clear up and end
FREE_FALL, GLIDES, PARACHUTE = 1, 3, 46        # falls, or the parachute is open; the weapon
JUST_DARK = 0x195d0                 # a routine of the main script: the picture gets black where the player is
LOWRIDER = 536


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

    def passed(self, number: int) -> scm.Arg:
        return self[f"passed_{number}"]


# ---------------------------------------------------------------- writing script code
class Code:
    """A list of instructions with labels that can be put in front of the next one."""

    def __init__(self, script: scm.Script) -> None:
        self.script, self.ops, self._next = script, [], []

    def add(self, name: str, *args) -> scm.Op:
        return self.put(from_op(name, *args))

    def put(self, made: scm.Op) -> scm.Op:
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

    def model(self, number: int) -> None:
        """Loads a model and waits for it."""
        wait, ready = self.label("model"), self.label("model")
        self.add("REQUEST_MODEL", number)
        self.here(wait)
        self.test([("NOT HAS_MODEL_LOADED", number)], ready)
        self.add("WAIT", 0)
        self.add("GOTO", wait)
        self.here(ready)

    def done(self) -> List[scm.Op]:
        if self._next:
            raise ValueError("a label is left over at the end")
        return self.ops


# ---------------------------------------------------------------- reading the original
_PROGRESS = {"PLAY_MISSION_PASSED_TUNE", "ADD_SCORE", "CLEAR_WANTED_LEVEL", "REGISTER_MISSION_PASSED", "PLAYER_MADE_PROGRESS",
             "AWARD_PLAYER_MISSION_RESPECT", "SET_GANG_WARS_ACTIVE"}
_OLD_THREADS = {"INT", "SWEET", "CRASH", "RYDER", "SMOKE", "STRAP", "CESAR", "LA1FIN", "BCRASH", "CAT", "TRU", "BCESAR", "GARAGE", "SCRASH",
                "WUZI", "SYND", "STEAL", "ZERO", "DESERT", "CASINO", "VCRASH", "DOC", "HEIST", "MANSION", "GROVE", "RIOT", "INTROST",
                "FLOW", "MOB_LA1", "MOB_CAT", "MOB_SF", "MOB_VEG", "MOB_LA2", "KEYCARD", "LITCAS", "IMPEXPM", "MOB_RAN"}
_OPEN_THREADS = {"TRUCKS", "QUARRYS", "BUY3"}               # side jobs that a mission brings; here they are there from the start
_OPEN_NAMES = {"SWITCH_ENTRY_EXIT", "ACTIVATE_GARAGE"}
_OPEN_FLAGS = {67, 195, 885, 1420, 1869, 1872, 1903, 2163, 2654, 2655}
_OPEN_PICKUPS = {13, 16, 38, 45, 47}                        # the spray can, Emmet's pistol, the places to save
# Of that, what is there from the start even if side content opens with the story: the houses to save in, Emmet's pistol and the
# spray can, which all belong to the open map. Marks on the map, flags and doors.
_ALWAYS_MARKS, _ALWAYS_FLAGS, _ALWAYS_DOORS = {31, 1717, 1730, 1731, 1732, 1733, 1734}, {885, 1420, 1903, 2163}, {"CARLS"}
_SLOT_NAMES = {"CREATE_PICKUP", "CREATE_PICKUP_WITH_AMMO", "CREATE_PROTECTION_PICKUP", "SWITCH_CAR_GENERATOR", "SET_GANG_WEAPONS",
               "SET_RELATIONSHIP", "SET_ZONE_GANG_STRENGTH"}
_SLOT_FLAGS = {816, 2555, 2556, 2557, 7510}
_KEEPS = {12: {"SWITCH_CAR_GENERATOR"}, 109: {"SET_ZONE_GANG_STRENGTH"}}     # these belong to the mission itself
# Films about what the player has won (somebody else may have won it). Counted from the start of the mission; the screen
# is dark at both ends.
_CUTS = {74: (0x6902, 0x69e8), 82: (0x106c, 0x1152)}
SHOPS = ("CARLS", "AMMUN1", "AMMUN2", "AMMUN3", "AMMUN4", "AMMUN5", "BARBERS", "BARBER2", "BARBER3", "FDPIZA", "FDCHICK", "FDBURG",
         "TATTOO", "CSCHP", "CSSPRT", "LACS1", "CLOTHGP", "CSDESGN", "CSEXL", "GYM1", "GYM2", "GYM3", "MADDOGS", "MDDOGS")
GARAGES = ("BODLAWN", "MODLAST", "MDSSFSE", "MDS1SFS", "VECMOD")
# What opens some things that no single mission brings: they ask for a school as well
STREET_RACES, CAR_SHOP, CASINOS = "races", "car shop", "casinos"
# With the story: when the doors open. 0 for the start, CASINOS for the pilot licence.
DOORS = ((0, ("CARLS",)), (12, ("BARBERS", "BARBER2", "BARBER3", "FDPIZA", "FDCHICK", "FDBURG", "TATTOO")), (15, ("GYM1", "GYM2", "GYM3")),
         (16, ("CSCHP", "CSSPRT", "LACS1")), (19, ("BODLAWN", "MODLAST")), (21, ("AMMUN1", "AMMUN2", "AMMUN3", "AMMUN4", "AMMUN5")),
         (47, ("CLOTHGP", "MDSSFSE", "MDS1SFS")), (92, ("CSEXL",)), (102, ("MADDOGS", "MDDOGS")), (CASINOS, ("CSDESGN", "VECMOD")))
DRIVING_LICENCE, PILOT_LICENCE = scm.variable(86), scm.variable(87)
RACES_ARE_ON, CASINOS_ARE_OPEN = scm.variable(1398), scm.variable(1403)     # the game's own notes


def _message(o: scm.Op) -> bool:
    return o.name in ("PRINT_WITH_NUMBER_BIG", "PRINT_BIG") and str(o.args[0].value).startswith("M_PASS")


def passed_parts(mission: List[scm.Op], places: Sequence[scm.Op]) -> List[range]:
    """For every place where a pass is noted the instructions around it, from the start of the routine up to its RETURN."""
    found = []
    for at in [i for i, o in enumerate(mission) if any(o is p for p in places)]:
        first = last = at
        while mission[first - 1].name not in ("RETURN", "TERMINATE_THIS_SCRIPT"):
            first -= 1
        while mission[last].name != "RETURN":
            last += 1
        found.append(range(first, last))
    return found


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


def _blip(o: scm.Op) -> int:
    """The variable of the mark on the map an instruction is about, -1 if it is about something else."""
    if o.name.startswith("ADD_") and "BLIP_FOR" in o.name:
        return _global(o, len(o.args) - 1)
    return _global(o) if o.name in ("REMOVE_BLIP", "CHANGE_BLIP_DISPLAY", "SET_BLIP_ENTRY_EXIT") else -1


def copy(o: scm.Op) -> scm.Op:
    return scm.Op(o.code, list(o.args), ended=o.ended)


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


def put_before(ops: List[scm.Op], place: scm.Op, new) -> None:
    """Writes instructions in front of another one. Jumps to that one lead to the new ones. Labels that stand at the end of the
    new code are put on the old instruction."""
    after: List[scm.Label] = []
    if isinstance(new, Code):
        after, new._next = new._next, []
        new = new.done()
    if not new:
        place.labels += after
        return
    new[0].labels, place.labels = place.labels + new[0].labels, after
    i = next(i for i, o in enumerate(ops) if o is place)
    ops[i:i] = new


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
        self.threads_named = _names(script.main)
        self.thread = {name: label for label_id, name in self.threads_named.items() for label in self._labels(label_id)}
        self.bases = {n: beginning(m) for n, m in enumerate(script.missions)}
        s = script
        self.begin, self.finish, self.outside = s.new_label("begin"), s.new_label("finish"), s.new_label("outside")
        self.fold, self.hold, self.land, self.leave, self.glide = (
            s.new_label(name) for name in ("fold", "hold", "land", "leave", "glide"))
        self.shops, self.wait_dark, self.chain = s.new_label("shops"), s.new_label("wait_dark"), s.new_label("chain")
        self.wakes = {place: s.new_label("wake") for place in story.HOSPITALS + story.POLICE}
        self.marks = s.new_label("markers")
        self.rewards: Dict[int, List[scm.Op]] = {n: [] for n in story.SLOT}
        self.messages: Dict[int, scm.Op] = {}
        self.opening: List[scm.Op] = []
        self.story_locks = False                # True: side content opens where the original opens it
        self.opened: Dict[object, List[scm.Op]] = {}    # then: what a slot opens, and STREET_RACES, CAR_SHOP and CASINOS
        self.opens: Dict[object, scm.Label] = {}
        self.locks = s.new_label("locks")
        self.extra_start: List[tuple] = []      # instructions other modules want in the start script
        self.extra_threads: List[scm.Label] = []
        self._late: List[scm.Op] = []
        self._late_key: tuple = ()

    def _labels(self, wanted: int) -> List[scm.Label]:
        if not hasattr(self, "_by_id"):
            self._by_id = {id(label): label for o in self.script.main for label in o.labels}
        return [self._by_id[wanted]] if wanted in self._by_id else []

    def _main_at(self, place: int) -> scm.Label:
        """The label of an instruction of the original main script."""
        if not hasattr(self, "_by_place"):
            self._by_place = {o.at: o for o in self.script.main if o.at >= 0}
        return self.script.mark(self._by_place[place]) if not self._by_place[place].labels else self._by_place[place].labels[0]

    # ------------------------------------------------------------ the work
    def apply(self) -> State:
        scenes = {story.spot(n).scene: self._main_at(story.spot(n).scene) for n in story.SLOT}
        scenes[0x10245] = self._main_at(0x1035e)        # Catalina's cabin
        scenes[-1] = self._main_at(0x102cf)             # where the player meets her
        scenes[JUST_DARK] = self._main_at(JUST_DARK)
        self.scenes = scenes
        parts = {n: self._split(n) for n in range(11, 113) if n in story.SLOT}
        self._phones_open()
        self.opens = {what: self.script.new_label("opens") for what in self.opened}
        for number, places in parts.items():
            self._hand_over(number, places)
        self._race()
        for number in parts:
            self._frame(number)
        self._stay_dark(next(n for n in parts if self.slot_of[n] == story.LAST))
        self._old_ways()
        self._side_doors()
        self._valet()
        self._purchases()
        self._start_script()
        code = Code(self.script)
        self._shared_routines(code)
        self._chain_thread(code)
        self._marker_thread(code)
        if self.story_locks:
            self._lock_thread(code)
        self.script.main += code.done()
        prune(self.script)
        self._check()
        return self.state

    # ------------------------------------------------------------ the missions
    def _thread_of(self, o: scm.Op) -> str:
        return self.threads_named.get(id(o.args[0].value), "?") if o.name == "START_NEW_SCRIPT" else ""

    def _split(self, number: int) -> List[scm.Op]:
        """Leaves the mission its own tidying up. What the player earns goes to self.rewards, what opens the map to
        self.opening. Returns the instructions in whose place the slot's progress goes."""
        mission = self.script.missions[number]
        places = [o for o in mission if o.name == "REGISTER_MISSION_PASSED"]
        if number == 45:                # a film and a telephone call, not registered in the original
            places = [o for o in mission if o.name == "SET_VAR_INT" and _global(o) == 2163]
        elif number in LEFT_IN_THE_DARK:        # the first two parts of the finale
            places = [o for o in mission if o.name == "ADD_VAL_TO_INT_VAR" and _global(o) == 629]
        if len(places) != {WU_ZI_MU: 2, 36: 0}.get(number, 1):
            raise ValueError(f"mission {number} registers {len(places)} passes")
        inside = [mission[i] for part in passed_parts(mission, places) for i in part]
        if number == WU_ZI_MU:          # the whole mission is one routine
            inside = [o for i, o in enumerate(mission) if any(x is p for x in mission[max(0, i - 6):i + 6] for p in places)]
        if number == 45:
            inside = span(mission, (0x32d, 0x38e))
        cut = span(mission, _CUTS[number]) if number in _CUTS else []
        gone, rewards = {id(o): o for o in cut}, self.rewards[number]
        if number == 74:                # the money of Zero's shop; the film about it is cut
            rewards += [copy(o) for o in mission if _global(o, len(o.args) - 1) == 1908 or o.name == "SET_VAR_INT" and _global(o) == 1907]
            gone.update({id(o): o for o in mission if _global(o, len(o.args) - 1) == 1908})
        keeps = _KEEPS.get(number, set())
        for o in inside:
            if id(o) in gone or o in places or o.name in keeps:
                continue
            thread, target, mark = self._thread_of(o), _global(o), _blip(o)
            if o.name in _PROGRESS:
                fate = None
            elif _message(o):
                self.messages[number] = copy(o)
                fate = None
            elif o.name == "ADD_VAL_TO_INT_VAR" and target in COUNTERS or thread in _OLD_THREADS or mark in CONTACT_BLIPS:
                fate = None
            elif o.name == "SET_INT_STAT" and o.args[0].value == 181 or o.name in ("REMOVE_IPL", "SWITCH_ROADS_ON", "SWITCH_ROADS_OFF"):
                fate = None
            elif o.name == "SET_MAX_WANTED_LEVEL" and o.args[0].kind != scm.LOCAL or o.name == "REMOVE_ALL_CHAR_WEAPONS":
                fate = None
            elif number == 38 and (o.name == "SET_ZONE_GANG_STRENGTH" or target == 816):
                fate = None             # the Ballas take Grove Street: that would close the gang wars for good
            elif thread in _OPEN_THREADS or o.name in _OPEN_NAMES or o.name == "SET_VAR_INT" and target in _OPEN_FLAGS or mark >= 0:
                fate = self._opened_by(number, o)
            elif number == 22 and o.name == "SET_GLOBAL_VAR_BIT_CONST" and target == GIRLFRIENDS and self.story_locks:
                fate = self._opened_by(number, o)       # Denise
            elif number == 14 and o.name == "SET_ZONE_GANG_STRENGTH":
                fate = self.opening
            elif o.name in ("CREATE_PICKUP", "CREATE_PICKUP_WITH_AMMO") and number in _OPEN_PICKUPS or o.name == "REMOVE_PICKUP" and target >= 0:
                fate = self.opening
            elif o.name in _SLOT_NAMES or thread == "TCASH" or o.name == "SET_VAR_INT" and target in _SLOT_FLAGS:
                fate = rewards
            else:
                continue
            gone[id(o)] = o
            if fate is not None:
                fate.append(copy(o))
        if any(a.kind in (scm.LOCAL, *scm.LISTS) and not (number == 82 and o.name == "CREATE_PICKUP") for o in rewards + self.opening for a in o.args):
            raise ValueError(f"mission {number} rewards something with its own variables")
        if any(a.kind in (scm.LOCAL, *scm.LISTS) for o in self.opened.get(number, ()) for a in o.args):
            raise ValueError(f"mission {number} opens something with its own variables")
        for o in rewards:               # the jetpack at the airstrip: its handle is not needed by anybody
            if number == 82 and o.name == "CREATE_PICKUP":
                o.args[-1] = self.state["spare"]
        gone = {k: o for k, o in gone.items() if not any(o is p for p in places)}
        drop(mission, list(gone.values()))
        return places

    def _opened_by(self, what, o: scm.Op) -> List[scm.Op]:
        """Where an instruction belongs that opens something: to the start of the game, or to what opens it in the original."""
        always = (not self.story_locks or _blip(o) in _ALWAYS_MARKS or o.name == "SET_VAR_INT" and _global(o) in _ALWAYS_FLAGS
                  or o.name in _OPEN_NAMES and o.args[0].value in _ALWAYS_DOORS or "PICKUP" in o.name)
        return self.opening if always else self.opened.setdefault(what, [])

    def _hand_over(self, number: int, places: List[scm.Op]) -> None:
        """Writes the slot's progress into the mission that is played there, in the place where the mission registered itself."""
        mission = self.script.missions[number]
        if number == 36:                # its race registers the pass, see `_race`
            return
        for o in places:
            played = 148 if number == WU_ZI_MU and o.args[0].value == "BCES4_2" else number
            put_before(mission, o, self._progress(played))
            drop(mission, [o])

    def _progress(self, played: int) -> List[scm.Op]:
        """What the marker gives when the mission `played` was passed there."""
        number = self.slot_of[played]
        slot, s, c = story.SLOT[number], self.state, Code(self.script)
        c.add("SET_VAR_INT", s.passed(number), 1)
        if slot.counter:
            borrowed = slot.counter == CATALINA and played in (41, 42, 43, 44)
            c.add("ADD_VAL_TO_INT_VAR", s["kept"] if borrowed else scm.variable(slot.counter), 1)
        paid = self.pay and slot.money
        if number == story.LAST:        # nothing is said: the picture gets black, and the closing cutscenes begin
            c.add("SET_VAR_INT", s["ending"], DUE)
            self._darken(c, 1500)
        else:
            c.add("PLAY_MISSION_PASSED_TUNE", 1)
            if paid:
                c.add("PRINT_WITH_NUMBER_BIG", "M_PASSS" if slot.respect else "M_PASS", slot.money, 5000, 1)
            elif slot.respect:
                c.add("PRINT_WITH_NUMBER_BIG", "M_PASSR", slot.respect, 5000, 1)
            else:
                c.add("PRINT_BIG", "M_PASSD", 5000, 1)
        if paid:
            c.add("ADD_SCORE", PLAYER, slot.money)
        if slot.respect:
            c.add("AWARD_PLAYER_MISSION_RESPECT", slot.respect)
        c.add("CLEAR_WANTED_LEVEL", PLAYER)
        c.add("REGISTER_MISSION_PASSED", slot.title)
        c.add("PLAYER_MADE_PROGRESS", 1)
        for o in self.rewards[number]:
            c.put(copy(o))
        if number in self.opened:
            c.add("GOSUB", self.opens[number])
        if number == story.LAST:
            c.add("SET_INT_STAT", 181, 4)
            c.add("SET_VAR_INT", s["goal"], 1)
            c.add("SET_VAR_INT", s["moved"], 0)
            c.add("GOSUB", self.hold)
            return c.done()
        # Where the player goes now. The next part of the finale begins wherever he is, so nothing moves him before it. Only two
        # missions leave him in the dark, in a house that is shut from now on or at its door: there he comes out at the door
        followed, dark = number in story.FOLLOWED, played in LEFT_IN_THE_DARK
        if self.after == AFTER_STAY or followed:
            place = story.ENDINGS[played] if dark else None
        elif self.after == AFTER_ENDING:        # where the original mission of this marker would have ended
            place = story.ENDINGS[number] if played != number or dark else None
        else:                                   # at the marker, which is noted already
            place = None
        if place:
            for field, value in zip(("return_x", "return_y", "return_z", "return_heading"), place):
                c.add("SET_VAR_FLOAT", s[field], value)
        if place or dark:
            c.add("SET_VAR_INT", s["moved"], 1)
        elif followed:
            c.add("SET_VAR_INT", s["moved"], 0)
        return c.done()

    @staticmethod
    def _darken(c: Code, time: int) -> None:
        c.add("SET_PLAYER_CONTROL", PLAYER, 0)
        c.add("SET_FADING_COLOUR", 0, 0, 0)
        c.add("DO_FADE", time, 0)

    def _stay_dark(self, played: int) -> None:
        """The mission at the last marker: once it is passed its own tidying must not bring back the picture and the control."""
        for number in {story.mission_of(played)} | ({RACE} if played == 36 else set()):
            mission = self.script.missions[number]
            for o in [o for o in mission if o.name in ("DO_FADE", "SET_PLAYER_CONTROL") and o.args[1].value == 1
                      or o.name == "PLAY_MISSION_PASSED_TUNE"]:     # the race has one of its own
                c, stay = Code(self.script), self.script.new_label("dark")
                c.test([("NOT IS_INT_VAR_EQUAL_TO_NUMBER", self.state["ending"], DUE)], stay)
                following = mission[next(i for i, x in enumerate(mission) if x is o) + 1]
                put_before(mission, o, c)
                following.labels.append(stay)

    def _race(self) -> None:
        """The races of the story are in the mission that also has the tournaments. The first one passes "High Stakes, Low-rider"."""
        mission, base = self.script.missions[RACE], self.bases[RACE]
        won = span(mission, (0x4cc0, 0x4cf9))
        place = next(o for o in won if _message(o))
        gone = [o for o in won if o.name in ("ADD_SCORE",) or _message(o) or _blip(o) in CONTACT_BLIPS
                or o.name == "ADD_VAL_TO_INT_VAR" and _global(o) in COUNTERS]
        if len(gone) != 4:
            raise ValueError("the race does not end as it should")
        first = [o for o in span(mission, (0xbee7, 0xbf38)) if o.name in ("PLAYER_MADE_PROGRESS",)
                 or o.name == "REGISTER_MISSION_PASSED" and o.args[0].value == "CESAR_1"]
        # the prize of "Wu Zi Mu" comes with its last film
        prize = [o for o in span(mission, (0xc0a1, 0xc0e4)) if o.name in ("ADD_SCORE", "START_NEW_SCRIPT", "PLAYER_MADE_PROGRESS")]
        if len(first) != 2 or len(prize) != 3 or base < 0:
            raise ValueError("the race does not pay as it should")
        put_before(mission, place, self._progress(36))
        drop(mission, gone + first + prize)
        front, back = self._ends(mission)
        self._chain_end(back, {1: None, 2: 3, 4: 5}, won=[(2, 3), (4, 8)])
        self._wrap(mission, front, back)

    def _ends(self, _mission: List[scm.Op]):
        return Code(self.script), Code(self.script)

    def _wrap(self, mission: List[scm.Op], front: Code, back: Code) -> None:
        first = next(o for o in mission if o.name == "GOSUB")
        last = next(o for o in mission if o.name == "TERMINATE_THIS_SCRIPT")
        put_before(mission, last, back)
        put_before(mission, first, front)

    def _chain_end(self, c: Code, _following: dict, won: Sequence[tuple]) -> None:
        """Behind a race: if it belonged to the story and was won, its film follows. Otherwise the player goes back."""
        s, out = self.state, c.label("race")
        c.test([("IS_INT_VAR_GREATER_THAN_NUMBER", s["racing"], 0)], out)      # a race of a tournament ends as it always did
        for racing, count in won:
            lost = c.label("race")
            c.test([("IS_INT_VAR_EQUAL_TO_NUMBER", s["racing"], racing), ("IS_INT_VAR_EQUAL_TO_NUMBER", scm.variable(492), count)], lost)
            c.add("SET_VAR_INT", ON_MISSION, 1)
            c.add("SET_VAR_INT", s["next"], racing + 1)
            c.add("GOTO", out)
            c.here(lost)
        c.add("GOSUB", self.finish)
        c.here(out)
        c.add("SET_VAR_INT", s["racing"], 0)

    def _frame(self, number: int) -> None:
        """What stands around a mission."""
        mission, s, v = self.script.missions[number], self.state, scm.variable
        drop(mission, [o for o in mission if _blip(o) in CONTACT_BLIPS])
        self._turned_away(number)
        before, after = self._ends(mission)
        skip, end = before.label("frame"), before.label("frame")
        before.add("SET_VAR_INT", ON_MISSION, 1)
        if number == WU_ZI_MU:
            before.test([("IS_INT_VAR_EQUAL_TO_NUMBER", s["racing"], 0)], skip)     # the film after a race
            other = before.label("frame")
            before.test([("IS_INT_VAR_EQUAL_TO_NUMBER", s["slot"], self.slot_of[48])], other)
            self._arrive(before, 48)
            before.add("SET_VAR_INT", v(492), 0)
            before.add("GOTO", skip)
            before.here(other)
            self._arrive(before, 148)
            before.add("SET_VAR_INT", v(492), 5)
            before.here(skip)
        else:
            self._arrive(before, number)
            self._prepare(before, number, end)

        if number in (41, 42, 43, 44):
            after.add("SET_VAR_INT_TO_VAR_INT", v(CATALINA), s["kept"])
        if number in RACES:             # a race follows: this one thread sees `next` when the mission is gone
            follows, normal = after.label("frame"), after.label("frame")
            if number == 36:
                after.test([("IS_INT_VAR_EQUAL_TO_NUMBER", v(2336), 1)], normal)
                after.here(end)
                after.add("SET_VAR_INT", v(2336), 0)
                after.add("SET_VAR_INT", s["raced"], 1)
                after.add("SET_VAR_INT", s["next"], 1)
            else:
                second = after.label("frame")
                after.test([("IS_INT_VAR_EQUAL_TO_NUMBER", v(492), 1)], second)
                after.add("SET_VAR_INT", s["next"], 2)
                after.add("GOTO", follows)
                after.here(second)
                after.test([("IS_INT_VAR_EQUAL_TO_NUMBER", v(492), 6)], normal)
                after.add("SET_VAR_INT", s["next"], 4)
            after.here(follows)
            after.add("SET_VAR_INT", ON_MISSION, 1)
            after.add("TERMINATE_THIS_SCRIPT")
            after.here(normal)
        after.add("GOSUB", self.finish)
        ending = self._ending(mission) if number == story.LAST else None
        self._wrap(mission, before, after)
        if ending:
            put_before(mission, mission[0], ending)

    def _ending(self, mission: List[scm.Op]) -> Code:
        """The closing cutscenes and the credits are for the last marker, whatever is played there; the last mission itself just
        ends like any other one. They stay in its script: it is started once more, and then plays nothing but the ending.
        Returns what comes in front of the mission."""
        closing, tidy = span(mission, (0xa06f, 0xdd84)), span(mission, (0xdd84, 0xde50))
        money = span(mission, (0x9fc4, 0x9fce))
        weapon = [o for o in tidy if o.name in ("GIVE_WEAPON_TO_CHAR", "REMOVE_WEAPON_FROM_CHAR")]
        names = {o.name for o in closing}
        if (closing[0].name != "LOAD_SCENE_IN_DIRECTION" or closing[0].labels or not {"LOAD_CUTSCENE", "START_CREDITS"} <= names
                or [o.name for o in money] != ["ADD_SCORE"] or "ADD_SCORE" in names
                or tidy[0].name != "SWITCH_WIDESCREEN" or tidy[-1] is not weapon[-1] or len(weapon) != 3):
            raise ValueError("the ending is not where it should be")
        show, normal = (self.script.new_label("ending") for _ in range(2))
        usual = self.script.new_label("tidy")
        drop(mission, money)            # the marker pays

        # the mission: what follows the closing part gives the player back the camera and the control. At the last marker the
        # ending comes at once, so there it stays black
        i = next(i for i, o in enumerate(mission) if o is closing[0])
        ended = {id(o) for o in closing + tidy}
        back = [] if self.slot_of[story.LAST] == story.LAST else [from_op("GOSUB", usual)]
        mission[i:] = back + [copy(o) for o in weapon] + [o for o in mission[i:] if id(o) not in ended]

        # the ending
        end = Code(self.script)
        end.here(show)
        end.add("LOAD_MISSION_TEXT", "RIOT4")
        end.add("DISPLAY_ZONE_NAMES", 0)        # nothing is written on the black picture
        end.add("GOSUB", self.leave)
        end.add("SET_CHAR_COORDINATES", CHAR, *BY_THE_BRIDGE)
        for local in (297, 298):        # what the credits count with
            end.add("SET_LVAR_INT", scm.local(local), 0)
        drop(tidy, weapon)
        tidy[0].labels.append(usual)
        mission += end.done() + closing + [from_op("GOSUB", usual), from_op("RETURN")] + tidy + [from_op("RETURN")]

        c, s = Code(self.script), self.state
        c.test([("IS_INT_VAR_EQUAL_TO_NUMBER", s["ending"], PLAYING)], normal)
        c.add("GOSUB", show)
        c.add("DISPLAY_ZONE_NAMES", 1)
        c.add("SET_VAR_INT", s["ending"], 0)
        c.add("SET_VAR_INT", s["moved"], 0)
        c.add("MISSION_HAS_FINISHED")
        c.add("GOSUB", self.finish)
        c.add("TERMINATE_THIS_SCRIPT")
        c.here(normal)
        return c

    def _turned_away(self, number: int) -> None:
        """Nobody is too fat for a mission. Only the lungs count, as in the original: "Amphibious Assault" wants more than 50."""
        mission, base = self.script.missions[number], self.bases[number]
        if number in TOO_FAT:
            at = TOO_FAT[number]
            asks = [o for o in mission if at <= o.at - base < at + 0x1a]
            if ([o.name for o in asks] != ["GET_INT_STAT", "ANDOR", "IS_INT_LVAR_GREATER_THAN_NUMBER", "GOTO_IF_FALSE"]
                    or asks[0].args[0].value != FAT or asks[2].args[1].value != 600):
                raise ValueError(f"mission {number} does not ask how fat CJ is where it should")
            asks[2].args[1] = scm.number(32767)         # the statistic ends at 1000
        elif number == 56:
            asks = [o for o in mission if o.name == "GET_INT_STAT" and o.args[0].value == LUNGS]
            leaves = next((o for o in mission if o.at - base == NO_BREATH), None)
            if len(asks) != 1 or leaves is None or leaves.name != "GOTO":
                raise ValueError("Amphibious Assault does not ask for the lungs where it should")
            slot = self.slot_of[number]
            if story.spot(slot) != story.spot(number):      # back to the marker, even if the player stays where missions end
                c = Code(self.script)
                c.add("SET_VAR_INT", self.state["moved"], 1)
                put_before(mission, leaves, c)

    def _arrive(self, c: Code, number: int) -> None:
        """Brings the player from the marker he entered to the place where this mission begins. In the finale he may come from
        anywhere, even out of the air."""
        s, slot = self.state, self.slot_of[number]
        home, there = story.spot(slot), story.spot(number)
        moved = home != there
        c.add("SET_VAR_INT", s["moved"], int(moved and self.after != AFTER_STAY))
        c.add("GOSUB", self.begin)
        if moved or slot in story.FOLLOWED.values():
            c.add("GOSUB", self.leave)
            self._go(c, there)

    def _prepare(self, c: Code, number: int, end: scm.Label) -> None:
        """What a mission takes for granted because of the missions before it."""
        s, v = self.state, scm.variable
        if number in HOURS:
            c.add("SET_TIME_OF_DAY", HOURS[number], 0)
        if number in (41, 42, 43, 44):
            c.add("SET_VAR_INT_TO_VAR_INT", s["kept"], v(CATALINA))
            c.add("SET_VAR_INT", v(CATALINA), number - 41)
        elif number == 34:              # the first half, a talk at the Burger Shot, only shows the way to the party
            c.add("SET_VAR_INT", v(1939), 1)
        elif number == 59:              # the same: how the player finds Jizzy's club
            c.add("SET_VAR_INT", v(1905), 1)
        elif number == 36:              # once the player was at the race he need not drive there again
            drive = c.label("drive")
            c.test([("IS_INT_VAR_EQUAL_TO_NUMBER", s["raced"], 1)], drive)
            c.add("GOTO", end)
            c.here(drive)
            self._lowrider(c)
        elif number in RIOTING:
            c.add("SET_LA_RIOTS", 1)
        if number in RECRUITS:
            again, enough = c.label("recruits"), c.label("recruits")
            c.here(again)
            c.add("FIND_MAX_NUMBER_OF_GROUP_MEMBERS", v(47))
            c.test([("IS_NUMBER_GREATER_THAN_INT_VAR", 2, v(47))], enough)
            c.add("AWARD_PLAYER_MISSION_RESPECT", 5)
            c.add("WAIT", 0)
            c.add("GOTO", again)
            c.here(enough)

    def _lowrider(self, c: Code) -> None:
        """"High Stakes, Low-rider" begins in a lowrider. Who comes without one gets one."""
        car, make, have = scm.variable(2197), c.label("lowrider"), c.label("lowrider")
        c.test([("IS_CHAR_IN_ANY_CAR", CHAR)], make)
        c.add("STORE_CAR_CHAR_IS_IN_NO_SAVE", CHAR, car)
        c.test([("IS_CAR_LOW_RIDER", car)], make)
        c.add("GOTO", have)
        c.here(make)
        c.model(LOWRIDER)
        x, y, z = story.CONTACT["cesar"].spot.where
        out = c.label("lowrider")
        c.test([("IS_CHAR_IN_ANY_CAR", CHAR)], out)
        c.add("WARP_CHAR_FROM_CAR_TO_COORD", CHAR, x + 5.0, y - 6.0, z)
        c.here(out)
        c.add("CLEAR_AREA", x, y, z, 5.0, 1)
        c.add("CREATE_CAR", LOWRIDER, x, y, z, car)
        c.add("WARP_CHAR_INTO_CAR", CHAR, car)
        c.add("MARK_MODEL_AS_NO_LONGER_NEEDED", LOWRIDER)
        c.here(have)

    def _go(self, code: Code, spot: story.Spot) -> None:
        x, y, z = spot.where
        if spot.inside:
            code.add("SET_AREA_VISIBLE", spot.inside)
        code.add("REQUEST_COLLISION", x, y)
        code.add("LOAD_SCENE", x, y, z)
        if spot.inside:
            code.add("SET_CHAR_AREA_VISIBLE", CHAR, spot.inside)
        code.add("SET_CHAR_COORDINATES", CHAR, x, y, z)
        code.add("SET_CHAR_HEADING", CHAR, spot.heading)

    # ------------------------------------------------------------ the old ways into the missions
    def _phones_open(self) -> None:
        """What the original opens after a telephone call: gyms, shops for sale, schools, races, places to save."""
        marks = {122, 2629, 2630, 527, 66, 596, 630, 632, 528, 529, 530, 531, 1733, 1734, 2590}
        found, places, now = [], [], ""
        for o in self.script.main:
            now = o.args[0].value if o.name == "SCRIPT_NAME" else now
            if now not in ("MOB_LA1", "MOB_SF") or now == "MOB_LA1" and o.at < 0x2ccaa:
                continue
            if (_blip(o) in marks and not 0x2d67f <= o.at < 0x2d6a0 or self._thread_of(o) in ("BUY1", "BUY2", "TRACE", "BSCHOO", "BIKES")
                    or o.name in ("CREATE_PICKUP", "REMOVE_PICKUP", "ACTIVATE_GARAGE")
                    or o.name == "SET_VAR_INT" and _global(o) in (1398, 885)):
                found.append(copy(o))
                # what the story, or a licence, has to bring before the telephone rings
                places.append(next(what for end, what in ((0x2d421, 15), (0x2d605, 49), (0x2d783, 50), (0x2d857, STREET_RACES),
                                                          (0x2d8fb, CAR_SHOP), (0x2d9cb, 63), (0x2dc12, CASINOS)) if o.at < end))
        if len(found) != 48:
            raise ValueError(f"the telephone calls open {len(found)} things")
        # Two shops for sale have the face of the man whose missions come later, and three marks stay at the edge of the radar.
        # Here they look like every other house for sale, so that a face always means a mission.
        plain = 0
        for o in found:
            if o.name == "ADD_SPRITE_BLIP_FOR_CONTACT_POINT" and _blip(o) in (66, 527, 596):
                o.code = scm.CODE["ADD_SHORT_RANGE_SPRITE_BLIP_FOR_CONTACT_POINT"]
                if _blip(o) != 596:
                    o.args[3] = scm.number(31)
                plain += 1
        if plain != 3:
            raise ValueError("the shops for sale are not marked as they should be")
        for o, what in zip(found, places):
            self._opened_by(what, o).append(o)
        if self.story_locks:
            if set(places) != {15, 49, 50, STREET_RACES, CAR_SHOP, 63, CASINOS} or 63 in self.opened:
                raise ValueError(f"the telephone calls open other things: {set(places)}")
            self.opened[15].append(scm.op("SET_VAR_INT", scm.variable(1348), 1))        # the doors of the gyms
            self.opened[69] = [scm.op("SET_VAR_INT", scm.variable(1909), 1)]            # the list of cars at the docks

    def _is_old_thread(self, o: scm.Op) -> bool:
        return self._thread_of(o) in _OLD_THREADS

    def _old_ways(self) -> None:
        """No old marker script starts any more, and nobody rings."""
        self.import_export = self.thread["IMPEXPM"]
        for part in (self.script.main, *self.script.missions):
            drop(part, [o for o in part if self._is_old_thread(o)])
        drop(self.script.missions[69], [o for o in self.script.missions[69] if o.name == "SET_VAR_INT" and _global(o) == 1909])

    def _side_doors(self) -> None:
        """The driving school asks for the story in the original, the pilot school too, and so does one of the girlfriends. Here they
        are open, or they ask as they always did."""
        if self.story_locks:
            # Didier Sachs counts how far the story is by the parts of the state that are open, and here all of them are. The script
            # also ended with that shop, whatever else was still closed.
            asks, = [o for o in self.script.main if o.at == 0x19384]
            ends, = [o for o in self.script.main if o.at == 0x193c7]
            if asks.name != "IS_INT_VAR_GREATER_THAN_NUMBER" or _global(asks) != 25 or ends.name != "TERMINATE_THIS_SCRIPT":
                raise ValueError("the script that opens shops and houses is not as expected")
            asks.args = [self.state.passed(92), scm.number(0)]
            drop(self.script.main, [ends])
            return
        helena, = [o for o in self.script.main if o.at == 0x2349d]
        if helena.name != "IS_NUMBER_GREATER_THAN_INT_VAR" or _global(helena, 1) != 458:
            raise ValueError("the girlfriends ask for something else")
        helena.args[0] = scm.number(-1)
        asked = [o for o in self.script.main if o.name == "IS_INT_VAR_GREATER_THAN_NUMBER"
                 and (_global(o) == 541 and 0x11158 <= o.at < 0x112d8 or _global(o) == 593 and 0x1187f <= o.at < 0x11963)]
        if len(asked) != 3:
            raise ValueError("the schools ask for something else")
        for o in asked:
            o.args[1] = scm.number(-1)

    def _valet(self) -> None:
        """Who wants to park cars needs the suit, and in the original only one story mission gives it. Here it lies ready
        where the job begins. Failing that mission does not end the job either."""
        job = self.script.streams[self.script.stream_names.index("VALET")]
        sorry = [o for o in job if o.name == "PRINT_NOW" and o.args[0].value == "VAL_90"]
        ends = [o for o in self.script.missions[51] if o.name == "SET_VAR_INT" and _global(o) == 1872 and o.args[1].value == 0]
        if len(sorry) != 1 or len(ends) != 1:
            raise ValueError("the parking job is not as expected")
        c = Code(self.script)
        c.add("GIVE_PLAYER_CLOTHES_OUTSIDE_SHOP", PLAYER, "VALET", "VALET", 17)
        c.add("BUILD_PLAYER_MODEL", PLAYER)
        put_before(job, sorry[0], c)
        drop(job, sorry)
        if self.story_locks:            # it may be played before the job is there
            drop(self.script.missions[51], ends)
        else:
            ends[0].args[1] = scm.number(1)

    def _purchases(self) -> None:
        """Which of the first three properties is bought is kept where the game keeps it for the houses."""
        mission = self.script.missions[134]
        shop = 527                      # this mark also stands for "for sale"; it has to go
        drop(mission, [o for o in mission if _blip(o) in CONTACT_BLIPS and _blip(o) != shop])
        c = Code(self.script)
        for p in story.PROPERTIES[:3]:
            other = c.label("bought")
            c.test([("IS_INT_VAR_EQUAL_TO_NUMBER", scm.variable(1735), p.index)], other)
            c.add("SET_VAR_INT", scm.variable(p.flag), 1)
            c.here(other)
        put_before(mission, next(o for o in mission if o.name == "SET_FADING_COLOUR"), c)

    # ------------------------------------------------------------ the start of the game
    def _start_script(self) -> None:
        """The intro stays, with the bicycle and the ride to the Johnson House. Where the original closes the bridges and most
        doors, the map is opened instead. The markers wait until the intro is over: that is when the player has a bicycle or a car,
        or goes away. The first one is where the ride ends."""
        c, v, intro = Code(self.script), scm.variable, self.script.missions[2]
        opened = span(intro, (0x1c4c, 0x23bf))
        if opened[0].name != "SWITCH_WIDESCREEN" or opened[-1].name != "SET_VAR_INT":
            raise ValueError("the intro is not what it should be")
        closed = ("PDOMES", "PDOMES2", "GANG", "RCPLAY", "PAPER", "ABATOIR", "LACRAK", "DHANGAR")
        kept = [o for o in opened if o.name in (
            "SWITCH_WIDESCREEN", "SET_PLAYER_CONTROL", "START_NEW_SCRIPT", "DISPLAY_ZONE_NAMES", "SWITCH_PED_ROADS_BACK_TO_ORIGINAL",
            "RELEASE_WEATHER", "USE_TEXT_COMMANDS", "SET_NEAR_CLIP", "SET_AREA_VISIBLE", "ADD_SCORE", "CLEAR_PRINTS", "REMOVE_BLIP",
            "ADD_SPRITE_BLIP_FOR_COORD", "SET_CHAR_HEALTH", "REMOVE_ALL_CHAR_WEAPONS")
            or o.name in ("SWITCH_ENTRY_EXIT", "DEACTIVATE_GARAGE") and (o.args[0].value in closed or self.story_locks)
            or o.name == "SET_VAR_INT"]
        if sum(o.name in ("SWITCH_ENTRY_EXIT", "DEACTIVATE_GARAGE") for o in kept) != len(closed) + self.story_locks * len(SHOPS + GARAGES):
            raise ValueError("the intro closes other doors")
        for o in kept + self.opening:
            c.put(copy(o))
        c.add("SET_INT_STAT", 181, 3)
        for index, value in ((56, 0), (1912, 0), (885, 18)):
            c.add("SET_VAR_INT", v(index), value)
        if not self.story_locks:
            for index in (23, 1403, 1348, 1398, 195, 1909):
                c.add("SET_VAR_INT", v(index), 1)
            c.add("SET_GLOBAL_VAR_BIT_CONST", v(GIRLFRIENDS), 0)    # Denise, whom a mission introduces in the original
        c.add("START_NEW_SCRIPT", self.import_export)
        c.add("GOSUB", self.shops)
        c.add("SET_VAR_INT", self.state["seed"], scm.Arg(scm.INT32, self.seed_key))
        for made in self.extra_start:
            c.add(*made)
        put_before(intro, opened[0], c.done())
        drop(intro, opened)
        # what follows the routine in the mission
        ending = span(intro, (0x26dd, 0x2792))
        drop(intro, [o for o in ending if o.name.startswith("ADD_SPRITE_BLIP")])
        done = next(o for o in ending if o.name == "SET_VAR_INT" and _global(o) == 409)
        t = Code(self.script)
        for label in [self.marks, self.chain, *([self.locks] if self.story_locks else []), *self.extra_threads]:
            t.add("START_NEW_SCRIPT", label)
        put_before(intro, done, t.done())

    # ------------------------------------------------------------ routines everybody uses
    def _shared_routines(self, c: Code) -> None:
        s, v = self.state, scm.variable
        spot = (s["return_x"], s["return_y"], s["return_z"])

        # Before the player is moved he must not be falling any more. The game's own parachute script takes the sudden stop for the
        # end of the fall, and he dies. It clears up when it is told to, as two missions of the original do
        c.here(self.fold)
        folded = c.label("fold")
        c.add("GET_NUMBER_OF_INSTANCES_OF_STREAMED_SCRIPT", CHUTE_SCRIPT, s["spare"])
        c.test([("IS_PLAYER_PLAYING", PLAYER), ("IS_INT_VAR_GREATER_THAN_NUMBER", v(CHUTE), 0),
                ("IS_INT_VAR_GREATER_THAN_NUMBER", s["spare"], 0)], folded)
        c.add("SET_VAR_INT", v(CHUTE), CHUTE_FOLD)
        c.add("WAIT", 0)
        c.add("GOTO", self.fold)
        c.here(folded)
        c.add("RETURN")

        # when he loses the control in the air: he stays where he is until the picture is black
        c.here(self.hold)
        held = c.label("hold")
        c.test([("IS_PLAYER_PLAYING", PLAYER), ("NOT IS_CHAR_IN_ANY_CAR", CHAR)], held)
        c.test([("IS_CHAR_IN_AIR", CHAR), ("IS_INT_VAR_GREATER_THAN_NUMBER", v(CHUTE), 0)], held, any_of=True)
        c.add("GOSUB", self.fold)
        c.add("SET_CHAR_VELOCITY", CHAR, 0.0, 0.0, 0.0)
        c.add("FREEZE_CHAR_POSITION", CHAR, 1)
        c.here(held)
        c.add("RETURN")

        # right before he is put somewhere else, on foot
        c.here(self.land)
        c.add("GOSUB", self.fold)
        c.add("FREEZE_CHAR_POSITION", CHAR, 0)
        c.add("CLEAR_CHAR_TASKS_IMMEDIATELY", CHAR)     # a jetpack too
        c.add("SET_CHAR_VELOCITY", CHAR, 0.0, 0.0, 0.0)
        c.add("RETURN")

        # Who falls or glides with the parachute in his hands keeps his height when he is moved after a mission: `moved` gets 2.
        # Not if there is too little room to land by himself, here until the picture is black, or above the ground he goes to
        c.here(self.glide)
        walks, opened, room = (c.label("glide") for _ in range(3))
        c.test([("IS_PLAYER_PLAYING", PLAYER), ("NOT IS_CHAR_IN_ANY_CAR", CHAR)], walks)
        c.add("GET_CURRENT_CHAR_WEAPON", CHAR, s["spare"])
        c.add("GET_CHAR_HEIGHT_ABOVE_GROUND", CHAR, s["height"])
        c.test([("IS_INT_VAR_EQUAL_TO_NUMBER", s["spare"], PARACHUTE), ("IS_FLOAT_VAR_GREATER_THAN_NUMBER", s["height"], 40.0)], walks)
        c.add("GET_CHAR_COORDINATES", CHAR, s["speed_x"], s["speed_y"], s["height"])
        c.add("SET_VAR_FLOAT_TO_VAR_FLOAT", s["speed_z"], s["return_z"])
        c.test([("IS_INT_VAR_EQUAL_TO_NUMBER", v(CHUTE), FREE_FALL)], opened)
        c.add("ADD_VAL_TO_FLOAT_VAR", s["speed_z"], 100.0)
        c.add("GOTO", room)
        c.here(opened)
        c.test([("IS_INT_VAR_EQUAL_TO_NUMBER", v(CHUTE), GLIDES)], walks)
        c.add("ADD_VAL_TO_FLOAT_VAR", s["speed_z"], 15.0)
        c.here(room)
        c.test([("IS_FLOAT_VAR_GREATER_THAN_FLOAT_VAR", s["height"], s["speed_z"])], walks)
        c.add("SET_VAR_INT", s["moved"], 2)
        c.here(walks)
        c.add("RETURN")

        # before a mission: where to wake up if it goes wrong
        c.here(self.begin)
        if self.wake_up == WAKE_MARKER:
            c.add("OVERRIDE_NEXT_RESTART", *spot, s["return_heading"])
        elif self.wake_up == WAKE_HOSPITAL:     # an arrest is looked after in the item script, see world.py
            c.add("OVERRIDE_NEXT_RESTART", s["wake_x"], s["wake_y"], s["wake_z"], s["wake_heading"])
            c.add("SET_VAR_INT", s["waking"], 1)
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

        # leaves the car, the air and whatever house the player is in
        c.here(self.leave)
        walks = c.label("leave")
        c.test([("IS_PLAYER_PLAYING", PLAYER), ("IS_CHAR_IN_ANY_CAR", CHAR)], walks)
        c.add("WARP_CHAR_FROM_CAR_TO_COORD", CHAR, *spot)
        c.here(walks)
        c.add("GOSUB", self.land)
        c.here(self.outside)
        c.add("SET_CHAR_AREA_VISIBLE", CHAR, 0)
        c.add("SET_AREA_VISIBLE", 0)
        c.add("CLEAR_EXTRA_COLOURS", 0)
        c.add("SET_PLAYER_IS_IN_STADIUM", 0)
        c.add("RETURN")

        # every shop is open, or those that the story has opened; some missions shut them, or open one for themselves
        c.here(self.shops)
        for what, names in DOORS:
            locked, shut, after = self.story_locks and what, c.label("shops"), c.label("shops")
            if locked:
                c.test([("IS_INT_VAR_EQUAL_TO_NUMBER", CASINOS_ARE_OPEN if what == CASINOS else s.passed(what), 1)], shut)
            for opens in (1, 0) if locked else (1,):
                for name in names:
                    if name in SHOPS:
                        c.add("SWITCH_ENTRY_EXIT", name, opens)
                    else:
                        c.add("ACTIVATE_GARAGE" if opens else "DEACTIVATE_GARAGE", name)
                if locked and opens:
                    c.add("GOTO", after)
                    c.here(shut)
            c.here(after)
        c.add("SET_VAR_INT", s["doors"], 0)
        c.add("RETURN")
        for what, label in self.opens.items():
            c.here(label)
            for o in self.opened[what]:
                c.put(copy(o))
            c.add("RETURN")

        # after a mission: what it may have left behind goes back to normal
        c.here(self.finish)
        end, on_foot, placed, turned, level, peace, wars, stands, dark, shade, landed = (c.label("end") for _ in range(11))
        c.add("SET_DEATHARREST_STATE", 0)
        c.add("SET_VAR_INT", ON_MISSION, 1)
        c.add("SET_VAR_INT", s["racing"], 0)
        if self.story_locks:                    # the player may still be inside one of the shops, see `_lock_thread`
            c.add("SET_VAR_INT", s["doors"], 1)
        else:
            c.add("GOSUB", self.shops)
        c.add("SET_VAR_INT", v(1912), 0)        # the cranes at the docks and the taxis work
        c.add("SET_VAR_INT", v(56), 0)
        for name, *values in (("SET_CAR_DENSITY_MULTIPLIER", 1.0), ("SET_PED_DENSITY_MULTIPLIER", 1.0), ("SET_WANTED_MULTIPLIER", 1.0),
                              ("RELEASE_WEATHER",), ("SWITCH_RANDOM_TRAINS", 1), ("SWITCH_EMERGENCY_SERVICES", 1),
                              ("SET_CREATE_RANDOM_GANG_MEMBERS", 1), ("SET_CREATE_RANDOM_COPS", 1), ("SWITCH_POLICE_HELIS", 1),
                              ("SWITCH_COPS_ON_BIKES", 1), ("SWITCH_AMBIENT_PLANES", 1), ("DISABLE_ALL_ENTRY_EXITS", 0), ("SHUT_ALL_CHARS_UP", 0),
                              ("SET_SCRIPT_LIMIT_TO_GANG_SIZE", 99), ("SET_TIME_SCALE", 1.0)):
            c.add(name, *values)
        c.test([("IS_INT_VAR_EQUAL_TO_NUMBER", s["riot"], 0)], peace)       # not if the weather is "riot"
        c.add("SET_LA_RIOTS", 0)
        c.here(peace)
        c.add("SET_GANG_WARS_ACTIVE", 0)
        c.test([("IS_INT_VAR_EQUAL_TO_NUMBER", s.passed(21), 1)], wars)
        c.add("SET_GANG_WARS_ACTIVE", 1)
        c.here(wars)
        c.add("SET_MAX_WANTED_LEVEL", 4)
        c.test([("IS_INT_VAR_EQUAL_TO_NUMBER", s.passed(78), 1)], level)
        c.add("SET_MAX_WANTED_LEVEL", 6)
        c.here(level)
        c.test([("IS_PLAYER_PLAYING", PLAYER)], end)
        if self.wake_up != WAKE_NEAREST:
            c.add("CANCEL_OVERRIDE_RESTART")
            c.add("SET_VAR_INT", s["waking"], 0)
        c.test([("NOT IS_INT_VAR_EQUAL_TO_NUMBER", s["ending"], DUE)], end)     # it stays black until the closing cutscenes
        for name, *values in (("SET_PLAYER_CONTROL", 1), ("SET_POLICE_IGNORE_PLAYER", 0), ("SET_EVERYONE_IGNORE_PLAYER", 0),
                              ("SET_PLAYER_FIRE_BUTTON", 1), ("DISABLE_PLAYER_SPRINT", 0), ("SET_PLAYER_DUCK_BUTTON", 1),
                              ("SET_PLAYER_JUMP_BUTTON", 1), ("SET_PLAYER_GROUP_RECRUITMENT", 1)):
            c.add(name, PLAYER, *values)
        # who died or got busted is at the hospital or the police station
        c.test([("NOT HAS_DEATHARREST_BEEN_EXECUTED",), ("NOT IS_INT_VAR_EQUAL_TO_NUMBER", s["moved"], 0)], end)
        c.add("WAIT", 4000)
        c.test([("IS_PLAYER_PLAYING", PLAYER)], end)
        c.add("SET_PLAYER_CONTROL", PLAYER, 0)
        c.add("SET_POLICE_IGNORE_PLAYER", PLAYER, 1)
        c.add("SET_EVERYONE_IGNORE_PLAYER", PLAYER, 1)
        c.add("SET_FADING_COLOUR", 0, 0, 0)
        c.add("GOSUB", self.glide)
        c.test([("IS_INT_VAR_EQUAL_TO_NUMBER", s["moved"], 2)], stands)
        c.add("DO_FADE", 250, 0)        # not longer, because he goes on falling
        c.here(shade)
        c.test([("GET_FADING_STATUS",)], dark)
        c.add("WAIT", 0)
        c.add("GOTO", shade)
        c.here(stands)
        c.add("GOSUB", self.hold)
        c.add("DO_FADE", 1000, 0)
        c.add("GOSUB", self.wait_dark)
        c.here(dark)
        c.test([("IS_PLAYER_PLAYING", PLAYER)], end)
        c.add("GOSUB", self.outside)
        c.add("REQUEST_COLLISION", spot[0], spot[1])
        c.add("LOAD_SCENE", *spot)
        c.test([("IS_CHAR_IN_ANY_CAR", CHAR)], on_foot)
        c.add("WARP_CHAR_FROM_CAR_TO_COORD", CHAR, *spot)
        c.add("GOTO", placed)
        c.here(on_foot)
        c.add("DETACH_CHAR_FROM_CAR", CHAR)     # a scene may have tied him to something
        c.test([("IS_INT_VAR_EQUAL_TO_NUMBER", s["moved"], 2)], landed)
        c.test([("IS_INT_VAR_EQUAL_TO_NUMBER", v(CHUTE), FREE_FALL), ("IS_INT_VAR_EQUAL_TO_NUMBER", v(CHUTE), GLIDES)], landed, any_of=True)
        c.add("GET_CHAR_VELOCITY", CHAR, s["speed_x"], s["speed_y"], s["speed_z"])      # a move takes his speed, which kills him
        c.add("SET_CHAR_COORDINATES", CHAR, spot[0], spot[1], s["height"])
        c.add("SET_CHAR_VELOCITY", CHAR, s["speed_x"], s["speed_y"], s["speed_z"])
        c.add("GOTO", turned)
        c.here(landed)
        c.add("GOSUB", self.land)
        c.add("SET_CHAR_COORDINATES", CHAR, *spot)
        c.here(placed)
        c.add("SET_CHAR_HEADING", CHAR, s["return_heading"])
        c.here(turned)
        c.add("SWITCH_WIDESCREEN", 0)
        c.add("RESTORE_CAMERA_JUMPCUT")
        c.add("SET_CAMERA_BEHIND_PLAYER")
        c.add("SET_POLICE_IGNORE_PLAYER", PLAYER, 0)
        c.add("SET_EVERYONE_IGNORE_PLAYER", PLAYER, 0)
        c.add("SET_PLAYER_CONTROL", PLAYER, 1)
        c.add("DO_FADE", 1000, 1)
        c.here(end)
        c.add("SET_VAR_INT", ON_MISSION, 0)
        c.add("RETURN")

    def _chain_thread(self, c: Code) -> None:
        """Starts the next part of a chain as soon as the one before has ended."""
        s, v, top = self.state, scm.variable, c.label("chain")
        c.here(self.chain)
        c.add("SCRIPT_NAME", "APCHAIN")
        c.here(top)
        c.add("WAIT", 0)
        c.test([("IS_INT_VAR_GREATER_THAN_NUMBER", s["next"], 0)], top)
        c.add("SET_VAR_INT_TO_VAR_INT", s["racing"], s["next"])
        c.add("SET_VAR_INT", s["next"], 0)
        c.add("SET_VAR_INT", v(121), 0)
        for part, race, count in ((1, 0, None), (2, 7, 2), (3, None, 4), (4, 8, 7), (5, None, 9)):
            other = c.label("chain")
            c.test([("IS_INT_VAR_EQUAL_TO_NUMBER", s["racing"], part)], other)
            if count is not None:
                c.add("SET_VAR_INT", v(492), count)
            if race is not None:
                c.add("SET_VAR_INT", v(352), race)
                c.add("SET_VAR_INT", v(2196), 0)
            c.add("LOAD_AND_LAUNCH_MISSION_INTERNAL", WU_ZI_MU if race is None else RACE)
            c.add("GOTO", top)
            c.here(other)
        c.add("GOTO", top)

    # ------------------------------------------------------------ side content that waits for the story
    def _lock_thread(self, c: Code) -> None:
        """What a slot opens is opened where it is passed. This looks after the rest: the doors after a mission, and what waits
        for a licence as well. In the original the telephone rings for these."""
        s, top = self.state, c.label("locks")
        equal = "IS_INT_VAR_EQUAL_TO_NUMBER"
        c.here(self.locks)
        c.add("SCRIPT_NAME", "APLOCKS")
        c.here(top)
        c.add("WAIT", 1000)
        c.test([("IS_PLAYER_PLAYING", PLAYER), (equal, ON_MISSION, 0)], top)
        c.add("GET_AREA_VISIBLE", s["spare"])
        other = c.label("locks")
        c.test([(equal, s["doors"], 1), (equal, s["spare"], 0)], other)
        c.add("GOSUB", self.shops)
        c.here(other)
        for what, done, *asked in ((CAR_SHOP, s["car_shop"], (equal, s.passed(63), 1), (equal, DRIVING_LICENCE, 1)),
                                   (STREET_RACES, RACES_ARE_ON, (equal, s.passed(78), 1), (equal, DRIVING_LICENCE, 1)),
                                   (CASINOS, CASINOS_ARE_OPEN, ("IS_INT_VAR_GREATER_THAN_NUMBER", PILOT_LICENCE, 0))):
            other = c.label("locks")
            c.test([(equal, done, 0), *asked], other)
            c.add("SET_VAR_INT", done, 1)
            c.add("SET_VAR_INT", s["doors"], 1)
            c.add("GOSUB", self.opens[what])
            c.here(other)
        c.add("GOTO", top)

    # ------------------------------------------------------------ the markers
    def _marker_thread(self, c: Code) -> None:
        """Looks after all the markers. One thread for everybody: the game has room for 96, and the casinos alone start more
        than forty, one for each machine and table."""
        s, top, busy = self.state, c.label("markers"), c.label("markers")
        c.here(self.marks)
        c.add("SCRIPT_NAME", "APMARKS")
        for contact in story.CONTACTS:
            c.add("SET_VAR_INT", s[f"shown_{contact.key}"], 0)
            c.add("SET_VAR_INT", s[f"away_{contact.key}"], 0)
            c.add("SET_VAR_INT", s[f"told_{contact.key}"], 0)
        c.here(top)
        c.add("WAIT", 200)
        c.test([("IS_PLAYER_PLAYING", PLAYER), ("IS_INT_VAR_EQUAL_TO_NUMBER", ON_MISSION, 0)], busy)
        other = c.label("ending")       # the last marker is passed: the closing cutscenes and the credits
        c.test([("IS_INT_VAR_EQUAL_TO_NUMBER", s["ending"], DUE)], other)
        c.add("SET_VAR_INT", ON_MISSION, 1)
        c.add("SET_VAR_INT", s["ending"], PLAYING)
        self._darken(c, 1500)
        c.add("GOSUB", self.wait_dark)
        c.add("LOAD_AND_LAUNCH_MISSION_INTERNAL", story.LAST)
        c.add("GOTO", top)
        c.here(other)
        for contact in story.CONTACTS:
            self._contact(c, contact, top)
        c.add("GOTO", top)
        c.here(busy)
        for contact in story.CONTACTS:
            c.add("SET_VAR_INT", s[f"away_{contact.key}"], 0)
        c.add("GOTO", top)

    def _contact(self, c: Code, contact: story.Contact, top: scm.Label) -> None:
        """First the script finds out which slot is next and whether it may be played, then it looks after the marker.
        shown_...: the marker is shown, away_...: the player has been away from it, told_...: the "locked" text was shown.
        Local variables: 0@ the slot, 1@ it is locked, 2@ it begins by itself."""
        s = self.state
        shown, away, told = (s[f"{what}_{contact.key}"] for what in ("shown", "away", "told"))
        turn, locked, itself = (scm.local(i) for i in range(3))
        done, closed, elsewhere, hide = (c.label(contact.key) for _ in range(4))
        blip, slots = scm.variable(contact.blip_variable), story.contact_slots(contact.key)
        spots = list(dict.fromkeys(story.spot(slot.number) for slot in slots))
        markers = {spot: c.label(contact.key) for spot in spots}
        c.add("SET_LVAR_INT", locked, 0)

        for i, slot in enumerate(slots):
            following, go = c.label(contact.key), markers[story.spot(slot.number)]
            c.test([("IS_INT_VAR_EQUAL_TO_NUMBER", s.passed(slot.number), 0)], following)
            asked = [("IS_INT_VAR_EQUAL_TO_NUMBER", s.passed(need), 1) for need in slot.needs
                     if not i or need != slots[i - 1].number]    # the one right before is passed already
            if slot.buy >= 0:
                asked.append(("IS_INT_VAR_EQUAL_TO_NUMBER", scm.variable(story.PROPERTIES[slot.buy].flag), 1))
            if asked:
                c.test(asked, closed)
            c.add("SET_LVAR_INT", turn, slot.number)
            kind, count = story.gate_need(self.gate_mode, slot.number, self.free_slots)
            if kind:
                c.test([("IS_INT_VAR_GREATER_OR_EQUAL_TO_NUMBER", s[f"gate_{kind}"], count)], self._locked(c, locked, go))
            c.add("GOTO", go)
            c.here(following)
        c.here(closed)          # every slot of this contact is done, or its next one has to wait
        c.add("GOSUB", hide)
        c.add("GOTO", done)
        for o in self._late:
            c.put(o)
        self._late = []

        for spot in spots:
            here = [slot for slot in slots if story.spot(slot.number) == spot]
            by_car = {slot.number in story.BY_CAR for slot in here}
            if len(by_car) != 1:
                raise ValueError(f"{contact.name}: a marker for cars and for people on foot")
            stand = "LOCATE_CHAR_ANY_MEANS_3D" if by_car == {True} else "LOCATE_CHAR_ON_FOOT_3D"
            is_open, present, start = (c.label(contact.key) for _ in range(3))
            c.here(markers[spot])
            c.test([("IS_INT_LVAR_EQUAL_TO_NUMBER", locked, 1)], is_open)
            c.add("GOSUB", hide)
            c.add("GOTO", present)
            c.here(is_open)
            c.test([("IS_INT_VAR_EQUAL_TO_NUMBER", shown, 0)], present)
            c.add("REMOVE_BLIP", blip)
            c.add("ADD_SPRITE_BLIP_FOR_CONTACT_POINT", *spot.where, scm.variable(contact.icon), blip)
            if spot.inside:
                c.add("SET_BLIP_ENTRY_EXIT", blip, *story.ENTRANCES[spot.inside], 20.0)
            c.add("SET_VAR_INT", shown, 1)
            c.here(present)
            begin = c.label(contact.key)
            follows = any(slot.number in story.FOLLOWED.values() for slot in here)
            if follows:         # only once: whoever fails walks to the marker
                alone = c.label(contact.key)
                c.test([("IS_INT_LVAR_EQUAL_TO_INT_VAR", turn, s["follow"])], alone)
                c.test([("IS_INT_VAR_EQUAL_TO_NUMBER", s["rested"], 1), ("CAN_PLAYER_START_MISSION", PLAYER)], done)
                c.add("SET_LVAR_INT", itself, 1)
                c.add("GOTO", begin)
                c.here(alone)
            c.test([(stand, CHAR, *spot.where, *spot.reach, 0)], elsewhere)
            c.test([("IS_INT_LVAR_EQUAL_TO_NUMBER", locked, 1)], start)
            c.test([("IS_INT_VAR_EQUAL_TO_NUMBER", told, 0)], done)
            c.add("PRINT_HELP", "AP_LOCK")
            c.add("SET_VAR_INT", told, 1)
            c.add("GOTO", done)

            c.here(start)
            c.test([("IS_INT_VAR_EQUAL_TO_NUMBER", away, 1), ("CAN_PLAYER_START_MISSION", PLAYER)], done)
            if follows:
                c.add("SET_LVAR_INT", itself, 0)
                c.here(begin)
            c.add("SET_VAR_INT", ON_MISSION, 1)
            for field, value in zip(("return_x", "return_y", "return_z", "return_heading"), story.outside_of(spot)):
                c.add("SET_VAR_FLOAT", s[field], value)
            x, y, *_ = story.outside_of(spot)
            c.add("GOSUB", self.wakes[story.nearest(story.HOSPITALS, x, y)])
            c.add("GOSUB", self.wakes[story.nearest(story.POLICE, x, y)])
            c.add("SET_VAR_INT_TO_LVAR_INT", s["slot"], turn)
            c.add("SET_VAR_INT", away, 0)
            c.add("GOSUB", hide)        # the next marker of this contact may be somewhere else
            for slot in here:
                other = c.label(contact.key)
                if slot is not here[-1]:
                    c.test([("IS_INT_LVAR_EQUAL_TO_NUMBER", turn, slot.number)], other)
                c.add("PRINT_BIG", slot.title, 1000, 2)
                c.add("SET_PLAYER_CONTROL", PLAYER, 0)
                if slot.number in story.FOLLOWED or slot.number in story.ONE_GATE:
                    c.add("SET_VAR_INT", s["follow"], story.FOLLOWED.get(slot.number, 0))
                dark = c.label(contact.key)
                if slot.number in story.FOLLOWED.values():      # the picture of the marker is only for who stands there
                    usual = c.label(contact.key)
                    c.test([("IS_INT_LVAR_EQUAL_TO_NUMBER", itself, 1)], usual)
                    c.add("GOSUB", self.hold)
                    c.add("GOSUB", self.scenes[JUST_DARK])
                    c.add("GOTO", dark)
                    c.here(usual)
                c.add("GOSUB", self.scenes[-1 if slot.number == 41 else spot.scene])
                c.here(dark)
                c.add("LOAD_AND_LAUNCH_MISSION_INTERNAL", story.mission_of(self.order[slot.number]))
                c.add("GOTO", top)
                if slot is not here[-1]:
                    c.here(other)

        c.here(elsewhere)    # not at the marker
        c.add("SET_VAR_INT", away, 1)
        c.add("SET_VAR_INT", told, 0)
        c.add("GOTO", done)
        c.here(hide)
        ready = c.label()
        c.test([("IS_INT_VAR_EQUAL_TO_NUMBER", shown, 1)], ready)
        c.add("REMOVE_BLIP", blip)
        c.add("SET_VAR_INT", shown, 0)
        c.here(ready)
        c.add("RETURN")
        c.here(done)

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

    def _check(self) -> None:
        """No old way into a story mission may be left, and every mission has to be started exactly once."""
        started: List[int] = []
        for part in [self.script.main] + self.script.missions:
            started += [o.args[0].value for o in part if o.name == "LOAD_AND_LAUNCH_MISSION_INTERNAL"
                        and o.args[0].value in range(11, 113) and o.args[0].value not in (71, 83)]
        # 40, the first evening with a girlfriend, is gone; the race and the film after it are started by the chain,
        # and the last mission also has the ending
        wanted = sorted([story.mission_of(n) for n in story.SLOT] + [RACE] * 3 + [WU_ZI_MU] * 2 + [story.LAST])
        races = [n for n in started if n == RACE]
        if sorted(n for n in started if n != RACE) != [n for n in wanted if n != RACE] or len(races) < 3:
            raise ValueError(f"some story missions can be started twice or never: {started}")


# ---------------------------------------------------------------- taking out what is no longer used
_ENDS = {"GOTO", "RETURN", "TERMINATE_THIS_SCRIPT"}


def prune(script: scm.Script) -> int:
    """Removes the parts of the main script nothing leads to any more, and the jumps to the very next instruction:
    there is little room in this script. Returns how many instructions went."""
    main = script.main
    at = {id(label): i for i, o in enumerate(main) for label in o.labels}
    todo, seen = [0], set()
    for part in (*script.missions, *script.streams):
        for o in part:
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
    left = [o for i, o in enumerate(main) if i in seen]
    script.main = []
    for o in reversed(left):
        after = script.main[-1] if script.main else None
        if after and o.name == "GOTO" and any(label is o.args[0].value for label in after.labels):
            after.labels[:0] = o.labels
        else:
            script.main.append(o)
    script.main.reverse()
    return len(main) - len(script.main)
