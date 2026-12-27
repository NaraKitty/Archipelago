"""The story of Grand Theft Auto: Liberty City Stories as places to start missions ("slots") and what each one needs.

This one table is read twice: the patcher writes the mission markers of the disc from it, and the
Archipelago world takes its logic from it. So the game and the logic cannot disagree.

A slot is a marker of the original game ("Vincenzo's third mission"). Its number is the number the original
mission has in MAIN.SCM. Which mission is played there is another matter: see `Shuffle` in options and
patching/missions.py.

`needs` was read in the disc's own scripts: the marker scripts, the telephone scripts that open them, and what
every mission does when it is passed.
"""
from typing import Dict, List, NamedTuple, Tuple

PORTLAND, STAUNTON, SHORESIDE = 1, 2, 3
ISLANDS = {PORTLAND: "Portland", STAUNTON: "Staunton Island", SHORESIDE: "Shoreside Vale"}
GROUND = -100.0         # as a height: wherever the ground is


class Spot(NamedTuple):
    """Where the player has to stand to start a mission. A reach without a height only asks for the place on the map."""
    where: Tuple[float, float, float]
    reach: Tuple[float, ...] = (2.5, 2.5)
    phone: int = 0                              # the game's variable of the phone that rings, 0 for none
    blip: Tuple[float, float, float] = ()       # if the mark on the map is somewhere else
    ring: bool = False                          # the original draws a ring here
    note: Tuple[float, float, float] = ()       # and puts a note on the door


class Contact(NamedTuple):
    key: str
    name: str
    sprite: int
    blip_variable: int          # the game's own variable for the blip
    island: int
    spot: Spot
    ride: Tuple[float, float, float, float]     # where the taxi drops the player who failed here
    routine: Tuple[str, int]    # the original's "passed" routine and the number of the contact in it
    done: int                   # the original's variable for "all of them are done"


CONTACTS: List[Contact] = [
    Contact("vincenzo", "Vincenzo Cilli", 40, 2303, PORTLAND, Spot((1127.22, -1108.3, GROUND)), (1142.0, -1103.0, 10.7, 90.0),
            ("main_274d8", 0), 240),
    Contact("jd", "JD O'Toole", 35, 2320, PORTLAND, Spot((895.13, -425.61, 13.89), (2.5, 2.5, 2.5)), (908.0, -414.0, 14.0, 180.0),
            ("main_274d8", 2), 246),
    Contact("salvatore", "Salvatore Leone", 36, 2311, PORTLAND, Spot((1455.7, -187.3, GROUND)), (1379.0, -301.0, 48.5, 0.0),
            ("main_274d8", 3), 243),
    Contact("ma", "Ma Cipriani", 33, 2329, PORTLAND, Spot((1219.8, -319.7, 27.4), (1.0, 2.0, 2.0)), (1199.0, -344.0, 24.0, 0.0),
            ("main_274d8", 1), 249),
    Contact("maria", "Maria Latore", 37, 2335, PORTLAND, Spot((1116.38, -481.21, GROUND)), (1128.75, -475.67, 19.82, 0.0),
            ("main_274d8", 4), 252),
    Contact("salvatore2", "Salvatore Leone in Staunton", 36, 2346, STAUNTON, Spot((309.385, 167.607, 5.783)), (309.45, 92.97, 14.925, 91.0),
            ("main_28377", 0), 295),
    Contact("leon", "Leon McAffrey", 38, 2355, STAUNTON, Spot((-174.85, -314.94, GROUND)), (-111.0, -330.0, 15.0, 180.0),
            ("main_28377", 1), 298),
    Contact("donald", "Donald Love", 34, 2360, STAUNTON, Spot((220.19, -1497.44, 27.42)), (200.0, -1517.0, 25.0, 30.0),
            ("main_28377", 2), 301),
    Contact("ned", "Ned Burner", 32, 2368, STAUNTON, Spot((18.07, -1125.289, 26.45), (1.0, 2.0, 2.0)), (34.0, -1140.0, 25.0, 0.0),
            ("main_28377", 3), 304),
    Contact("salvatore3", "Salvatore Leone in Custody", 36, 2373, SHORESIDE, Spot((-1256.58, -44.953, 58.89)), (-1242.5, -54.5, 56.5, 90.0),
            ("main_28dc8", 0), 445),
    Contact("donald2", "Donald Love in Shoreside", 34, 2381, SHORESIDE, Spot((-1039.83, -175.56, 33.74)), (-972.0, -187.0, 33.0, 180.0),
            ("main_28dc8", 1), 448),
    Contact("toshiko", "Toshiko Kasen", 39, 2389, SHORESIDE, Spot((323.11, -1360.75, 27.43)), (310.0, -1373.0, 25.0, 0.0),
            ("main_28dc8", 2), 451),
]
CONTACT: Dict[str, Contact] = {c.key: c for c in CONTACTS}


