"""The story of Grand Theft Auto: Vice City Stories as places to start missions ("slots") and what each one needs.

This one table is read twice: the patcher writes the mission markers of the disc from it, and the
Archipelago world takes its logic from it. So the game and the logic cannot disagree.

A slot is a marker of the original game ("Phil's third mission"). Its number is the number the original mission has in
MAIN.SCM. Which mission is played there is another matter: see `Shuffle` in options and patching/missions.py.

`needs` was read in the disc's own scripts: how many conditions every mission waits for, which passed mission takes one
of them away, and which message on the pager does. The original tells its story in three acts. A new act begins when
everybody of the old one is done, so the first slots of an act need the last one of the act before it.
"""
from typing import Dict, List, NamedTuple, Tuple

MAINLAND, BEACH = 1, 2
ISLANDS = {MAINLAND: "Vice City Mainland", BEACH: "Vice Beach"}


class Spot(NamedTuple):
    """Where the player has to stand to start a mission, and which way he faces afterwards. A sprite of 0 is the contact's."""
    where: Tuple[float, float, float]
    heading: float
    sprite: int = 0


class Contact(NamedTuple):
    key: str
    name: str
    sprite: int
    game: int                   # the original's number of this person
    act: int                    # the original counts anew in each act
    spot: Spot
    ride: Tuple[float, float, float, float]     # where the taxi drops the player who failed here


_LOUISE, _LOUISE_RIDE = Spot((-870.44, -267.3, 11.1), 228.6), (-864.2562, -251.8332, 10.7282, 180.36)
CONTACTS: List[Contact] = [
    Contact("jer", "Sergeant Jerry Martinez", 43, 0, 0, Spot((-1604.56, -132.32, 13.8), 284.0), (-1707.49, -313.99, 14.43, 92.17)),
    Contact("phi", "Phil Cassidy", 40, 1, 0, Spot((-710.9955, -1556.0549, 12.5462), 33.4), (-736.423, -1493.5746, 11.1079, 276.69)),
    Contact("mar", "Marty Jay Williams", 39, 2, 0, Spot((-940.58, -855.0, 12.2), 216.5), (-978.4573, -960.6746, 14.5323, 47.04)),
    Contact("lou", "Louise Cassidy-Williams", 38, 3, 0, _LOUISE, _LOUISE_RIDE),
    Contact("lou2", "Louise Cassidy-Williams in Act Two", 38, 3, 1, _LOUISE, _LOUISE_RIDE),
    Contact("lan", "Lance Vance", 37, 4, 1, Spot((-830.4094, 1038.3303, 15.75), 84.6), (-864.8459, 1027.8939, 10.7733, 359.67)),
    Contact("umb", "Umberto Robina", 45, 5, 1, Spot((-1113.46, -423.03, 10.8), 273.7), (-1105.4003, -412.7285, 10.5014, 188.87)),
    Contact("bry", "Bryan Forbes", 35, 6, 1, Spot((-889.8, 172.01, 9.39), 42.8), (-888.5598, 198.4668, 9.0955, 125.34)),
    Contact("men", "Armando and Diego Mendez", 44, 7, 2, Spot((18.03, 1138.81, 19.51), 110.7), (24.9848, 1110.353, 16.2861, 43.99)),
    Contact("ren", "Reni Wassulmaier", 41, 8, 2, Spot((-19.8, 925.45, 10.9), 328.0), (20.519, 971.6989, 10.6328, 172.86)),
    Contact("lan2", "Lance Vance in Act Three", 37, 4, 2, Spot((-103.28, -1604.07, 10.28), 312.0), (-90.3686, -1559.2847, 10.1721, 236.86)),
    Contact("gon", "Gonzalez", 36, 9, 2, Spot((86.23, 584.1, 14.4), 294.7), (160.8511, 240.3145, 19.0033, 103.94)),
    Contact("dia", "Ricardo Diaz", 42, 11, 2, Spot((-378.69, -537.77, 17.39), 0.9), (-284.0605, -488.0216, 10.9142, 272.93)),
]
CONTACT: Dict[str, Contact] = {c.key: c for c in CONTACTS}


