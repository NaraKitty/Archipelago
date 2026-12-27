"""The randomizers that work in the mission scripts: who and what is in the missions, weapons, voices, pickups.

Every function takes its own random numbers, so switching one of them on or off changes nothing about the others.
Statistics of weapons and vehicles are never touched.
"""
from random import Random
from typing import Collection, Dict, List, Mapping, NamedTuple, Sequence, Set, Tuple

try:
    from . import scm
    from .. import catalogue, story
except ImportError:
    import catalogue
    import scm
    import story

DEBUG = 102             # missions from here on belong to the developers, and those before the story's set up the city
MISSIONS = tuple(sorted(story.SLOT))    # only the story: the side missions belong to certain vehicles

# ---------------------------------------------------------------- vehicles, by what they can carry
CARS_4 = (171, 176, 186, 195, 196, 200, 203, 209, 211, 271, 274, 276)                               # four doors
CARS_2 = (172, 175, 177, 187, 192, 197, 199, 201, 206, 239, 253, 254, 256, 259, 265, 266, 267, 270, 272, 273)
LONG = (228,)                                           # a limousine: replaced, but never put where something else was
VANS_4 = (182, 210, 223, 224, 235)                      # not the Topfun (242): it has no shape to collide with
VANS_2 = (180, 217, 236, 238, 243)
BIKES = (190, 205, 212, 231, 232, 252)
FAST_BOATS = (215, 257, 258, 264)
SLOW_BOATS = (214, 225, 249, 250)
_MISSION_CARS = {**{m: CARS_4 for m in CARS_4 + LONG}, **{m: CARS_2 + CARS_4 for m in CARS_2},
                 **{m: VANS_4 for m in VANS_4}, **{m: VANS_2 + VANS_4 for m in VANS_2}, **{m: BIKES for m in BIKES},
                 **{m: FAST_BOATS for m in FAST_BOATS}, **{m: SLOW_BOATS + FAST_BOATS for m in SLOW_BOATS}}
VEHICLES = range(170, 280)
_ASKS_FOR = ("IS_CHAR_IN_MODEL", "IS_CAR_MODEL")

# ---------------------------------------------------------------- people
# Everybody from the streets, the gangs and the crews. Model 15 is in the list, but not on the disc.
PEDS = (14, *range(16, 88), *range(89, 119))
_SPECIAL_JOBS = (6, 16, 17)     # police, ambulance and fire crews: for them the "model" is a rank


class Star(NamedTuple):
    film: str       # the file for the films
    model: int      # the model for the streets, 0 if there is none
    body: str       # and its name


# The story's characters. In the films they are looked for by name; the missions have smaller models of most of them.
STARS: Tuple[Star, ...] = (
    Star("CSArman", 121, "ARMAN"), Star("CSBarry", 122, "BARRY"), Star("CSBry", 124, "BRY"), Star("CSDiaz", 128, "DIAZ"),
    Star("CSDiego", 129, "DIEGO"), Star("CSJerry", 135, "JERRY"), Star("CSLanSm", 136, "LANSM"), Star("CSLanSt", 137, "LANST"),
    Star("CSLou", 138, "LOU"), Star("CSLouM", 141, "LOUM"), Star("CSMarty", 142, "MARTY"), Star("CSPhCol", 146, "PHCOL"),
    Star("CSPhil", 147, "PHIL"), Star("CSReni", 148, "RENI"), Star("CSRenOp", 149, "RENOP"), Star("CSUmb", 153, "UMBER"),
    Star("CSDAss1", 109, "DIAGGA"), Star("CSMenG1", 113, "MENGGA"),
    Star("CSFrank", 0, ""), Star("CSHank", 0, ""), Star("CSJanet", 0, ""), Star("CSJavie", 0, ""), Star("CSMaryJ", 0, ""),
    Star("CSTroy", 0, ""), Star("CSCub1", 0, ""), Star("CSCub2", 0, ""), Star("CSCub3", 0, ""), Star("CSCub4", 0, ""),
    Star("CSWFWom", 0, ""), Star("CSEmMan", 0, ""), Star("CSEmWom", 0, ""), Star("CSLouA", 0, ""), Star("CSLouS", 0, ""),
    Star("CSPhCol2", 0, ""), Star("CSDAss2", 0, ""), Star("CSMenG2", 0, ""))