class Slot(NamedTuple):
    number: int
    name: str
    contact: str
    title: str               # the key of its title in the game's text; it is registered with it too
    needs: Tuple[int, ...]   # the slots that have to be passed first
    money: int


SLOTS: List[Slot] = [
    Slot(9, "Home Sweet Home", "vincenzo", "VIC1", (), 100),
    Slot(48, "Slacker", "vincenzo", "VIC2", (9,), 100),
    Slot(49, "Dealing Revenge", "vincenzo", "VIC3", (48,), 500),
    Slot(50, "Snuff", "vincenzo", "VIC4", (49,), 500),
    Slot(51, "Smash and Grab", "vincenzo", "VIC5", (50,), 1000),
    Slot(52, "Hot Wheels", "vincenzo", "VIC6", (51,), 0),
    Slot(53, "The Portland Chainsaw Masquerade", "vincenzo", "VIC7", (52, 70), 3000),
    Slot(54, "The Offer", "salvatore", "SAL1", (64,), 500),
    Slot(55, "Ho Selecta!", "salvatore", "SAL2", (54,), 500),
    Slot(56, "Frighteners", "salvatore", "SAL3", (55,), 1000),
    Slot(57, "Rollercoaster Ride", "salvatore", "SAL4", (56,), 1000),
    Slot(58, "Contra-Banned", "salvatore", "SAL5", (57, 78), 1000),
    Slot(59, "Sindacco Sabotage", "salvatore", "SAL6", (58, 53), 1500),
    Slot(60, "The Trouble with Triads", "salvatore", "SAL7", (59,), 1500),
    Slot(61, "Driving Mr Leone", "salvatore", "SAL8", (60,), 4000),
    Slot(63, "Bone Voyeur!", "jd", "JDT1", (50,), 500),
    Slot(64, "Don in 60 Seconds", "jd", "JDT2", (63,), 1000),
    Slot(65, "A Volatile Situation", "jd", "JDT3", (64,), 1000),
    Slot(66, "Blow up 'Dolls'", "jd", "JDT4", (65,), 1500),
    Slot(67, "Salvatore's Salvation", "jd", "JDT5", (66, 58, 75), 1500),
    Slot(68, "The Guns of Leone", "jd", "JDT6", (67,), 3000),
    Slot(69, "Calm before the Storm", "jd", "JDT7", (68,), 1000),
    Slot(70, "The Made Man", "jd", "JDT8", (69,), 1500),
    Slot(71, "Snappy Dresser", "ma", "MAC1", (51,), 100),
    Slot(72, "Big Rumble in Little China", "ma", "MAC2", (71,), 0),
    Slot(73, "Grease Sucho", "ma", "MAC3", (72,), 1000),
    Slot(74, "Dead Meat", "ma", "MAC4", (73,), 500),
    Slot(75, "No Son of Mine", "ma", "MAC5", (74,), 0),
    Slot(76, "Shop 'til you Strop", "maria", "MAR1", (55,), 100),
    Slot(77, "Taken for a Ride", "maria", "MAR2", (76,), 500),
    Slot(78, "Booby Prize", "maria", "MAR3", (77,), 0),
    Slot(79, "Biker Heat", "maria", "MAR4", (78,), 1500),
    Slot(80, "Overdose of Trouble", "maria", "MAR5", (79,), 0),
    Slot(82, "A Walk in the Park", "salvatore2", "SALS1", (61,), 1500),
    Slot(81, "Making Toni", "salvatore2", "SALS2", (82,), 2000),
    Slot(83, "Caught in the Act", "salvatore2", "SALS3", (81, 92), 2000),
    Slot(84, "Search and Rescue", "salvatore2", "SALS4", (83,), 2000),
    Slot(85, "Taking the Peace", "salvatore2", "SALS5", (84,), 2500),
    Slot(86, "Shoot the Messenger", "salvatore2", "SALS6", (85,), 2500),
    Slot(87, "Sayonara Sindaccos", "leon", "RAYS1", (83,), 2000),
    Slot(88, "The Whole 9 Yardies", "leon", "RAYS2", (87,), 2000),
    Slot(89, "Crazy '69'", "leon", "RAYS3", (88,), 2000),
    Slot(90, "Night of the Livid Dreads", "leon", "RAYS4", (89,), 2000),
    Slot(91, "Munitions Dump", "leon", "RAYS5", (90, 86), 2500),
    Slot(92, "The Morgue Party Candidate", "donald", "DONS1", (81,), 1000),
    Slot(93, "Steering the Vote", "donald", "DONS2", (92,), 1500),
    Slot(94, "Cam-Pain", "donald", "DONS3", (93,), 1500),
    Slot(95, "Friggin' the Riggin'", "donald", "DONS4", (94,), 1500),
    Slot(96, "Love & Bullets", "donald", "DONS5", (95,), 2000),
    Slot(97, "Counterfeit Count", "donald", "DONS6", (96,), 2500),
    Slot(98, "Love on the Rocks", "donald", "DONS7", (97, 91, 102), 0),
    Slot(99, "L.C. Confidential", "ned", "NEDS1", (92,), 1500),
    Slot(100, "The Passion of the Heist", "ned", "NEDS2", (99,), 1500),
    Slot(101, "Karmageddon", "ned", "NEDS3", (100,), 1500),
    Slot(102, "False Idols", "ned", "NEDS4", (101,), 1500),
    Slot(103, "Rough Justice", "salvatore3", "SALH1", (98,), 2500),
    Slot(104, "Dead Reckoning", "salvatore3", "SALH2", (103,), 3000),
    Slot(105, "Shogun Showdown", "salvatore3", "SALH3", (104,), 3000),
    Slot(106, "The Shoreside Redemption", "salvatore3", "SALH4", (105, 113), 4000),
    Slot(107, "The Sicilian Gambit", "salvatore3", "SALH5", (106,), 500000),
    Slot(108, "Panlantic Land Grab", "donald2", "DONH1", (104,), 3000),
    Slot(109, "Stop the Press", "donald2", "DONH2", (108,), 2000),
    Slot(110, "Morgue Party Resurrection", "donald2", "DONH3", (109,), 2000),
    Slot(111, "No Money, Mo' Problems", "donald2", "DONH4", (110,), 0),
    Slot(112, "Bringing the House Down", "donald2", "DONH5", (111, 117), 5000),
    Slot(113, "Love on the Run", "donald2", "DONH6", (112,), 6000),
    Slot(114, "More Deadly than the Male", "toshiko", "TOSH1", (105,), 2000),
    Slot(115, "Cash Clash", "toshiko", "TOSH2", (114,), 3000),
    Slot(116, "A Date with Death", "toshiko", "TOSH3", (115,), 2000),
    Slot(117, "Cash in Kazuki's Chips", "toshiko", "TOSH4", (116,), 4000),
]
SLOT: Dict[int, Slot] = {s.number: s for s in SLOTS}
FIRST, LAST = 9, 107

