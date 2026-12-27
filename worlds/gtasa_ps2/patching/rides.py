"""Random vehicles for races, side missions and side jobs.

The moment one of them starts, the vehicle the player sits in is exchanged for a random one of the same type. While it
runs, nothing asks for a certain vehicle any more. Firefighter is left alone: nothing else has a water cannon.

Side jobs (taxi, paramedic, vigilante, burglary, pimping) still start with the button in their own vehicle, and that one
comes back at the end, so that they can be started again.

A course starts when the player gets into a vehicle of the right type in its parking space, whatever it is, and never
anywhere else. The one the game parks there becomes a random one. One the player has parked there himself is his choice,
so he keeps it.

Races, stadium events and the triathlon bring vehicles of their own: they are new ones every time. The three races that are
missions of the story are left to the setting for missions, and airplanes stay what they are.
"""
from typing import Dict, List, NamedTuple, Tuple

try:
    from . import scm, shuffle
    from .missions import CHAR, ON_MISSION, Code, State
except ImportError:
    import scm
    import shuffle
    from missions import CHAR, ON_MISSION, Code, State

CARS = shuffle.CARS_2 + shuffle.CARS_4
ANY = CARS + shuffle.VANS_2 + shuffle.VANS_4
ROOMY = shuffle.CARS_4 + shuffle.VANS_4     # seats for three
BICYCLES, SMALL_BIKES = (481, 509, 510), (448, 462)
BIKES = shuffle.BIKES + SMALL_BIKES
FAST_BIKES = (461, 521, 522, 581)
TWO_WHEELS = BICYCLES + BIKES
EVERY_BIKE = tuple(sorted(TWO_WHEELS + (523,)))
KARTS = (424, 457, 471, 485, 530, 568, 571, 572, 583)
HELICOPTERS = shuffle.HELICOPTERS + (417, 447, 469, 548, 563)
SAME = ()               # whatever the player comes with: a car stays a car, and a motorcycle a motorcycle


class Job(NamedTuple):
    asks: Tuple[int, ...]           # what the original wants to see the player in
    pool: Tuple[int, ...]
    but: Tuple[int, ...] = ()       # these are not exchanged


class Place(NamedTuple):
    """A parking space of a course."""
    model: int                      # what the original parks there
    flag: int                       # where the original remembers that the player has come with this model from elsewhere
    pool: Tuple[int, ...]           # what it becomes
    spot: Tuple[float, float, float, float]     # x, y, z and how far from there


JOBS: Dict[int, Job] = {121: Job((), ROOMY), 122: Job((416,), ROOMY), 124: Job((), SAME, (425, 430, 497)), 125: Job((), ANY), 127: Job((), ROOMY)}
COURIER, MOUNTAIN, STUNT = 131, 132, 133
STUNT_KIND = 726        # which of the two stunt courses: 0 or 1
PLACES: Dict[int, Tuple[Place, ...]] = {
    COURIER: (Place(481, 189, TWO_WHEELS, (1359.45, -1755, 12.85, 4)), Place(463, 189, TWO_WHEELS, (-2590.44, 73.21, 3.91, 4)),
              Place(462, 189, TWO_WHEELS, (1887.79, 2087.39, 10.05, 4))),
    MOUNTAIN: (Place(510, 175, TWO_WHEELS, (-2309.23, -1651.22, 483.09, 10.5)),),
    # one course needs jumps out of a standing start, the other one high speed
    STUNT: (Place(481, 152, BICYCLES, (1946.09, -1380.72, 18, 4)), Place(522, 153, FAST_BIKES, (-1696.53, 77.72, 3.55, 4)))}
SIGN = {place: number * 10 + i * (number == STUNT) for number, places in PLACES.items() for i, place in enumerate(places)}
RACES, RACE_TABLE, STORY_RACES = 35, 716, (0, 7, 8)
STADIUM_CARS, STADIUM_BIKES, TRIATHLON = 128, 129, 130
POOLS: Tuple[Tuple[int, ...], ...] = (ANY, BICYCLES, BIKES, CARS, FAST_BIKES, HELICOPTERS, KARTS, ROOMY, TWO_WHEELS)
LISTS = POOLS + (EVERY_BIKE,)       # for the add-on
SPOTS = tuple((*place.spot, place.model, SIGN[place], len(LISTS), 0) for places in PLACES.values() for place in places)
PATIENCE = 300      # frames for a model to load; after that everything stays as it is