_GANGSTERS = (109, 113)     # these belong to the streets as well: they lend their looks, but keep their own there
# Whom the player can look like, besides the stars: ordinary people, and their numbers.
EXTRAS: Dict[str, int] = {
    "ALBERTO": 120, "BURGER": 123, "FLMCRW": 130, "GONZ": 132, "HITMAN": 133, "SARGE": 151, "SHOPKPR": 152, "BRYB": 125, "GTR1": 131,
    "GTR2": 134, "HMYAP": 34, "BMYPI": 53, "WMYLG": 72, "WFYSH": 85, "BFOST": 39, "WMYSK": 84, "WMOGO": 70, "BMYBB": 54, "JFOTO": 87,
    "MEDIC": 12, "FIREMAN": 13, "VICE1": 117, "GANG1A": 91, "GANG3A": 95, "PGANG7A": 89, "BMODK": 36}
NAMES: Dict[str, int] = {s.body: s.model for s in STARS if s.body}

# ---------------------------------------------------------------- weapons
GUNS = (19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 34)
HEAVY = (35,)                       # at most one of these in a mission
HAND = (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11)
BLASTS = (12, 17, 32, 33)
WEAPON_MODEL = {**{n: 330 + n for n in range(1, 12)}, 12: 342, 13: 342, 17: 344, 19: 346, 20: 347, 21: 349, 22: 350, 23: 351, 24: 353,
                25: 354, 26: 355, 27: 356, 28: 352, 29: 348, 30: 357, 31: 358, 32: 359, 33: 360, 34: 361, 35: 362}
_SECOND_MODEL = {32: 345, 35: 366}      # the rocket, and the part of the minigun that turns
_SET_NUMBER = ("SET_INT", "SET_VAR_INT_TO_CONSTANT")


def _is_whole(a) -> bool:
    return a.kind == scm.INT and isinstance(a.value, int)


def _set(o: scm.Op, index: int, value) -> None:
    o.args[index] = scm.number(value) if isinstance(value, int) else scm.text(value)


# where these commands have a model
_MODEL_AT = {"CREATE_CHAR": 1, "CREATE_CHAR_INSIDE_CAR": 2, "CREATE_CHAR_AS_PASSENGER": 2, "CREATE_CAR": 0, "REQUEST_MODEL": 0,
             "HAS_MODEL_LOADED": 0, "MARK_MODEL_AS_NO_LONGER_NEEDED": 0, "SET_CAR_MODEL_COMPONENTS": 0}
_JOB_AT = {"CREATE_CHAR": 0, "CREATE_CHAR_INSIDE_CAR": 1, "CREATE_CHAR_AS_PASSENGER": 1}
_CALLS = ("CALL", "CALL_NOT")
_JUMPS = ("GOTO", "GOTO_IF_FALSE", "GOTO_IF_TRUE", "GOSUB")
_ENDS = ("GOTO", "RETURN", "RETURN_TRUE", "RETURN_FALSE", "TERMINATE_THIS_SCRIPT")
Variable = Tuple[int, int]


def _variables(a: scm.Arg) -> Set[Variable]:
    """The variable an argument stands for, or all of a list: (kind, number)."""
    if a.kind in (scm.GLOBALS, scm.LOCALS):
        first, _, size = a.value
        return {(scm.GLOBAL if a.kind == scm.GLOBALS else scm.LOCAL, first + i) for i in range(size)}
    return {(a.kind, a.value)} if a.kind in (scm.GLOBAL, scm.LOCAL) else set()


