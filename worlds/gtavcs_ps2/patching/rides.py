"""Random vehicles for races, side missions and side jobs.

The moment one of them starts, the vehicle the player sits in is exchanged for a random one of the same type. While it
runs, nothing asks for a certain vehicle any more.

Side jobs (taxi, paramedic, police, air rescue) still start with the button in their own vehicle, and that one comes back
at the end, so that they can be started again. After a street race the player gets his own vehicle back as well.

A course starts when the player gets into a vehicle of the right type in its parking space, whatever it is, and never
anywhere else. The one the game parks there becomes a random one. One the player has parked there himself is his choice,
so he keeps it.

Some have to stay as they are, because nothing else can do what they need: the fire engine and the fire copter with their
water cannons, the Hunter of Skywolf with its guns, the hovercraft, which swims and drives, and the three planes.
"""
from typing import Dict, List, NamedTuple, Tuple

try:
    from . import scm, shuffle
    from .missions import PLAYER, Code, State
except ImportError:
    import scm
    import shuffle
    from missions import PLAYER, Code, State

ON_MISSION, IN_CAR = 684, 2513      # the original's variables. The second one is the vehicle the player is in, or 0
CARS = shuffle.CARS_2 + shuffle.CARS_4
ANY = CARS + shuffle.VANS_2 + shuffle.VANS_4
ROOMY = shuffle.CARS_4 + shuffle.VANS_4         # seats for three patients
BIG = (216, 220, 221, 235, 237, 240, 241) + shuffle.VANS_2      # what can push a street empty
OFF_ROAD = (170, 200, 209, 245, 255, 259)
BIKES = shuffle.BIKES + (202, 229)
SMALL_BIKES = BIKES + (178, 179)
BOATS = shuffle.FAST_BOATS + (233,)
HELICOPTERS = (213, 260, 261, 279)              # with seats for the passengers of a sightseeing flight
OWN = ()                # whatever the player comes with: a car stays a car, and a motorcycle a motorcycle
EVERY_BIKE = BIKES + (178, 179, 191)
EVERY_BOAT = BOATS + shuffle.SLOW_BOATS + (185, 219, 247, 248, 277)
_NO_CARS = EVERY_BIKE + EVERY_BOAT + HELICOPTERS + (173, 188, 189, 194, 198, 208, 222, 242, 262, 263, 275, 278)
EVERY_CAR = tuple(n for n in shuffle.VEHICLES if n not in _NO_CARS)


class Place(NamedTuple):
    """The parking spaces of a course."""
    model: int                      # what the original parks there
    takes: Tuple[int, ...]          # what counts as well
    spots: Tuple[Tuple[float, float, float, float], ...]        # x, y, z and how far from there


JOBS: Dict[int, Tuple[int, ...]] = {        # what they become
    14: ROOMY, 15: ANY, 17: HELICOPTERS, 19: ROOMY,     # paramedic, police, air rescue, taxi
    26: BOATS, 27: BIG, 28: OFF_ROAD, 29: SMALL_BIKES, 30: BIKES, 31: CARS, 32: SMALL_BIKES, 33: CARS, 34: HELICOPTERS,
    40: BIKES, 42: BIKES}
