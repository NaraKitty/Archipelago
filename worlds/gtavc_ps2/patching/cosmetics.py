"""The randomizers that work in the game's data files: traffic, people on the streets, car colours, sky and light, weather.

Only lists of names, classes and colours change. Handling and weapon statistics are left alone.
"""
import colorsys
import re
import struct
from random import Random
from typing import List, Sequence, Tuple

TRAFFIC_CLASSES = ("normal", "poorfamily", "richfamily", "executive", "worker", "big", "taxi")
BIKE_CLASSES = ("moped", "motorbike")
# What cannot drive in traffic: aeroplanes, helicopters and RC models; what starts a job or a mission by being entered (ice cream,
# pizza, the RC van, the ambulance and the like); and everything whose driver the game only loads when he is needed.
_NOT_IN_TRAFFIC = {155, 162, 163, 171, 177, 180, 181, 194, 195, 199, 217, 218, 227, 231} | {137, 146, 147, 153, 156, 157, 178, 189, 220}
WEATHER_TABLES = (0x43B0F0, 0x43B170)   # without and with hurricanes: 64 numbers of two bytes each
_CARS, _BIKES = 67, 5


def traffic(default_ide: bytes, rng: Random) -> bytes:
    """Every road vehicle goes into a random class of the traffic, those that never drove there included. Motorcycles
    stay in their own two classes, because the game wants riders for them."""
    lines = default_ide.decode("latin-1").split("\n")
    start = next(i for i, x in enumerate(lines) if x.strip() == "cars")
    cars, bikes = [], []
    for i in range(start + 1, len(lines)):
        if lines[i].strip() == "end":
            break
        fields = [f.strip() for f in lines[i].split(",")]
        if fields[0].isdigit() and fields[3] in ("car", "bike") and int(fields[0]) not in _NOT_IN_TRAFFIC:
            (cars if fields[3] == "car" else bikes).append((i, fields))
    if (len(cars), len(bikes)) != (_CARS, _BIKES):
        raise ValueError(f"the list of vehicles is not what it should be ({len(cars)}, {len(bikes)})")
    for rows, classes in ((cars, TRAFFIC_CLASSES), (bikes, BIKE_CLASSES)):
        order = list(range(len(rows)))
        rng.shuffle(order)
        for n, row in enumerate(order):
            i, fields = rows[row]
            rare = int(fields[0]) in (133, 161, 167, 173, 185)     # buses and lorries, but not everywhere
            fields[7:10] = [classes[n % len(classes)], "3" if rare else "10", "7"]
            lines[i] = ", ".join(fields) + ("\r" if lines[i].endswith("\r") else "")
    return "\n".join(lines).encode("latin-1")


def street_people(pedgrp: bytes, rng: Random) -> bytes:
    """Other people in every part of the city, by day and by night."""
    lines = pedgrp.decode("latin-1").replace("\r", "").split("\n")
    groups: List[Tuple[int, List[str]]] = []
    for i, line in enumerate(lines):
        names = re.findall(r"\w+", line.split("#")[0].split("//")[0])
        if names:
            if len(names) != 16:
                raise ValueError("a group of people does not have sixteen members")
            groups.append((i, [n.upper() for n in names]))
    if len(groups) != 67:
        raise ValueError(f"the list of people is not what it should be ({len(groups)})")
    everybody = sorted({n for _, names in groups for n in names})
    for i, _ in groups:
        lines[i] = ", ".join(rng.sample(everybody, 16))
    return "\r\n".join(lines).encode("latin-1")


def _vivid(rng: Random) -> Tuple[int, int, int]:
    r, g, b = colorsys.hsv_to_rgb(rng.random(), rng.uniform(0.35, 1.0), rng.uniform(0.35, 1.0))
    return int(r * 255), int(g * 255), int(b * 255)


