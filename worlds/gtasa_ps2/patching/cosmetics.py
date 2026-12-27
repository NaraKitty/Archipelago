"""The randomizers that work in the game's data files: traffic, people on the streets, car colours, sky and light, weather.

Only lists of names and colours change. Handling and weapon statistics are left alone.
"""
import colorsys
import re
from random import Random
from typing import Collection, Dict, List, Sequence, Tuple

# ---------------------------------------------------------------- traffic
# Models by their names in VEHICLES.IDE. Vehicles of the emergency services, trains, aircraft, tanks and radio-controlled models are
# left out. Taxis stay where they are, because a job needs them.
_CARS = ("landstal bravura buffalo linerun peren sentinel stretch manana infernus voodoo cheetah moonbeam esperant washing bobcat premier "
         "banshee previon stallion rumpo romero admiral turismo flatbed yankee caddy solair glendale oceanic patriot hermes sabre zr350 walton "
         "regina comet burrito camper baggage dozer rancher virgo greenwoo hotring sandking blistac boxville benson mesa hotrina hotrinb "
         "bloodra rnchlure supergt elegant journey petro rdtrain nebula majestic buccanee fortune cadrona willard feltzer remingtn slamvan "
         "blade vincent bullet clover sadler hustler intruder primo tampa sunrise merit utility yosemite windsor uranus jester sultan "
         "stratum elegy flash tahoma savanna bandito broadway tornado stafford newsvan emperor euros hotdog club picador alpha phoenix glenshit "
         "sadlshit huntley tug kart mower sweeper mule bfinject bus coach trash cement packer towtruck hotknife topfun pony securica "
         "dft30 monster tractor mrwhoop forklift").split()
_BIKES = "pizzaboy pcj600 faggio freeway sanchez fcr900 nrg500 bf400 wayfarer bmx mtbike bike quad".split()
_GROUPS_OF_PEDS = 57                    # lines of PEDGRP.DAT with names


def traffic(cargrp: bytes, vehicles: bytes, rng: Random) -> bytes:
    """Other cars for every kind of driver. Boats, aircraft and the lists of the cheats stay."""
    rows = (re.split(r"[,\s]+", line.strip()) for line in vehicles.decode("latin-1").split("\n"))
    known = {f[1].lower(): f[3] for f in rows if len(f) > 8 and f[0].isdigit()}
    cars = [c for c in _CARS if known.get(c) in ("car", "mtruck")]
    bikes = [b for b in _BIKES if known.get(b) in ("bike", "bmx", "quad")]
    if len(cars) != len(_CARS) or len(bikes) != len(_BIKES):
        raise ValueError(f"the list of vehicles is not what it should be ({len(cars)}, {len(bikes)})")
    lines, changed = cargrp.decode("latin-1").replace("\r", "").split("\n"), 0
    for i, line in enumerate(lines):
        names, sign, note = line.partition("#")
        names = [n for n in re.split(r"[,\s]+", names.lower()) if n]
        if not names or "Cheat" in note or any(known.get(n) not in ("car", "mtruck", "bike", "bmx", "quad") for n in names):
            continue
        made: List[str] = []
        for name in names:      # a driver on a motorcycle needs one: each name stays of its kind
            if name in ("taxi", "cabbie"):
                made.append(name)
                continue
            pool = cars if known[name] in ("car", "mtruck") else bikes
            left = [n for n in pool if n not in made] or pool
            made.append(rng.choice(left))
        lines[i] = ", ".join(made) + "\t" + sign + note
        changed += 1
    if changed < 20:
        raise ValueError(f"only {changed} lists of cars were found")
    return "\r\n".join(lines).encode("latin-1")


