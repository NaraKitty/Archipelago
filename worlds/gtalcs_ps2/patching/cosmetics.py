"""The weather of the day: which kind comes when, and when it is a riot."""
import struct
from random import Random
from typing import List

WEATHER_TABLE = 0x39A2E0    # 64 halfwords: the kind of weather for each hour played, then it starts again
KINDS = 6                   # 0 sunny, 1 cloudy, 2 rainy, 3 foggy, 4 very sunny, 5 hurricane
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
    """The 32 words of the weather table: any weather at any time."""
    return list(struct.unpack("<32I", struct.pack("<64H", *(rng.randrange(KINDS) for _ in range(64)))))