class Slot(NamedTuple):
    number: int
    name: str
    contact: str
    place: int               # its number in the original's own count
    title: str               # the key of its title in the game's text; it is registered with it too
    needs: Tuple[int, ...]   # the slots that have to be passed first
    money: int


SLOTS: List[Slot] = [
    # the first act
    Slot(7, "Soldier", "jer", 1, "JER_A01", (), 50),
    Slot(44, "Cleaning House", "jer", 2, "JER_A02", (7,), 100),
    Slot(45, "Conduct Unbecoming", "jer", 3, "JER_A03", (44,), 0),
    Slot(46, "Cholo Victory", "phi", 1, "PHI_A01", (45,), 200),
    Slot(47, "Boomshine Blowout", "phi", 2, "PHI_A02", (46,), 250),
    Slot(48, "Truck Stop", "phi", 3, "PHI_A03", (47,), 300),
    Slot(49, "Marked Men", "phi", 4, "PHI_A04", (48, 54), 0),
    Slot(50, "Shakedown", "mar", 1, "MAR_A01", (46,), 500),
    Slot(51, "Fear the Repo", "mar", 2, "MAR_A02", (50,), 500),
    Slot(52, "Waking Up the Neighbors", "mar", 3, "MAR_A03", (51,), 500),
    Slot(53, "O, Brothel, Where Art Thou?", "mar", 4, "MAR_A04", (52,), 700),
    Slot(54, "Got Protection?", "mar", 5, "MAR_A05", (53,), 500),
    Slot(55, "When Funday Comes", "lou", 1, "LOU_A01", (51,), 500),
    Slot(56, "Takin' Out the White-Trash", "lou", 2, "LOU_A02", (55,), 200),
    Slot(57, "D.I.V.O.R.C.E.", "lou", 3, "LOU_A03", (56, 49), 0),
    Slot(58, "To Victor, the Spoils", "lou", 4, "LOU_A04", (57,), 1500),
    # the second act: 58 is the last of the first one
    Slot(59, "Hose the Hoes", "lou2", 1, "LOU_B01", (61,), 300),
    Slot(60, "Robbing the Cradle", "lou2", 2, "LOU_B02", (59,), 300),
    Slot(61, "Jive Drive", "lan", 1, "LAN_B01", (58,), 0),
    Slot(62, "The Audition", "lan", 2, "LAN_B02", (61, 59), 750),
    Slot(63, "Caught as an Act", "lan", 4, "LAN_B04", (62, 69, 60, 70), 750),
    Slot(64, "Snitch Hitch", "lan", 5, "LAN_B05", (63,), 1000),
    Slot(65, "From Zero to Hero", "lan", 6, "LAN_B06", (64, 72), 3000),
    Slot(66, "Nice Package", "umb", 1, "UMB_B01", (61,), 750),
    Slot(67, "Balls", "umb", 2, "UMB_B02", (66,), 800),
    Slot(68, "Papi Don't Screech", "umb", 3, "UMB_B03", (67,), 1000),
    Slot(69, "Havana Good Time", "umb", 4, "UMB_B04", (68,), 1500),
    Slot(70, "Money for Nothing", "bry", 1, "BRY_B01", (62,), 1500),
    Slot(71, "Leap and Bound", "bry", 3, "BRY_B03", (70, 63), 1500),
    Slot(72, "The Bum Deal", "bry", 4, "BRY_B04", (71,), 0),
    # the third act: 65 is the last of the second one
    Slot(73, "The Mugshot Longshot", "men", 1, "MEN_C01", (85,), 0),
    Slot(74, "Hostile Takeover", "men", 2, "MEN_C02", (73,), 1000),
    Slot(75, "Unfriendly Competition", "men", 3, "MEN_C03", (74,), 1300),
    Slot(76, "High Wire", "men", 5, "MEN_C05", (75,), 1500),
    Slot(77, "Burning Bridges", "men", 6, "MEN_C06", (76, 89, 95), 0),
    Slot(78, "Accidents Will Happen", "ren", 1, "REN_C01", (84,), 850),
    Slot(79, "The Colonel's Coke", "ren", 2, "REN_C02", (78, 86), 850),
    Slot(80, "Kill Phil", "ren", 3, "REN_C03", (79,), 1000),
    Slot(81, "Say Cheese", "ren", 4, "REN_C04", (80,), 850),
    Slot(82, "Kill Phil: Part 2", "ren", 5, "REN_C05", (81, 94), 1500),
    Slot(83, "So Long Schlong", "ren", 6, "REN_C06", (82, 90), 1000),
    Slot(11, "In the Air Tonight", "ren", 7, "REN_C07", (83, 91, 98), 3000),
    Slot(84, "Brawn of the Dead", "lan2", 1, "LAN_C01", (65,), 850),
    Slot(85, "Blitzkrieg", "lan2", 3, "LAN_C03", (84, 78), 500),
    Slot(86, "Turn On, Tune In, Bug Out", "lan2", 4, "LAN_C04", (85, 74), 300),
    Slot(87, "Taking the Fall", "lan2", 5, "LAN_C05", (86, 93), 300),
    Slot(88, "White Lies", "lan2", 6, "LAN_C06", (87,), 1500),
    Slot(89, "Where It Hurts Most", "lan2", 7, "LAN_C07", (88,), 500),
    Slot(90, "Blitzkrieg Strikes Again", "lan2", 8, "LAN_C08", (89, 77), 700),
    Slot(91, "Lost and Found", "lan2", 9, "LAN_C09", (90,), 1500),
    Slot(92, "Light My Pyre", "lan2", 10, "LAN_C10", (91, 11), 2500),
    Slot(93, "Home's on the Range", "gon", 2, "GON_C02", (80,), 1000),
    Slot(94, "Purple Haze", "gon", 3, "GON_C03", (93,), 1000),
    Slot(95, "Farewell to Arms", "gon", 4, "GON_C04", (94, 97), 2500),
    Slot(96, "Steal the Deal", "dia", 1, "DIA_C01", (82,), 1500),
    Slot(97, "The Exchange", "dia", 2, "DIA_C02", (96,), 1750),
    Slot(98, "Domo Arigato Domestoboto", "dia", 3, "DIA_C03", (97, 90), 2000),
    Slot(99, "Over the Top", "dia", 4, "DIA_C04", (98, 92), 3000),
    Slot(100, "Last Stand", "dia", 5, "DIA_C05", (99,), 5000),
]
SLOT: Dict[int, Slot] = {s.number: s for s in SLOTS}
FIRST, LAST = 7, 100

