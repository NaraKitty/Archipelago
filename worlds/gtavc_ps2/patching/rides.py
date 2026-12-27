"""Random vehicles for races, side missions and side jobs.

The moment one of them starts, the vehicle the player sits in is exchanged for a random one of the same type. While it
runs, nothing asks for a certain vehicle any more. Firefighter is left alone: nothing else has a water cannon.

Side jobs (taxi, ambulance, police) still start with the button in their own vehicle, and that one comes back at the end,
so that they can be started again. After a street race the player gets his own vehicle back as well.

A course starts when the player gets into a vehicle of the right type in its parking space, whatever it is, and never
anywhere else. The one the game parks there becomes a random one. One the player has parked there himself is his choice,
so he keeps it. The three stadium events bring a vehicle of their own: it is a new one every time.
"""
from typing import Dict, List, NamedTuple, Optional, Tuple

try:
    from . import scm, shuffle
    from .missions import PLAYER, Code, State
except ImportError:
    import scm
    import shuffle
    from missions import PLAYER, Code, State

ON_MISSION = 313
JINGLE = 1              # TOOL_JINGLE in runtime/addon.c: the horn plays the jingle of the ice cream van
CARS = shuffle.CARS_2 + shuffle.CARS_4
ANY = CARS + shuffle.VANS_2 + shuffle.VANS_4
ROOMY = shuffle.CARS_4 + shuffle.VANS_4     # seats for three patients
BIKES, BOATS = shuffle.BIKES + (178, 192), shuffle.FAST_BOATS
HELICOPTERS = (155, 227) + shuffle.HELICOPTERS
OWN = ()                # whatever the player comes with: a car stays a car, and a motorcycle a motorcycle
EVERY_BIKE = BIKES
EVERY_BOAT = shuffle.FAST_BOATS + shuffle.SLOW_BOATS
EVERY_HELICOPTER = HELICOPTERS + (177,)
EVERY_CAR = tuple(n for n in range(130, 237) if n not in EVERY_BIKE + EVERY_BOAT + EVERY_HELICOPTER + (154, 160, 165, 171, 180, 181, 190, 194, 195, 231, 235))


class Job(NamedTuple):
    asks: Tuple[int, ...]           # what the original wants to see the player in
    pool: Tuple[int, ...]
    tool: int = 0
    text: Optional[str] = None      # the exchange belongs in front of the scene with this text, not at the start


class Place(NamedTuple):
    """The parking spaces of a course."""
    models: Tuple[int, ...]         # what the original parks there
    takes: Tuple[int, ...]          # what counts as well
    spots: Tuple[Tuple[float, float, float, float], ...]        # x, y, z and how far from there
    drive_in: bool = False          # the original's vehicle may also come from elsewhere


JOBS: Dict[int, Job] = {
    75: Job((), ROOMY), 76: Job((146,), ROOMY), 78: Job((155, 147), ANY),                 # taxi, paramedic, police
    82: Job((), OWN, text="RACES_4"), 83: Job((), ANY, JINGLE), **{n: Job((), HELICOPTERS) for n in (84, 85, 86, 87)},
    88: Job((198,), BIKES), 89: Job((130,), CARS), 90: Job((191,), BIKES), 91: Job((169,), CARS), 92: Job((), BIKES),
    96: Job((), BOATS)}
PLACES: Dict[int, Place] = {
    83: Place((153,), EVERY_CAR, ((-866.5, -572, 10.5, 5),), True),
    84: Place((199,), EVERY_HELICOPTER, ((-569.1, 851.1, 22.8, 6),), True), 85: Place((199,), EVERY_HELICOPTER, ((28.4, -1311.8, 16.5, 6),), True),
    86: Place((199,), EVERY_HELICOPTER, ((375.8, 332.9, 11.5, 6),), True), 87: Place((199,), EVERY_HELICOPTER, ((-886.6, 236.6, 14, 6),), True),
    88: Place((198,), EVERY_BIKE, ((-425, 1410, 10.5, 5),)), 89: Place((130,), EVERY_CAR, ((-425, 1410, 10.5, 5),)),
    90: Place((191,), EVERY_BIKE, ((507.4, -308.8, 12.8, 4),)), 91: Place((169,), EVERY_CAR, ((127, -1158, 32, 4),)),
    92: Place((178,), EVERY_BIKE, ((-904.2, 808.9, 10.5, 8), (-1028.2, 82.2, 11.2, 8), (413.8, 97.7, 10.5, 8))),
    96: Place((176, 223), EVERY_BOAT, ((-585.8, -1506.8, 5, 14),))}
