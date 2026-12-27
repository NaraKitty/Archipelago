"""Random vehicles for races, side missions and side jobs.

The moment one of them starts, the vehicle the player sits in is exchanged for a random one of the same type. While it
runs, nothing asks for a certain vehicle any more. Firefighter is left alone: nothing else has a water cannon.

Side jobs (taxi, ambulance, police, garbage truck) still start with the button in their own vehicle, and that one comes
back at the end, so that they can be started again. After a street race the player gets his own vehicle back as well.

A course starts when the player gets into a vehicle of the right type in its parking space, whatever it is, and never
anywhere else. The one the game parks there becomes a random one. One the player has parked there himself is his choice,
so he keeps it.
"""
from typing import Dict, List, NamedTuple, Optional, Tuple

try:
    from . import scm, shuffle
    from .missions import PLAYER, Code, State
except ImportError:
    import scm
    import shuffle
    from missions import PLAYER, Code, State

ON_MISSION = 560
CARS = shuffle.CARS_2 + shuffle.CARS_4
ANY = CARS + shuffle.VANS_2 + shuffle.VANS_4
ROOMY = shuffle.CARS_4 + shuffle.VANS_4         # seats for three patients
BIG = (139, 145, 158, 159, 163, 180) + shuffle.VANS_2      # what can push a street empty
BIKES = shuffle.BIKES + (203, 204)
OWN = ()                # whatever the player comes with: a car stays a car. On foot it is a motorcycle
EVERY_BIKE = tuple(range(202, 211))
EVERY_CAR = tuple(n for n in range(130, 192) if n not in (164, 169))       # no plane, no toy


class Job(NamedTuple):
    asks: Tuple[int, ...]           # what the original wants to see the player in
    pool: Tuple[int, ...]
    handle: Optional[int] = None    # the variable in which the main script keeps the parked vehicle of this course


class Place(NamedTuple):
    """The parking space of a course."""
    models: Tuple[int, ...]         # what the original parks there
    takes: Tuple[int, ...]          # what counts as well
    spot: Tuple[float, float, float, float]     # x, y, z and how far from there


JOBS: Dict[int, Job] = {
    10: Job((151, 166, 181), ROOMY), 11: Job((147,), ROOMY), 12: Job((148, 157, 158, 162), ANY),        # taxi, paramedic, police
    13: Job((), BIG), 15: Job((139,), ANY), 20: Job((), BIKES, 3759), 21: Job((), BIKES), 22: Job((), BIKES),
    23: Job((), BIKES, 3761)}
RACE_START = 0xBDA4     # the routine of the main script that lines the cars of a street race up
RACES = (36, 37, 38, 39, 40, 41)
TIME_TRIALS = range(24, 34)
GIVEN = (42, 43, 44, 45)        # these put the player onto a motorcycle of their own
PLACES: Dict[int, Place] = {
    13: Place((138,), EVERY_CAR, (-83.9, -431.8, 15.3, 6)), 20: Place((206,), EVERY_BIKE, (448.7, -735.7, 16.1, 5)),
    21: Place((204,), EVERY_BIKE, (1038.1, -665.9, 14.4, 8)), 22: Place((203,), EVERY_BIKE, (136, -1265.2, 25.6, 8)),
    23: Place((210,), EVERY_BIKE, (1327.5, -531.9, 42.3, 5)), 24: Place((210, 209), EVERY_BIKE, (796.5, 15, 5, 5)),
    42: Place((206,), EVERY_BIKE, (875.7, -805.6, 14.5, 5)), 43: Place((202,), EVERY_BIKE, (-666.8, 54.1, 18.7, 5)),
    44: Place((207,), EVERY_BIKE, (946.2, -418.6, 14.6, 5)), 45: Place((210,), EVERY_BIKE, (1162.4, 0.6, 1.2, 5))}
POOLS: Tuple[Tuple[int, ...], ...] = tuple(sorted(({job.pool for job in JOBS.values()} | {CARS, BIKES}) - {OWN}))
LISTS = POOLS + (EVERY_CAR, EVERY_BIKE)         # for the add-on
SPOTS = tuple((*place.spot, place.models[0], n, LISTS.index(place.takes) + 1, 0) for n, place in PLACES.items())
PATIENCE = 300          # frames for a model to load; after that everything stays as it is


