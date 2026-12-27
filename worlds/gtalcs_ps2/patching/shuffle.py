"""The randomizers that work in the mission scripts: who and what is in the missions, weapons, voices, pickups.

Every function takes its own random numbers, so switching one of them on or off changes nothing about the others.
Statistics of weapons and vehicles are never touched.
"""
from random import Random
from typing import Dict, List, NamedTuple, Sequence, Set, Tuple

try:
    from . import scm
    from .. import catalogue, story
except ImportError:
    import catalogue
    import scm
    import story

FIRST_MISSION, DEBUG = 9, 118       # missions 0 to 8 set up the city; 118 belongs to the developers

# ---------------------------------------------------------------- vehicles, by what they can carry
CARS_4 = (131, 135, 136, 137, 143, 148, 151, 152, 166, 172, 176, 181, 190, 191)                     # four doors
CARS_2 = (130, 132, 133, 141, 142, 146, 150, 153, 155, 156, 160, 167, 173, 174, 175, 185, 186, 187, 189)
LONG = (140,)                                           # a limousine: replaced, but never put where something else was
VANS_4 = (144, 149, 168, 177, 178, 183, 184)
VANS_2 = (145, 170, 171, 179, 180)
BIKES = (202, 205, 206, 207, 208, 209, 210)
FAST_BOATS = (193, 194)
SLOW_BOATS = (195,)
_MISSION_CARS = {**{m: CARS_4 for m in CARS_4 + LONG}, **{m: CARS_2 + CARS_4 for m in CARS_2},
                 **{m: VANS_4 for m in VANS_4}, **{m: VANS_2 + VANS_4 for m in VANS_2}, **{m: BIKES for m in BIKES},
                 **{m: FAST_BOATS for m in FAST_BOATS}, **{m: SLOW_BOATS + FAST_BOATS for m in SLOW_BOATS}}
_CAR_OPS = {"CREATE_CAR": 0, "REQUEST_MODEL": 0, "HAS_MODEL_LOADED": 0, "MARK_MODEL_AS_NO_LONGER_NEEDED": 0}
_ASKS_FOR = ("IS_PLAYER_IN_MODEL", "IS_CAR_MODEL")
# The RC missions, the courses with a dirt bike, the sales and the races stay as they are.
_KEEP_MISSIONS = {16, 17, 18, 19, *range(23, 42), 45}

# ---------------------------------------------------------------- people
PEDS = tuple(range(1, 8)) + tuple(range(9, 69)) + tuple(range(79, 105))      # 105 and 106 are in the list, but not on the disc
FIRST_SPECIAL = 108             # special character 1 is model 109
_SPECIAL_JOBS = (6, 16, 17)     # police, ambulance and fire crews: for them the "model" is a rank
_PED_OPS = {"CREATE_CHAR": (0, 1), "CREATE_CHAR_INSIDE_CAR": (1, 2), "CREATE_CHAR_AS_PASSENGER": (1, 2)}
# The story's characters: the body for the films, and the smaller one for the missions where there is one.
STARS: Dict[str, str] = {
    "CSSAL": "SAL_01", "CSVINC": "VINC_01", "CSTOOL": "TOOL_01", "CSLOVE": "LOVE_01", "CSMAR": "MAR_01", "CSKAS": "KAS_01",
    "CSRAY": "RAY_01", "CSMAC": "MCAFFRY", "CSGIMP": "GIMP", "CSHOBO": "HOBO_01", "CSUNCLE": "", "CSMAYOR": "", "CSCHERYL": "",
    "CSSALP": "", "CSGUARD": "", "CSMARB": ""}
_ALSO = {"SALBOOT": "CSSAL", "SAL_CON": "CSSAL", "WKAS_01": "CSKAS"}        # in other clothes
# Everybody else who is loaded by name. All of them are small and act in the missions.
EXTRAS = ("AVERY", "BIKER1", "BIKER2", "CAMPMAN", "CAMPWOM", "CASA", "CHAUFF", "DELIASS", "DONOVAN", "GRDANG1", "GRDANG2", "GREASE",
          "HOLEJOG", "HOPPER", "JDMADE", "KAZUKI", "MASTOR", "MICKEYH", "MIGUEL", "M_HOLE", "NED_01", "PAULIE", "PHILC", "THUG_01",
          "THUG_02", "WAYNE")
