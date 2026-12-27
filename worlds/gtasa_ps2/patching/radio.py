"""The songs of the radio, shuffled across the ten music stations.

The disc has one small table that says for each piece of sound in which archive it lies, and where. A song is a body and a
few openings and endings, with and without the DJ; they lie one after another in the table. A song moves as a whole, so the
program plays another song at the same place and everything belongs together. The talk station, the news, the advertisements
and the DJs' own shows stay as they are."""
import struct
from random import Random
from typing import List, NamedTuple, Tuple

TRACKS = "AUDIO/CONFIG/TRAKLKUP.DAT"
_ROW = 12       # archive, place, size
_COUNT = 1922

# per station: the archive, its first song's body, and the openings and endings of each song
_STATIONS: Tuple[Tuple[str, int, int, str], ...] = (
    ("Playback FM", 4, 231, "33 " * 12),
    ("K-Rose", 5, 365, "33 " * 15),
    ("K-DST", 6, 513, "33 33 33 33 32 33 33 11 32 33 33 33 33 33 33 33 33"),
    ("Bounce FM", 8, 827, "33 " * 17),
    ("SF-UR", 9, 981, "22 " * 16),
    ("Radio Los Santos", 10, 1111, "33 33 33 33 33 32 32 32 22 33 33 33 22 33 23 13"),
    ("Radio X", 11, 1259, "33 " * 14 + "11"),
    ("CSR 103.9", 12, 1399, "33 " * 13),
    ("K-Jah West", 13, 1542, "33 33 33 33 33 33 33 33 33 33 33 23 33 33 32 32"),
    ("Master Sounds 98.3", 14, 1706, "33 33 33 33 33 33 32 33 33 33 33 22 11 32 33 32 31 33"),
)


class Song(NamedTuple):
    station: str
    body: int
    openings: Tuple[int, ...]
    endings: Tuple[int, ...]


def songs() -> List[Song]:
    found = []
    for station, _, body, pieces in _STATIONS:
        for openings, endings in pieces.split():
            first = body + 1
            middle = first + int(openings)
            behind = middle + int(endings)
            found.append(Song(station, body, tuple(range(first, middle)), tuple(range(middle, behind))))
            body = behind
    return found


def shuffled(original: bytes, rng: Random) -> bytes:
    """The table with every song in another song's place."""
    if len(original) != _COUNT * _ROW:
        raise ValueError("the table of the radio has another size than expected")
    rows = [original[i:i + _ROW] for i in range(0, len(original), _ROW)]
    archive_of = {station: archive for station, archive, _, _ in _STATIONS}
    known = songs()
    for song in known:
        pieces = (song.body, *song.openings, *song.endings)
        sizes = [struct.unpack_from("<I", rows[i], 8)[0] for i in pieces]
        if any(rows[i][0] != archive_of[song.station] for i in pieces) or sizes[0] <= max(sizes[1:]):
            raise ValueError(f"song {song.body} of the radio is not where it should be")
    mixed = known[:]
    rng.shuffle(mixed)
    made = rows[:]
    for place, song in zip(known, mixed):
        made[place.body] = rows[song.body]
        for theirs, ours in ((place.openings, song.openings), (place.endings, song.endings)):
            for i, piece in enumerate(theirs):
                made[piece] = rows[ours[i % len(ours)]]
    return b"".join(made)