def _routines(script: scm.Script, state: State) -> Dict[object, scm.Label]:
    """Adds them to the main script: one per pool that has a model picked, "put" that exchanges the vehicle, "back"."""
    c, s = Code(script), state
    car, model, old, x, y, z, turn, health, count = (s[f"ride_{n}"] for n in ("car", "model", "old", "x", "y", "z", "turn", "health", "count"))
    made: Dict[object, scm.Label] = {}
    pick = c.label("ride_pick")
    for number, pool in enumerate(POOLS, 1):
        made[pool] = c.here(c.label("ride_pool"))
        c.add("SET_VAR_INT", model, -number)        # the add-on puts a model of this list in its place
        c.add("GOTO", pick)
    c.here(pick)
    c.add("WAIT", 0)
    c.test([("IS_INT_VAR_GREATER_THAN_NUMBER", model, 0)], pick)
    c.add("RETURN")
    made[OWN], no_car = c.label("ride_pick_own"), c.label("ride_pick_bike")
    c.here(made[OWN])
    c.test([("IS_PLAYER_IN_ANY_CAR", PLAYER), ("NOT IS_PLAYER_ON_ANY_BIKE", PLAYER)], no_car)
    c.add("GOTO", made[CARS])
    c.here(no_car)
    c.add("GOTO", made[BIKES])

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
    c.test([("NOT IS_INT_VAR_GREATER_THAN_NUMBER", count, PATIENCE), ("IS_PLAYER_PLAYING", PLAYER)], stop)
    c.test([("IS_PLAYER_IN_ANY_CAR", PLAYER)], stop)
    c.test([("HAS_MODEL_LOADED", model)], wait)
    c.add("STORE_CAR_PLAYER_IS_IN", PLAYER, car)
    c.add("GET_CAR_MODEL", car, old)
    c.add("GET_CAR_COORDINATES", car, x, y, z)
    c.add("GET_CAR_HEADING", car, turn)
    c.add("GET_CAR_HEALTH", car, health)
    c.add("WARP_PLAYER_FROM_CAR_TO_COORD", PLAYER, x, y, z)
    c.add("DELETE_CAR", car)
    c.add("ADD_VAL_TO_FLOAT_VAR", z, -0.5)      # the game puts the wheels there, not the middle
    c.add("CREATE_CAR", model, x, y, z, car)
    c.add("SET_CAR_HEADING", car, turn)
    c.add("SET_CAR_HEALTH", car, health)
    c.add("WARP_PLAYER_INTO_CAR", PLAYER, car)
    c.here(stop)
    c.add("MARK_MODEL_AS_NO_LONGER_NEEDED", model)
    c.add("RETURN")

    # a course that starts in a parking space: his own vehicle stays, and its model is what the course gives him later
    made["keep"] = c.label("ride_keep")
    c.here(made["keep"])
    c.add("SET_VAR_INT", old, 0)
    c.test([("IS_PLAYER_PLAYING", PLAYER), ("IS_PLAYER_IN_ANY_CAR", PLAYER)], made[BIKES])
    c.add("STORE_CAR_PLAYER_IS_IN_NO_SAVE", PLAYER, car)
    c.add("GET_CAR_MODEL", car, model)
    c.add("RETURN")

    made["back"], stay = c.label("ride_back"), c.label("ride_stay")
    c.here(made["back"])
    c.test([("IS_INT_VAR_GREATER_THAN_NUMBER", old, 0), ("IS_PLAYER_PLAYING", PLAYER), ("NOT IS_CAR_DEAD", car)], stay)
    c.test([("IS_PLAYER_IN_CAR", PLAYER, car)], stay)
    c.add("SET_VAR_INT_TO_VAR_INT", model, old)
    c.add("GOSUB", made["exchange"])
    c.here(stay)
    c.add("SET_VAR_INT", old, 0)
    c.add("RETURN")
    script.main += c.done()
    return made


def _start(mission: List[scm.Op]) -> int:
    """Where the exchange belongs: behind the flag that says a mission is running."""
    return 1 + next(i for i, o in enumerate(mission) if o.name == "SET_VAR_INT" and o.args[0] == scm.variable(ON_MISSION) and o.args[1].value == 1)


def _end(mission: List[scm.Op]) -> int:
    """In front of the last routine, which tidies up."""
    last = next(i for i, o in enumerate(mission) if o.name == "TERMINATE_THIS_SCRIPT")
    while mission[last].name != "GOSUB":
        last -= 1
    return last


def _insert(mission: List[scm.Op], at: int, new: List[scm.Op]) -> None:
    new[0].labels, mission[at].labels = mission[at].labels, []
    mission[at:at] = new