SPECIALS = tuple(sorted(b for b in STARS.values() if b)) + EXTRAS
# Whom the player can look like: (body, body for the films). An extra has no other one for the films.
PLAYER_MODELS = tuple(sorted((b, a) for a, b in STARS.items() if b)) + tuple(
    (e, "") for e in ("AVERY", "BIKER1", "DONOVAN", "JDMADE", "KAZUKI", "MICKEYH", "MIGUEL", "NED_01", "PAULIE", "PHILC", "WAYNE"))

# ---------------------------------------------------------------- weapons
GUNS = (17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 32)
HEAVY = (33,)                       # at most one of these in a mission
HAND = (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11)
BLASTS = (12, 15, 30, 31)
WEAPON_MODEL = {1: 259, 2: 260, 3: 261, 4: 262, 5: 263, 6: 264, 7: 265, 8: 266, 9: 267, 10: 268, 11: 269, 12: 270, 15: 272, 17: 274,
                18: 275, 19: 277, 20: 278, 21: 279, 22: 281, 23: 282, 24: 283, 25: 284, 26: 280, 27: 276, 28: 285, 29: 286, 30: 287,
                31: 288, 32: 289, 33: 290}
_SECOND_MODEL = {30: 273, 33: 294}      # the rocket, and the part of the minigun that turns
DRIVE_BY = 40


def _is_whole(a) -> bool:
    return a.kind == scm.INT and isinstance(a.value, int)


def _set(o: scm.Op, index: int, value) -> None:
    o.args[index] = scm.number(value) if isinstance(value, int) else scm.text(value)


def _loads(o: scm.Op) -> bool:
    """A call of the routine that loads the model it is given and waits for it. The model is its argument 2."""
    return o.name == "CALL" and o.args[1].value.name == "main_71ce"


def _loaded(mission: List[scm.Op]) -> Set[int]:
    """The models a mission loads by their number. One that comes from a list, or is always there, cannot be exchanged."""
    asked = [o.args[2 if _loads(o) else 0] for o in mission if _loads(o) or o.name == "REQUEST_MODEL"]
    return {a.value for a in asked if _is_whole(a)}


# where these commands have a model
_MODEL_AT = {**{name: index for name, (_, index) in _PED_OPS.items()}, **_CAR_OPS}


def _variables(a: scm.Arg) -> Set[Tuple[int, int]]:
    """The variable an argument stands for, or all of a list: (kind, number)."""
    if a.kind in (scm.GLOBALS, scm.LOCALS):
        first, _, size = a.value
        return {(scm.GLOBAL if a.kind == scm.GLOBALS else scm.LOCAL, first + i) for i in range(size)}
    return {(a.kind, a.value)} if a.kind in (scm.GLOBAL, scm.LOCAL) else set()


def _handed_on(script: scm.Script) -> List[Set[int]]:
    """For every mission the numbers that become models in a roundabout way: they are given to a routine that makes somebody
    of them, or kept in a variable. They have to stay as they are, wherever else the mission uses them."""
    place = {id(label): (part, i) for part in [script.main] + script.missions for i, o in enumerate(part) for label in o.labels}
    known: Dict[int, Set[Tuple[int, int]]] = {}

    def models(o: scm.Op) -> Set[Tuple[int, int]]:
        """The variables this instruction takes a model from."""
        if o.name in _MODEL_AT:
            return _variables(o.args[_MODEL_AT[o.name]])
        found: Set[Tuple[int, int]] = set()
        if o.name == "CALL":
            inside = routine(o.args[1].value)
            for i, a in enumerate(o.args[2:]):
                if (scm.LOCAL, i) in inside:
                    found |= _variables(a)
            found |= {v for v in inside if v[0] == scm.GLOBAL}
        return found

    def routine(label: scm.Label) -> Set[Tuple[int, int]]:
        """The same for a whole routine. The first of its own local variables are what it is given."""
        if id(label) not in known:
            known[id(label)] = set()        # for one that calls itself
            found: Set[Tuple[int, int]] = set()
            seen, left = set(), [place[id(label)]]
            while left:
                part, i = left.pop()
                while (id(part), i) not in seen and i < len(part):
                    seen.add((id(part), i))
                    o = part[i]
                    found |= models(o)
                    if o.name in ("GOTO", "GOTO_IF_FALSE", "GOTO_IF_TRUE", "GOSUB"):
                        left.append(place[id(o.args[0].value)])
                    if o.name in ("GOTO", "RETURN", "RETURN_TRUE", "RETURN_FALSE", "TERMINATE_THIS_SCRIPT"):
                        break
                    i += 1
            known[id(label)] = found
        return known[id(label)]

    out = []
    for mission in script.missions:
        keepers = set().union(*(models(o) for o in mission)) if mission else set()
        numbers: Set[int] = set()
        for o in mission:
            if o.name in ("SET_VAR_INT", "SET_LVAR_INT") and _is_whole(o.args[1]) and _variables(o.args[0]) & keepers:
                numbers.add(o.args[1].value)
            elif o.name == "CALL" and not _loads(o):
                inside = routine(o.args[1].value)
                numbers |= {a.value for i, a in enumerate(o.args[2:]) if _is_whole(a) and (scm.LOCAL, i) in inside}
        out.append(numbers)
    return out