ASKS = {14: (227,), 32: (178,), 33: (255,), 42: (212,)}         # what they want to see the player in later on
PLACES: Dict[int, Tuple[Place, ...]] = {
    26: (Place(233, EVERY_BOAT, ((-140.4, 1031.1, 5.9, 8),)),),
    27: (Place(237, EVERY_CAR, ((-89, 916.2, 11.1, 8),)), Place(216, EVERY_CAR, ((-949.2, -1458.8, 12.6, 8),))),
    28: (Place(230, EVERY_CAR, ((-445.2, 1383.3, 11.4, 6),)),), 29: (Place(178, EVERY_BIKE, ((-427.4, 1551.3, 11.3, 6),)),),
    30: (Place(205, EVERY_BIKE, ((-566.9, 1387.3, 11.8, 6),)),), 31: (Place(184, EVERY_CAR, ((98.1, 310.3, 19.4, 6),)),),
    32: (Place(178, EVERY_BIKE, ((384.9, 1226.6, -198.4, 6),)),), 33: (Place(255, EVERY_CAR, ((753.2, -230.9, 12, 6),)),),
    34: (Place(213, HELICOPTERS, ((-1236.4, -901.2, 14.9, 8),)),), 35: (Place(188, (188,), ((-783.4, 923.3, 11.1, 8),)),),
    37: (Place(275, (275,), ((-1175.1, -1103.1, 15.4, 8),)),),
    38: (Place(222, (222,), ((-1276.8, -1085.4, 14.7, 8),)),), 39: (Place(278, (278,), ((587.2, -1758.7, 7.7, 8),)),),
    40: (Place(205, EVERY_BIKE, ((488.5, -1725, 8.8, 6),)),), 41: (Place(222, (222,), ((-1776.1, -1151.2, 14.2, 8),)),),
    42: (Place(212, EVERY_BIKE, ((-583.7, 826.2, 11.1, 6), (339.3, 972.6, 11.5, 6), (-806.2, -1229.2, 11.2, 6), (138.2, -1230.8, 16.7, 6))),),
    43: (Place(198, (198,), ((-259.4, -1658.7, 6.4, 8), (-1179.6, -40.7, 6.5, 8))),)}
GIVEN = {26: (5502, 233), 28: (5414, 230), 29: (5418, 178), 30: (5437, 205), 31: (5459, 184)}  # the variable with the model of a new one
LATER = {40: ((233, BOATS),), 41: ((258, BOATS), (212, BIKES))}     # vehicles that wait along the way: model -> what they become
CRASH, CRASH_SOUTH = 27, (-949.2, -1458.8)      # this one has two places and tells them apart by the vehicle
RACES, RACE_ON, RACE_GIVE = 36, 0x2E37, 11995   # where a race begins, and where the original gives a racer his vehicle
RACE_TYPE = 5765                # 1 = cars, 2 = motorcycles, 3 = quads
PARK = 176896                   # the main script's routine that watches a parking space asks for the model here
POLICE_CAR = "main_2b153"
POOLS: Tuple[Tuple[int, ...], ...] = tuple(sorted(set(JOBS.values()) | {CARS, BIKES, BOATS}))
LISTS = POOLS + tuple(sorted({place.takes for places in PLACES.values() for place in places} - set(POOLS)))     # for the add-on
SPOTS = tuple((*spot, place.model, place.model, LISTS.index(place.takes) + 1, 0) for places in PLACES.values() for place in places for spot in place.spots)
PATIENCE = 300      # frames for a model to load; after that everything stays as it is


