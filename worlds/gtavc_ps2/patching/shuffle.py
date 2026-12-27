"""The randomizers that work in the mission scripts: who and what is in the missions, weapons, voices, pickups.

Every function takes its own random numbers, so switching one of them on or off changes nothing about the others.
Statistics of weapons and vehicles are never touched.
"""
from random import Random
from typing import Dict, List, Mapping, NamedTuple, Sequence, Set, Tuple

try:
    from . import people, scm
    from .. import catalogue, story
except ImportError:
    import catalogue
    import people
    import scm
    import story

WHOLE = (scm.INT8, scm.INT16, scm.INT32)

# ---------------------------------------------------------------- vehicles, by what they can carry
CARS_4 = (130, 134, 135, 148, 150, 151, 168, 174, 175, 179, 188, 196, 197, 200, 209, 216, 222)      # four doors
CARS_2 = (131, 132, 140, 141, 142, 145, 149, 152, 159, 164, 169, 204, 205, 206, 207, 208, 210, 211, 213, 219, 221, 224, 225, 226,
          230, 232, 233, 234, 235, 236)
LONG = (139, 201)                                       # limousines: replaced, but never put where something else was
VANS_4 = (143, 170, 172, 189, 212, 228)
VANS_2 = (144, 186, 229)
BIKES = (166, 191, 193, 198)
FAST_BOATS = (176, 182, 223)
SLOW_BOATS = (136, 183, 184, 202, 203, 214)
HELICOPTERS = (199, 217, 218)
_MISSION_CARS = {**{m: CARS_4 for m in CARS_4 + LONG}, **{m: CARS_2 + CARS_4 for m in CARS_2},
                 **{m: VANS_4 for m in VANS_4}, **{m: VANS_2 + VANS_4 for m in VANS_2}, **{m: BIKES for m in BIKES + (192,)},
                 **{m: FAST_BOATS for m in FAST_BOATS}, **{m: SLOW_BOATS + FAST_BOATS for m in SLOW_BOATS},
                 **{m: HELICOPTERS for m in HELICOPTERS}}
_CAR_OPS = {"CREATE_CAR": 0, "REQUEST_MODEL": 0, "HAS_MODEL_LOADED": 0, "MARK_MODEL_AS_NO_LONGER_NEEDED": 0, "SUPPRESS_CAR_MODEL": 0,
            "DONT_SUPPRESS_CAR_MODEL": 0}
_ASKS_FOR = ("IS_PLAYER_IN_MODEL", "IS_CAR_MODEL", "IS_CHAR_IN_MODEL")
# The boat that hangs in the crane, the jobs with a vehicle of their own and the RC races stay as they are.
_KEEP_MISSIONS = {0, 1, 2, 14, 75, 76, 77, 78, 92, 93, 94, 95}
# Somebody shoots out of these helicopters, tied to a place beside the door.
_KEEP_HELICOPTERS = {11, 13, 15, 35}

# ---------------------------------------------------------------- people
PEDS = tuple(m for m in range(1, 107) if m != 8)
FIRST_SPECIAL = 108             # special character 1 is model 109
_SPECIAL_JOBS = (6, 16, 17)     # police, ambulance and fire crews: for them the "model" is a rank
_PED_OPS = {"CREATE_CHAR": (0, 1), "CREATE_CHAR_INSIDE_CAR": (1, 2), "CREATE_CHAR_AS_PASSENGER": (1, 2)}
# The story's characters: the body for the films, and the smaller one for the missions where there is one.
STARS: Dict[str, str] = {
    "CSALSB2": "IGALSCB", "CSBUDDY": "IGBUDDY", "CSCANDY": "IGCANDY", "CSCOLO": "IGCOLON", "CSDIAZ": "IGDIAZ", "CSDICK": "IGDICK",
    "CSGONZ": "IGGONZ", "CSHLARY": "IGHLARY", "CSJEZZ": "IGJEZZ", "CSKEN": "IGKEN", "CSMERC": "IGMERC", "CSMERC2": "IGMERC2",
    "CSPERCY": "IGPERCY", "CSPHIL": "IGPHIL", "CSSONNY": "IGSONNY",
    **{actor: body for body, actor in people.MADE.items()}}     # the original has no small ones of these