def _routines(script: scm.Script, state: State) -> Dict[object, scm.Label]:
    """Adds them to the main script: one per pool that has a model picked, "put" that exchanges the vehicle, "back"."""
    c, s = Code(script), state
    car, model, old, x, y, z, turn, health, count = (s[f"ride_{n}"] for n in ("car", "model", "old", "x", "y", "z", "turn", "health", "count"))
    made: Dict[object, scm.Label] = {}
    pick = c.label("ride_pick")
    for number, pool in enumerate(POOLS, 1):
        made[pool] = c.here(c.label("ride_pool"))
        c.add("SET_VAR_INT", model, -number)        # the add-on puts a model of this pool in its place
        c.add("GOTO", pick)
    c.here(pick)
    c.add("WAIT", 0)
    c.test([("IS_INT_VAR_GREATER_THAN_NUMBER", model, 0)], pick)
    c.add("RETURN")
    made[SAME], a_car = c.label("ride_pick_same"), c.label("ride_pick_car")
    c.here(made[SAME])
    c.test([("IS_CHAR_ON_ANY_BIKE", CHAR)], a_car)
    c.add("GOTO", made[BIKES])
    c.here(a_car)
    c.add("GOTO", made[CARS])

    made["put"], wait, stop = c.label("ride_put"), c.label("ride_wait"), c.label("ride_stop")
    c.here(made["put"])
    c.add("SET_VAR_INT", old, 0)
    made["exchange"] = c.label("ride_exchange")
    c.here(made["exchange"])
    c.add("REQUEST_MODEL", model)
    c.add("SET_VAR_INT", count, 0)
    c.here(wait)
    c.add("WAIT", 0)
    c.add("ADD_VAL_TO_INT_VAR", count, 1)
    c.test([("NOT IS_INT_VAR_GREATER_THAN_NUMBER", count, PATIENCE), ("NOT IS_CHAR_DEAD", CHAR), ("IS_CHAR_IN_ANY_CAR", CHAR)], stop)
    c.test([("HAS_MODEL_LOADED", model)], wait)
    c.add("STORE_CAR_CHAR_IS_IN_NO_SAVE", CHAR, car)
    c.add("GET_CAR_MODEL", car, old)
    c.add("GET_CAR_COORDINATES", car, x, y, z)
    c.add("GET_CAR_HEADING", car, turn)
    c.add("GET_CAR_HEALTH", car, health)
    c.add("WARP_CHAR_FROM_CAR_TO_COORD", CHAR, x, y, z)
    c.add("DELETE_CAR", car)
    c.add("ADD_VAL_TO_FLOAT_VAR", z, -0.5)      # the game puts the wheels there, not the middle
    c.add("CREATE_CAR", model, x, y, z, car)
    c.add("SET_CAR_HEADING", car, turn)
    c.add("SET_CAR_HEALTH", car, health)
    c.add("WARP_CHAR_INTO_CAR", CHAR, car)
    c.here(stop)
    c.add("MARK_MODEL_AS_NO_LONGER_NEEDED", model)
    c.add("RETURN")

    made["back"], stay = c.label("ride_back"), c.label("ride_stay")
    c.here(made["back"])
    c.test([("IS_INT_VAR_GREATER_THAN_NUMBER", old, 0), ("NOT IS_CHAR_DEAD", CHAR), ("NOT IS_CAR_DEAD", car)], stay)
    c.test([("IS_CHAR_IN_CAR", CHAR, car)], stay)
    c.add("SET_VAR_INT_TO_VAR_INT", model, old)
    c.add("GOSUB", made["exchange"])
    c.here(stay)
    c.add("SET_VAR_INT", old, 0)
    c.add("RETURN")
    script.main += c.done()
    return made


def _is(a: scm.Arg, value: int) -> bool:
    return shuffle._is_whole(a) and a.value == value


def _start(mission: List[scm.Op]) -> int:
    """Where the exchange belongs: behind the name of the script and the flag that says a mission is running."""
    name = next(i for i, o in enumerate(mission) if o.name == "SCRIPT_NAME")
    flag = next(i for i, o in enumerate(mission) if o.name == "SET_VAR_INT" and o.args[0].value == ON_MISSION.value and o.args[1].value == 1)
    if max(name, flag) > 40:
        raise ValueError("a side mission does not begin as it should")
    return max(name, flag) + 1


