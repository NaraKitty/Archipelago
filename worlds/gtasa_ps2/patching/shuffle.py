"""The randomizers that work in the mission scripts: who and what is in the missions, weapons, voices, pickups. The films are in people.py.

Every function takes its own random numbers, so switching one of them on or off changes nothing about the others.
Statistics of weapons and vehicles are never touched.
"""
import struct
from random import Random
from typing import Dict, List, NamedTuple, Sequence, Set, Tuple, Union

try:
    from . import scm
    from .. import catalogue
except ImportError:
    import catalogue
    import scm

WHOLE = (scm.INT8, scm.INT16, scm.INT32)
CHAR = 3 * 4                    # the script's variable for the player's body, as it stands in an argument

# ---------------------------------------------------------------- vehicles, by what they can carry
CARS_4 = (400, 404, 405, 421, 426, 445, 458, 466, 467, 470, 479, 490, 492, 507, 516, 529, 540, 546, 547, 550, 551, 560, 561, 566, 567,
          579, 580, 585)
CARS_2 = (401, 402, 410, 411, 412, 415, 419, 422, 429, 434, 436, 439, 442, 451, 474, 475, 477, 478, 480, 489, 491, 496, 500, 506, 517,
          518, 526, 527, 533, 534, 535, 536, 541, 542, 543, 545, 549, 554, 555, 558, 559, 562, 565, 575, 576, 587, 589, 600, 602, 603)
LONG = (409,)                                           # limousines: replaced, but never put where something else was
VANS_4 = (413, 418, 440, 459, 482, 498, 582, 609)
VANS_2 = (414, 456, 499)
BIKES = (461, 463, 468, 521, 522, 581, 586)
FAST_BOATS = (446, 452, 493)
SLOW_BOATS = (454, 473, 484)
HELICOPTERS = (487, 488, 497)
_MISSION_CARS = {**{m: CARS_4 for m in CARS_4 + LONG}, **{m: CARS_2 + CARS_4 for m in CARS_2}, **{m: VANS_4 for m in VANS_4},
                 **{m: VANS_2 for m in VANS_2}, **{m: BIKES for m in BIKES}, **{m: FAST_BOATS for m in FAST_BOATS},
                 **{m: SLOW_BOATS for m in SLOW_BOATS}, **{m: HELICOPTERS for m in HELICOPTERS}}
_CAR_OPS = {"CREATE_CAR": 0, "REQUEST_MODEL": 0, "HAS_MODEL_LOADED": 0, "MARK_MODEL_AS_NO_LONGER_NEEDED": 0, "SUPPRESS_CAR_MODEL": 0,
            "DONT_SUPPRESS_CAR_MODEL": 0, "CUSTOM_PLATE_FOR_NEXT_CAR": 0, "CUSTOM_PLATE_DESIGN_FOR_NEXT_CAR": 0,
            "SET_FORCE_RANDOM_CAR_MODEL": 0, "GET_NUM_OF_MODELS_KILLED_BY_PLAYER": 1}
_ASKS_FOR = ("IS_CAR_MODEL", "IS_CHAR_IN_MODEL")
# Parts, paint jobs and hydraulics only fit the vehicle they are made for.
_FITTED = ("ADD_VEHICLE_MOD", "GIVE_VEHICLE_PAINTJOB", "SET_CAR_HYDRAULICS", "CONTROL_CAR_HYDRAULICS")
FIRST_STORY, LAST_STORY = 11, 112

# ---------------------------------------------------------------- people
PEDS = tuple(m for m in range(7, 265) if m not in (8, 42, 65, 74, 86, 119, 149, 208, 211, 217, 256, 257, 217))
UNDRESSED = ("SWFYSTR", "SBFYSTR", "WFYSEX", "VWFYST1", "VBFYST2", "VHFYST3")       # they stay in their clubs and out of the films
FIRST_SPECIAL = 290             # special character 1 is model 290
_PED_OPS = {"CREATE_CHAR": (0, 1), "CREATE_CHAR_INSIDE_CAR": (1, 2), "CREATE_CHAR_AS_PASSENGER": (1, 2)}
_SPECIAL_JOBS = (0, 1, 6, 17, 18, 19)       # police, ambulance and fire crews
SPECIALS = ("ANDRE", "CAT", "CESAR", "DWAYNE", "EMMET", "FORELLI", "HERN", "JANITOR", "JETHRO", "JIZZY", "KENDL", "MACCER", "MADDOGG",
            "OGLOC", "PAUL", "PULASKI", "ROSE", "RYDER2", "RYDER3", "SINDACO", "SMOKE", "SMOKEV", "SWEET", "TBONE", "TENPEN", "TORINO",
            "TRUTH", "WUZIMU", "ZERO")