_ALSO = {"IGBUDY2": "CSBUDDY", "IGHLRY2": "CSHLARY", "IGPHIL2": "CSPHIL", "IGPHIL3": "CSPHIL"}      # in other clothes
# Everybody else who is loaded by name. All of them are small and act in films and missions alike. The dancers of the
# strip club and the film actress stay where they are.
EXTRAS = ("BGA", "BGB", "BOUNCA", "BURGER", "CDRIVRA", "CDRIVRB", "CGONA", "CGONB", "CHEF", "CMRAMAN", "COURIER", "CREWA", "CREWB",
          "CSASSA", "CSASSB", "CSASSC", "CSERVRA", "CSERVRB", "CSJUGGZ", "CSPABLO", "CSPEPE", "DGOONA", "DGOONB", "DGOONC", "FLOOZYA",
          "FLOOZYB", "FLOOZYC", "FSFA", "MBA", "MBB", "MGOONA", "MSERVER", "PRINTRA", "PRINTRB", "PRINTRC", "PSYCHO", "SAM",
          "SGC", "SGOONA", "SGOONB", "SHOOTRA", "SHOOTRB", "SPANDXA", "SPANDXB", "S_KEEP")
SPECIALS = tuple(sorted(STARS.values())) + tuple(e for e in EXTRAS if not e.startswith("CS"))
# Whom the player can look like: (body, body for the films)
PLAYER_MODELS = tuple(sorted((b, a) for a, b in STARS.items())) + tuple(
    (e, e) for e in ("BURGER", "CHEF", "CMRAMAN", "COURIER", "FSFA", "PSYCHO", "SAM", "SGC", "SPANDXA", "S_KEEP"))

# ---------------------------------------------------------------- weapons
GUNS = (17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 32)
HEAVY = (33,)                       # at most one of these in a mission
HAND = (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11)
BLASTS = (12, 15, 30, 31)
WEAPON_MODEL = {1: 259, 2: 260, 3: 261, 4: 262, 5: 263, 6: 264, 7: 265, 8: 266, 9: 267, 10: 268, 11: 269, 12: 270, 15: 272, 17: 274,
                18: 275, 19: 277, 20: 278, 21: 279, 22: 281, 23: 282, 24: 283, 25: 284, 26: 280, 27: 276, 28: 285, 29: 286, 30: 287,
                31: 288, 32: 289, 33: 290}
_SECOND_MODEL = {30: 273, 33: 294}      # the rocket, and the part of the minigun that turns
RUN_OVER, DRIVE_BY = 40, 42


def _is_whole(a) -> bool:
    return a.kind in WHOLE and isinstance(a.value, int)


def _set(o: scm.Op, index: int, value) -> None:
    o.args[index] = scm.number(value) if isinstance(value, int) else scm.text(value)


def _parts(script: scm.Script) -> List[List[scm.Op]]:
    return [script.main] + script.missions


def _loaded(mission: Sequence[scm.Op]) -> Set[int]:
    """The models a mission loads by their number. One that is always there (a police car, the most ordinary man) comes without
    being asked for, and in its place nothing else can stand: the game stops when a model is not there."""
    return {o.args[0].value for o in mission if o.name == "REQUEST_MODEL" and _is_whole(o.args[0])}