class Models(NamedTuple):
    """The numbers in a mission that are models."""
    places: List[Tuple[scm.Op, int]]    # where they are written: an instruction and which of its values
    keep: Set[int]                      # numbers that are models in a way that cannot be followed; they have to stay


class _Finder:
    """Follows the models of the missions. A model can be written into the instruction that uses it, be kept in a variable,
    or be handed to a routine that makes somebody of it."""

    def __init__(self, script: scm.Script) -> None:
        self.script = script
        self.place = {id(label): (part, i) for part in [script.main] + script.missions
                      for i, o in enumerate(part) for label in o.labels}
        self.known: Dict[int, Tuple[Set[Variable], Set[Variable]]] = {}

    def routine(self, label: scm.Label) -> Tuple[Set[Variable], Set[Variable]]:
        """The variables a routine takes models from, and those it compares with something. The first of its own variables
        are what it is given."""
        if id(label) not in self.known:
            self.known[id(label)] = set(), set()        # for one that calls itself
            taken: Set[Variable] = set()
            asked: Set[Variable] = set()
            seen, left = set(), [self.place[id(label)]]
            while left:
                part, i = left.pop()
                while (id(part), i) not in seen and i < len(part):
                    seen.add((id(part), i))
                    o = part[i]
                    taken |= self.models(o)
                    if o.name.startswith("IS_"):
                        asked |= {v for a in o.args for v in _variables(a)}
                    if o.name in _JUMPS:
                        left.append(self.place[id(o.args[0].value)])
                    if o.name in _ENDS:
                        break
                    i += 1
            self.known[id(label)] = taken, asked
        return self.known[id(label)]

    def models(self, o: scm.Op) -> Set[Variable]:
        """The variables this instruction takes a model from."""
        if o.name in _MODEL_AT:
            return _variables(o.args[_MODEL_AT[o.name]])
        found: Set[Variable] = set()
        if o.name in _CALLS:
            taken, _ = self.routine(o.args[1].value)
            for i, a in enumerate(o.args[2:]):
                if (scm.LOCAL, i) in taken:
                    found |= _variables(a)
            found |= {v for v in taken if v[0] == scm.GLOBAL}
        return found

    def mission(self, number: int) -> Models:
        mission = self.script.missions[number]
        keepers: Set[Variable] = set().union(*(self.models(o) for o in mission))
        while True:     # a model that is copied from one variable to another
            more = {v for o in mission if o.name == "SET_INT_TO_INT" and _variables(o.args[0]) & keepers for v in _variables(o.args[1])}
            if more <= keepers:
                break
            keepers |= more
        places: List[Tuple[scm.Op, int]] = []
        keep: Set[int] = set()
        for o in mission:
            whole = [i for i, a in enumerate(o.args) if _is_whole(a)]
            if o.name in _MODEL_AT:
                if _MODEL_AT[o.name] in whole:
                    places.append((o, _MODEL_AT[o.name]))
            elif o.name in _SET_NUMBER:
                if 1 in whole and _variables(o.args[0]) & keepers:
                    if o.args[0].kind in (scm.GLOBAL, scm.GLOBALS):
                        places.append((o, 1))
                    else:       # the same local variable is something else in the next routine
                        keep.add(o.args[1].value)
            elif o.name in _CALLS:
                taken, asked = self.routine(o.args[1].value)
                for i, a in enumerate(o.args[2:]):
                    if _is_whole(a) and (scm.LOCAL, i) in taken:
                        if (scm.LOCAL, i) in asked:
                            keep.add(a.value)
                        else:
                            places.append((o, i + 2))
            elif o.name in _ASKS_FOR or any(v in keepers and v[0] == scm.GLOBAL for a in o.args for v in _variables(a)):
                keep |= {o.args[i].value for i in whole}
        # what is only let go of here was loaded in a way that is not followed: it stays as it is
        seen = {o.args[i].value for o, i in places if o.name != "MARK_MODEL_AS_NO_LONGER_NEEDED"}
        return Models([(o, i) for o, i in places if o.args[i].value in seen], keep)


