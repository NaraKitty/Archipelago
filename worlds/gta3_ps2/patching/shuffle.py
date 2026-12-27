"""The randomizers that work in the mission scripts: who and what is in the missions, weapons, voices, pickups.

Every function takes its own random numbers, so switching one of them on or off changes nothing about the others.
Statistics of weapons and vehicles are never touched.
"""
from random import Random
from typing import Dict, Iterable, List, Sequence, Set, Tuple

try:
    from . import scm
    from .. import catalogue, story
except ImportError:
    import catalogue
    import scm
    import story

WHOLE = (scm.INT8, scm.INT16, scm.INT32)

# ---------------------------------------------------------------- vehicles
CARS_4 = (90, 94, 95, 96, 99, 102, 107, 110, 111, 116, 128, 134, 138, 148)                      # four doors
CARS_2 = (91, 92, 100, 101, 105, 109, 112, 114, 115, 119, 129, 135, 136, 137)
VANS_4 = (103, 106, 108, 117, 118, 130, 139, 144)
VANS_2 = (98, 104, 113, 132, 133, 146)
BIG = (93, 97, 121, 127, 145)
BOATS = (120, 142, 143, 150)
_MISSION_CARS = {**{m: CARS_4 for m in CARS_4}, **{m: CARS_2 + CARS_4 for m in CARS_2},
                 **{m: VANS_4 for m in VANS_4}, **{m: VANS_2 + VANS_4 for m in VANS_2}}
_CAR_OPS = {"CREATE_CAR": 0, "REQUEST_MODEL": 0, "HAS_MODEL_LOADED": 0, "MARK_MODEL_AS_NO_LONGER_NEEDED": 0, "SUPPRESS_CAR_MODEL": 0,
            "DONT_SUPPRESS_CAR_MODEL": 0}
_KEEP_CARS = {21: set(range(90, 151))}     # Drive Misty For Me's garage asks for nearly every model

# ---------------------------------------------------------------- people
PEDS = tuple(range(1, 26)) + tuple(range(30, 87))
_SPECIAL_JOBS = (6, 16, 17)     # police, ambulance and fire crews: for them the "model" is a rank
_PED_OPS = {"CREATE_CHAR": (0, 1), "CREATE_CHAR_INSIDE_CAR": (1, 2), "CREATE_CHAR_AS_PASSENGER": (1, 2)}
HEADS = {"ASUKA": "ASUKAH", "CAT": "CATH", "COL1": "COL1H", "CURLY": "CURLYH", "EIGHT2": "EIGHTH", "FRANKIE": "FRANKH",
         "JOEY": "JOEYH", "KEEPER": "KEEPERH", "KENJI": "KENJIH", "LOVE": "LOVEH", "LOVE2": "LOVEH", "LUIGI": "LUIGIH",
         "MARIA": "MARIAH", "MICKY": "MICKYH", "MIGUEL": "MIGUELH", "MISTY": "MISTYH", "RAY": "RAYH", "TONY": "TONYH",
         "PLAYER": "PLAYERH", "JOEY2": "JOEYH", "EIGHT": "EIGHTH"}
HEADLESS = ("BOMBER", "BUTLER", "CHUNKY", "COL2", "COLROB", "DEALER", "DONKY", "LIPS", "OJG", "OJG2", "OJG_P", "ROBBER", "S_GUARD",
            "SAM", "TANNER")
SPECIALS = tuple(sorted(set(HEADS) - {"PLAYER"})) + HEADLESS
PLAYER_MODELS = tuple(sorted(set(HEADS) - {"PLAYER"}))      # those with a head for the films

# ---------------------------------------------------------------- weapons
GUNS = (2, 3, 4, 5, 6, 7)
ANYTHING = (1,) + GUNS + (8, 9, 10, 11)
WEAPON_MODEL = {1: 172, 2: 173, 3: 178, 4: 176, 5: 171, 6: 180, 7: 177, 8: 175, 9: 181, 10: 174, 11: 170}

_EVERYDAY = {"WRECKED", "UPSIDE", "IN_VEH", "OUT_VEH", "IN_VEH2", "HELP1", "HEY", "HEY2", "HEY3", "HEY4", "HEY5", "HEY6", "HEY7", "HEY8"}


def _is_whole(a) -> bool:
    return a.kind in WHOLE and isinstance(a.value, int)


def _set(o: scm.Op, index: int, value) -> None:
    o.args[index] = scm.number(value) if isinstance(value, int) else scm.text(value)