# ---------------------------------------------------------------- vehicles in missions
def mission_cars(script: scm.Script, rng: Random, given: Mapping[int, int]) -> Dict[int, Dict[int, int]]:
    """Other vehicles in the missions. A car has at least as many doors as before; motorcycles, boats and helicopters stay
    what they are. What a mission asks for by its model stays, and so does what it gives the player (`given`)."""
    made: Dict[int, Dict[int, int]] = {}
    for number, mission in enumerate(script.missions):
        if number in _KEEP_MISSIONS:
            continue
        keep = {o.args[-1].value for o in mission if o.name in _ASKS_FOR} | {given.get(number, 0)}
        if number in _KEEP_HELICOPTERS:
            keep.update(HELICOPTERS)
        used = {o.args[0].value for o in mission if o.name == "CREATE_CAR" and _is_whole(o.args[0])}
        swap = {m: rng.choice(_MISSION_CARS[m]) for m in sorted(used & _loaded(mission)) if m in _MISSION_CARS and m not in keep}
        for o in mission:
            index = _CAR_OPS.get(o.name)
            if index is not None and _is_whole(o.args[index]) and o.args[index].value in swap:
                _set(o, index, swap[o.args[index].value])
            elif o.name == "SET_CAR_MODEL_COMPONENTS" and o.args[0].value in swap:
                o.args = [scm.number(v) for v in (swap[o.args[0].value], -2, -2)]     # another car has other parts
        made[number] = swap
    return made


RC_BANDIT, RC_BARON, RC_RAIDER, RC_GOBLIN = 171, 194, 195, 231


def rc_cars(script: scm.Script, rng: Random) -> int:
    """Other vehicles for the three RC courses. Returns 1 if the car race has ordinary cars, whose wrecks stay."""
    raider, bandit, baron = (script.missions[n] for n in (93, 94, 95))
    given = [[o for o in m if o.name.startswith("GIVE_REMOTE_CONTROLLED")] for m in (raider, bandit, baron)]
    if [len(g) for g in given] != [1, 1, 1] or (given[0][0].args[-1].value, given[2][0].args[-1].value) != (RC_RAIDER, RC_BARON):
        raise ValueError("the RC missions are not what they should be")
    flying = {id(raider): (RC_RAIDER, (RC_RAIDER, RC_GOBLIN)), id(baron): (RC_BARON, (RC_BARON, RC_RAIDER, RC_GOBLIN))}
    for mission in (raider, baron):
        old, pool = flying[id(mission)]
        new = rng.choice(pool)
        for o in mission:
            for i, a in enumerate(o.args):
                if _is_whole(a) and a.value == old and (o.name in _CAR_OPS or o.name.startswith("GIVE_REMOTE")):
                    _set(o, i, new)
    car = rng.choice(CARS_2 + (RC_BANDIT,) * 6)
    for o in bandit:
        index = _CAR_OPS.get(o.name)
        if index is not None and _is_whole(o.args[index]) and o.args[index].value == RC_BANDIT:
            _set(o, index, car)
        elif o is given[1][0]:
            made = scm.op("GIVE_REMOTE_CONTROLLED_MODEL_TO_PLAYER", *o.args, car)
            o.code, o.args = made.code, made.args
    return int(car != RC_BANDIT)


# What starts something, what cannot be found anywhere else, and what does not drive on a road
_KEEP_PARKED = {-1, 130, 137, 146, 147, 150, 153, 155, 156, 157, 161, 162, 163, 168, 169, 173, 177, 178, 187, 188, 189, 190, 191, 198, 199,
                215, 216, 217, 218, 227, 160, 176, 182, 183, 184, 202, 203, 214, 223}


def parked_cars(script: scm.Script, rng: Random) -> None:
    """Other parked cars."""
    places = [o for part in _parts(script) for o in part
              if o.name == "CREATE_CAR_GENERATOR" and _is_whole(o.args[4]) and o.args[4].value not in _KEEP_PARKED]
    pool = CARS_2 + CARS_4 + VANS_2 + VANS_4 + BIKES
    models = [rng.choice(pool) if rng.random() < 0.5 else o.args[4].value for o in places]
    rng.shuffle(models)
    for o, model in zip(places, models):
        _set(o, 4, model)