# ---------------------------------------------------------------- weapons
GUNS = (22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33)
HEAVY = (35, 36, 37, 38)            # at most one of these in a mission
HAND = (1, 2, 3, 4, 5, 6, 7, 8, 9)
BLASTS = (16, 18)
WEAPON_MODEL = {1: 331, 2: 333, 3: 334, 4: 335, 5: 336, 6: 337, 7: 338, 8: 339, 9: 341, 16: 342, 18: 344, 22: 346, 23: 347, 24: 348,
                25: 349, 26: 350, 27: 351, 28: 352, 29: 353, 30: 355, 31: 356, 32: 372, 33: 357, 34: 358, 35: 359, 36: 360, 37: 361, 38: 362}
_SECOND_MODEL = {35: 345, 36: 345}      # the rocket
_WEAPON_OPS = {"GIVE_WEAPON_TO_CHAR": 1, "SET_CURRENT_CHAR_WEAPON": 1, "HAS_CHAR_GOT_WEAPON": 1, "IS_CURRENT_CHAR_WEAPON": 1,
               "REMOVE_WEAPON_FROM_CHAR": 1, "SET_CHAR_AMMO": 1, "ADD_AMMO_TO_CHAR": 1, "GET_AMMO_IN_CHAR_WEAPON": 1}


def _is_whole(a) -> bool:
    return a.kind in WHOLE and isinstance(a.value, int)


def _set(o: scm.Op, index: int, value) -> None:
    o.args[index] = scm.number(value) if isinstance(value, int) else scm.text(value)


def _parts(script: scm.Script) -> List[List[scm.Op]]:
    return [script.main] + script.missions


def _global(o: scm.Op, i: int = 0) -> int:
    return o.args[i].value // 4 if len(o.args) > i and o.args[i].kind == scm.GLOBAL else -1


def _loaded(mission: Sequence[scm.Op]) -> Set[int]:
    """The models a mission loads by their number. One that is always there (a police car, the most ordinary man) comes without
    being asked for, and in its place nothing else can stand: the game stops when a model is not there."""
    return {o.args[0].value for o in mission if o.name == "REQUEST_MODEL" and _is_whole(o.args[0])}


# ---------------------------------------------------------------- vehicles in missions
def mission_cars(script: scm.Script, rng: Random) -> Dict[int, Dict[int, int]]:
    """Other vehicles in the missions. A car has at least as many doors as before; motorcycles, boats and helicopters stay
    what they are. What a mission asks for by its model stays, and so does what gets special parts."""
    made: Dict[int, Dict[int, int]] = {}
    for number, mission in enumerate(script.missions):
        if not FIRST_STORY <= number <= LAST_STORY or number == 35 or any(o.name in _FITTED for o in mission):
            continue
        keep = {o.args[-1].value for o in mission if o.name in _ASKS_FOR}
        # a model that also stands in a list of numbers is chosen while the mission runs
        keep.update(o.args[1].value for o in mission if o.name.startswith("SET_") and o.name.endswith("_TO_CONSTANT") and _is_whole(o.args[1]))
        used = {o.args[0].value for o in mission if o.name == "CREATE_CAR" and _is_whole(o.args[0])}
        swap = {m: rng.choice(_MISSION_CARS[m]) for m in sorted(used & _loaded(mission)) if m in _MISSION_CARS and m not in keep}
        for o in mission:
            index = _CAR_OPS.get(o.name)
            if index is not None and _is_whole(o.args[index]) and o.args[index].value in swap:
                _set(o, index, swap[o.args[index].value])
            elif o.name == "SET_CAR_MODEL_COMPONENTS" and _is_whole(o.args[0]) and o.args[0].value in swap:
                o.args = [scm.number(v) for v in (swap[o.args[0].value], -1, -1)]     # another car has other parts
        made[number] = swap
    return made