# events that put the player into a vehicle: mission -> (its model, what else it can be)
GIVEN: Dict[int, Tuple[int, Tuple[int, ...]]] = {79: (224, CARS), 80: (234, ANY), 81: (198, BIKES)}
POOLS: Tuple[Tuple[int, ...], ...] = tuple(sorted(({job.pool for job in JOBS.values()} | {pool for _, pool in GIVEN.values()} | {CARS, BIKES}) - {OWN}))
LISTS = POOLS + tuple(sorted({place.takes for place in PLACES.values()} - set(POOLS)))      # for the add-on
SPOTS = tuple((*spot, place.models[0], n, LISTS.index(place.takes) + 1, int(place.drive_in)) for n, place in PLACES.items() for spot in place.spots)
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
    made[OWN], car_pool = c.label("ride_pick_own"), c.label("ride_pick_car")
    c.here(made[OWN])
    c.test([("IS_PLAYER_ON_ANY_BIKE", PLAYER)], car_pool)
    c.add("GOTO", made[BIKES])
    c.here(car_pool)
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

    made["back"], stay = c.label("ride_back"), c.label("ride_stay")
    c.here(made["back"])
    c.test([("IS_INT_VAR_GREATER_THAN_NUMBER", old, 0), ("IS_PLAYER_PLAYING", PLAYER), ("NOT IS_CAR_DEAD", car)], stay)
    c.test([("IS_PLAYER_IN_CAR", PLAYER, car)], stay)
    c.add("SET_VAR_INT_TO_VAR_INT", model, old)
    c.add("GOSUB", made["exchange"])
    c.here(stay)
    c.add("SET_VAR_INT", old, 0)
    c.add("SET_VAR_INT", s["ride_tool"], 0)
    c.add("RETURN")
    script.main += c.done()
    return made


# random weapons load their models at the very beginning of a mission and let go of them at the very end, see `shuffle.mission_weapons`
_LOADING = ("REQUEST_MODEL", "LOAD_ALL_MODELS_NOW", "MARK_MODEL_AS_NO_LONGER_NEEDED")


def _start(mission: List[scm.Op]) -> int:
    """Where the exchange belongs: behind the name of the script and the flag that says a mission is running."""
    name = next(i for i, o in enumerate(mission) if o.name == "SCRIPT_NAME")
    flag = next(i for i, o in enumerate(mission) if o.name == "SET_VAR_INT" and o.args[0].value == 4 * ON_MISSION and o.args[1].value == 1)
    if sum(o.name not in _LOADING for o in mission[:max(name, flag)]) > 20:
        raise ValueError("a side mission does not begin as it should")
    return max(name, flag) + 1


def _before(mission: List[scm.Op], text: str) -> int:
    """The beginning of the scene with this text: where the player loses control."""
    i, = [i for i, o in enumerate(mission) if o.name == "PRINT_BIG" and o.args[0].value == text]
    while mission[i].name != "SET_PLAYER_CONTROL":
        i -= 1
    return i


def _end(mission: List[scm.Op]) -> int:
    """In front of the last routine, which tidies up."""
    end = next(i for i, o in enumerate(mission) if o.name == "TERMINATE_THIS_SCRIPT")
    frame = [i for i in range(end) if mission[i].name not in _LOADING]
    if mission[frame[-1]].name != "GOSUB" or len(frame) > 8:
        raise ValueError("a side mission does not end as it should")
    return frame[-1]


def _insert(mission: List[scm.Op], at: int, new: List[scm.Op]) -> None:
    new[0].labels, mission[at].labels = mission[at].labels, []
    mission[at:at] = new