def _loaded(mission: Sequence[scm.Op]) -> Set[int]:
    """The models a mission loads by their number. One that is always there (a police car, the most ordinary man) comes without
    being asked for, and in its place nothing else can stand: the game stops when a model is not there."""
    return {o.args[0].value for o in mission if o.name == "REQUEST_MODEL" and _is_whole(o.args[0])}


# ---------------------------------------------------------------- vehicles in missions
def mission_cars(script: scm.Script, rng: Random) -> Dict[int, Dict[int, int]]:
    """Other cars in the missions. A car keeps its kind (car or van) and has at least as many doors as before."""
    made: Dict[int, Dict[int, int]] = {}
    for number, mission in enumerate(script.missions):
        keep = set(_KEEP_CARS.get(number, ())) | {149}
        for o in mission:       # models the mission asks for by name
            if o.name in ("IS_PLAYER_IN_MODEL", "IS_CAR_MODEL", "IS_CHAR_IN_MODEL"):
                keep.add(o.args[-1].value)
        used = {o.args[0].value for o in mission if o.name == "CREATE_CAR" and _is_whole(o.args[0])}
        swap = {m: rng.choice(_MISSION_CARS[m]) for m in sorted(used & _loaded(mission)) if m in _MISSION_CARS and m not in keep}
        for o in mission:
            index = _CAR_OPS.get(o.name)
            if index is not None and _is_whole(o.args[index]) and o.args[index].value in swap:
                _set(o, index, swap[o.args[index].value])
        made[number] = swap
    return made


RC_MISSIONS = (3, 4, 5, 6)     # "Toyminator" keeps its RC Bandits: they have to fit under the trucks
RC_BANDIT = 131


def rc_cars(script: scm.Script, rng: Random) -> int:
    """Another car for the four RC missions; returns its model. It is none that the missions want you to destroy."""
    missions = [script.missions[n] for n in RC_MISSIONS]
    targets = {o.args[0].value for m in missions for o in m if o.name == "GET_NUM_OF_MODELS_KILLED_BY_PLAYER"}
    if not targets or not all(any(o.name == "GIVE_REMOTE_CONTROLLED_CAR_TO_PLAYER" for o in m) for m in missions):
        raise ValueError("the RC missions are not what they should be")
    model = rng.choice([m for m in CARS_2 + CARS_4 if m not in targets])
    for o in (o for m in missions for o in m):
        if o.name in ("REQUEST_MODEL", "HAS_MODEL_LOADED", "MARK_MODEL_AS_NO_LONGER_NEEDED") and o.args[0].value == RC_BANDIT:
            _set(o, 0, model)
    return model


def parked_cars(script: scm.Script, rng: Random) -> None:
    """Other parked cars. What starts something stays: emergency vehicles, the RC vans, and the Patriots, Landstalkers
    and Stallions of the off-road missions. So do boats and the airfield's Dodos."""
    keep = {149, 126, 116, 97, 106, 117, 122, 123, 107, 96, 90, 129} | set(BOATS)
    places = [o for o in script.main if o.name == "CREATE_CAR_GENERATOR" and _is_whole(o.args[4]) and o.args[4].value not in keep]
    pool = CARS_2 + CARS_4 + VANS_2 + VANS_4
    models = [rng.choice(pool) if rng.random() < 0.5 else o.args[4].value for o in places]
    rng.shuffle(models)
    for o, model in zip(places, models):
        _set(o, 4, model)


# ---------------------------------------------------------------- people in missions
def mission_peds(script: scm.Script, rng: Random) -> None:
    """Other people in the missions: ordinary models and the special ones that are not part of a film."""
    for mission in script.missions:
        used: Set[int] = set()
        keep: Set[int] = {o.args[0].value for o in mission if o.name == "CREATE_CUTSCENE_OBJECT"}    # actors
        for o in mission:
            if o.name in _PED_OPS:
                job, model = (o.args[i] for i in _PED_OPS[o.name])
                if not _is_whole(model):
                    continue
                (keep if not _is_whole(job) or job.value in _SPECIAL_JOBS else used).add(model.value)
        swap = {m: rng.choice(PEDS) for m in sorted((used - keep) & _loaded(mission)) if m in PEDS}
        for o in mission:
            if o.name in _PED_OPS:
                index = _PED_OPS[o.name][1]
            elif o.name in ("REQUEST_MODEL", "HAS_MODEL_LOADED", "MARK_MODEL_AS_NO_LONGER_NEEDED"):
                index = 0
            else:
                continue
            if _is_whole(o.args[index]) and o.args[index].value in swap:
                _set(o, index, swap[o.args[index].value])
        for load, uses in _special_loads(mission):
            if "CREATE_CUTSCENE_OBJECT" not in uses and uses:
                _set(load, 1, rng.choice(SPECIALS))