# ---------------------------------------------------------------- people in missions
def mission_peds(script: scm.Script, rng: Random) -> None:
    """Other people in the missions: ordinary models and the special ones that are not part of a film."""
    counted = {o.args[i].value for m in script.missions for o in m for i, name in (
        (0, "GET_NUM_OF_MODELS_KILLED_BY_PLAYER"), (1, "IS_CHAR_MODEL")) if o.name == name}
    pool = [m for m in PEDS if m not in counted]
    for number, mission in enumerate(script.missions):
        if number < 3:
            continue
        used: Set[int] = set()
        keep: Set[int] = {o.args[0].value for o in mission if o.name == "CREATE_CUTSCENE_OBJECT"} | counted      # actors
        for o in mission:
            if o.name in _PED_OPS:
                job, model = (o.args[i] for i in _PED_OPS[o.name])
                if _is_whole(model):
                    (keep if not _is_whole(job) or job.value in _SPECIAL_JOBS else used).add(model.value)
        swap = {m: rng.choice(pool) for m in sorted((used - keep) & _loaded(mission)) if m in PEDS}
        for o in mission:
            if o.name in _PED_OPS:
                index = _PED_OPS[o.name][1]
            elif o.name in ("REQUEST_MODEL", "HAS_MODEL_LOADED", "MARK_MODEL_AS_NO_LONGER_NEEDED"):
                index = 0
            else:
                continue
            if _is_whole(o.args[index]) and o.args[index].value in swap:
                _set(o, index, swap[o.args[index].value])
        others: Dict[str, str] = {}     # somebody who is loaded twice stays the same person
        for load, uses in _special_loads(mission):
            name = load.args[1].value
            if uses and "CREATE_CUTSCENE_OBJECT" not in uses and name in SPECIALS + tuple(_ALSO):
                _set(load, 1, others.setdefault(name, rng.choice(SPECIALS)))


def _special_loads(mission: Sequence[scm.Op]) -> List[Tuple[scm.Op, Set[str]]]:
    """Every loading of a special character with what is made of it before its place is used again."""
    found, now = [], {}
    for o in mission:
        if o.name == "LOAD_SPECIAL_CHARACTER":
            now[FIRST_SPECIAL + o.args[0].value] = entry = (o, set())
            found.append(entry)
        elif o.name in _PED_OPS or o.name == "CREATE_CUTSCENE_OBJECT":
            model = o.args[0 if o.name == "CREATE_CUTSCENE_OBJECT" else _PED_OPS[o.name][1]]
            if _is_whole(model) and model.value in now:
                now[model.value][1].add(o.name)
    return found


def street_names(models: bytes) -> List[str]:
    """The files of the ordinary people, as far as their clothes have the same name."""
    names = {}
    for line in models.decode("latin-1").splitlines():
        fields = [f.strip() for f in line.split(",")]
        if len(fields) > 6 and fields[0].isdigit() and fields[1].lower() == fields[2].lower() and len(fields[1]) < 8:
            names.setdefault(int(fields[0]), fields[1].upper())
    return [names[m] for m in PEDS if m in names]


def film_people(rng: Random, street: Sequence[str]) -> Dict[str, str]:
    """Other people play the story's characters, in the films and in the missions: name -> whose file is loaded instead. Half of
    them are other characters, and half are people from the street.
    The names stay, because the films look for their actors by name. Stars and extras are dealt separately: the films have
    just enough memory for the big models they were made with."""
    stars = sorted(STARS)
    other = dict(zip(stars, rng.sample(stars, len(stars))))
    swap: Dict[str, str] = dict(zip(EXTRAS, rng.sample(EXTRAS, len(EXTRAS))))
    guests = rng.sample(sorted(street), len(street))
    swap.update((name, guests.pop()) for name in EXTRAS if rng.random() < 0.5)
    for star, new in other.items():
        body = STARS[new]
        if rng.random() < 0.5:
            new = body = guests.pop()
        swap[star] = new
        for name in [STARS[star]] + [n for n, whose in _ALSO.items() if whose == star]:
            if name:
                swap[name] = body
    return {a: b for a, b in sorted(swap.items()) if a != b}


NEXT_LOOK = 37      # leads to all of the 80 looks