# Slots that start somewhere else than their contact's usual place
SPOTS: Dict[int, Spot] = {
    82: Spot((59.329, -962.55, 25.128), phone=1261),
    81: Spot((270.24, -423.24, 60.17), (1.2, 1.2), blip=(290.09, -426.0, 25.0), ring=True, note=(270.24, -424.37, 61.0)),
    84: Spot((198.1, -1418.9, 25.456), phone=1262),
    85: Spot((203.33, -135.12, 16.763), phone=1263),
    86: Spot((-83.06, -493.08, 16.17), phone=1264),
    107: Spot((1455.7, -187.3, 55.41)),
    111: Spot((-1116.99, 52.92, 58.58)),
    112: Spot((-1116.99, 52.92, 58.58)),
    113: Spot((-358.97, 246.79, 60.54)),
}
RIDES: Dict[int, Tuple[float, float, float, float]] = {
    82: (50.35, -973.3, 24.98, 0.0), 81: (262.08, -486.68, 26.17, 0.0), 84: (195.27, -1406.42, 26.47, 270.0),
    85: (241.72, -123.41, 21.23, 180.0), 86: (-93.21, -510.37, 16.02, 0.0), 107: (1379.0, -301.0, 48.5, 0.0),
    111: (-1124.0, 15.0, 58.0, 90.0), 112: (-1124.0, 15.0, 58.0, 90.0), 113: (-349.0, 235.0, 59.0, 90.0)}