# ---------------------------------------------------------------- vehicles in missions
def mission_cars(script: scm.Script, rng: Random) -> Dict[int, Dict[int, int]]:
    """Other vehicles in the missions. A car has at least as many doors as before; motorcycles and boats stay what they
    are. What a mission asks for by its model stays."""
    made: Dict[int, Dict[int, int]] = {}
    find = _Finder(script)
    for number in MISSIONS:
        places, keep = find.mission(number)
        used = sorted({o.args[i].value for o, i in places} & set(_MISSION_CARS) - keep)
        swap = {m: rng.choice(_MISSION_CARS[m]) for m in used}
        for o, i in places:
            if o.args[i].value in swap:
                _set(o, i, swap[o.args[i].value])
                if o.name == "SET_CAR_MODEL_COMPONENTS":        # another car has other parts
                    o.args[1:] = [scm.number(-1), scm.number(-1)]
        made[number] = swap
    return made


# What starts something and what does not drive on a road. The vehicles of the side missions wait in a list of their own.
_PARKED_POOL = CARS_2 + CARS_4 + VANS_2 + VANS_4 + (212, 205, 190, 232, 252)
JOB_CARS = (980, 995, 996, 997, 998, 999, *range(1012, 1028))
PARKED_CARS = 112


def parked_cars(script: scm.Script, rng: Random) -> None:
    """Other parked cars. One of each vehicle that is wanted at the docks keeps its place, so that it can be found."""
    setup = script.missions[1]
    sometimes = {o.args[0].value for part in [script.main] + script.missions[2:DEBUG] for o in part if o.name == "SWITCH_CAR_GENERATOR"}
    places = [o for o in setup if o.name == "CREATE_CAR_GENERATOR" and o.args[-1].value not in JOB_CARS
              and _is_whole(o.args[4]) and o.args[4].value in _PARKED_POOL]
    if len(places) != PARKED_CARS:
        raise ValueError(f"found {len(places)} parked cars")
    kept: Set[int] = set()
    for model, name in (row for cars in catalogue.IMPORT_CARS for row in cars):
        if model not in _PARKED_POOL:
            continue
        here = [o.args[-1].value for o in places if o.args[4].value == model]
        sure = [v for v in here if v not in sometimes]
        if not here:
            raise ValueError(f"no parked {name}")
        kept |= {rng.choice(sure)} if sure else set(here)
    places = [o for o in places if o.args[-1].value not in kept]
    models = [rng.choice(_PARKED_POOL) if rng.random() < 0.5 else o.args[4].value for o in places]
    rng.shuffle(models)
    for o, model in zip(places, models):
        _set(o, 4, model)


# ---------------------------------------------------------------- people in missions
def _people(script: scm.Script, number: int, models: Models) -> List[Tuple[scm.Op, int]]:
    """The places of a mission where the model of a person is written."""
    ranks = {o.args[_MODEL_AT[o.name]].value for o in script.missions[number] if o.name in _JOB_AT
             and _is_whole(o.args[_JOB_AT[o.name]]) and o.args[_JOB_AT[o.name]].value in _SPECIAL_JOBS}
    return [(o, i) for o, i in models.places if o.args[i].value not in models.keep | ranks and o.name != "SET_CAR_MODEL_COMPONENTS"]


NAMED = "V041A"         # loads somebody by the name of the model and gives back its number
# ordinary people whom the missions ask for by name, and their models
_BY_NAME = {"HFYPR": 31, "WMYCR": 55, "HMYAP": 34, "HFYBE": 24, "WFYPR": 76, "WMYST": 58, "WMOCA": 80, "WMOST": 59, "WMYRI": 62, "WMYCW": 68,
            "HMORI": 23, "BMYST": 40, "BMYPI": 53, "WFYBE": 64, "BFYBE": 45, "WMYLG": 72, "WFYSK": 83, "BMOTR": 52, "HMOST": 19, "WFOST": 57}