def street_people(pedgrp: bytes, rng: Random) -> bytes:
    """Other people in every part of the state. The gangs keep their members: the player's own have to be known."""
    lines = pedgrp.decode("latin-1").replace("\r", "").split("\n")
    groups: List[Tuple[int, List[str], str]] = []
    for i, line in enumerate(lines):
        names, sign, note = line.partition("#")
        found = re.findall(r"\w+", names)
        if found:
            groups.append((i, [n.upper() for n in found], sign + note))
    people = [g for g in groups if "POPCYCLE_GROUP" in g[2] and "AIRCREW" not in g[2]]
    if len(groups) != _GROUPS_OF_PEDS or len(people) < 30:
        raise ValueError(f"the list of people is not what it should be ({len(groups)}, {len(people)})")
    everybody = sorted({n for _, names, _ in people for n in names})
    for i, names, note in people:
        lines[i] = ", ".join(rng.sample(everybody, len(names)) if len(names) <= len(everybody) else names) + "\t" + note
    return "\r\n".join(lines).encode("latin-1")


def ped_voices(peds: bytes, rng: Random) -> bytes:
    """People speak with other people's voices. The game sorts its voices into ordinary people, gangs, girlfriends, shop keepers and
    the emergency services: everybody stays with their own kind, because each kind has other things to say."""
    lines = peds.decode("latin-1").replace("\r", "").split("\n")
    kinds: Dict[str, List[Tuple[int, List[str]]]] = {}
    for i, line in enumerate(lines):
        fields = [f.strip() for f in line.split("#")[0].split(",")]
        if len(fields) == 14 and fields[0].isdigit() and fields[11] != "PED_TYPE_PLAYER":
            kinds.setdefault(fields[11], []).append((i, fields))
    if sum(map(len, kinds.values())) < 250 or len(kinds.get("PED_TYPE_GEN", ())) < 150:
        raise ValueError(f"the list of people is not what it should be ({ {k: len(v) for k, v in kinds.items()} })")
    for rows in kinds.values():
        voices = [fields[12:14] for _, fields in rows]
        rng.shuffle(voices)
        for (i, fields), voice in zip(rows, voices):
            lines[i] = ", ".join(fields[:12] + voice)
    return "\r\n".join(lines).encode("latin-1")


# ---------------------------------------------------------------- colours of cars
def _vivid(rng: Random) -> Tuple[int, int, int]:
    r, g, b = colorsys.hsv_to_rgb(rng.random(), rng.uniform(0.35, 1.0), rng.uniform(0.35, 1.0))
    return int(r * 255), int(g * 255), int(b * 255)