def player_looks(rng: Random) -> List[Tuple[str, str]]:
    """Body and film body of the player, 80 of them. With "every mission" each marker has its own (0 to 79), otherwise it is the first
    one. An outfit leads to the one NEXT_LOOK further on, and that is always somebody else."""
    looks: List[Tuple[str, str]] = [("", "")] * 80
    before = first = rng.choice(PLAYER_MODELS)
    for i in range(80):
        looks[i * NEXT_LOOK % 80] = before = first if not i else rng.choice([m for m in PLAYER_MODELS if m != before and (i < 79 or m != first)])
    return looks


# ---------------------------------------------------------------- weapons
def mission_weapons(script: scm.Script, rng: Random, anything: bool) -> None:
    """Other weapons for the people in the missions: up to four kinds for each mission, which are loaded before it begins."""
    pool = GUNS * 2 + HEAVY + ((HAND * 2 + BLASTS * 2) if anything else ())
    rare = HEAVY + BLASTS
    for number, mission in enumerate(script.missions):
        given = [i for i, o in enumerate(mission)
                 if o.name == "GIVE_WEAPON_TO_CHAR" and _is_whole(o.args[1]) and o.args[1].value in WEAPON_MODEL]
        if number < 3 or not given:
            continue
        # models the mission throws away before its last weapon is handed out
        gone = {o.args[0].value for o in mission[:given[-1]] if o.name == "MARK_MODEL_AS_NO_LONGER_NEEDED" and _is_whole(o.args[0])}
        kinds: List[int] = []
        while len(kinds) < min(4, len(given)):
            weapon = rng.choice(pool)
            if WEAPON_MODEL[weapon] not in gone and weapon not in kinds and not (weapon in rare and set(kinds) & set(rare)):
                kinds.append(weapon)
        for i in given:
            weapon, ammo = rng.choice(kinds), mission[i].args[2]
            _set(mission[i], 1, weapon)
            if _is_whole(ammo) and ammo.value < 100:
                _set(mission[i], 2, max(ammo.value, 30))
        _keep_loaded(mission, sorted({m for k in kinds for m in (WEAPON_MODEL[k], _SECOND_MODEL.get(k, 0)) if m}))


def _keep_loaded(mission: List[scm.Op], models: Sequence[int]) -> None:
    """Loads models before a mission begins, and lets go of them when it is over."""
    last = next(i for i, o in enumerate(mission) if o.name == "TERMINATE_THIS_SCRIPT")
    first = next(i for i, o in enumerate(mission) if o.name == "GOSUB")
    if first > last:
        raise ValueError("a mission does not begin as it should")
    let_go = [scm.op("MARK_MODEL_AS_NO_LONGER_NEEDED", m) for m in models]
    load = [scm.op("REQUEST_MODEL", m) for m in models] + [scm.op("LOAD_ALL_MODELS_NOW")]
    for at, ops in ((last, let_go), (first, load)):
        ops[0].labels, mission[at].labels = mission[at].labels, []
        mission[at:at] = ops


def gang_weapons(script: scm.Script, rng: Random, anything: bool) -> None:
    pool = GUNS + HEAVY + ((HAND + BLASTS) if anything else ())
    given: Dict[int, Tuple[int, int]] = {}
    for part in _parts(script):
        for o in part:
            if o.name == "SET_GANG_WEAPONS" and all(_is_whole(a) for a in o.args):
                first, second = given.setdefault(o.args[0].value, (rng.choice(pool), rng.choice(pool)))
                _set(o, 1, first)
                _set(o, 2, second)


_RAMPAGE_WEAPON, _RAMPAGE_MODEL, _RAMPAGE_HANDLE = 1506, 1505, 1504
_AGAINST_VEHICLES = (1392, 1406, 1407, 1415)        # the skulls whose rampages count vehicles


def _global(o: scm.Op, i: int = 0) -> int:
    return o.args[i].value // 4 if len(o.args) > i and o.args[i].kind == scm.GLOBAL else -1