def _forget_model(mission: List[scm.Op], asks: Tuple[int, ...]) -> None:
    """Any vehicle will do where the original wants a certain one."""
    for i, o in enumerate(mission):
        if o.name == "IS_PLAYER_IN_MODEL" and o.args[1].value not in asks:
            raise ValueError("a side mission asks for an unexpected vehicle")
        if o.name in ("IS_PLAYER_IN_MODEL", "IS_CHAR_IN_ANY_POLICE_VEHICLE"):
            mission[i] = scm.op(("NOT " if o.negated else "") + "IS_PLAYER_IN_ANY_CAR", PLAYER)
            mission[i].labels = o.labels


def _triggers(main: List[scm.Op], state: State) -> None:
    """The main script's watch over the parking spaces: it has to see the sign of the add-on instead of the models. The
    original keeps in mind whether somebody came with the model from elsewhere; that is what the sign is for now."""
    watches: Dict[int, List[int]] = {}
    begin = 0
    for i, o in enumerate(main):
        if o.name == "SCRIPT_NAME":
            begin = i
        elif o.name == "LOAD_AND_LAUNCH_MISSION_INTERNAL" and o.args[0].value in PLACES:
            if o.args[0].value in watches:
                raise ValueError(f"side mission {o.args[0].value} is started twice")
            watches[o.args[0].value] = list(range(begin, i))
    for number, place in PLACES.items():
        asks = [i for i in watches[number] if main[i].name == "IS_PLAYER_IN_MODEL" and main[i].args[1].value in place.models]
        if len(asks) != (1 if place.drive_in else 2) * len(place.models):
            raise ValueError(f"side mission {number} is not started as it should be")
        for i in asks:
            first = not place.drive_in and i < asks[len(place.models)]
            new = scm.op("IS_INT_VAR_EQUAL_TO_NUMBER", state["ride_parked"], -1 if first else number)
            new.labels, main[i] = main[i].labels, new
        if place.drive_in:              # nobody parks as exactly as the original
            for i in range(watches[number][0], watches[number][-1] + 25):
                if main[i].name == "LOCATE_PLAYER_IN_CAR_3D" and [a.value for a in main[i].args[4:7]] == [2.0, 2.0, 2.0]:
                    main[i].args[4:7] = [scm.op("LOCATE_PLAYER_IN_CAR_3D", 5.0).args[0]] * 3


def apply(script: scm.Script, state: State) -> None:
    routines = _routines(script, state)
    _triggers(script.main, state)
    for number, job in JOBS.items():
        mission = script.missions[number]
        _forget_model(mission, job.asks)
        calls = [scm.op("GOSUB", routines[key]) for key in (job.pool, "put")]
        if job.tool:
            calls.append(scm.op("SET_VAR_INT", state["ride_tool"], job.tool))
        only = []
        if number == 78:            # Brown Thunder needs a helicopter that can shoot
            only = [scm.op("ANDOR", 0), scm.op("NOT IS_PLAYER_IN_FLYING_VEHICLE", PLAYER)]
        elif number in PLACES:      # his own one stays
            models = PLACES[number].models
            only = [scm.op("ANDOR", 19 + len(models) if len(models) > 1 else 0)] + [scm.op("IS_PLAYER_IN_MODEL", PLAYER, m) for m in models]
        at = _before(mission, job.text) if job.text else _start(mission)
        behind = mission[at]
        if only:
            skip = script.new_label("ride_own")
            calls = [scm.op("SET_VAR_INT", state["ride_old"], 0)] + only + [scm.op("GOTO_IF_FALSE", skip)] + calls
        _insert(mission, at, calls)
        if only:
            behind.labels.append(skip)
        if number not in PLACES:
            _insert(mission, _end(mission), [scm.op("GOSUB", routines["back"])])
    for number, (model, pool) in GIVEN.items():
        mission = script.missions[number]
        _forget_model(mission, (model,))
        for o in mission:
            index = shuffle._CAR_OPS.get(o.name)
            if index is not None and shuffle._is_whole(o.args[index]) and o.args[index].value == model:
                o.args[index] = state["ride_model"]
        _insert(mission, _start(mission), [scm.op("GOSUB", routines[pool])])
