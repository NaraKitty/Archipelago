"""PS2/GAME.DTZ: the game's packed data file, a picture of memory with everything that other games of the series keep in
text files. This module unpacks and packs it and holds the randomizers that work in it: the traffic, the people on the
streets, the paints of the cars, and the colours of sky and light.

Only lists of models and colours change. Handling and weapon statistics are left alone.
"""
import colorsys
import struct
import zlib
from random import Random
from typing import Dict, List, Sequence, Tuple

FILE = "PS2/GAME.DTZ"
SIZE = 0x6495D0                 # unpacked
BUFFER = 0x68B000               # the game unpacks inside this space: the packed file waits at its end
HEADER = b"GATG"

# The places of the tables: the words at these offsets point to them.
_COLOURS, _MODELS, _TRAFFIC, _TRAFFIC_COUNTS, _GROUPS, _LIGHT, _WEATHER = 0x90, 0x3C, 0x40, 0x44, 0xB8, 0xB4, 0xAC
_EXPECTED = {_COLOURS: 0x174F00, _MODELS: 0x3B64C8, _TRAFFIC: 0x345E14, _TRAFFIC_COUNTS: 0x4C81B8, _GROUPS: 0x3EF590, _LIGHT: 0x5931E0,
             _WEATHER: 0x185690}

# ---------------------------------------------------------------- traffic
CLASSES, IN_CLASS = 13, 25                  # classes 0 to 6 are cars, 7 and 8 motorcycles, 9 to 12 boats
_CLASS_AT, _DOORS_AT = 0x275, 0x274         # in the record of a vehicle
_CAR_CLASSES, _BIKE_CLASSES = range(0, 7), range(7, 9)
# Buses and lorries: they join, but only a few of a class.
_LARGE = (216, 220, 228, 235, 236, 237, 238, 240, 241, 243)
# Cars that never drive in the original's traffic and can. Not: police, army, fire engine and ambulance, which have their own
# drivers; the ice cream van (244), the quads, what cannot drive on a road, and the Topfun (242), which has no shape to
# collide with and stops the game.
_ALSO_CARS = (184, 187, 209, 228, 237, 245, 265, 267, 269, 273)
_ALSO_BIKES = (231,)

# ---------------------------------------------------------------- people
GROUPS, IN_GROUP = 71, 16
_THEIR_OWN = (41, 43, 51, 52)               # groups of one kind for one place: golfers, and the guards in the hills
_ONLY_THERE = (34, 69, 70)

# ---------------------------------------------------------------- light: 56 tables of 24 hours and 8 kinds of weather
WEATHERS, HOURS = 8, 24
_FIRST_TABLE, _TABLE = 0x280, HOURS * WEATHERS
# number of the first of the three tables of a colour, in the order of the file (tables 33 to 36 are two of double size,
# 37 to 39 are numbers for the shadows)
AMBIENT = (0, 3, 6, 9)
SKY = AMBIENT + (12, 15, 18, 21, 24, 40, 43, 46, 52)        # sun light, sky, sun, clouds, water
TRAILS = (49,)
LEAST_TRAILS = 48                           # the original's are so faint that no other colour of them could be seen
INDOORS = 6         # this "weather" is the light inside of buildings; there is no sky
TINT = 0.6          # how much of the light that falls on everything is colour
# sky, clouds, water: by day and by night
LEAST_LIGHT = {15: (215, 105), 18: (205, 85), 40: (150, 60), 43: (190, 80), 46: (150, 50), 52: (150, 95)}


def _daylight(hour: int) -> float:
    """1 by day, 0 by night, and something between in the morning and in the evening."""
    return max(0.0, min(1.0, (hour - 4) / 3, (22 - hour) / 3))


def _other_colour(values: Sequence[int], hue: float, full: float, least: Tuple[int, int], hour: int) -> List[int]:
    """The same light in another colour. Most of the original's skies are dark grey, and no colour can be seen on them,
    so the sky, the clouds and the water shine at least as much as `least` says: by day and by night."""
    day, night = least
    light = max(max(values), night + (day - night) * _daylight(hour)) / 255
    return [int(v * 255) for v in colorsys.hsv_to_rgb(hue, full, light)]


def _tinted(values: Sequence[int], hue: float, full: float) -> List[int]:
    """The light that falls on everything: only tinted, and as bright as before."""
    colour = colorsys.hsv_to_rgb(hue, full * TINT, 1.0)
    light = sum(values) / sum(colour)
    return [min(255, int(light * c)) for c in colour]


def _word(data: bytes, at: int) -> int:
    return struct.unpack_from("<I", data, at)[0]