# Slots that start somewhere else than their contact's usual place
SPOTS: Dict[int, Spot] = {
    61: Spot((-1383.42, -792.7, 14.66), 253.1, 46), 63: Spot((-1057.48, 1255.46, 9.02), 311.9),
    70: Spot((-601.45, 1224.78, 10.03), 267.5),
    81: Spot((-62.76, 961.78, 10.94), 214.9), 11: Spot((-129.87, -979.29, 11.06), 287.5),
    94: Spot((295.58, 757.6, 12.9), 49.6), 95: Spot((-378.69, -537.77, 17.39), 0.9),
}
RIDES: Dict[int, Tuple[float, float, float, float]] = {
    61: (-1445.7413, -826.1328, 14.4968, 49.45), 63: (-1047.345, 1276.8107, 8.5404, 181.45), 70: (-638.6342, 1172.0677, 10.7674, 237.58),
    81: (20.519, 971.6989, 10.6328, 172.86), 11: (-97.8891, -961.7418, 10.1756, 194.4), 94: (276.4294, 762.1486, 10.7702, 323.16),
    95: (-284.0605, -488.0216, 10.9142, 272.93)}


def spot(number: int) -> Spot:
    return SPOTS.get(number) or CONTACT[SLOT[number].contact].spot


def ride(number: int) -> Tuple[float, float, float, float]:
    return RIDES.get(number) or CONTACT[SLOT[number].contact].ride