def _end(mission: List[scm.Op]) -> int:
    """In front of the last routine, which tidies up."""
    last = next(i for i, o in enumerate(mission) if o.name == "TERMINATE_THIS_SCRIPT")
    if mission[last - 1].name != "GOSUB" or last > 8:
        raise ValueError("a side mission does not end as it should")
    return last - 1


def _insert(mission: List[scm.Op], at: int, new: List[scm.Op]) -> None:
    new[0].labels, mission[at].labels = mission[at].labels, []
    mission[at:at] = new


def _forget_model(mission: List[scm.Op], asks: Tuple[int, ...]) -> None:
    """Any vehicle will do where the original wants a certain one."""
    for i, o in enumerate(mission):
        if o.name in ("IS_CHAR_IN_TAXI", "IS_CHAR_IN_ANY_POLICE_VEHICLE") or (o.name == "IS_CHAR_IN_MODEL" and o.args[1].value in asks):
            if o.args[0].value != CHAR.value:
                raise ValueError("a side mission asks for the vehicle of somebody else")
            mission[i] = scm.op(("NOT " if o.negated else "") + "IS_CHAR_IN_ANY_CAR", CHAR)
            mission[i].labels = o.labels


def _triggers(main: List[scm.Op], state: State) -> None:
    """The main script's watch over the parking spaces: it has to see the sign of the add-on instead of the models."""
    begin = next(i for i, o in enumerate(main) if o.name == "SCRIPT_NAME" and o.args[0].value == "ODDVEH")
    for number, places in PLACES.items():
        for place in places:
            end = next(i for i in range(begin + 1, len(main)) if main[i].name == "SCRIPT_NAME")
            asks = [i for i in range(begin, end) if main[i].name == "IS_CHAR_IN_MODEL" and _is(main[i].args[1], place.model)
                    and any(o.name in ("SET_VAR_INT", "IS_INT_VAR_EQUAL_TO_NUMBER") and o.args[0].value == 4 * place.flag for o in main[i:i + 6])]
            if len(asks) != 2 or main[asks[0] + 3].name != "LOCATE_CHAR_ANY_MEANS_3D" or main[asks[0] + 5].name != "SET_VAR_INT":
                raise ValueError(f"side mission {number} is not started as it should be")
            new = scm.op("IS_INT_VAR_EQUAL_TO_NUMBER", state["ride_parked"], SIGN[place])
            new.labels, main[asks[1]] = main[asks[1]].labels, new
            first, behind = asks[0] - 1, asks[0] + 6        # whether he came from elsewhere is part of the sign now
            main[behind].labels = main[first].labels + main[behind].labels
            del main[first:behind]
    end = next(i for i in range(begin + 1, len(main)) if main[i].name == "SCRIPT_NAME")
    skill = [o for o in main[begin:end] if o.name == "IS_INT_VAR_GREATER_OR_EQUAL_TO_NUMBER" and o.args[1].value in (200, 400)]
    if len(skill) != 2:
        raise ValueError("the bicycle courses do not ask for skill as they should")
    for o in skill:         # it is not a bicycle any more
        o.args[1] = scm.number(0)


def _races(mission: List[scm.Op], state: State, routines: Dict[object, scm.Label]) -> None:
    """The table of every race: six random ones, or three kinds if there are more, as many as the original has in memory."""
    kinds = {**{m: BIKES for m in BIKES}, 468: BIKES, 571: KARTS, 568: KARTS, 487: HELICOPTERS, 488: HELICOPTERS, 425: HELICOPTERS}
    entries = [i for i, o in enumerate(mission) if o.name == "SET_LVAR_INT_TO_CONSTANT" and o.args[0].kind == scm.LOCAL
               and RACE_TABLE <= o.args[0].value < RACE_TABLE + 16]
    races: List[List[int]] = []
    for i in entries:
        if mission[i].args[0].value == RACE_TABLE:
            races.append([])
        races[-1].append(i)
    if len(races) != 27:
        raise ValueError("the table of the races is not as it should be")
    for number, places in reversed(list(enumerate(races))):
        models = [mission[i].args[1].value for i in places]
        if number in STORY_RACES or models[0] in (476, 513, 520):       # airplanes
            continue
        pool = kinds.get(models[0], CARS)
        for entry in reversed(range(len(places))):
            at, where = places[entry], mission[places[entry]].args[0]
            if len(places) > 6 and entry > 2:
                new = [scm.op("SET_LVAR_INT_TO_LVAR_INT", where, scm.Arg(scm.LOCAL, RACE_TABLE + entry % 3))]
            else:
                new = [scm.op("GOSUB", routines[pool]), scm.op("SET_LVAR_INT_TO_VAR_INT", where, state["ride_model"])]
            new[0].labels = mission[at].labels
            mission[at:at + 1] = new