def rampage_weapons(script: scm.Script, rng: Random) -> int:
    """Another weapon for each rampage; those against vehicles keep to weapons that can destroy one. Those with a car
    (running people over, shooting out of the window) stay."""
    changed, against, model = 0, False, None
    for o in script.main:
        if o.name == "SET_VAR_INT_TO_VAR_INT" and _global(o) == _RAMPAGE_HANDLE:
            against = _global(o, 1) in _AGAINST_VEHICLES
        elif o.name == "SET_VAR_INT_TO_CONSTANT" and _global(o, 0) == _RAMPAGE_MODEL:
            model = o
        elif o.name == "SET_VAR_INT_TO_CONSTANT" and _global(o, 0) == _RAMPAGE_WEAPON and o.args[1].value not in (RUN_OVER, DRIVE_BY):
            weapon = rng.choice((26, 30, 32, 33) if against else (10, 11, 12, 15) + GUNS + (30, 31, 33))
            _set(o, 1, weapon)
            _set(model, 1, WEAPON_MODEL[weapon])
            changed += 1
    if changed != 30:
        raise ValueError(f"found {changed} rampages with a weapon")
    return changed


# ---------------------------------------------------------------- pickups
def _street(script: scm.Script) -> List[scm.Op]:
    """What lies around for free. The health and adrenaline in front of shops costs money and stays where it is."""
    known = {row[0] for row in catalogue.STREET_PICKUPS if row[2] != catalogue.FOR_SALE}
    found = [o for part in (script.main, script.missions[0]) for o in part
             if o.name in ("CREATE_PICKUP", "CREATE_PICKUP_WITH_AMMO") and _global(o, len(o.args) - 1) in known]
    if len(found) != len(known):
        raise ValueError(f"found {len(found)} street pickups")
    return found


def street_pickups(script: scm.Script, rng: Random) -> None:
    """What lies on the streets is dealt anew. The places stay, so the checks stay where they are."""
    places = _street(script)
    contents = []
    for o in places:
        ammo = o.args[2].value if o.name == "CREATE_PICKUP_WITH_AMMO" else None
        contents.append((o.args[0].value, o.args[1].value, ammo))
    rng.shuffle(contents)
    for o, (model, kind, ammo) in zip(places, contents):
        where, handle = o.args[-4:-1], o.args[-1]
        if ammo is None:
            made = scm.op("CREATE_PICKUP", model, kind, *where, handle)
        else:
            made = scm.op("CREATE_PICKUP_WITH_AMMO", model, kind, ammo, *where, handle)
        o.code, o.args = made.code, made.args


def packages_anywhere(script: scm.Script, rng: Random) -> None:
    """Hidden packages and the pickups on the streets share all their places."""
    packages = [o for part in (script.main, script.missions[0]) for o in part if o.name == "CREATE_COLLECTABLE1"]
    if len(packages) != len(catalogue.PACKAGES):
        raise ValueError("the hidden packages are not what they should be")
    street = _street(script)
    places = [list(o.args[0:3]) for o in packages] + [list(o.args[-4:-1]) for o in street]
    rng.shuffle(places)
    for o, where in zip(packages, places):
        o.args[0:3] = where
    for o, where in zip(street, places[len(packages):]):
        o.args[-4:-1] = where


# ---------------------------------------------------------------- voices and texts
_NOISES = ("CHEER", "OOH")            # and everything without a number in its name


class NewText(NamedTuple):
    """A subtitle that has to be copied into the text table of another mission."""
    key: str
    table: str
    old_key: str
    old_table: str


class _Line:
    def __init__(self, mission: int, name: str) -> None:
        self.mission, self.name, self.key = mission, name, ""
        self.loads: List[scm.Op] = []
        self.prints: List[scm.Op] = []