def _missions(script: scm.Script) -> List[Tuple[int, List[scm.Op]]]:
    return [(n, m) for n, m in enumerate(script.missions) if FIRST_MISSION <= n < DEBUG]


# ---------------------------------------------------------------- vehicles in missions
def mission_cars(script: scm.Script, rng: Random) -> Dict[int, Dict[int, int]]:
    """Other vehicles in the missions. A car has at least as many doors as before; motorcycles and boats stay what they
    are. What a mission asks for by its model stays."""
    made: Dict[int, Dict[int, int]] = {}
    handed = _handed_on(script)
    for number, mission in _missions(script):
        if number in _KEEP_MISSIONS:
            continue
        keep = {o.args[-1].value for o in mission if o.name in _ASKS_FOR} | handed[number]
        used = {o.args[0].value for o in mission if o.name == "CREATE_CAR" and _is_whole(o.args[0])}
        swap = {m: rng.choice(_MISSION_CARS[m]) for m in sorted(used & _loaded(mission)) if m in _MISSION_CARS and m not in keep}
        for o in mission:
            index = 2 if _loads(o) else _CAR_OPS.get(o.name)
            if index is not None and _is_whole(o.args[index]) and o.args[index].value in swap:
                _set(o, index, swap[o.args[index].value])
            elif o.name == "SET_CAR_MODEL_COMPONENTS" and o.args[0].value in swap:
                o.args = [scm.number(v) for v in (swap[o.args[0].value], -2, -2)]     # another car has other parts
        made[number] = swap
    return made


# What starts something and what does not drive on a road
_KEEP_PARKED = {-1, 138, 139, 147, 148, 151, 157, 158, 162, 163, 166, 181, 182, 193, 194, 195, 196, 202, 203, 204, 206, 207, 209, 210}
PARKED_CARS = 112
_PARKED = 3500              # the variables of the parked cars begin behind this one; those before it belong to the car sales


def parked_cars(script: scm.Script, rng: Random) -> None:
    """Other parked cars. One of each car the garage asks for keeps its place, so that it can be found."""
    setup = script.missions[2]
    always = {o.args[0].value for o in setup if o.name == "SWITCH_CAR_GENERATOR" and o.args[1].value == 101}
    sometimes = {o.args[0].value for part in [script.main] + script.missions[3:DEBUG] for o in part if o.name == "SWITCH_CAR_GENERATOR"}
    places = [o for o in setup if o.name == "CREATE_CAR_GENERATOR" and o.args[-1].value > _PARKED
              and _is_whole(o.args[4]) and o.args[4].value not in _KEEP_PARKED]
    if len(places) != PARKED_CARS:
        raise ValueError(f"found {len(places)} parked cars")
    kept: Set[int] = set()
    for model, name in catalogue.IMPORTS:
        if model in _KEEP_PARKED:
            continue
        here = [o.args[-1].value for o in places if o.args[4].value == model]
        sure = [v for v in here if v in always and v not in sometimes]
        if not here:
            raise ValueError(f"no parked {name}")
        kept |= {rng.choice(sure)} if sure else set(here)
    places = [o for o in places if o.args[-1].value not in kept]
    pool = CARS_2 + CARS_4 + VANS_2 + VANS_4 + (205,)
    models = [rng.choice(pool) if rng.random() < 0.5 else o.args[4].value for o in places]
    rng.shuffle(models)
    for o, model in zip(places, models):
        _set(o, 4, model)