def mission_peds(script: scm.Script, rng: Random) -> None:
    """Other people in the missions, as far as they do not have a name in the story."""
    counted = {o.args[i].value for m in script.missions[:DEBUG] for o in m for i, name in (
        (0, "GET_NUM_OF_MODELS_KILLED_BY_PLAYER"), (1, "IS_CHAR_MODEL")) if o.name == name}
    counted |= {o.args[1].value for o in script.main if o.name == "IS_CHAR_MODEL"}
    pool = [m for m in PEDS if m not in counted]
    find = _Finder(script)
    for number in MISSIONS:
        places = _people(script, number, find.mission(number))
        swap = {m: rng.choice(pool) for m in sorted({o.args[i].value for o, i in places}) if m in pool}
        for o, i in places:
            if o.args[i].value in swap:
                _set(o, i, swap[o.args[i].value])
        others: Dict[str, str] = {}     # somebody who is loaded twice stays the same person
        for load in script.missions[number]:
            if load.name == NAMED and str(load.args[0].value).upper() in _BY_NAME:
                _set(load, 0, others.setdefault(load.args[0].value.upper(), rng.choice(tuple(_BY_NAME))))


def _cast(rng: Random) -> Dict[Star, Star]:
    """Who plays whom: another character or, half of the time, somebody from the street. Everybody looks the same in the films
    and in the missions."""
    cast = dict(zip(STARS, rng.sample(STARS, len(STARS))))
    guests = rng.sample(sorted(_BY_NAME), len(_BY_NAME))
    others = rng.sample([m for m in PEDS if m not in _BY_NAME.values()], sum(not s.model for s in STARS))
    for star in STARS:
        if rng.random() < 0.5:
            if star.model:
                name = guests.pop()
                cast[star] = Star(passer_by(_BY_NAME[name]), _BY_NAME[name], name)
            else:
                cast[star] = Star(passer_by(others.pop()), 0, "")
    return cast


def _in_missions(star: Star) -> bool:
    return bool(star.model) and star.model not in _GANGSTERS


def lent_numbers(cast: Mapping[Star, Star]) -> Dict[Star, Star]:
    """Characters who only have a body for the films, and act in a mission: whose number they get there. For each of them there is
    somebody left who only acts in films now, or not at all."""
    acting = [new for star, new in cast.items() if _in_missions(star)]
    free = [s for s in STARS if _in_missions(s) and s not in acting]
    return dict(zip([s for s in acting if not s.model], free))


def passer_by(model: int) -> str:
    """How the add-on knows an ordinary person, who has a number and no name: a 1 and the number."""
    return "\x01" + chr(model)


def film_people(rng: Random) -> Dict[str, str]:
    """The story's characters swap places in the films: name -> whose file is loaded instead. And a number -> whose file it
    leads to, see lent_numbers."""
    cast = _cast(rng)
    return {**{a.film: b.film for a, b in cast.items() if a != b},
            **{passer_by(b.model): a.film for a, b in lent_numbers(cast).items()}}


def mission_stars(script: scm.Script, rng: Random) -> None:
    """The same characters swap places in the missions. Needs the same random numbers as film_people."""
    cast = _cast(rng)
    lent = lent_numbers(cast)
    models = {a.model: lent.get(b, b).model for a, b in cast.items() if _in_missions(a)}
    names = {a.body: lent.get(b, b).body for a, b in cast.items() if _in_missions(a)}
    find = _Finder(script)
    for number in MISSIONS:
        for o, i in _people(script, number, find.mission(number)):
            if o.args[i].value in models:
                _set(o, i, models[o.args[i].value])
        for load in script.missions[number]:
            if load.name == NAMED and str(load.args[0].value).upper() in names:
                _set(load, 0, names[load.args[0].value.upper()])


LOOKS = 120


class Look(NamedTuple):
    body: str       # the name of a model
    film: str       # the double for the films