def _spoken_lines(script: scm.Script) -> List[_Line]:
    """Every spoken line of every mission, with the subtitle that belongs to it."""
    lines: List[_Line] = []
    for number, mission in enumerate(script.missions):
        if number < 3:
            continue
        here: Dict[str, _Line] = {}
        loads = [(i, o.args[0].value, o.args[1].value) for i, o in enumerate(mission) if o.name == "LOAD_MISSION_AUDIO"]
        for i, _, name in loads:
            here.setdefault(name, _Line(number, name)).loads.append(mission[i])
        printed: Dict[str, List[scm.Op]] = {}
        for o in mission:
            if o.name in ("PRINT_NOW", "CLEAR_THIS_PRINT"):
                printed.setdefault(o.args[0].value, []).append(o)
        claims: Dict[str, Set[str]] = {}
        for i, o in enumerate(mission):
            if o.name != "PLAY_MISSION_AUDIO":
                continue
            following = []
            for near in mission[i + 1:i + 6]:
                if near.name == "PLAY_MISSION_AUDIO":
                    break
                following.append(near)
            show = next((q for q in following + mission[max(0, i - 3):i][::-1] if q.name == "PRINT_NOW"), None)
            before = next((name for at, slot, name in reversed(loads) if at < i and slot == o.args[0].value), None)
            behind = next((name for at, slot, name in loads if at > i and slot == o.args[0].value), None)
            if show is None:
                continue
            key = show.args[0].value
            name = key if key in (before, behind) else before
            if name is None or here[name].key not in ("", key):
                continue
            here[name].key = key
            if show not in here[name].prints:
                here[name].prints.append(show)
            claims.setdefault(key, set()).add(name)
        for line in here.values():
            if not line.key and line.name in printed and line.name not in claims:
                line.key = line.name
                claims[line.key] = {line.name}
            if line.key and len(claims[line.key]) == 1:
                line.prints = printed[line.key]
        lines += here.values()
    return lines


def voice_lines(script: scm.Script, rng: Random) -> List[NewText]:
    """The lines spoken in the missions trade places, each with its own subtitle. Every mission has a text table of its own;
    returns the subtitles that have to be copied."""
    tables = {n: next((o.args[0].value for o in m if o.name == "LOAD_MISSION_TEXT"), "MAIN") for n, m in enumerate(script.missions)}
    lines = [x for x in _spoken_lines(script) if any(c.isdigit() for c in x.name) and not x.name.startswith(_NOISES)]
    texts: List[NewText] = []
    for with_text in (True, False):
        group = [x for x in lines if bool(x.key) == with_text]
        dealt = [(x.name, x.key, tables[x.mission]) for x in group]
        rng.shuffle(dealt)
        for line, (name, key, table) in zip(group, dealt):
            for o in line.loads:
                _set(o, 1, name)
            if with_text and (key, table) != (line.key, tables[line.mission]):
                made = NewText(f"AV{len(texts)}", tables[line.mission], key, table)
                texts.append(made)
                for o in line.prints:
                    _set(o, 0, made.key)
    return texts


# ---------------------------------------------------------------- radar
_ICON_VARIABLES = range(417, 433)       # one for each contact


def radar_icons(script: scm.Script, rng: Random) -> None:
    """Every picture on the radar becomes another one, the same everywhere: contacts, shops, garages and hideouts."""
    shown = [(o, -2) for part in _parts(script) for o in part if "SPRITE_BLIP_FOR" in o.name and _is_whole(o.args[-2])]
    shown += [(o, 1) for part in _parts(script) for o in part
              if o.name in ("SET_VAR_INT_TO_CONSTANT", "SET_VAR_INT") and _global(o) in _ICON_VARIABLES and _is_whole(o.args[1])]
    icons = sorted({o.args[i].value for o, i in shown})
    others = dict(zip(icons, rng.sample(icons, len(icons))))
    for o, i in shown:
        _set(o, i, others[o.args[i].value])


def ped_voices(rng: Random) -> List[int]:
    """For the add-on: whose voice each ped model uses."""
    table = list(range(128))
    for a, b in zip(PEDS, rng.sample(PEDS, len(PEDS))):
        table[a] = b
    return table


assert set(story.SLOT) <= set(range(80))


def large_texts(script: scm.Script) -> Set[str]:
    """The names of the texts that are shown in large letters, "mission passed" among them."""
    return {o.args[0].value for part in [script.main] + script.missions for o in part
            if o.name.startswith("PRINT_") and "BIG" in o.name and isinstance(o.args[0].value, str)}
