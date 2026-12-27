"""Random vehicles for side missions and side jobs.

The moment one of them starts, the vehicle the player sits in is exchanged for a random one of the same type. While it
runs, nothing asks for a certain vehicle any more. Firefighter is left alone: nothing else has a water cannon.

Side jobs (taxi, ambulance, police) still start with the button in their own vehicle, and that one comes back at the end,
so that they can be started again.

A course starts when the player gets into a vehicle in its parking space, whatever it is, and never anywhere else. The
one the game parks there becomes a random one. One the player has parked there himself is his choice, so he keeps it.
"""
from typing import Dict, List, NamedTuple, Tuple

try:
    from . import scm, shuffle
    from .missions import PLAYER, Code, State
except ImportError:
    import scm
    import shuffle
    from missions import PLAYER, Code, State

ON_MISSION = 207
CARS = shuffle.CARS_2 + shuffle.CARS_4      # what can be quick enough for the off-road missions
ANY = CARS + shuffle.VANS_2 + shuffle.VANS_4
ROOMY = shuffle.CARS_4 + shuffle.VANS_4             # seats for three patients, and doors for a fare
EVERY_CAR = tuple(n for n in range(90, 151) if n not in (120, 124, 125, 126, 131, 140, 141, 142, 143, 147, 150))     # no boats, trains, planes, toys


class Job(NamedTuple):
    asks: Tuple[int, ...]       # what the original wants to see the player in
    pool: Tuple[int, ...]


class Place(NamedTuple):
    """The parking space of a course."""
    x: float
    y: float
    z: float
    reach: float


JOBS: Dict[int, Job] = {
    7: Job((96,), CARS), 8: Job((90,), CARS), 9: Job((96,), CARS), 10: Job((129,), CARS),       # Patriot, Landstalker, Stallion
    11: Job((106,), ROOMY), 13: Job((116, 117, 122, 107), ANY), 14: Job((110, 128, 148), ROOMY)}
PLACES: Dict[int, Place] = {
    7: Place(1300, -642, 11.7, 6), 8: Place(63.4, -590.5, 25.9, 5), 9: Place(-218.5, 263.7, 3.5, 6), 10: Place(283.2, -566.4, 25.9, 5)}
LISTS: Tuple[Tuple[int, ...], ...] = tuple(sorted({job.pool for job in JOBS.values()})) + (EVERY_CAR,)
SPOTS = tuple((*place, JOBS[n].asks[0], n, LISTS.index(EVERY_CAR) + 1, 0) for n, place in PLACES.items())     # for the add-on
PATIENCE = 300      # frames for a model to load; after that everything stays as it is


def _routines(script: scm.Script, state: State) -> Dict[object, scm.Label]:
    """Adds them to the main script: one per pool that has a model picked, "put" that exchanges the vehicle, "back"."""
    c, s = Code(script), state
    car, model, old, x, y, z, turn, health, count = (s[f"ride_{n}"] for n in ("car", "model", "old", "x", "y", "z", "turn", "health", "count"))
    made: Dict[object, scm.Label] = {}
    pick = c.label("ride_pick")
    for number, pool in enumerate(LISTS[:-1], 1):
        made[pool] = c.here(c.label("ride_pool"))
        c.add("SET_VAR_INT", model, -number)        # the add-on puts a model of this list in its place
        c.add("GOTO", pick)
    c.here(pick)
    c.add("WAIT", 0)
    c.test([("IS_INT_VAR_GREATER_THAN_NUMBER", model, 0)], pick)
    c.add("RETURN")

    # what the player sits in; none of the original's scripts asks the game for the number of a model
    made["seen"] = c.label("ride_seen")
    c.here(made["seen"])
    c.add("SET_VAR_INT", old, 0)
    for m in sorted({m for n, job in JOBS.items() if n not in PLACES for m in job.asks}):
        other = c.label("ride_other")
        c.test([("IS_PLAYER_PLAYING", PLAYER), ("IS_PLAYER_IN_MODEL", PLAYER, m)], other)
        c.add("SET_VAR_INT", old, m)
        c.here(other)
    c.add("RETURN")

    made["put"], wait, stop = c.label("ride_put"), c.label("ride_wait"), c.label("ride_stop")
    c.here(made["put"])
    c.add("REQUEST_MODEL", model)
    c.add("SET_VAR_INT", count, 0)
    c.here(wait)
    c.add("WAIT", 0)
    c.add("ADD_VAL_TO_INT_VAR", count, 1)
    c.test([("NOT IS_INT_VAR_GREATER_THAN_NUMBER", count, PATIENCE), ("IS_PLAYER_PLAYING", PLAYER)], stop)
    c.test([("IS_PLAYER_IN_ANY_CAR", PLAYER)], stop)
    c.test([("HAS_MODEL_LOADED", model)], wait)
    c.add("STORE_CAR_PLAYER_IS_IN", PLAYER, car)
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

    made["back"], stay = c.label("ride_back"), c.label("ride_stay")
    c.here(made["back"])
    c.test([("IS_INT_VAR_GREATER_THAN_NUMBER", old, 0), ("IS_PLAYER_PLAYING", PLAYER), ("NOT IS_CAR_DEAD", car)], stay)
    c.test([("IS_PLAYER_IN_CAR", PLAYER, car)], stay)
    c.add("SET_VAR_INT_TO_VAR_INT", model, old)
    c.add("GOSUB", made["put"])
    c.here(stay)
    c.add("SET_VAR_INT", old, 0)
    c.add("RETURN")
    script.main += c.done()
    return made