def contact_slots(key: str) -> List[Slot]:
    """The slots of one contact in the order they come up."""
    return sorted((s for s in SLOTS if s.contact == key), key=lambda s: s.place)


# The order in which the shared "Progressive Mission" item opens the slots: the way the story is usually played.
# Every slot stands behind everything it needs, so the n-th item always opens a slot that can be started.
STORY_ORDER: Tuple[int, ...] = (
    7, 44, 45, 46, 50, 47, 51, 48, 52, 55, 53, 56, 54, 49, 57, 58,
    61, 59, 66, 60, 67, 62, 68, 70, 69, 63, 64, 71, 72, 65,
    84, 78, 85, 73, 74, 86, 75, 79, 76, 80, 93, 87, 81, 94, 88, 82, 89, 96, 97, 95, 77, 90, 91, 83, 98, 11, 92, 99, 100)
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


def act_slots(act: int) -> List[int]:
    return [s.number for s in SLOTS if CONTACT[s.contact].act == act]


# The slot that ends an act. The original starts the next one when everybody of this one is done
ACT_ENDS = {0: 58, 1: 65}


def check_table() -> None:
    """Fails loudly if the table contradicts itself."""
    story = [7, 11, *range(44, 101)]
    if sorted(SLOT) != story or sorted(STORY_ORDER) != story:
        raise ValueError("the table or the story order does not hold every slot once")
    for s in SLOTS:
        for n in s.needs:
            if STORY_PLACE[n] >= STORY_PLACE[s.number]:
                raise ValueError(f"slot {s.number} comes before slot {n}, which it needs")
        act = CONTACT[s.contact].act
        if act and not set(act_slots(act - 1)) <= everything_before(s.number):
            raise ValueError(f"slot {s.number} could open before its act")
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
    """How many items of which kind a marker asks for: ("story", 5) or ("phi", 2); ("", 0) for none.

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


# ---------------------------------------------------------------- where the original missions end
# (x, y, z, heading): the last place a mission sends the player to, or puts him. Missions that end wherever the
# last enemy falls get the place where that fight begins, those that end inside a house or on a roof the street before it.
ENDINGS: Dict[int, Tuple[float, float, float, float]] = {
    7: (-1653.8, -266.9, 15.4, 90.0),           # Fort Baxter
    44: (-810.7, -1184.4, 10.1, 290.0),         # the apartment in Little Havana
    45: (-1720.7, -277.3, 15.1, 0.0),
    46: (-695.0, -1565.0, 11.5, 30.0),          # Phil's depot
    47: (-1235.4, -278.9, 10.5, 90.0),
    48: (-728.7, -1510.9, 10.8, 0.0),
    49: (-687.3, -1567.9, 11.6, 30.0),
    50: (-947.5, -863.0, 12.2, 180.0),          # the trailer park
    51: (-931.9, -1088.4, 13.9, 0.0),
    52: (-950.4, -847.6, 12.2, 90.0),
    53: (-1157.2, -699.5, 10.6, 90.0),          # Stonewall J's
    54: (-959.1, 181.0, 9.6, 90.0),
    55: (-928.6, -813.4, 11.1, 169.3),
    56: (-864.3, -251.8, 10.7, 180.0),          # the street in front of Mary-Beth's apartment
    57: (-1086.9, 342.6, 10.2, 0.0),            # the compound
    58: (-930.8, -665.6, 11.3, 0.0),
    59: (-952.2, 181.4, 9.5, 270.0),
    60: (-864.3, -251.8, 10.7, 180.0),
    61: (-846.8, 1037.6, 15.8, 90.0),           # Lance's hotel
    62: (-880.5, 814.3, 9.7, 0.0),              # the film studio
    63: (-908.0, -1076.1, 13.7, 0.0),
    64: (-1737.2, -408.5, 14.1, 83.9),
    65: (-771.0, -883.2, 10.0, 263.7),
    66: (-749.7, -1364.3, 11.4, 0.0),
    67: (-1105.4, -412.7, 10.5, 190.0),         # Cafe Robina
    68: (-1169.2, -600.7, 11.2, 0.0),
    69: (-974.7, 79.6, 10.4, 0.0),
    70: (-1138.4, -235.2, 10.4, 270.0),
    71: (-753.9, -1156.8, 10.7, 0.0),
    72: (-895.2, 172.4, 8.4, 90.0),
    73: (-1052.5, -270.2, 10.4, 0.0),           # the printing works
    74: (522.3, 624.7, 11.1, 0.0),
    75: (623.1, -266.7, 13.8, 90.0),
    76: (-913.6, -658.8, 11.1, 0.0),            # the original ends on a roof, this is where its flight begins
    77: (-1186.6, -834.9, 13.5, 90.0),
    78: (-71.5, -1262.1, 10.5, 0.0),
    79: (-556.5, 594.0, 11.1, 180.0),
    80: (-169.0, -1119.5, 10.2, 0.0),           # Phil Collins's hotel
    81: (-4.0, 940.5, 9.9, 0.0),
    82: (-1063.0, 1248.7, 7.7, 140.0),          # the stadium
    83: (-110.0, -975.4, 10.5, 270.0),
    84: (-88.0, -1578.0, 10.3, 330.0),          # Lance's apartment on Ocean Beach
    85: (-962.2, 194.5, 8.7, 174.0),            # one of the businesses
    86: (-637.2, 781.9, 22.9, 0.0),
    87: (-718.7, 487.9, 8.7, 30.0),
    88: (-109.8, -1615.0, 9.1, 0.0),
    89: (-822.8, 1162.5, 10.1, 0.0),            # the Downtown hospital
    90: (-1151.6, -271.0, 10.3, 183.0),
    91: (-852.7, -299.5, 10.1, 0.0),
    92: (25.0, 1110.4, 16.3, 44.0),             # in front of the Mendez mansion
    93: (81.0, 586.8, 14.6, 90.0),
    94: (166.7, -941.7, 10.5, 0.0),
    95: (-1364.1, -1237.5, 17.9, 0.0),          # the airport
    96: (-378.9, -520.9, 11.7, 0.0),            # Diaz's mansion
    97: (-357.1, -534.0, 11.0, 0.0),
    98: (-378.0, -544.0, 16.3, 0.0),
    99: (-1714.8, -301.8, 14.6, 90.0),
    100: (-864.9, 1162.5, 10.1, 0.0),         # Downtown, below the tower
    11: (-1063.0, 1248.7, 7.7, 140.0),
}

HOSPITALS = ((-884.49, -470.41, 12.0774, 270.0), (-822.83, 1149.01, 11.3765, 0.0), (493.5, 703.1, 11.1, 90.0), (-135.5, -978.0, 10.5, 281.7))
POLICE = ((-872.66, -683.42, 10.177, 315.0), (-657.34, 762.18, 10.5616, 135.0), (508.9, 506.8, 10.3, 174.0), (398.8, -469.7, 10.7, 323.0))


def nearest(places, x: float, y: float) -> Tuple[float, float, float, float]:
    return min(places, key=lambda p: (p[0] - x) ** 2 + (p[1] - y) ** 2)


def island_at(x: float, y: float) -> int:
    """The small islands between the two big ones count to the beach. Downtown and the port reach further east than the rest."""
    edge = -214.0 if y > 413.0 else -253.0 if y < -899.0 else -748.0
    return MAINLAND if x < edge else BEACH


def _check_endings() -> None:
    if sorted(ENDINGS) != sorted(SLOT):
        raise ValueError("every mission needs a place where it ends")
    for number, (x, y, _, _) in ENDINGS.items():
        for n in SLOT:
            where = spot(n).where
            if (x - where[0]) ** 2 + (y - where[1]) ** 2 < 4.5 ** 2:
                raise ValueError(f"mission {number} would end on the marker of slot {n} and start the next one at once")


_check_endings()