# ---------------------------------------------------------------- people in missions
def mission_peds(script: scm.Script, rng: Random) -> None:
    """Other people in the missions: ordinary models and the special ones."""
    counted = {o.args[i].value for m in script.missions[:DEBUG] for o in m for i, name in (
        (0, "GET_NUM_OF_MODELS_KILLED_BY_PLAYER"), (1, "IS_CHAR_MODEL")) if o.name == name}
    pool = [m for m in PEDS if m not in counted]
    handed = _handed_on(script)
    for number, mission in _missions(script):
        used: Set[int] = set()
        keep: Set[int] = counted | handed[number]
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
            elif _loads(o):
                index = 2
            else:
                continue
            if _is_whole(o.args[index]) and o.args[index].value in swap:
                _set(o, index, swap[o.args[index].value])
        others: Dict[str, str] = {}     # somebody who is loaded twice stays the same person
        for load in mission:
            if load.name == "LOAD_SPECIAL_CHARACTER" and load.args[1].value.upper() in SPECIALS + tuple(_ALSO):
                _set(load, 1, others.setdefault(load.args[1].value.upper(), rng.choice(SPECIALS)))


def passer_by(model: int) -> str:
    """How the add-on knows an ordinary person, who has a number and no name: a 1 and the number."""
    return "\x01" + chr(model)


def film_people(rng: Random) -> Dict[str, str]:
    """Other people play the story's characters, in the films and in the missions: name -> whose file is loaded instead. Half of
    them are other characters, and half are people from the street.
    The names stay, because the films look for their actors by name. Stars and extras are dealt separately: the films have
    just enough memory for the big models they were made with."""
    stars = sorted(STARS)
    other = dict(zip(stars, rng.sample(stars, len(stars))))
    swap: Dict[str, str] = dict(zip(EXTRAS, rng.sample(EXTRAS, len(EXTRAS))))
    guests = rng.sample(PEDS, len(PEDS))
    swap.update((name, passer_by(guests.pop())) for name in EXTRAS if rng.random() < 0.5)
    for star, new in other.items():
        body = STARS[new] or new        # the add-on makes a body for the films fit for the streets, and the other way round
        if rng.random() < 0.5:
            new = body = passer_by(guests.pop())
        swap[star] = new
        for name in [STARS[star]] + [n for n, whose in _ALSO.items() if whose == star]:
            if name:
                swap[name] = body
    return {a: b for a, b in sorted(swap.items()) if a != b}


LOOKS = 120


def player_looks(rng: Random, every_mission: bool) -> List[Tuple[str, str]]:
    """Body and film body of the player for each marker, by its number in the script."""
    def look() -> Tuple[str, str]:
        body, film = rng.choice(PLAYER_MODELS)
        return body, film or body

    one = look()
    return [look() if every_mission else one for _ in range(LOOKS)]


# ---------------------------------------------------------------- weapons
def mission_weapons(script: scm.Script, rng: Random, anything: bool) -> None:
    """Other weapons for the people in the missions: up to four kinds for each mission, which are loaded before it begins."""
    pool = GUNS * 2 + HEAVY + ((HAND * 2 + BLASTS * 2) if anything else ())
    rare = HEAVY + BLASTS
    for _, mission in _missions(script):
        given = [i for i, o in enumerate(mission)
                 if o.name == "GIVE_WEAPON_TO_CHAR" and _is_whole(o.args[1]) and o.args[1].value in WEAPON_MODEL]
        if not given:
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
    """Loads models when a mission begins, and lets go of them when it is over."""
    ends = [i for i, o in enumerate(mission) if o.name == "TERMINATE_THIS_SCRIPT"]
    if not ends:
        raise ValueError("a mission has no end")
    for at, name, more in [(i, "MARK_MODEL_AS_NO_LONGER_NEEDED", []) for i in reversed(ends)] + [
            (int(mission[0].name == "SCRIPT_NAME"), "REQUEST_MODEL", ["LOAD_ALL_MODELS_NOW"])]:
        ops = [scm.op(name, m) for m in models] + [scm.op(n) for n in more]
        ops[0].labels, mission[at].labels = mission[at].labels, []
        mission[at:at] = ops


def gang_weapons(script: scm.Script, rng: Random, anything: bool) -> None:
    pool = GUNS + HEAVY + ((HAND + BLASTS) if anything else ())
    given: Dict[int, Tuple[int, int]] = {}
    for part in [script.main] + script.missions:
        for o in part:
            if o.name == "SET_GANG_WEAPONS" and all(_is_whole(a) for a in o.args):
                first, second = given.setdefault(o.args[0].value, (rng.choice(pool), rng.choice(pool)))
                _set(o, 1, first)
                _set(o, 2, second)
    if len(given) != 9:
        raise ValueError(f"found the weapons of {len(given)} gangs")