def car_colours(carcols: bytes, rng: Random) -> bytes:
    """New paints, and other paints for every car. Number 0 (black) and 1 (white) stay."""
    lines = carcols.decode("latin-1").replace("\r", "").split("\n")
    made, section, count = [], "", 0
    for line in lines:
        bare = line.split("#")[0].strip()
        if bare in ("col", "car"):
            section = bare
        elif bare == "end":
            section = ""
        elif bare and section == "col":
            numbers = re.findall(r"\d+", bare)
            if count > 1:
                line = "%d,%d,%d" % _vivid(rng) + "\t" + " ".join(numbers[3:])
            count += 1
        elif bare and section == "car":
            fields = [f for f in re.split(r"[,\s]+", bare) if f]
            pairs = min(8, max(4, (len(fields) - 1) // 2))
            line = fields[0] + ", " + ", ".join(f"{rng.randrange(count)},{rng.randrange(count)}" for _ in range(pairs))
        made.append(line)
    if count < 64:
        raise ValueError("the list of car colours is not what it should be")
    return "\r\n".join(made).encode("latin-1")


# where the colours stand in a line of TIMECYC.DAT (each is three numbers; the water has a fourth for how clear it is)
WEATHERS, HOURS, NUMBERS = 7, 24, 52
AMBIENT = (0, 3, 6, 9)
SKY = AMBIENT + (12, 15, 18, 21, 24, 36, 39, 42, 48)
TRAILS = (45,)
INDOORS = 6         # this "weather" is the light inside of buildings; there is no sky
TINT = 0.6          # how much of the light that falls on everything is colour
# sky, clouds, water: by day and by night
LEAST_LIGHT = {15: (215, 105), 18: (205, 85), 36: (150, 60), 39: (190, 80), 42: (150, 50), 48: (150, 95)}
LEAST_AMBIENT = (85, 40)     # the light on everything, by day and by night: colours cannot be told apart in the dark


def _daylight(hour: int) -> float:
    """1 by day, 0 by night, and something between in the morning and in the evening."""
    return max(0.0, min(1.0, (hour - 4) / 3, (22 - hour) / 3))


def _other_colour(values: Sequence[int], hue: float, full: float, least: Tuple[int, int], hour: int) -> List[int]:
    """The same light in another colour. Most of the original's skies are dark grey, and no colour can be seen on them,
    so the sky, the clouds and the water shine at least as much as `least` says: by day and by night."""
    day, night = least
    light = max(max(values), night + (day - night) * _daylight(hour)) / 255
    return [int(v * 255) for v in colorsys.hsv_to_rgb(hue, full, light)]


def _tinted(values: Sequence[int], hue: float, full: float, hour: int) -> List[int]:
    """The light that falls on everything: only tinted, and as bright as before, or as LEAST_AMBIENT says."""
    colour = colorsys.hsv_to_rgb(hue, full * TINT, 1.0)
    day, night = LEAST_AMBIENT
    light = max(sum(values), 3 * (night + (day - night) * _daylight(hour))) / sum(colour)
    return [min(255, int(light * c)) for c in colour]


def weather_colours(timecyc: bytes, rng: Random, colours: Sequence[int], changes: int = 5) -> bytes:
    """Other colours for light, sky, sun, clouds and water, or for the trails, for every weather. A night stays
    darker than a day. changes: how many colours a day has, which pass into each other."""
    lines = timecyc.decode("latin-1").replace("\r", "").split("\n")
    rows = [i for i, x in enumerate(lines) if x.strip() and not x.strip().startswith("//")]
    if len(rows) != WEATHERS * HOURS or any(len(lines[i].split("//")[0].split()) != NUMBERS for i in rows):
        raise ValueError(f"TIMECYC.DAT is not what it should be ({len(rows)} lines)")
    for weather in range(WEATHERS):
        keys = {}
        for group in colours:
            hours = sorted(rng.sample(range(HOURS), changes))
            keys[group] = [(h, rng.random(), rng.uniform(0.35, 0.9) if group in TRAILS else rng.uniform(0.55, 1.0)) for h in hours]
        for hour in range(HOURS):
            i = rows[weather * HOURS + hour]
            fields = lines[i].split("//")[0].split()
            for group in colours:
                values = [int(float(v)) for v in fields[group:group + 3]]
                hue, full = _between(keys[group], hour)
                least = (0, 0) if weather == INDOORS else LEAST_LIGHT.get(group, (0, 0))
                made = _tinted(values, hue, full, hour) if group in AMBIENT else _other_colour(values, hue, full, least, hour)
                fields[group:group + 3] = [str(v) for v in made]
            lines[i] = " ".join(fields)
    return "\r\n".join(lines).encode("latin-1")


def _between(keys, hour: int) -> Tuple[float, float]:
    """The hue and strength at an hour, between the two key hours around it (the day is a circle)."""
    after = next((k for k in keys if k[0] >= hour), (keys[0][0] + 24,) + keys[0][1:])
    before = next((k for k in reversed(keys) if k[0] < hour), (keys[-1][0] - 24,) + keys[-1][1:])
    part = (hour - before[0]) / (after[0] - before[0])
    turn = (after[1] - before[1] + 0.5) % 1.0 - 0.5
    return (before[1] + turn * part) % 1.0, before[2] + (after[2] - before[2]) * part


RIOT_HOURS = {"never": 0, "sometimes": 4, "often": 12}     # of the 64 hours after which the weather list starts again


def riot_places(rng: Random, how_often: str) -> List[int]:
    """The places of the weather list where the weather is a riot. There is always calm weather in between."""
    places: List[int] = []
    while len(places) < RIOT_HOURS[how_often]:
        place = rng.randrange(2, 63)    # not in the first minutes of the game
        if all(abs(place - other) > 2 for other in places):
            places.append(place)
    return sorted(places)


def weather_words(rng: Random) -> List[int]:
    """The 32 words of a weather table: any weather at any time (0 sunny, 1 cloudy, 2 rainy, 3 foggy, 4 very sunny,
    5 hurricane)."""
    kinds = [rng.randrange(6) for _ in range(64)]
    return [a | b << 16 for a, b in struct.iter_unpack("<2H", struct.pack("<64H", *kinds))]