def _routines(script: scm.Script, state: State) -> Dict[object, scm.Label]:
    """Adds them to the main script: one per pool that has a model picked, "put" that exchanges the vehicle, "back"."""
    c, s = Code(script), state
    car, model, old, x, y, z, turn, health, count = (s[f"ride_{n}"] for n in ("car", "model", "old", "x", "y", "z", "turn", "health", "count"))
    made: Dict[object, scm.Label] = {}
    pick = c.label("ride_pick")
    for number, pool in enumerate(POOLS, 1):
        made[pool] = c.here(c.label("ride_pool"))
        c.add("SET_INT", model, -number)        # the add-on puts a model of this list in its place
        c.add("GOTO", pick)
    c.here(pick)
    c.add("WAIT", 0)
    c.test([("IS_INT_GREATER", model, 0)], pick)
    c.add("RETURN")
    made[OWN], car_pool = c.label("ride_pick_own"), c.label("ride_pick_car")
    c.here(made[OWN])
    c.test([("IS_CHAR_ON_ANY_BIKE", PLAYER)], car_pool)
    c.add("GOTO", made[BIKES])
    c.here(car_pool)
    c.add("GOTO", made[CARS])

    made["put"], wait, stop = c.label("ride_put"), c.label("ride_wait"), c.label("ride_stop")
    c.here(made["put"])
    c.add("SET_INT", old, 0)
    made["exchange"] = c.label("ride_exchange")
    c.here(made["exchange"])
    c.add("REQUEST_MODEL", model)
    c.add("SET_INT", count, 0)
    c.here(wait)
    c.add("WAIT", 0)
    c.add("ADD_INT", count, 1)
    c.test([("NOT IS_INT_GREATER", count, PATIENCE), ("IS_CHAR_STILL_ALIVE", PLAYER)], stop)
    c.test([("IS_CHAR_IN_ANY_CAR", PLAYER)], stop)
    c.test([("HAS_MODEL_LOADED", model)], wait)
    c.add("STORE_CAR_CHAR_IS_IN", PLAYER, car)
    c.add("GET_CAR_MODEL", car, old)
    c.add("GET_CAR_COORDINATES", car, x, y, z)
    c.add("GET_CHAR_HEADING_2", car, turn)      # the same command as for people
    c.add("GET_CAR_HEALTH", car, health)
    c.add("WARP_CHAR_FROM_CAR_TO_COORD", PLAYER, x, y, z)
    c.add("DELETE_CAR", car)
    c.add("ADD_FLOAT", z, -0.5)     # the game puts the wheels there, not the middle
    c.add("CREATE_CAR", model, x, y, z, car)
    c.add("SET_CHAR_HEADING_2", car, turn)
    c.add("SET_CAR_HEALTH", car, health)
    c.add("WARP_CHAR_INTO_CAR", PLAYER, car)
    c.here(stop)
    c.add("MARK_MODEL_AS_NO_LONGER_NEEDED", model)
    c.add("WAIT", 0)                # until the original has noticed what he is in now
    c.add("WAIT", 0)
    c.add("RETURN")

    # a course that starts in a parking space: his own vehicle stays, and its model is what the course gives him later
    made["keep"], on_foot = c.label("ride_keep"), c.label("ride_on_foot")
    c.here(made["keep"])
    c.add("SET_INT", old, 0)
    c.test([("IS_CHAR_STILL_ALIVE", PLAYER), ("IS_CHAR_IN_ANY_CAR", PLAYER)], on_foot)
    c.add("STORE_CAR_PLAYER_IS_IN_NO_SAVE", PLAYER, car)
    c.add("GET_CAR_MODEL", car, model)
    c.here(on_foot)
    c.add("RETURN")

    made["back"], stay = c.label("ride_back"), c.label("ride_stay")
    c.here(made["back"])
    c.test([("IS_INT_GREATER", old, 0), ("IS_CHAR_STILL_ALIVE", PLAYER), ("IS_CAR_STILL_ALIVE", car)], stay)
    c.test([("IS_CHAR_IN_CAR", PLAYER, car)], stay)
    c.add("SET_INT_TO_INT", model, old)
    c.add("GOSUB", made["exchange"])
    c.here(stay)
    c.add("SET_INT", old, 0)
    c.add("RETURN")
    script.main += c.done()
    return made


def _start(mission: List[scm.Op]) -> int:
    """Where the exchange belongs: behind the flag that says a mission is running."""
    return 1 + next(i for i, o in enumerate(mission) if o.name == "SET_INT" and o.args[0] == scm.variable(ON_MISSION) and o.args[1].value == 1)


def _end(mission: List[scm.Op]) -> int:
    """In front of the last routine, which tidies up."""
    last = next(i for i, o in enumerate(mission) if o.name == "TERMINATE_THIS_SCRIPT")
    while mission[last].name != "GOSUB":
        last -= 1
    return last


def _insert(mission: List[scm.Op], at: int, new: List[scm.Op]) -> None:
    new[0].labels, mission[at].labels = mission[at].labels, []
    mission[at:at] = new


def _swap(ops: List[scm.Op], i: int, new: scm.Op) -> None:
    new.labels, ops[i] = ops[i].labels, new