def unpack(packed: bytes) -> bytearray:
    data = bytearray(zlib.decompress(packed))
    if len(data) != SIZE or data[:4] != HEADER or _word(data, 8) != SIZE \
            or any(_word(data, at) != where for at, where in _EXPECTED.items()):
        raise ValueError("GAME.DTZ is not what it should be")
    return data


def fits(packed: bytes) -> bool:
    """The game unpacks the file over itself. Is every byte read before something is written to its place?"""
    if len(packed) >= BUFFER:
        return False
    start = BUFFER - (len(packed) + 15 & ~15)
    unpacker, written, step = zlib.decompressobj(), 0, 512
    for at in range(0, len(packed), step):
        written += len(unpacker.decompress(packed[at:at + step]))
        if written + 1024 > start + at:             # what this piece became ends before the piece itself begins
            return at + step >= len(packed) and written <= start + at
    return written == SIZE


def pack(data: bytes) -> bytes:
    for level in (9, 6, 8, 7):
        packed = zlib.compress(bytes(data), level)
        if fits(packed):
            return packed
    raise ValueError("GAME.DTZ cannot be packed small enough")


def _vehicle(data: bytes, model: int) -> int:
    where = _word(data, _word(data, _MODELS) + 4 * model)
    if data[where + 0x10] != 6:
        raise ValueError(f"model {model} is no vehicle")
    return where


def traffic_lists(data: bytes) -> List[List[int]]:
    table, counts = _word(data, _TRAFFIC), _word(data, _TRAFFIC_COUNTS)
    return [list(struct.unpack_from(f"<{_word(data, counts + 4 * c)}i", data, table + 4 * IN_CLASS * c)) for c in range(CLASSES)]


def traffic(data: bytearray, rng: Random) -> None:
    """Every road vehicle goes into a random class of the traffic, those that never drove there included. Motorcycles
    stay in their own two classes, because the game wants riders for them. Boats stay."""
    lists = traffic_lists(data)
    if [len(x) for x in lists] != [11, 7, 5, 6, 7, 4, 2, 2, 5, 3, 2, 2, 4]:
        raise ValueError("the traffic is not what it should be")
    made: Dict[int, List[int]] = {}
    for classes, extra in ((_CAR_CLASSES, _ALSO_CARS), (_BIKE_CLASSES, _ALSO_BIKES)):
        models = [m for c in classes for m in lists[c]] + list(extra)
        small, large = [m for m in models if m not in _LARGE], [m for m in models if m in _LARGE]
        rng.shuffle(small)
        rng.shuffle(large)
        for n, model in enumerate(large + small):       # the large ones come first and so never meet in one class
            made.setdefault(classes[n % len(classes)], []).append(model)
    table, counts = _word(data, _TRAFFIC), _word(data, _TRAFFIC_COUNTS)
    for number, models in made.items():
        if not 0 < len(models) <= IN_CLASS:
            raise ValueError("a class of the traffic is too large")
        struct.pack_into(f"<{len(models)}i", data, table + 4 * IN_CLASS * number, *models)
        struct.pack_into("<i", data, counts + 4 * number, len(models))
        for model in models:
            data[_vehicle(data, model) + _CLASS_AT] = number


def people_groups(data: bytes) -> List[List[int]]:
    where = _word(data, _GROUPS)
    return [list(struct.unpack_from(f"<{IN_GROUP}i", data, where + 4 * IN_GROUP * g)) for g in range(GROUPS)]


def street_people(data: bytearray, rng: Random) -> None:
    """Other people in every part of the city, by day and by night."""
    groups = people_groups(data)
    everybody = sorted({m for group in groups for m in group} - set(_ONLY_THERE))
    if not 40 < len(everybody) < 120 or not 14 < everybody[0] <= everybody[-1] < 153:
        raise ValueError("the people on the streets are not what they should be")
    where = _word(data, _GROUPS)
    for g in range(GROUPS):
        if g in _THEIR_OWN:
            if not set(groups[g]) <= set(_ONLY_THERE):
                raise ValueError("the people on the streets are not what they should be")
            continue
        struct.pack_into(f"<{IN_GROUP}i", data, where + 4 * IN_GROUP * g, *rng.sample(everybody, IN_GROUP))