def player_looks(rng: Random, every_mission: bool, lent: Collection[str] = ()) -> List[Look]:
    """How the player looks: for each marker, by its number in the script, or for each of the clothes in the wardrobe. The
    clothes have to differ, because the game knows them by the model. Whose number is lent looks like somebody else."""
    stars = [Look(s.body, s.film) for s in STARS if s.body and passer_by(s.model) not in lent]
    extras = [Look(name, passer_by(model)) for name, model in EXTRAS.items()]
    if every_mission:
        return [rng.choice(stars) if rng.random() < 0.6 else rng.choice(extras) for _ in range(LOOKS)]
    clothes = rng.sample(stars, min(9, len(stars)))
    clothes += rng.sample(extras, 14 - len(clothes))
    rng.shuffle(clothes)
    return clothes + clothes[:1] * (LOOKS - len(clothes))


# ---------------------------------------------------------------- weapons
def mission_weapons(script: scm.Script, rng: Random, anything: bool) -> None:
    """Other weapons for the people in the missions: up to four kinds for each mission, which are loaded before it begins.
    What the player is given stays: some missions can only be done with it."""
    pool = GUNS * 2 + HEAVY + ((HAND * 2 + BLASTS * 2) if anything else ())
    rare = HEAVY + BLASTS
    for number in MISSIONS:
        mission = script.missions[number]
        given = [i for i, o in enumerate(mission) if o.name == "GIVE_WEAPON_TO_CHAR" and _is_whole(o.args[1])
                 and o.args[1].value in WEAPON_MODEL and o.args[0] != scm.variable(677)]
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
                if o.args[1].value or o.args[2].value:      # nothing at all: a mission wants peace
                    _set(o, 1, first)
                    _set(o, 2, second)
    if len(given) != 9:
        raise ValueError(f"found the weapons of {len(given)} gangs")


RAMPAGE_MODEL, RAMPAGE_TARGET, RAMPAGE_WEAPON = 13, 14, 19      # variables of the rampage script


def rampage_weapons(script: scm.Script, rng: Random) -> int:
    """Another weapon for each rampage; those against vehicles (their first target is -2) keep to weapons that can destroy
    one. Those out of the window of a car (their weapon is 43 or 45) stay."""
    main = script.main
    start = next(i for i, o in enumerate(main) if o.name == "SCRIPT_NAME" and o.args[0].value == "RAMPAGE")
    end = next(i for i in range(start, len(main)) if main[i].name == "START_KILL_FRENZY")
    changed = found = 0
    models = [i for i in range(start, end) if main[i].name in _SET_NUMBER and main[i].args[0] == scm.local(RAMPAGE_MODEL)]
    for i in models:
        target, = [o for o in main[i:i + 3] if o.name in _SET_NUMBER and o.args[0] == scm.local(RAMPAGE_TARGET)]
        weapon, = [o for o in main[i:i + 8] if o.name in _SET_NUMBER and o.args[0] == scm.local(RAMPAGE_WEAPON)]
        found += 1
        if main[i].args[1].value == -2 or weapon.args[1].value > 40:
            continue
        if WEAPON_MODEL.get(weapon.args[1].value) != main[i].args[1].value:
            raise ValueError("the weapon of a rampage is not what it should be")
        new = rng.choice((28, 29, 32, 34, 35) if target.args[1].value == -2 else (10, 11, 12, 17) + GUNS + (32, 33, 35))
        _set(main[i], 1, WEAPON_MODEL[new])
        _set(weapon, 1, new)
        changed += 1
    if found != len(catalogue.RAMPAGES):
        raise ValueError(f"found {found} rampages")
    return changed


# ---------------------------------------------------------------- pickups
def _street(script: scm.Script) -> List[scm.Op]:
    """What lies around for free, in the order of the catalogue."""
    known = {row[0]: i for i, row in enumerate(catalogue.STREET_PICKUPS)}
    found = [o for o in script.missions[0] if o.name.startswith("CREATE_PICKUP") and o.args[-1].kind == scm.GLOBAL
             and o.args[-1].value in known]
    if len(found) != len(known):
        raise ValueError(f"found {len(found)} street pickups")
    return sorted(found, key=lambda o: known[o.args[-1].value])