def rampage_weapons(script: scm.Script, rng: Random) -> int:
    """Another weapon for each rampage; those against vehicles (their first target is -2) keep to weapons that can destroy
    one. Those out of the window of a car stay."""
    rampages = [o for o in script.main if o.name == "START_KILL_FRENZY"]
    if len(rampages) != 20:
        raise ValueError(f"found {len(rampages)} rampages")
    changed = 0
    for o in rampages:
        if o.args[1].value != DRIVE_BY:
            _set(o, 1, rng.choice((26, 30, 32, 33) if o.args[4].value == -2 else (10, 11, 12, 15) + GUNS + (30, 31, 33)))
            changed += 1
    return changed


# ---------------------------------------------------------------- pickups
def _street(script: scm.Script) -> List[scm.Op]:
    """What lies around for free, in the order of the catalogue."""
    known = {row[0]: i for i, row in enumerate(catalogue.STREET_PICKUPS)}
    found = [o for o in script.missions[3] if o.name.startswith("CREATE_PICKUP") and o.args[-1].kind == scm.GLOBAL
             and o.args[-1].value in known]
    if len(found) != len(known):
        raise ValueError(f"found {len(found)} street pickups")
    return sorted(found, key=lambda o: known[o.args[-1].value])


def street_pickups(script: scm.Script, rng: Random) -> None:
    """What lies on the streets is dealt anew. The places stay, so the checks stay where they are."""
    places = _street(script)
    contents = [(o.args[0], o.args[1], o.args[2] if o.name == "CREATE_PICKUP_WITH_AMMO" else None) for o in places]
    rng.shuffle(contents)
    for o, (model, kind, ammo) in zip(places, contents):
        where, handle = o.args[-4:-1], o.args[-1]
        made = scm.op("CREATE_PICKUP", model, kind, *where, handle) if ammo is None else \
            scm.op("CREATE_PICKUP_WITH_AMMO", model, kind, ammo, *where, handle)
        o.code, o.args = made.code, made.args


def packages_anywhere(script: scm.Script, rng: Random) -> None:
    """Hidden packages and the pickups on the streets share all their places."""
    packages = [o for o in script.missions[1] if o.name == "CREATE_PICKUP"]
    if len(packages) != len(catalogue.PACKAGES):
        raise ValueError(f"found {len(packages)} hidden packages")
    street = _street(script)
    places = [list(o.args[-4:-1]) for o in packages] + [list(o.args[-4:-1]) for o in street]
    rng.shuffle(places)
    for o, where in zip(packages, places):
        o.args[-4:-1] = where
    for o, where in zip(street, places[len(packages):]):
        o.args[-4:-1] = where


# ---------------------------------------------------------------- voices and texts
SPOKEN_LINES = 639
NO_TEXT = tuple(f"DONS7A{x}" for x in "ABCDEFG")       # the original asks for their subtitles, but there are none
SUBTITLE = "C0655"          # shows a line: key, time, how


class NewText(NamedTuple):
    """A subtitle that has to be copied into the text table of another mission."""
    key: str
    table: str
    old_key: str
    old_table: str


class _Line(NamedTuple):
    name: str               # of the sound
    key: str                # of its subtitle
    table: str
    loads: List[scm.Op]
    prints: List[scm.Op]


def _talks(mission: List[scm.Op]) -> Dict[str, Dict[int, str]]:
    """The routines that play the lines of a conversation: which call loads which line. The next call plays it."""
    where = {label.name: i for i, o in enumerate(mission) for label in o.labels}
    found: Dict[str, Dict[int, str]] = {}
    for o in mission:
        if o.name != "CALL" or o.args[1].value.name in found or o.args[1].value.name not in where:
            continue
        i, loads, turn, plays = where[o.args[1].value.name], {}, None, 0
        while i < len(mission) and mission[i].name != "RETURN":
            x = mission[i]
            if x.name == "IS_INT_LVAR_EQUAL_TO_NUMBER" and x.args[0].value == 0:
                turn = x.args[1].value
            elif x.name == "LOAD_MISSION_AUDIO" and turn is not None:
                loads[turn], turn = x.args[1].value, None
            plays += x.name == "PLAY_MISSION_AUDIO"
            i += 1
        found[o.args[1].value.name] = loads if plays == 1 and len(loads) > 1 else {}
    return found