# What does not drive on a road, or belongs to a job
_PARKED = CARS_2 + CARS_4 + VANS_2 + VANS_4 + BIKES
_COURSES = (2343, 2346, 2349, 2355, 2799, 2803)          # where the vehicles stand that start a course, patching/rides.py


def parked_cars(script: scm.Script, rng: Random) -> int:
    """Other parked cars, where the script puts them (safe houses, shops and rewards)."""
    places = [o for part in _parts(script) for o in part
              if o.name == "CREATE_CAR_GENERATOR" and _is_whole(o.args[4]) and o.args[4].value in _PARKED and _global(o) not in _COURSES]
    models = [rng.choice(_PARKED) if rng.random() < 0.5 else o.args[4].value for o in places]
    rng.shuffle(models)
    for o, model in zip(places, models):
        _set(o, 4, model)
    return len(places)


# ---------------------------------------------------------------- people in missions
def _dressed(peds: bytes) -> Dict[int, str]:
    """The numbers and the names of the bodies of ordinary people. Some people need a file of movements of their own, like those
    from the beach; they and the undressed ones are left out."""
    names = {}
    for line in peds.decode("latin-1").splitlines():
        fields = [f.strip() for f in line.split(",")]
        if len(fields) > 8 and fields[0].isdigit() and fields[8].lower() == "null":
            names[int(fields[0])] = fields[1].upper()
    return {m: names[m] for m in PEDS if m in names and names[m] not in UNDRESSED}


def people_names(peds: bytes) -> List[str]:
    """The names of the bodies for everybody a film may use: people from the street and the story's characters outside the films.
    The game does not load files of movements for a film."""
    return list(_dressed(peds).values()) + list(SPECIALS)