def _special_loads(mission: Sequence[scm.Op]) -> List[Tuple[scm.Op, Set[str]]]:
    """Every loading of a special character with what is made of it before its place is used again."""
    found, now = [], {}
    for o in mission:
        if o.name == "LOAD_SPECIAL_CHARACTER":
            now[25 + o.args[0].value] = entry = (o, set())
            found.append(entry)
        elif o.name in _PED_OPS or o.name == "CREATE_CUTSCENE_OBJECT":
            model = o.args[0 if o.name == "CREATE_CUTSCENE_OBJECT" else _PED_OPS[o.name][1]]
            if _is_whole(model) and model.value in now:
                now[model.value][1].add(o.name)
    return found


def street_names(models: bytes) -> List[str]:
    """The files of the ordinary people, as far as the add-on has room for the name."""
    names = {}
    for line in models.decode("latin-1").splitlines():
        fields = [f.strip() for f in line.split(",")]
        if len(fields) == 7 and fields[0].isdigit() and fields[1].lower() == fields[2].lower() and len(fields[1]) < 8:
            names[int(fields[0])] = fields[1].upper()
    return [names[m] for m in PEDS if m in names]


def film_people(rng: Random, street: Sequence[str] = ()) -> Dict[str, str]:
    """Other people play the story's characters, in the films and in the missions: name -> whose file is loaded instead. Half of
    them are other characters, and half are people from the street.
    The names stay, because the films look for their actors by name. Every character's body gets its own head."""
    groups: Dict[str, List[str]] = {}
    for body in sorted(set(HEADS) - {"PLAYER"}):
        groups.setdefault(HEADS[body], []).append(body)
    heads = sorted(groups)
    other = heads[:]
    rng.shuffle(other)
    swap: Dict[str, str] = {}
    for old, new in zip(heads, other):
        swap[old] = new
        for i, body in enumerate(groups[old]):
            swap[body] = groups[new][i % len(groups[new])]
    guests = rng.sample(sorted(street), len(street))
    for old in heads:
        if len(guests) > 1 and rng.random() < 0.5:
            guest = guests.pop()
            swap.update((body, guest) for body in groups[old])
    extras = list(HEADLESS)
    rng.shuffle(extras)
    swap.update(zip(HEADLESS, extras))
    swap.update((name, guests.pop()) for name in HEADLESS if len(guests) > 1 and rng.random() < 0.5)
    return {a: b for a, b in swap.items() if a != b}


def player_looks(rng: Random, every_mission: bool) -> List[Tuple[str, str]]:
    """Body and head of the player for each marker (0 to 79)."""
    one = rng.choice(PLAYER_MODELS)
    names = [rng.choice(PLAYER_MODELS) if every_mission else one for _ in range(80)]
    return [(name, HEADS[name]) for name in names]


# ---------------------------------------------------------------- weapons
def mission_weapons(script: scm.Script, rng: Random, anything: bool) -> None:
    """Other weapons for the people in the missions. All weapon models are kept loaded then (see frame())."""
    pool, light = (ANYTHING, (1, 2, 3)) if anything else (GUNS, (2, 3))
    for mission in script.missions:
        # The last mission takes the player's weapons away in front of its first guards: those get nothing worse than
        # they had.
        unarmed = next((i for i, o in enumerate(mission) if o.name == "REMOVE_ALL_PLAYER_WEAPONS"), 0)
        for i, o in enumerate(mission):
            if o.name == "GIVE_WEAPON_TO_CHAR" and _is_whole(o.args[1]) and o.args[1].value in ANYTHING:
                weapon = rng.choice(light if i < unarmed else pool)
                _set(o, 1, weapon)
                if _is_whole(o.args[2]) and o.args[2].value < 100:
                    _set(o, 2, max(o.args[2].value, 30))


