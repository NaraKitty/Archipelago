"""The weather of the day: which kind comes when, and when it is a riot."""
from random import Random
from typing import List

PLACES = 256                # the kind of weather for each hour played, then it starts again
KINDS = (0, 1, 2, 3, 4, 5, 7)      # sunny, cloudy, rainy, foggy, very sunny, hurricane, hazy. 6 is for rooms
RIOT_HOURS = {"never": 0, "sometimes": 16, "often": 48}     # of the 256 hours after which the weather list starts again


def riot_places(rng: Random, how_often: str) -> List[int]:
    """The places of the weather list where the weather is a riot. There is always calm weather in between."""
    places: List[int] = []
    while len(places) < RIOT_HOURS[how_often]:
        place = rng.randrange(2, PLACES - 1)    # not in the first minutes of the game
        if all(abs(place - other) > 2 for other in places):
            places.append(place)
    return sorted(places)


def weather_words(rng: Random) -> List[int]:
    """Any weather at any time."""
    return [rng.choice(KINDS) for _ in range(PLACES)]