# Where the original's short film at the marker leaves the player before the mission begins: (x, y, z, heading)
_ROOM_VIC, _YARD_VIC = (1120.68, -1107.34, 10.9, 0.0), (1135.04, -1107.3, 10.9, 0.0)
_JD, _SAL, _MA = (884.01, -417.3, 14.3, 270.0), (1455.7, -187.3, 55.3, 90.0), (1219.8, -319.7, 27.4, 180.0)
_MARIA, _LEON, _NED = (1117.24, -481.14, 19.3, 270.0), (-186.48, -314.3, 2.22, 90.0), (23.07, -1120.29, 26.45, 180.0)
_DONALD, _CUSTODY, _TOSHIKO = (220.19, -1497.44, 27.42, 0.0), (-1256.58, -44.95, 58.3, 90.0), (323.11, -1360.75, 25.3, 90.0)
_DONALD2 = (-1040.95, -176.85, 33.0, 180.0)
STARTS: Dict[int, Tuple[float, float, float, float]] = {
    9: (1030.63, -650.2, 15.1, 0.0),        # in front of the station, where the intro ends
    48: _ROOM_VIC, 49: _YARD_VIC, 50: _YARD_VIC, 51: _ROOM_VIC, 52: _ROOM_VIC, 53: _YARD_VIC,
    **{n: _SAL for n in (*range(54, 62), 107)}, **{n: _JD for n in range(63, 71)}, **{n: _MA for n in range(71, 76)},
    **{n: _MARIA for n in range(76, 81)}, **{n: _LEON for n in range(87, 92)}, **{n: _DONALD for n in range(92, 99)},
    **{n: _NED for n in range(99, 103)}, **{n: _CUSTODY for n in range(103, 107)}, **{n: _TOSHIKO for n in range(114, 118)},
    82: (59.329, -962.55, 25.128, 0.0), 81: (270.24, -423.24, 60.17, 0.0), 83: (303.74, 172.35, 5.86, 180.0),
    84: (198.1, -1418.9, 25.456, 0.0), 85: (203.33, -135.12, 16.763, 0.0), 86: (-83.06, -493.08, 16.17, 0.0),
    108: _DONALD2, 109: _DONALD2, 110: _DONALD2, 111: (-1091.74, 60.77, 57.55, 90.0), 112: (-1118.01, 55.17, 57.64, 90.0),
    113: (-358.97, 246.79, 60.54, 90.0),
}


def spot(number: int) -> Spot:
    return SPOTS.get(number) or CONTACT[SLOT[number].contact].spot


def ride(number: int) -> Tuple[float, float, float, float]:
    return RIDES.get(number) or CONTACT[SLOT[number].contact].ride


def contact_slots(key: str) -> List[Slot]:
    """The slots of one contact in the order they come up."""
    found = {s.number: s for s in SLOTS if s.contact == key}
    order: List[Slot] = []
    while found:
        ready = [n for n, s in found.items() if not any(need in found for need in s.needs)]
        order.append(found.pop(min(ready)))
    return order


# The order in which the shared "Progressive Mission" item opens the slots: the way the story is usually played.
# Every slot stands behind everything it needs, so the n-th item always opens a slot that can be started.
STORY_ORDER: Tuple[int, ...] = (
    9, 48, 49, 50, 63, 51, 71, 64, 54, 52, 72, 55, 76, 65, 73, 56, 77, 66, 74, 57, 78, 75, 58, 79, 67, 80, 68, 69, 70, 53, 59, 60, 61,
    82, 81, 92, 83, 99, 87, 93, 84, 100, 88, 94, 85, 101, 89, 95, 86, 102, 90, 96, 91, 97, 98,
    103, 104, 108, 105, 114, 109, 115, 110, 116, 111, 117, 112, 113, 106, 107)
STORY_PLACE: Dict[int, int] = {number: place for place, number in enumerate(STORY_ORDER)}


def everything_before(number: int) -> frozenset:
    """All slots that have to be passed before this one can start."""
    seen, left = set(), list(SLOT[number].needs)
    while left:
        n = left.pop()
        if n not in seen:
            seen.add(n)
            left += SLOT[n].needs
    return frozenset(seen)