def _belongs(mission: List[scm.Op]) -> Dict[str, str]:
    """Sounds whose subtitle has a name of its own: the one that is shown together with the sound, as long as there is no
    doubt about it."""
    talks = _talks(mission)
    pairs: Dict[str, Set[str]] = {}
    last: Dict[Tuple[int, str], str] = {}
    for i, o in enumerate(mission):
        if o.name == "LOAD_MISSION_AUDIO":
            last[o.args[0].kind, str(o.args[0].value)] = o.args[1].value
        elif o.name == "CALL" and len(o.args) > 2 and _is_whole(o.args[2]):
            sound = talks.get(o.args[1].value.name, {}).get(o.args[2].value - 1)
            for x in reversed(mission[max(0, i - 9):i]) if sound else ():
                if x.name == "CALL" and talks.get(x.args[1].value.name):
                    break
                if x.name == SUBTITLE:
                    pairs.setdefault(sound, set()).add(x.args[0].value)
                    break
        elif o.name == "PLAY_MISSION_AUDIO":
            sound = last.get((o.args[0].kind, str(o.args[0].value)))
            keys = {x.args[0].value for x in mission[max(0, i - 2):i + 3] if x.name == SUBTITLE}
            if sound and len(keys) == 1:
                pairs.setdefault(sound, set()).update(keys)
    wanted: Dict[str, int] = {}
    for keys in pairs.values():
        for key in keys:
            wanted[key] = wanted.get(key, 0) + 1
    return {sound: key for sound, keys in pairs.items() if len(keys) == 1 for key in keys if wanted[key] == 1}


def _spoken_lines(script: scm.Script) -> List[_Line]:
    """The spoken lines and their subtitles. Most have one name for both. The lines whose subtitle cannot be told for
    sure are left out: they keep their places."""
    lines: List[_Line] = []
    for number, mission in _missions(script):
        table = next((o.args[0].value for o in mission if o.name == "LOAD_MISSION_TEXT"), "MAIN")
        loads: Dict[str, List[scm.Op]] = {}
        prints: Dict[str, List[scm.Op]] = {}
        for o in mission:
            if o.name == "LOAD_MISSION_AUDIO":
                loads.setdefault(o.args[1].value, []).append(o)
            elif o.name in (SUBTITLE, "PRINT_NOW", "CLEAR_THIS_PRINT"):
                prints.setdefault(o.args[0].value, []).append(o)
        shown = {key for key, ops in prints.items() if any(o.name == SUBTITLE for o in ops)}
        other = _belongs(mission)
        for name, found in loads.items():
            key = name if name in shown else other.get(name)
            if key is not None and (key == name or key not in loads) and key not in NO_TEXT:
                lines.append(_Line(name, key, table, found, prints[key]))
    return lines


def voice_lines(script: scm.Script, rng: Random) -> List[NewText]:
    """The lines spoken in the missions trade places, each with its own subtitle. Every mission has a text table of its own;
    returns the subtitles that have to be copied."""
    lines = _spoken_lines(script)
    if len(lines) != SPOKEN_LINES:
        raise ValueError(f"found {len(lines)} spoken lines")
    dealt = [(x.name, x.key, x.table) for x in lines]
    rng.shuffle(dealt)
    texts: List[NewText] = []
    for line, (name, key, table) in zip(lines, dealt):
        for o in line.loads:
            _set(o, 1, name)
        if (key, table) != (line.key, line.table):
            made = NewText(f"AV{len(texts)}", line.table, key, table)
            texts.append(made)
            for o in line.prints:
                _set(o, 0, made.key)
    return texts


# ---------------------------------------------------------------- radar
def radar_icons(script: scm.Script, rng: Random) -> None:
    """Every picture on the radar becomes another one, the same everywhere: contacts, shops, garages and hideouts."""
    shown = [(o, -2) for part in [script.main] + script.missions[:DEBUG] for o in part
             if "SPRITE_BLIP_FOR" in o.name and _is_whole(o.args[-2])]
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


assert max(story.SLOT) < LOOKS


def large_texts(script: scm.Script) -> Set[str]:
    """The names of the texts that are shown in large letters, "mission passed" among them."""
    return {o.args[0].value for part in [script.main] + script.missions for o in part
            if o.name.startswith("PRINT_") and "BIG" in o.name and isinstance(o.args[0].value, str)}