def _forget_model(mission: List[scm.Op], asks: Tuple[int, ...]) -> None:
    """Any vehicle will do where the original wants a certain one."""
    for i, o in enumerate(mission):
        if o.name == "IS_PLAYER_IN_MODEL":
            if o.args[1].value not in asks:
                raise ValueError("a side mission asks for an unexpected vehicle")
            mission[i] = scm.op(("NOT " if o.negated else "") + "IS_PLAYER_IN_ANY_CAR", PLAYER)
            mission[i].labels = o.labels


def _triggers(main: List[scm.Op], state: State) -> None:
    """The main script's watch over the parking spaces: it has to see the sign of the add-on instead of the models. The
    original keeps in mind whether somebody came with the model from elsewhere; that is what the sign is for now."""
    end = 0
    for number, place in PLACES.items():
        launch = next(i for i, o in enumerate(main) if o.name == "LOAD_AND_LAUNCH_MISSION_INTERNAL" and o.args[0].value == number)
        asks = [i for i in range(launch) if main[i].name == "IS_PLAYER_IN_MODEL" and main[i].args[1].value in place.models][-2 * len(place.models):]
        if number == TIME_TRIALS[0]:        # behind them comes a menu
            asks = [i for i, o in enumerate(main[end:launch], end) if o.name == "IS_PLAYER_IN_MODEL"]
        middle = asks[len(place.models)]
        if len(asks) != 2 * len(place.models) or asks[0] < end or not all(
                o.name in ("IS_PLAYER_IN_AREA_3D", "LOCATE_PLAYER_ANY_MEANS_2D") and o.negated for o in main[middle - 40:middle] if "AREA_3D" in o.name):
            raise ValueError(f"side mission {number} is not started as it should be")
        for i in asks:
            new = scm.op("IS_INT_VAR_EQUAL_TO_NUMBER", state["ride_parked"], -1 if i < middle else number)
            new.labels, main[i] = main[i].labels, new
        end = launch


def apply(script: scm.Script, state: State) -> None:
    routines = _routines(script, state)
    _triggers(script.main, state)

    def parked(number: int) -> Tuple[List[scm.Op], scm.Label]:
        """What was parked there by the game is exchanged, and his own one stays. The label belongs behind it."""
        on = script.new_label("ride_on")
        models = PLACES[min(number, 24) if number in TIME_TRIALS else number].models
        code = [scm.op("GOSUB", routines["keep"])] + ([scm.op("ANDOR", 20 + len(models))] if len(models) > 1 else [])
        code += [scm.op("IS_PLAYER_IN_MODEL", PLAYER, m) for m in models] + [scm.op("GOTO_IF_FALSE", on)]
        return code + [scm.op("GOSUB", routines[BIG if number == 13 else BIKES]), scm.op("GOSUB", routines["put"]), scm.op("SET_VAR_INT", state["ride_old"], 0)], on

    for number, job in JOBS.items():
        mission = script.missions[number]
        _forget_model(mission, job.asks)
        at = _start(mission)
        if number not in PLACES:
            _insert(mission, at, [scm.op("GOSUB", routines[key]) for key in (job.pool, "put")])
            _insert(mission, _end(mission), [scm.op("GOSUB", routines["back"])])
            continue
        calls, on = parked(number)
        behind = mission[at]
        _insert(mission, at, calls)
        if job.handle:                  # and the course looks after the vehicle that is there now
            none = script.new_label("ride_none")
            more = [scm.op("ANDOR", 2), scm.op("IS_PLAYER_PLAYING", PLAYER), scm.op("IS_PLAYER_IN_ANY_CAR", PLAYER), scm.op("GOTO_IF_FALSE", none),
                    scm.op("STORE_CAR_PLAYER_IS_IN", PLAYER, scm.variable(job.handle))]
            more[0].labels.append(on)
            on = none
            where = mission.index(behind)
            mission[where:where] = more
        behind.labels.append(on)
    start = next(i for i, o in enumerate(script.main) if o.at == RACE_START)
    _insert(script.main, start, [scm.op("GOSUB", routines[key]) for key in (OWN, "put")])
    for number in RACES:
        mission = script.missions[number]
        _insert(mission, _end(mission), [scm.op("GOSUB", routines["back"])])
    for number in (*TIME_TRIALS, *GIVEN):
        mission = script.missions[number]
        models = PLACES[number if number in GIVEN else TIME_TRIALS[0]].models
        for o in mission:
            index = shuffle._CAR_OPS.get(o.name)
            if index is not None and shuffle._is_whole(o.args[index]) and o.args[index].value in models:
                o.args[index] = state["ride_model"]
        calls, on = parked(number)
        behind = mission[_start(mission)]
        _insert(mission, _start(mission), calls)
        behind.labels.append(on)