def street_pickups(script: scm.Script, rng: Random) -> None:
    """What lies on the streets is dealt anew. The places stay, so the checks stay where they are. A few pickups are put
    back by other scripts later: they get the same new content there."""
    places = _street(script)
    contents = [(o.args[0], o.args[1], o.args[2] if o.name == "CREATE_PICKUP_WITH_AMMO" else None) for o in places]
    rng.shuffle(contents)
    new = {o.args[-1].value: row for o, row in zip(places, contents)}
    again = [o for part in [script.main] + script.missions[1:DEBUG] for o in part if o.name.startswith("CREATE_PICKUP")
             and o.args[-1].kind == scm.GLOBAL and o.args[-1].value in new]
    for o in places + again:
        model, kind, ammo = new[o.args[-1].value]
        where, handle = o.args[-4:-1], o.args[-1]
        made = scm.op("CREATE_PICKUP", model, kind, *where, handle) if ammo is None else \
            scm.op("CREATE_PICKUP_WITH_AMMO", model, kind, ammo, *where, handle)
        o.code, o.args = made.code, made.args


# ---------------------------------------------------------------- voices and texts
SPOKEN_LINES = 943
SAYS = "main_aa14"          # loads a line: name of the sound, key of the subtitle, who speaks, how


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
    sounds: List[Tuple[scm.Op, int]]    # everywhere the mission names the sound
    texts: List[Tuple[scm.Op, int]]     # and the subtitle


def _spoken_lines(script: scm.Script) -> List[_Line]:
    """The spoken lines and their subtitles. Those that cannot be told for sure are left out: they keep their places."""
    lines: List[_Line] = []
    used: Dict[str, int] = {}
    for number in MISSIONS:
        mission = script.missions[number]
        tables = {o.args[0].value for o in mission if o.name == "LOAD_MISSION_TEXT"}
        if len(tables) != 1:
            continue
        said = {(o.args[2].value, o.args[3].value) for o in mission if o.name == "CALL" and o.args[1].value.name == SAYS
                and o.args[2].kind == o.args[3].kind == scm.TEXT}
        where: Dict[str, List[Tuple[scm.Op, int]]] = {}
        for o in mission:
            for i, a in enumerate(o.args):
                if a.kind == scm.TEXT:
                    where.setdefault(a.value, []).append((o, i))
        names, keys = [a for a, _ in said], [b for _, b in said]
        for name, key in sorted(said):
            used[name] = used.get(name, 0) + 1
            if names.count(name) == keys.count(key) == 1 and not name.startswith("SX_") and key not in names \
                    and all(o.name in _CALLS or o.name == "SET_TEXT" for o, _ in where[name] + where[key]):
                lines.append(_Line(name, key, next(iter(tables)), where[name], where[key]))
    return [x for x in lines if used[x.name] == 1]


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
        for o, i in line.sounds:
            _set(o, i, name)
        if (key, table) != (line.key, line.table):
            made = NewText(f"AV{len(texts)}", line.table, key, table)
            texts.append(made)
            for o, i in line.texts:
                _set(o, i, made.key)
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


VOICES = 160


def ped_voices(rng: Random) -> List[int]:
    """For the add-on: whose voice each ped model uses."""
    table = list(range(VOICES))
    for a, b in zip(PEDS, rng.sample(PEDS, len(PEDS))):
        table[a] = b
    return table


assert max(story.SLOT) < min(LOOKS, DEBUG)


def large_texts(script: scm.Script) -> Set[str]:
    """The names of the texts that are shown in large letters, "mission passed" among them."""
    return {o.args[0].value for part in [script.main] + script.missions for o in part
            if o.name.startswith("PRINT_") and "BIG" in o.name and isinstance(o.args[0].value, str)}