def car_colours(data: bytearray, rng: Random) -> None:
    """New paints. The table begins with 128 colours of other things; behind them stand the paints. Number 0 (black) and 1
    (white) stay. A few models have a colour of their own, and that stays as well: police, ambulance."""
    where = _word(data, _COLOURS) + 3 * 128
    count = next(i for i in range(2, 240) if not any(data[where + 3 * i:where + 3 * i + 24]))
    if not 64 < count < 128:
        raise ValueError("the paints are not what they should be")
    for i in range(2, count):
        r, g, b = colorsys.hsv_to_rgb(rng.random(), rng.uniform(0.35, 1.0), rng.uniform(0.35, 1.0))
        data[where + 3 * i:where + 3 * i + 3] = bytes((int(r * 255), int(g * 255), int(b * 255)))


def weather_list(data: bytearray, words: Sequence[int]) -> None:
    """The kind of weather for each hour that is played."""
    if len(words) != 256:
        raise ValueError("the list of the weather has 256 places")
    struct.pack_into("<256H", data, _word(data, _WEATHER), *words)


def weather_colours(data: bytearray, rng: Random, colours: Sequence[int], changes: int = 5) -> None:
    """Other colours for light, sky, sun, clouds and water, or for the trails, for every weather. A night stays
    darker than a day. changes: how many colours a day has, which pass into each other."""
    base = _word(data, _LIGHT) + _FIRST_TABLE
    for weather in range(WEATHERS):
        for colour in colours:
            hours = sorted(rng.sample(range(HOURS), changes))
            keys = [(h, rng.random(), rng.uniform(0.35, 0.9) if colour in TRAILS else rng.uniform(0.55, 1.0)) for h in hours]
            least = (0, 0) if weather == INDOORS else LEAST_LIGHT.get(colour, (LEAST_TRAILS,) * 2 if colour in TRAILS else (0, 0))
            for hour in range(HOURS):
                places = [base + _TABLE * (colour + i) + WEATHERS * hour + weather for i in range(3)]
                values, (hue, full) = [data[p] for p in places], _between(keys, hour)
                made = _tinted(values, hue, full) if colour in AMBIENT else _other_colour(values, hue, full, least, hour)
                for p, value in zip(places, made):
                    data[p] = value


# The pictures of the display whose colours stand in the picture itself: how many colours, and their brightest one.
# The dark bars are the empty part of health and armour.
DISPLAY = {"hudnumbers": 16, "bar_inside1": 16, "bar_inside2": 16, "bar_inside1dark": 16, "bar_inside2dark": 16}


def _picture(data: bytes, name: str) -> Tuple[int, int, int, int]:
    """Where a picture of the display stands: its palette, how many colours it has, width and height."""
    at = data.find(name.encode() + b"\0")
    if at < 0 or data.find(name.encode() + b"\0", at + 1) >= 0:
        raise ValueError(f"there is no picture {name}")
    raster = _word(data, at - 16)
    where, form = _word(data, raster + 8), _word(data, raster + 12)
    width, height, bits = 1 << (form & 63), 1 << (form >> 6 & 63), form >> 12 & 15
    return where + width * height * bits // 8, 1 << bits, width, height


def white_display(data: bytearray) -> None:
    """Digits and bars become white, so that the add-on can paint them. The bars' empty parts stay darker, and the green
    digits of the money become as bright as the golden ones of the clock."""
    palettes = {}
    for name, colours in DISPLAY.items():
        where, count, _, _ = _picture(data, name)
        if count != colours:
            raise ValueError(f"the picture {name} is not what it should be")
        palettes[name] = where, [tuple(data[where + 4 * i:where + 4 * i + 3]) for i in range(count)]
    for name, (where, palette) in palettes.items():
        bright = palettes[name.replace("dark", "")][1]
        for i, (r, g, b) in enumerate(palette):
            family = [max(c) for c in bright if min(c) < max(c) and (name != "hudnumbers" or (c[1] > c[0]) == (g > r))]
            light = 255 if r == g == b == 255 else min(255, max(r, g, b) * 255 // max(family))
            data[where + 4 * i:where + 4 * i + 3] = bytes([light] * 3)


def _between(keys: Sequence[Tuple[int, float, float]], hour: int) -> Tuple[float, float]:
    """The hue and strength at an hour, between the two key hours around it (the day is a circle)."""
    after = next((k for k in keys if k[0] >= hour), (keys[0][0] + 24,) + tuple(keys[0][1:]))
    before = next((k for k in reversed(keys) if k[0] < hour), (keys[-1][0] - 24,) + tuple(keys[-1][1:]))
    part = (hour - before[0]) / (after[0] - before[0])
    turn = (after[1] - before[1] + 0.5) % 1.0 - 0.5
    return (before[1] + turn * part) % 1.0, before[2] + (after[2] - before[2]) * part