def apply(script: scm.Script, state: State) -> None:
    routines = _routines(script, state)
    model = state["ride_model"]
    watch = next(i for i, o in enumerate(script.main) if o.at == PARK)
    if script.main[watch].name != "IS_CHAR_IN_MODEL":
        raise ValueError("the side missions are not started as they should be")
    _swap(script.main, watch, scm.op("IS_INT_EQUAL_TO_INT", state["ride_parked"], script.main[watch].args[1]))

    for number, pool in JOBS.items():
        mission = script.missions[number]
        for i, o in enumerate(mission):         # any vehicle will do where the original wants a certain one
            if o.name == "IS_CHAR_IN_MODEL" and o.args[0] == PLAYER:
                if o.args[1].value not in ASKS.get(number, ()):
                    raise ValueError("a side mission asks for an unexpected vehicle")
                _swap(mission, i, scm.op(("NOT " if o.negated else "") + "IS_CHAR_IN_ANY_CAR", PLAYER))
            elif o.name == "IS_CAR_MODEL" and number == 19:
                _swap(mission, i, scm.op("IS_CHAR_IN_ANY_CAR", PLAYER))
            elif o.name == "IS_CAR_MODEL" and number == CRASH:
                _swap(mission, i, scm.op("LOCATE_CHAR_ANY_MEANS_2D", PLAYER, *CRASH_SOUTH, 100.0, 100.0, 0))
            elif o.name == "CALL_NOT" and any(getattr(a.value, "name", None) == POLICE_CAR for a in o.args):
                _swap(mission, i, scm.op("NOT IS_CHAR_IN_ANY_CAR", PLAYER))
            elif number in GIVEN and o.name == "SET_INT" and (o.args[0], o.args[1].value) == (scm.variable(GIVEN[number][0]), GIVEN[number][1]):
                _swap(mission, i, scm.op("SET_INT_TO_INT", o.args[0], model))
        exchange = [scm.op("GOSUB", routines[key]) for key in (pool, "put")]
        only = []
        if number == 15:                # with a Hunter the police work is done from the air
            only = [scm.op("SET_INT", state["ride_old"], 0), scm.op("NOT IS_CHAR_IN_MODEL", PLAYER, 275)]
        elif number in PLACES:          # what was parked there by the game is exchanged, and his own one stays
            places = PLACES[number]
            only = [scm.op("GOSUB", routines["keep"])] + ([scm.op("ANDOR", 20 + len(places))] if len(places) > 1 else [])
            only += [scm.op("IS_CHAR_IN_MODEL", PLAYER, place.model) for place in places]
            exchange.append(scm.op("SET_INT", state["ride_old"], 0))
        at = _start(mission)
        if only:
            skip = script.new_label("ride_own")
            mission[at].labels.append(skip)
            exchange = only + [scm.op("GOTO_IF_FALSE", skip)] + exchange
            mission[at:at] = exchange
        else:
            _insert(mission, at, exchange)
        if number not in PLACES:
            _insert(mission, _end(mission), [scm.op("GOSUB", routines["back"])])

    for number, waiting in LATER.items():
        mission = script.missions[number]
        for original, pool in waiting:
            at = next(i for i, o in enumerate(mission) if o.name == "CREATE_CAR" and o.args[0].value == original)
            mission[at].args[0] = model
            _insert(mission, at, [scm.op("GOSUB", routines[pool]), scm.op("REQUEST_MODEL", model), scm.op("LOAD_ALL_MODELS_NOW")])
            mission.insert(at + 4, scm.op("MARK_MODEL_AS_NO_LONGER_NEEDED", model))

    race = script.missions[RACES]
    base = next(o.at for o in race if o.at >= 0)
    begin = next(i for i, o in enumerate(race) if o.at - base == RACE_ON)
    begin = next(i for i in range(begin, len(race)) if race[i].name == "SET_CAR_DENSITY_MULTIPLIER")        # the screen is black here
    give = next(o for o in race if o.name == "CALL" and o.at - base == RACE_GIVE)
    stay = script.new_label("ride_stay")
    race[begin].labels.append(stay)
    race[begin:begin] = [scm.op("NOT IS_INT_EQUAL", scm.variable(RACE_TYPE), 3), scm.op("GOTO_IF_FALSE", stay)] + [
        scm.op("GOSUB", routines[key]) for key in (OWN, "put")] + [scm.Op(give.code, [*give.args[:-1], state["ride_car"]])]
    _insert(race, _end(race), [scm.op("GOSUB", routines["back"])])