def car_colours(carcols: bytes, rng: Random) -> bytes:
    """New paints, and other paints for every car. Number 0 (black) and 1 (white) stay."""
    lines = carcols.decode("latin-1").replace("\r", "").split("\n")
    made, section, count, cars = [], "", 0, 0
    for line in lines:
        bare = line.split("#")[0].strip()
        if bare in ("col", "car", "car4"):
            section = bare
        elif bare == "end":
            section = ""
        elif bare and section == "col":
            if count > 1:       # the game looks for the note behind the colour and never stops if there is none
                line = "%d,%d,%d" % _vivid(rng) + "\t#" + (line.partition("#")[2] or " paint")
            count += 1
        elif bare and section:
            fields = [f for f in re.split(r"[,\s]+", bare) if f]
            each = 4 if section == "car4" else 2
            sets = min(8, max(4, (len(fields) - 1) // each))
            line = fields[0] + ", " + ", ".join(",".join(str(rng.randrange(count)) for _ in range(each)) for _ in range(sets))
            cars += 1
        made.append(line)
    if not 120 <= count <= 128 or cars < 150:
        raise ValueError(f"the list of car colours is not what it should be ({count}, {cars})")
    return "\r\n".join(made).encode("latin-1")


# ---------------------------------------------------------------- light and sky
# where the colours stand in a line of TIMECYC.DAT (each is three numbers; the water has a fourth for how clear it is)
WEATHERS, HOURS, NUMBERS = 23, 8, 52
AMBIENT = (0, 3, 6)
SKY = AMBIENT + (9, 12, 15, 18, 30, 33, 36)
TRAILS = {41: 0.35, 45: 0.7}    # the two colours that are laid over the picture, and how much of them is colour: the picture
                                # is multiplied with their sum, so with colour alone everything else would be black


def weather_colours(timecyc: bytes, rng: Random, colours: Collection[int], changes: int = 4) -> bytes:
    """Other colours for light, sky, sun, clouds and water, or for the trails, for every weather. They keep their brightness,
    so a night stays a night. changes: how many colours a day has, which pass into each other."""
    lines = timecyc.decode("latin-1").replace("\r", "").split("\n")
    rows = [i for i, x in enumerate(lines) if x.strip() and not x.strip().startswith("//")]
    if len(rows) != WEATHERS * HOURS or any(len(lines[i].split("//")[0].split()) != NUMBERS for i in rows):
        raise ValueError(f"TIMECYC.DAT is not what it should be ({len(rows)} lines)")
    for weather in range(WEATHERS):
        keys = {}
        for group in colours:
            hours = sorted(rng.sample(range(HOURS), changes))
            keys[group] = [(h, rng.random(), rng.uniform(0.35, 0.9)) for h in hours]
        for hour in range(HOURS):
            i = rows[weather * HOURS + hour]
            fields = lines[i].split("//")[0].split()
            for group in colours:
                values = [int(float(v)) for v in fields[group:group + 3]]
                if group in TRAILS:
                    hue, _ = _between(keys[group], hour)
                    fields[group:group + 3] = [str(v) for v in _tint(values, hue, TRAILS[group])]
                    continue
                light = max(values) / 255
                strength = 0.35 if group in AMBIENT else 1.0        # the light that falls on everything only gets a tint
                hue, full = _between(keys[group], hour)
                r, g, b = colorsys.hsv_to_rgb(hue, full * strength, light)
                fields[group:group + 3] = [str(int(v * 255)) for v in (r, g, b)]
            lines[i] = " ".join(fields)
    return "\r\n".join(lines[i] for i in rows).encode("latin-1") + b"\r\n"


def _tint(values: Sequence[int], hue: float, strength: float) -> List[int]:
    """As much light as before, part of it in another colour."""
    light, colour = sum(values) / 3, colorsys.hsv_to_rgb(hue, 1.0, 1.0)
    return [min(255, int(light * (1 - strength + strength * 3 * c / sum(colour)))) for c in colour]


def _between(keys, hour: int) -> Tuple[float, float]:
    """The hue and strength at an hour, between the two key hours around it (the day is a circle)."""
    after = next((k for k in keys if k[0] >= hour), (keys[0][0] + HOURS,) + keys[0][1:])
    before = next((k for k in reversed(keys) if k[0] < hour), (keys[-1][0] - HOURS,) + keys[-1][1:])
    part = (hour - before[0]) / (after[0] - before[0])
    turn = (after[1] - before[1] + 0.5) % 1.0 - 0.5
    return (before[1] + turn * part) % 1.0, before[2] + (after[2] - before[2]) * part


# ---------------------------------------------------------------- weather
# The program has a list of 64 weathers for each part of the country: countryside, Los Santos, San Fierro, Las Venturas, desert
WEATHER_LISTS, WEATHER_REGIONS, WEATHER_HOURS = 0x5FEED0, 5, 64
WEATHER_NAMES = 20      # every weather of the game except the one under water


def weather_lists(rng: Random) -> bytes:
    """Any weather anywhere, for one to four hours each."""
    lists = bytearray()
    for _ in range(WEATHER_REGIONS):
        hours: List[int] = []
        while len(hours) < WEATHER_HOURS:
            waiting = rng.sample(range(WEATHER_NAMES), WEATHER_NAMES)   # each one before any comes back
            for weather in waiting:
                hours += [weather] * rng.randint(1, 4)
        lists += bytes(hours[:WEATHER_HOURS])
    return bytes(lists)


RIOT_HOURS = {"never": 0, "sometimes": 4, "often": 12}     # of the 64 hours after which the weather list starts again


def riot_places(rng: Random, how_often: str) -> List[int]:
    """The places of the weather list where the weather is a riot. There is always calm weather in between."""
    places: List[int] = []
    while len(places) < RIOT_HOURS[how_often]:
        place = rng.randrange(2, 63)    # not in the first minutes of the game
        if all(abs(place - other) > 2 for other in places):
            places.append(place)
    return sorted(places)