def _brought(script: scm.Script, state: State, routines: Dict[object, scm.Label]) -> None:
    """Two stadium events and the triathlon put a vehicle of their own there."""
    model = state["ride_model"]
    mission = script.missions[STADIUM_BIKES]
    seen = 0
    for o in mission:
        index = 1 if o.name == "IS_CHAR_IN_MODEL" else 0
        if o.name in ("REQUEST_MODEL", "HAS_MODEL_LOADED", "CREATE_CAR", "MARK_MODEL_AS_NO_LONGER_NEEDED", "IS_CHAR_IN_MODEL") and _is(o.args[index], 468):
            o.args[index] = model
            seen += 1
    if seen != 8:
        raise ValueError("the stadium event with motorcycles is not as it should be")
    _insert(mission, _start(mission), [scm.op("GOSUB", routines[BIKES])])

    for number, old, pool in ((STADIUM_CARS, 504, ANY), (TRIATHLON, 510, TWO_WHEELS)):
        mission = script.missions[number]
        his = [i for i, o in enumerate(mission) if o.name == "CREATE_CAR" and _is(o.args[0], old) and
               (mission[i + 5].name == "WARP_CHAR_INTO_CAR" and mission[i + 5].args[0].value == CHAR.value if number == STADIUM_CARS else True)]
        load = [i for i, o in enumerate(mission) if o.name == "REQUEST_MODEL" and _is(o.args[0], old)]
        if len(his) != 1 or len(load) != 1 or load[0] > his[0]:
            raise ValueError(f"side mission {number} does not bring its vehicle as it should")
        mission[his[0]].args[0] = model
        mission.insert(his[0] + 1, scm.op("MARK_MODEL_AS_NO_LONGER_NEEDED", model))
        _insert(mission, load[0], [scm.op("GOSUB", routines[pool]), scm.op("REQUEST_MODEL", model), scm.op("LOAD_ALL_MODELS_NOW")])


def apply(script: scm.Script, state: State) -> None:
    routines = _routines(script, state)
    _triggers(script.main, state)
    for number, job in JOBS.items():
        mission = script.missions[number]
        _forget_model(mission, job.asks)
        at = _start(mission)
        behind = mission[at]
        calls = [scm.op("GOSUB", routines[job.pool]), scm.op("GOSUB", routines["put"])]
        if job.but:
            skip = script.new_label("ride_own")
            calls = [scm.op("SET_VAR_INT", state["ride_old"], 0), scm.op("ANDOR", len(job.but) - 1),
                     *(scm.op("NOT IS_CHAR_IN_MODEL", CHAR, m) for m in job.but), scm.op("GOTO_IF_FALSE", skip)] + calls
        _insert(mission, at, calls)
        if job.but:
            behind.labels.append(skip)
        _insert(mission, _end(mission), [scm.op("GOSUB", routines["back"])])
    for number, places in PLACES.items():       # his own one stays
        mission = script.missions[number]
        at = _start(mission)
        behind, calls, done = mission[at], [], script.new_label("ride_done")
        waiting: List[scm.Label] = []
        for i, place in enumerate(places):
            other = script.new_label("ride_other")
            kind = [scm.op("IS_INT_VAR_EQUAL_TO_NUMBER", scm.variable(STUNT_KIND), i)] if number == STUNT else []
            part = [scm.op("ANDOR", len(kind)), scm.op("IS_CHAR_IN_MODEL", CHAR, place.model), *kind, scm.op("GOTO_IF_FALSE", other),
                    scm.op("GOSUB", routines[place.pool]), scm.op("GOSUB", routines["put"]), scm.op("GOTO", done)]
            part[0].labels, waiting = waiting, [other]
            calls += part
        _insert(mission, at, calls)
        behind.labels += waiting + [done]
    _races(script.missions[RACES], state, routines)
    _brought(script, state, routines)