def _start(mission: List[scm.Op]) -> int:
    """Where the exchange belongs: behind the name of the script and the flag that says a mission is running."""
    name = next(i for i, o in enumerate(mission) if o.name == "SCRIPT_NAME")
    flag = next(i for i, o in enumerate(mission) if o.name == "SET_VAR_INT" and o.args[0].value == 4 * ON_MISSION and o.args[1].value == 1)
    if max(name, flag) > 12:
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


def _trigger(main: List[scm.Op], number: int, model: int, state: State) -> None:
    """The main script's watch over a parking space: it has to see the sign of the add-on instead of the model. The original
    keeps in mind whether somebody came with the model from elsewhere; that is what the sign is for now."""
    launch, = [i for i, o in enumerate(main) if o.name == "LOAD_AND_LAUNCH_MISSION_INTERNAL" and o.args[0].value == number]
    asks = [i for i in range(launch - 40, launch) if main[i].name == "IS_PLAYER_IN_MODEL" and main[i].args[1].value == model]
    if len(asks) != 2 or main[asks[0] + 1].name != "IS_PLAYER_IN_AREA_2D":
        raise ValueError(f"side mission {number} is not started as it should be")
    for i, sign in zip(asks, (-1, number)):
        new = scm.op("IS_INT_VAR_EQUAL_TO_NUMBER", state["ride_parked"], sign)
        new.labels, main[i] = main[i].labels, new


def open_car_park(script: scm.Script) -> None:
    """Multistorey Mayhem: the original looks for the Stallion in the street next to the car park, so the one parked inside
    never starts it. Now the car park counts as well."""
    for o in script.main:
        if o.name == "IS_PLAYER_IN_AREA_2D" and [a.value for a in o.args[1:5]] == [238.0, -612.0, 267.0, -469.0]:
            o.args[3] = scm.op("IS_PLAYER_IN_AREA_2D", 312.0).args[0]
            return
    raise ValueError("the car park of Multistorey Mayhem is not watched")


def apply(script: scm.Script, state: State) -> None:
    routines = _routines(script, state)
    for number, job in JOBS.items():
        mission = script.missions[number]
        for i, o in enumerate(mission):
            if o.name == "IS_PLAYER_IN_MODEL":
                if o.args[1].value not in job.asks:
                    raise ValueError(f"side mission {number} asks for an unexpected vehicle")
                mission[i] = scm.op(("NOT " if o.negated else "") + "IS_PLAYER_IN_ANY_CAR", PLAYER)
                mission[i].labels = o.labels
        calls = [scm.op("GOSUB", routines[job.pool])]
        if number in PLACES:        # his own one stays
            _trigger(script.main, number, job.asks[0], state)
            stays = script.new_label("ride_own")
            behind = mission[_start(mission)]
            _insert(mission, _start(mission), [scm.op("ANDOR", 0), scm.op("IS_PLAYER_IN_MODEL", PLAYER, job.asks[0]), scm.op("GOTO_IF_FALSE", stays)]
                    + calls + [scm.op("GOSUB", routines["put"])])
            behind.labels.append(stays)
        else:
            _insert(mission, _end(mission), [scm.op("GOSUB", routines["back"])])
            _insert(mission, _start(mission), calls + [scm.op("GOSUB", routines[key]) for key in ("seen", "put")])