def check_table() -> None:
    """Fails loudly if the table contradicts itself."""
    story = [9, *range(48, 62), *range(63, 118)]
    if sorted(SLOT) != story or sorted(STORY_ORDER) != story or sorted(STARTS) != story:
        raise ValueError("the table, the starts or the story order does not hold every slot once")
    for s in SLOTS:
        for n in s.needs:
            if STORY_PLACE[n] >= STORY_PLACE[s.number]:
                raise ValueError(f"slot {s.number} comes before slot {n}, which it needs")
    for c in CONTACTS:
        row = contact_slots(c.key)
        if not row:
            raise ValueError(f"{c.name} has no slot")
        for a, b in zip(row, row[1:]):
            if a.number not in everything_before(b.number):
                raise ValueError(f"{c.name}: slot {b.number} could open together with {a.number}")
    if set(SPOTS) != set(RIDES):
        raise ValueError("a marker of its own needs a taxi stop of its own")


check_table()


# ---------------------------------------------------------------- the gates
GATE_OFF, GATE_STORY, GATE_CONTACT = 0, 1, 2


def gate_need(mode: int, number: int, free: int = 1) -> Tuple[str, int]:
    """How many items of which kind a marker asks for: ("story", 5) or ("jd", 2); ("", 0) for none.

    free: how many slots are open without an item in story mode. In contact mode only the first slot is free, so its contact
    has one item less than slots."""
    if mode == GATE_STORY:
        count = STORY_PLACE[number] + 1 - free
        return ("story", count) if count > 0 else ("", 0)
    if mode == GATE_CONTACT and number != FIRST:
        s = SLOT[number]
        return s.contact, [x.number for x in contact_slots(s.contact) if x.number != FIRST].index(number) + 1
    return "", 0


def gate_needs(mode: int, number: int, free: int = 1) -> Dict[str, int]:
    """What the logic asks for: the marker's own gate and the gates of everything that has to be passed before it."""
    out: Dict[str, int] = {}
    for n in (number, *everything_before(number)):
        kind, count = gate_need(mode, n, free)
        if kind:
            out[kind] = max(out.get(kind, 0), count)
    return out


CREDITS = (1203.1, -331.18, 23.94, 89.8)      # the credits begin and end here; Toni waits here for the closing cutscenes too