def gang_weapons(script: scm.Script, rng: Random, anything: bool) -> None:
    pool = ANYTHING if anything else (1,) + GUNS
    given: Dict[int, Tuple[int, int]] = {}
    for part in [script.main] + script.missions:
        for o in part:
            if o.name == "SET_GANG_WEAPONS" and all(_is_whole(a) for a in o.args):
                first, second = given.setdefault(o.args[0].value, (rng.choice(pool), rng.choice(pool)))
                _set(o, 1, first)
                _set(o, 2, second)


def rampage_weapons(script: scm.Script, rng: Random) -> None:
    """Another weapon for each rampage; those against vehicles keep to weapons that can destroy one."""
    for o in script.main:
        if o.name == "START_KILL_FRENZY" and _is_whole(o.args[1]):
            _set(o, 1, rng.choice((4, 6, 8, 11) if o.args[4].value == -2 else (3, 4, 5, 6, 7, 8, 9, 10, 11)))


# ---------------------------------------------------------------- pickups
def _street(script: scm.Script) -> List[scm.Op]:
    known = {row[0] for row in catalogue.STREET_PICKUPS}
    found = [o for o in script.main if o.name in ("CREATE_PICKUP", "CREATE_PICKUP_WITH_AMMO")
             and o.args[-1].kind == scm.GLOBAL and o.args[-1].value // 4 in known]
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
    packages = [o for o in script.main if o.name == "CREATE_COLLECTABLE1"]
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
def voice_lines(script: scm.Script, rng: Random) -> None:
    """The lines spoken in the missions, each with its own subtitle."""
    spoken: List[Tuple[scm.Op, List[scm.Op]]] = []
    for mission in script.missions:
        load = None
        for i, o in enumerate(mission):
            if o.name == "LOAD_MISSION_AUDIO":
                load = o
                spoken.append((o, []))
            elif o.name == "PLAY_MISSION_AUDIO" and load is not None:
                for near in mission[i + 1:i + 4]:
                    if near.name == "PRINT_NOW" and near.args[0].value not in _EVERYDAY:
                        spoken[-1][1].append(near)
                        break
    # lines whose text is known, and lines without one, are dealt separately
    text_of: Dict[str, str] = {}
    for load, prints in spoken:
        if prints:
            text_of.setdefault(load.args[0].value, prints[0].args[0].value)
    for with_text in (True, False):
        lines = [(load, prints) for load, prints in spoken if (load.args[0].value in text_of) == with_text]
        names = [load.args[0].value for load, _ in lines]
        rng.shuffle(names)
        for (load, prints), name in zip(lines, names):
            old = text_of.get(load.args[0].value)
            _set(load, 0, name)
            for o in prints:
                if o.args[0].value == old:
                    _set(o, 0, text_of[name])


def pager(script: scm.Script, rng: Random) -> None:
    messages = [o for part in [script.main] + script.missions for o in part if o.name == "ADD_PAGER_MESSAGE"]
    texts = [o.args[0].value for o in messages]
    rng.shuffle(texts)
    for o, text in zip(messages, texts):
        _set(o, 0, text)


# ---------------------------------------------------------------- radar
def radar_icons(script: scm.Script, rng: Random) -> None:
    """Every picture on the radar becomes another one, the same everywhere: contacts, shops, garages and hideouts."""
    shown = [o for part in [script.main] + script.missions for o in part if o.name.startswith("ADD_SPRITE_BLIP_FOR")]
    icons = sorted({o.args[-2].value for o in shown})
    others = dict(zip(icons, rng.sample(icons, len(icons))))
    for o in shown:
        _set(o, -2, others[o.args[-2].value])


def ped_voices(rng: Random) -> List[int]:
    """For the add-on: whose voice each ped model uses."""
    speaking = [m for m in range(1, 83) if m not in (26, 27, 28, 29)]
    other = speaking[:]
    rng.shuffle(other)
    table = list(range(128))
    for a, b in zip(speaking, other):
        table[a] = b
    return table


def all_models_used(missions: Iterable[Sequence[scm.Op]]) -> Set[int]:
    return {o.args[0].value for m in missions for o in m if o.name == "REQUEST_MODEL" and _is_whole(o.args[0])}


assert set(story.SLOT) == set(range(15, 80))


def large_texts(script: scm.Script) -> Set[str]:
    """The names of the texts that are shown in large letters, "mission passed" among them."""
    return {o.args[0].value for part in [script.main] + script.missions for o in part
            if o.name.startswith("PRINT_") and "BIG" in o.name and isinstance(o.args[0].value, str)}