def crowd(peds: bytes, actors: Sequence[str]) -> List[Union[int, str]]:
    """Everybody the player can look like: the numbers of ordinary people and the names of those with a file of their own. The
    story's people and the films' actors come up as often as all the others."""
    street, named = list(_dressed(peds)), [*SPECIALS, *actors]
    return [*street, *(named * (len(street) // len(named)))]


def mission_peds(script: scm.Script, rng: Random, actors: Sequence[str] = ()) -> None:
    """Other people in the missions: ordinary models and the story's characters outside the films. The film actors who got a body for
    the missions take part as well."""
    counted = {o.args[1].value for m in script.missions for o in m
               if o.name in ("GET_NUM_OF_MODELS_KILLED_BY_PLAYER", "IS_CHAR_MODEL") and _is_whole(o.args[1])}
    pool = [m for m in PEDS if m not in counted]
    for number, mission in enumerate(script.missions):
        if not FIRST_STORY <= number <= LAST_STORY:
            continue
        used: Set[int] = set()
        keep: Set[int] = set(counted)
        for o in mission:
            if o.name in _PED_OPS:
                job, model = (o.args[i] for i in _PED_OPS[o.name])
                if _is_whole(model):
                    (keep if not _is_whole(job) or job.value in _SPECIAL_JOBS else used).add(model.value)
            elif o.name.startswith("SET_") and o.name.endswith("_TO_CONSTANT") and _is_whole(o.args[1]):
                keep.add(o.args[1].value)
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
        for o in mission:
            if o.name == "LOAD_SPECIAL_CHARACTER" and str(o.args[1].value).upper() in SPECIALS:
                name = str(o.args[1].value).upper()
                if name not in others:
                    others[name] = rng.choice([n for n in (*SPECIALS, *actors) if n not in others.values()])
                _set(o, 1, others[name])


# ---------------------------------------------------------------- weapons
def mission_weapons(script: scm.Script, rng: Random, anything: bool) -> None:
    """Other weapons for the people in the missions. In one mission a kind of weapon always becomes the same other kind, and
    what the player gets for a task stays."""
    pool = GUNS * 2 + HEAVY + ((HAND * 2 + BLASTS * 2) if anything else ())
    rare = HEAVY + BLASTS
    for number, mission in enumerate(script.missions):
        if not FIRST_STORY <= number <= LAST_STORY:
            continue
        ops = [o for o in mission if o.name in _WEAPON_OPS and o.args[0].value != CHAR and _is_whole(o.args[_WEAPON_OPS[o.name]])
               and o.args[_WEAPON_OPS[o.name]].value in WEAPON_MODEL]
        old = sorted({o.args[1].value for o in ops if o.name == "GIVE_WEAPON_TO_CHAR"})
        if not old:
            continue
        kinds: List[int] = []
        while len(kinds) < min(4, len(old)):
            weapon = rng.choice(pool)
            if weapon not in kinds and not (weapon in rare and set(kinds) & set(rare)):
                kinds.append(weapon)
        swap = {w: kinds[i] if i < len(kinds) else rng.choice(kinds) for i, w in enumerate(old)}
        for o in ops:
            new = swap.get(o.args[1].value)
            if new is None:
                continue
            _set(o, 1, new)
            if o.name == "GIVE_WEAPON_TO_CHAR" and _is_whole(o.args[2]) and o.args[2].value < 100:
                _set(o, 2, max(o.args[2].value, 30))
        models = sorted({m for k in kinds for m in (WEAPON_MODEL[k], _SECOND_MODEL.get(k, 0)) if m})
        for o in mission:       # a model that is still needed is not thrown away before the end
            if o.name == "MARK_MODEL_AS_NO_LONGER_NEEDED" and _is_whole(o.args[0]) and o.args[0].value in models:
                _set(o, 0, 0)
        _keep_loaded(mission, models)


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


def gang_weapons(script: scm.Script, rng: Random, anything: bool) -> List[scm.Op]:
    """Other weapons for all gangs. Returns the instructions that hand them out when a new game starts."""
    pool = GUNS + ((HAND + (18,)) if anything else ())
    given = {gang: [rng.choice(pool) for _ in range(3)] for gang in range(10)}
    for part in _parts(script):
        for o in part:
            if o.name == "SET_GANG_WEAPONS" and all(_is_whole(a) for a in o.args):
                for i, weapon in enumerate(given[o.args[0].value], 1):
                    _set(o, i, weapon)
    return [scm.op("SET_GANG_WEAPONS", gang, *weapons) for gang, weapons in given.items()]


# ---------------------------------------------------------------- pickups
PARACHUTE, SPRAY_CAN, CAMERA = 371, 365, 367


def _street(script: scm.Script) -> List[scm.Op]:
    known = {row[0] for row in catalogue.STREET_PICKUPS}
    found = [o for o in script.missions[0] if o.name in ("CREATE_PICKUP", "CREATE_PICKUP_WITH_AMMO") and _global(o, len(o.args) - 1) in known]
    if len(found) != len(known):
        raise ValueError(f"found {len(found)} street pickups")
    return found


def _stays(o: scm.Op) -> bool:
    """Parachutes stay on their towers. So do the things the gang tags and the snapshots need, where everybody can find them: the
    spray cans, and the camera in Ganton."""
    model, (x, y) = o.args[0].value, (a.value for a in o.args[-4:-2])
    return model in (PARACHUTE, SPRAY_CAN) or model == CAMERA and abs(x - 2500) < 100 and abs(y + 1680) < 100


def street_pickups(script: scm.Script, rng: Random) -> None:
    """What lies on the streets is dealt anew. The places stay, so the checks stay where they are."""
    places = [o for o in _street(script) if not _stays(o)]
    contents = [(o.args[0], o.args[1], o.args[2] if o.name == "CREATE_PICKUP_WITH_AMMO" else None) for o in places]
    rng.shuffle(contents)
    for o, (model, kind, ammo) in zip(places, contents):
        where, handle = o.args[-4:-1], o.args[-1]
        name = "CREATE_PICKUP" if ammo is None else "CREATE_PICKUP_WITH_AMMO"
        o.code, o.args = scm.CODE[name], [model, kind, *([ammo] if ammo else []), *where, handle]


def horseshoes_anywhere(script: scm.Script, rng: Random) -> None:
    """The horseshoes and the pickups on the streets share all their places."""
    shoes = [o for o in script.missions[0] if o.name == "CREATE_HORSESHOE_PICKUP"]
    if len(shoes) != len(catalogue.HORSESHOES):
        raise ValueError("the horseshoes are not what they should be")
    street = [o for o in _street(script) if not _stays(o)]
    places = [list(o.args[0:3]) for o in shoes] + [list(o.args[-4:-1]) for o in street]
    rng.shuffle(places)
    for o, where in zip(shoes, places):
        o.args[0:3] = where
    for o, where in zip(street, places[len(shoes):]):
        o.args[-4:-1] = where


# ---------------------------------------------------------------- voices and texts
class NewText(NamedTuple):
    """A subtitle that has to be copied into the text table of another mission."""
    key: str
    table: str
    old_key: str
    old_table: str


_LABELS = ("SET_VAR_TEXT_LABEL", "SET_LVAR_TEXT_LABEL")
_SOUNDS = ("SET_VAR_INT_TO_CONSTANT", "SET_LVAR_INT_TO_CONSTANT")


def _spoken_lines(mission: List[scm.Op]) -> List[Tuple[scm.Op, scm.Op]]:
    """Every spoken line of a mission: a list of subtitles followed by the list of their recordings."""
    runs: List[Tuple[int, int, int]] = []
    i = 0
    while i < len(mission):
        kind = 1 if mission[i].name in _LABELS else 2 if mission[i].name in _SOUNDS and mission[i].args[1].value >= 2000 else 0
        k = i + 1
        while kind and k < len(mission) and not mission[k].labels and mission[k].name in (_LABELS if kind == 1 else _SOUNDS):
            k += 1
        if kind:
            runs.append((kind, i, k))
        i = k
    pairs = []
    for (a, a0, a1), (b, b0, b1) in zip(runs, runs[1:]):
        if (a, b) == (1, 2) and a1 == b0 and a1 - a0 == b1 - b0:
            pairs += list(zip(mission[a0:a1], mission[b0:b1]))
    return pairs


def voice_lines(script: scm.Script, rng: Random) -> List[NewText]:
    """The lines spoken in the missions trade places, each with its own subtitle. Every mission has a text table of its own;
    returns the subtitles that have to be copied."""
    lines = []
    for number, mission in enumerate(script.missions):
        if not FIRST_STORY <= number <= LAST_STORY:
            continue
        table = next((o.args[0].value for o in mission if o.name == "LOAD_MISSION_TEXT"), "")
        if table:
            lines += [(label, sound, table) for label, sound in _spoken_lines(mission)
                      if isinstance(label.args[1].value, str) and _is_whole(sound.args[1])]
    if len(lines) < 2500:
        raise ValueError(f"only {len(lines)} spoken lines were found")
    dealt = [(label.args[1].value, sound.args[1], table) for label, sound, table in lines]
    rng.shuffle(dealt)
    texts: Dict[Tuple[str, str, str], NewText] = {}
    for (label, sound, table), (key, recording, whose) in zip(lines, dealt):
        if table.upper() != whose.upper():
            made = texts.setdefault((table, key, whose), NewText(f"AV{len(texts)}", table, key, whose))
            key = made.key
        _set(label, 1, key)
        sound.args[1] = recording
    return list(texts.values())


# ---------------------------------------------------------------- radar
def radar_icons(script: scm.Script, rng: Random) -> None:
    """Every picture on the radar becomes another one, the same everywhere: contacts, shops, garages and houses."""
    shown = [(o, i) for part in _parts(script) for o in part if "SPRITE_BLIP_FOR" in o.name
             for i in [len(o.args) - 2] if _is_whole(o.args[i])]
    shown += [(o, 1) for o in script.main if o.name in ("SET_VAR_INT_TO_CONSTANT", "SET_VAR_INT") and _is_whole(o.args[1])
              and _global(o) in _icon_variables(script)]
    icons = sorted({o.args[i].value for o, i in shown})
    others = dict(zip(icons, rng.sample(icons, len(icons))))
    for o, i in shown:
        _set(o, i, others[o.args[i].value])


def _icon_variables(script: scm.Script) -> Set[int]:
    if not hasattr(script, "icon_variables"):
        script.icon_variables = {_global(o, len(o.args) - 2) for part in _parts(script) for o in part if "SPRITE_BLIP_FOR" in o.name} - {-1}
    return script.icon_variables


def large_texts(script: scm.Script) -> Set[str]:
    """The names of the texts that are shown in large letters, "mission passed" among them."""
    return {o.args[0].value for part in [script.main] + script.missions for o in part
            if o.name.startswith("PRINT_") and "BIG" in o.name and isinstance(o.args[0].value, str)}