# ---------------------------------------------------------------- where the original missions end
# (x, y, z, heading): the last place a mission sends the player to, or puts him. Missions that end wherever the
# last enemy falls get the place where that fight begins. Nothing ends in Fort Staunton: it blows up in the story.
ENDINGS: Dict[int, Tuple[float, float, float, float]] = {
    9: (1125.0, -1102.1, 10.8, 180.0),          # the safe house in Portland
    48: (870.6, -637.0, 13.9, 0.0),
    49: (845.2, -673.5, 14.1, 180.0),
    50: (925.1, -347.4, 8.9, 0.0),
    51: (1114.0, -1102.1, 10.8, 180.0),
    52: (1144.0, 38.5, GROUND, 0.0),            # the crusher in Harwood
    53: (1585.1, -1137.7, 17.9, 0.0),           # the ship
    54: (1350.0, -817.5, 13.8, 90.0),
    55: (1356.3, -812.0, 13.8, 0.0),
    56: (910.0, -273.0, GROUND, 0.0),
    57: (796.4, 208.1, 2.8, 90.0),
    58: (1300.5, -310.6, 39.0, 0.0),
    59: (951.1, -342.5, GROUND, 0.0),
    60: (1421.4, -193.5, 49.3, 90.0),           # Salvatore's house
    61: (1037.5, -933.2, 15.0, 90.0),           # the Callahan Bridge
    63: (900.2, -425.6, 13.9, 270.0),
    64: (903.9, -425.5, 13.9, 270.0),
    65: (903.9, -425.5, 13.9, 270.0),
    66: (1010.0, -385.0, GROUND, 0.0),
    67: (1421.4, -186.1, 49.5, 90.0),
    68: (910.0, -417.0, GROUND, 90.0),
    69: (870.6, -821.0, GROUND, 0.0),
    70: (1153.0, 38.5, GROUND, 0.0),
    71: (1219.6, -323.8, GROUND, 180.0),        # Ma's restaurant
    72: (980.7, -702.0, GROUND, 0.0),
    73: (1027.7, -876.8, 13.9, 0.0),
    74: (920.4, -586.3, 13.9, 90.0),
    75: (1214.9, -316.7, GROUND, 90.0),
    76: (1122.0, -481.2, 19.7, 270.0),          # Maria's apartment
    77: (1122.0, -481.2, 19.7, 270.0),
    78: (1035.8, -846.3, 13.9, 0.0),
    79: (980.0, -690.0, GROUND, 0.0),
    80: (1122.0, -481.2, 18.8, 270.0),
    81: (259.8, -476.7, 25.1, 180.0),
    82: (99.2, -694.8, 25.1, 0.0),
    83: (545.2, -1049.5, 0.7, 90.0),
    84: (340.6, -432.3, 22.4, 0.0),
    85: (424.1, -1398.2, 24.8, 0.0),
    86: (-302.0, -127.7, 0.3, 0.0),
    87: (190.9, -1167.0, 25.0, 0.0),
    88: (178.8, 78.5, 15.0, 0.0),
    89: (95.7, -588.1, 24.9, 0.0),
    90: (230.1, -780.3, 25.1, 0.0),
    91: (250.0, -165.0, GROUND, 90.0),          # outside Fort Staunton
    92: (84.3, -1596.3, 25.1, 0.0),
    93: (154.1, -1196.2, 25.1, 0.0),
    94: (176.6, -687.5, 25.0, 0.0),
    95: (250.0, -126.4, GROUND, 90.0),          # outside Fort Staunton
    96: (208.3, -1491.2, 26.4, 0.0),            # Donald Love's house
    97: (-25.6, -557.6, 19.1, 0.0),
    98: (83.4, -1597.1, 25.1, 0.0),
    99: (-95.7, -1436.6, 25.1, 270.0),          # the Liberty Tree
    100: (-96.2, -1433.3, 25.1, 270.0),
    101: (338.0, -1230.5, GROUND, 0.0),
    102: (22.7, -1126.4, 25.1, 270.0),          # the cathedral
    103: (-1242.5, -54.5, 56.5, 270.0),
    104: (-1158.3, 294.5, 3.7, 0.0),
    105: (96.3, -322.9, 15.1, 0.0),
    106: (94.3, -951.5, GROUND, 0.0),
    107: (1454.9, -195.6, GROUND, 180.0),
    108: (-1047.0, -184.0, 33.0, 180.0),
    109: (-101.3, -1436.2, 25.1, 270.0),
    110: (-1347.5, -626.9, 10.1, 0.0),
    111: (-1123.3, 53.4, 57.6, 90.0),
    112: (-372.0, 246.0, GROUND, 90.0),         # the original ends at the mouth of a tunnel
    113: (-362.0, 241.4, 59.0, 90.0),
    114: (108.1, 242.5, GROUND, 0.0),
    115: (117.0, -367.0, GROUND, 0.0),
    116: (310.8, -1357.0, 25.7, 90.0),          # Toshiko's house
    117: (318.9, -1363.1, 25.1, 180.0),
}

HOSPITALS = ((1144.3, -588.74, 13.9, 90.0), (183.5, -17.8, 15.18, 180.0), (-1253.0, -138.2, 57.8, 90.0))
POLICE = ((1143.9, -675.2, 13.9, 90.0), (340.3, -1123.4, 25.0, 180.0), (-1259.5, -44.5, 57.8, 90.0))


def nearest(places, x: float, y: float) -> Tuple[float, float, float, float]:
    return min(places, key=lambda p: (p[0] - x) ** 2 + (p[1] - y) ** 2)


def island_at(x: float, y: float) -> int:
    """Two things tell the west coast of Staunton Island from Shoreside Vale: Shoreside comes further east in the north."""
    if x > 620.0:
        return PORTLAND
    return SHORESIDE if x < -350.0 or (x < -190.0 and y > 100.0) else STAUNTON


def _check_endings() -> None:
    if sorted(ENDINGS) != sorted(SLOT):
        raise ValueError("every mission needs a place where it ends")
    for number, (x, y, _, _) in ENDINGS.items():
        for n in SLOT:
            s = spot(n)
            if all(abs(a - b) <= r + 0.5 for a, b, r in zip((x, y), s.where, s.reach)):
                raise ValueError(f"mission {number} would end on the marker of slot {n} and start the next one at once")


_check_endings()
