"""The story of Grand Theft Auto: Vice City as places to start missions ("slots") and what each one needs.

This one table is read twice: the patcher writes the mission markers of the disc from it, and the
Archipelago world takes its logic from it. So the game and the logic cannot disagree.

A slot is a marker of the original game ("Diaz's third mission"). Its number is the number the original
mission has in MAIN.SCM. Which mission is played there is another matter: see `Shuffle` in options and
patching/missions.py.

`needs` was read in the disc's own scripts: the marker scripts, the telephone script that starts them,
and what every mission does when it is passed.
"""
from typing import Dict, List, NamedTuple, Tuple

BEACH, MAINLAND = 1, 2
ISLANDS = {BEACH: "Vice City Beach", MAINLAND: "Mainland"}
OUTSIDE, HOTEL, MANSION, MALIBU = 0, 1, 2, 17     # the numbers the game gives its interiors


class Spot(NamedTuple):
    """Where the player has to stand to start a mission."""
    where: Tuple[float, float, float]
    reach: Tuple[float, float, float] = (1.5, 2.0, 2.0)
    heading: float = 0.0
    inside: int = OUTSIDE
    phone: int = 0           # the game's variable of the phone that rings, 0 for none


class Contact(NamedTuple):
    key: str
    name: str
    sprite: int
    blip_variable: int       # the game's own variable for the blip
    island: int
    spot: Spot
    ride: Tuple[float, float, float, float] = ()    # where the taxi drops the player who failed here


CONTACTS: List[Contact] = [
    Contact("hotel", "Ocean View Hotel", 19, 221, BEACH, Spot((209.5, -1288.9, 12.4), (1.4, 1.8, 1.5), 100.0, inside=HOTEL)),
    Contact("lawyer", "Ken Rosenberg", 9, 223, BEACH, Spot((119.2, -826.9, 9.7), (1.2, 1.2, 2.0), 60.0), (110.6, -824.2, 9.6, 327.9)),
    Contact("cortez", "Colonel Cortez", 6, 228, BEACH, Spot((-246.6, -1360.5, 7.3), heading=90.0), (-163.0, -1439.4, 9.0, 201.5)),
    Contact("diaz", "Ricardo Diaz", 7, 234, MAINLAND, Spot((-378.5, -551.3, 18.2), (2.0, 2.0, 2.0), 180.0), (-288.2, -487.5, 9.8, 275.0)),
    Contact("kent", "Kent Paul", 8, 241, BEACH, Spot((491.0, -77.7, 10.4), heading=45.0), (512.6, -74.9, 9.6, 189.2)),
    Contact("avery", "Avery Carrington", 4, 243, BEACH, Spot((257.1, -231.7, 10.0), heading=270.0), (252.8, -230.9, 9.9, 333.9)),
    Contact("malibu", "Malibu Club", 13, 247, BEACH, Spot((463.9, -58.5, 10.5), heading=30.0, inside=MALIBU), (512.6, -74.9, 9.6, 189.2)),
    Contact("phil", "Phil Cassidy", 10, 253, MAINLAND, Spot((-1101.1, 343.2, 10.2), (1.5, 1.0, 2.0), 0.0), (-1004.5, 311.1, 9.9, 155.7)),
    Contact("film", "InterGlobal Films", 15, 256, MAINLAND, Spot((-69.4, 932.7, 9.9), heading=90.0), (21.5, 966.3, 9.5, 172.7)),
    Contact("estate", "Vercetti Estate", 29, 265, MAINLAND, Spot((-378.3, -579.8, 24.5), heading=180.0, inside=MANSION), (-288.2, -487.5, 9.8, 275.0)),
    Contact("print", "Print Works", 24, 271, MAINLAND, Spot((-1062.6, -278.8, 11.0), heading=90.0), (-1045.7, -292.5, 9.8, 97.6)),
    Contact("bikers", "Mitch Baker", 11, 274, MAINLAND, Spot((-597.3, 652.9, 10.0), heading=180.0), (-609.7, 658.9, 9.9, 279.4)),
    Contact("cubans", "Umberto Robina", 14, 278, MAINLAND, Spot((-1170.0, -606.9, 10.6), (2.0, 2.2, 3.0), 180.0), (-1173.5, -599.6, 10.2, 277.1)),
    Contact("haitians", "Auntie Poulet", 17, 283, MAINLAND, Spot((-962.4, 143.0, 8.2), heading=0.0), (-957.9, 122.8, 8.3, 356.9)),
    Contact("lovefist", "Love Fist", 23, 287, MAINLAND, Spot((-875.5, 1159.3, 10.2), heading=90.0), (-860.7, 1169.9, 10.0, 185.5)),
    Contact("phones", "Mr. Black (payphones)", 30, 297, BEACH, Spot((36.798, -1024.404, 9.451), (1.0, 1.0, 2.0), 180.0, phone=292)),
    Contact("cabs", "Kaufman Cabs", 22, 306, MAINLAND, Spot((-1003.1, 207.0, 10.0), (2.0, 2.0, 2.0), 166.6), (-1020.8, 191.1, 10.5, 350.0)),
]
CONTACT: Dict[str, Contact] = {c.key: c for c in CONTACTS}
BY_CAR = {"cabs"}       # the player may come in a car here


class Slot(NamedTuple):
    number: int
    name: str
    contact: str
    title: str               # the key of its title in the game's text; it is registered with it too
    flag: int                # the game's own "passed" variable
    needs: Tuple[int, ...]   # the slots that have to be passed first
    money: int
    buy: int = 0             # the property that has to be bought first (the number of its purchase mission)


SLOTS: List[Slot] = [
    Slot(2, "An Old Friend", "hotel", "INT_B", 222, (), 0),
    Slot(3, "The Party", "lawyer", "LAW_1", 224, (2,), 100),
    Slot(4, "Back Alley Brawl", "lawyer", "LAW_2", 225, (3,), 200),
    Slot(5, "Jury Fury", "lawyer", "LAW_3", 226, (4,), 400),
    Slot(6, "Riot", "lawyer", "LAW_4", 227, (5,), 1000),
    Slot(7, "Treacherous Swine", "cortez", "COL_1", 229, (6,), 250),
    Slot(8, "Mall Shootout", "cortez", "COL_2", 230, (7,), 500),
    Slot(9, "Guardian Angels", "cortez", "COL_3", 231, (8,), 1000),
    Slot(10, "Sir, Yes Sir!", "cortez", "COL_4", 232, (9, 13), 2000),
    Slot(11, "All Hands On Deck!", "cortez", "COL_5", 233, (10, 17), 5000),
    Slot(12, "The Chase", "diaz", "COK_1", 235, (9,), 1000),
    Slot(13, "Phnom Penh '86", "diaz", "COK_2", 236, (12,), 2000),
    Slot(14, "The Fastest Boat", "diaz", "COK_3", 237, (13,), 4000),
    Slot(15, "Supply & Demand", "diaz", "COK_4", 238, (14,), 10000),
    Slot(16, "Rub Out", "diaz", "ASS_1", 239, (15, 17), 50000),
    Slot(17, "Death Row", "kent", "KENT_1", 242, (15, 10), 0),
    Slot(18, "Four Iron", "avery", "TEX_1", 244, (6,), 500),
    Slot(19, "Demolition Man", "avery", "TEX_3", 245, (18,), 1000),
    Slot(20, "Two Bit Hit", "avery", "TEX_2", 246, (19, 13), 2500),
    Slot(21, "No Escape?", "malibu", "BANK_1", 248, (31,), 1000, buy=41),
    Slot(22, "The Shootist", "malibu", "BANK_2", 249, (21,), 2000),
    Slot(23, "The Driver", "malibu", "BANK_3", 250, (22,), 3000),
    Slot(24, "The Job", "malibu", "BANK_4", 251, (23,), 50000),
    Slot(25, "Gun Runner", "phil", "PHIL_1", 254, (24,), 2000),
    Slot(26, "Boomshine Saigon", "phil", "PHIL_2", 255, (25,), 4000),
    Slot(27, "Recruitment Drive", "film", "PORN_1", 257, (31,), 1000, buy=38),
    Slot(28, "Dildo Dodo", "film", "PORN_2", 258, (27,), 2000),
    Slot(29, "Martha's Mug Shot", "film", "PORN_3", 259, (28,), 4000),
    Slot(30, "G-spotlight", "film", "PORN_4", 260, (29,), 8000),
    Slot(31, "Shakedown", "estate", "BUD_1", 266, (16,), 2000),
    Slot(32, "Bar Brawl", "estate", "BUD_2", 267, (31,), 4000),
    Slot(33, "Cop Land", "estate", "BUD_3", 268, (32,), 10000),
    Slot(34, "Spilling the Beans", "print", "CNT_1", 272, (31,), 2000, buy=36),
    Slot(35, "Hit the Courier", "print", "CNT_2", 273, (34,), 5000),
    Slot(51, "Cap the Collector", "print", "CAP_1", 269, (35, 33), 30000),
    Slot(52, "Keep your Friends Close...", "estate", "FIN_1", 270, (33, 51), 30000),
    Slot(53, "Alloy Wheels of Steel", "bikers", "BIKE_1", 275, (63,), 1000),
    Slot(54, "Messing with the Man", "bikers", "BIKE_2", 276, (53,), 2000),
    Slot(55, "Hog Tied", "bikers", "BIKE_3", 277, (54,), 4000),
    Slot(56, "Stunt Boat Challenge", "cubans", "CUB_1", 279, (20,), 1000),
    Slot(57, "Cannon Fodder", "cubans", "CUB_2", 280, (56,), 2000),
    Slot(58, "Naval Engagement", "cubans", "CUB_3", 281, (57,), 4000),
    Slot(59, "Trojan Voodoo", "cubans", "CUB_4", 282, (58, 62), 10000),
    Slot(60, "Juju Scramble", "haitians", "HAT_1", 284, (56,), 1000),
    Slot(61, "Bombs Away!", "haitians", "HAT_2", 285, (60,), 2000),
    Slot(62, "Dirty Lickin's", "haitians", "HAT_3", 286, (61,), 5000),
    Slot(63, "Love Juice", "lovefist", "ROCK_1", 288, (16,), 2000),
    Slot(64, "Psycho Killer", "lovefist", "ROCK_2", 289, (63,), 4000),
    Slot(65, "Publicity Tour", "lovefist", "ROCK_3", 290, (64, 55), 8000),
    Slot(67, "Road Kill", "phones", "JOB_1", 298, (5,), 500),
    Slot(68, "Waste the Wife", "phones", "JOB_2", 299, (67, 8), 2000),
    Slot(69, "Autocide", "phones", "JOB_3", 300, (68, 14), 4000),
    Slot(70, "Check Out at the Check In", "phones", "JOB_4", 301, (69, 31), 8000),
    Slot(71, "Loose Ends", "phones", "JOB_5", 302, (70, 22), 16000),
    Slot(72, "V.I.P.", "cabs", "TAXI_1", 308, (31,), 1000, buy=40),
    Slot(73, "Friendly Rivalry", "cabs", "TAXI_2", 309, (72,), 2000),
    Slot(74, "Cabmaggedon", "cabs", "TAXI_3", 310, (73,), 5000),
]
SLOT: Dict[int, Slot] = {s.number: s for s in SLOTS}
FIRST, LAST = 2, 52

# Slots that start somewhere else than their contact's usual place
SPOTS: Dict[int, Spot] = {
    16: Spot((-244.6, -491.3, 10.6), (2.0, 2.0, 2.0), 90.0),
    32: Spot((-397.4, -561.3, 18.7), heading=90.0, inside=MANSION),
    33: Spot((-348.5, -541.8, 16.4), heading=0.0),
    68: Spot((482.529, 244.276, 10.09), (1.0, 1.0, 2.0), 180.0, phone=293),
    69: Spot((38.244, -1024.251, 9.451), (1.0, 1.0, 2.0), 180.0, phone=294),
    70: Spot((-1481.872, -825.305, 13.878), (1.0, 1.0, 2.0), 90.0, phone=295),
    71: Spot((-978.015, -530.704, 9.951), (1.0, 1.0, 2.0), 90.0, phone=296),
}


# where the player comes out of the houses with markers in them
DOORS = {HOTEL: (240.8, -1278.3, 10.9, 270.0), MALIBU: (493.1, -82.4, 9.8, 220.0), MANSION: (-377.06, -545.43, 16.0, 345.0)}


def spot(number: int) -> Spot:
    return SPOTS.get(number) or CONTACT[SLOT[number].contact].spot


# ---------------------------------------------------------------- the businesses
class Property(NamedTuple):
    number: int              # of the mission that is played when it is bought
    key: str
    name: str
    price: int
    price_variable: int
    needs: int               # the slot after which it is for sale, 0 for "from the start"


PROPERTIES: List[Property] = [
    Property(36, "print", "Print Works", 70000, 635, 31),
    Property(37, "sunshine", "Sunshine Autos", 50000, 625, 31),
    Property(38, "film", "InterGlobal Films", 60000, 630, 31),
    Property(39, "icecream", "Cherry Popper Ice Creams", 20000, 609, 31),
    Property(40, "cabs", "Kaufman Cabs", 40000, 620, 31),
    Property(41, "malibu", "Malibu Club", 120000, 639, 31),
    Property(42, "boatyard", "Boatyard", 10000, 604, 31),
    Property(43, "strip", "Pole Position Club", 30000, 614, 31),
    Property(44, "elswanko", "El Swanko Casa", 8000, 661, 0),
    Property(45, "links", "Links View Apartment", 6000, 653, 0),
    Property(46, "hyman", "Hyman Condo", 14000, 665, 0),
    Property(47, "ocean", "Ocean Heights Apartment", 7000, 657, 0),
    Property(48, "washington", "1102 Washington Street", 3000, 650, 0),
    Property(49, "vicepoint", "3321 Vice Point", 2500, 647, 0),
    Property(50, "skumole", "Skumole Shack", 1000, 644, 0),
]
PROPERTY: Dict[int, Property] = {p.number: p for p in PROPERTIES}

# Cap the Collector waits until seven businesses pay, the print works and the estate among them. These four only need
# to be bought and worked for; each of the three others is a row of missions. So one of those three has to be done.
BUSINESSES_NEEDED = 7
EASY_BUSINESSES = ("sunshine", "icecream", "boatyard", "strip")
BUSINESS_SLOTS = (24, 30, 74)
COLLECTOR = 51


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
    2, 3, 4, 5, 6, 7, 8, 18, 67, 9, 12, 68, 19, 13, 20, 10, 14, 69, 15, 17, 16,
    56, 11, 31, 60, 63, 32, 57, 21, 53, 34, 61, 33, 72, 22, 27, 64, 54, 62, 73, 58,
    23, 35, 28, 70, 55, 59, 74, 29, 24, 65, 71, 25, 30, 26, 51, 52)
STORY_PLACE: Dict[int, int] = {number: place for place, number in enumerate(STORY_ORDER)}


def everything_before(number: int) -> frozenset:
    """All slots that have to be passed before this one can start (for the collector: whichever business it is)."""
    seen, left = set(), list(SLOT[number].needs)
    while left:
        n = left.pop()
        if n not in seen:
            seen.add(n)
            left += SLOT[n].needs
    return frozenset(seen)


def ways(number: int) -> List[frozenset]:
    """Every smallest set of slots that opens this one. Only the collector (and what follows) has more than one."""
    before = everything_before(number)
    if number != COLLECTOR and COLLECTOR not in before:
        return [before]
    return [before | {n} | everything_before(n) for n in BUSINESS_SLOTS]


def check_table() -> None:
    """Fails loudly if the table contradicts itself."""
    if sorted(SLOT) != [*range(2, 36), *range(51, 66), *range(67, 75)] or sorted(STORY_ORDER) != sorted(SLOT):
        raise ValueError("the table or the story order does not hold every slot once")
    for s in SLOTS:
        for n in s.needs + (BUSINESS_SLOTS if s.number == COLLECTOR else ()):
            if STORY_PLACE[n] >= STORY_PLACE[s.number]:
                raise ValueError(f"slot {s.number} comes before slot {n}, which it needs")
        if s.buy and PROPERTY[s.buy].needs not in everything_before(s.number):
            raise ValueError(f"slot {s.number} needs a property that is not for sale yet")
    for c in CONTACTS:
        row = contact_slots(c.key)
        if not row:
            raise ValueError(f"{c.name} has no slot")
        for a, b in zip(row, row[1:]):
            if a.number not in everything_before(b.number):
                raise ValueError(f"{c.name}: slot {b.number} could open together with {a.number}")


check_table()


# ---------------------------------------------------------------- the gates
GATE_OFF, GATE_STORY, GATE_CONTACT = 0, 1, 2


def gate_need(mode: int, number: int, free: int = 1) -> Tuple[str, int]:
    """How many items of which kind a marker asks for: ("story", 5) or ("diaz", 2); ("", 0) for none.

    free: how many slots are open without an item in story mode. In contact mode only the first slot is free, so its contact
    has one item less than slots."""
    if mode == GATE_STORY:
        count = STORY_PLACE[number] + 1 - free
        return ("story", count) if count > 0 else ("", 0)
    if mode == GATE_CONTACT and number != FIRST:
        s = SLOT[number]
        return s.contact, [x.number for x in contact_slots(s.contact) if x.number != FIRST].index(number) + 1
    return "", 0


def gate_needs(mode: int, number: int, free: int = 1) -> List[Dict[str, int]]:
    """What the logic asks for: the marker's own gate and the gates of everything that has to be passed before it.
    A list of ways; one of them is enough."""
    found: List[Dict[str, int]] = []
    for way in ways(number):
        out: Dict[str, int] = {}
        for n in (number, *way):
            kind, count = gate_need(mode, n, free)
            if kind:
                out[kind] = max(out.get(kind, 0), count)
        if out not in found:
            found.append(out)
    return found


# ---------------------------------------------------------------- where the original missions end
# (x, y, z, heading): the last place a mission sends the player to, or puts him. Missions that end wherever the
# last enemy falls get the place where that fight begins. Those that end inside get the door.
ENDINGS: Dict[int, Tuple[float, float, float, float]] = {
    2: (240.8, -1278.3, 10.9, 270.0),        # the Ocean View Hotel
    3: (102.6, -1479.6, 10.3, 0.0),          # the Pole Position Club
    4: (240.8, -1278.3, 10.9, 270.0),        # the Ocean View Hotel
    5: (202.7, -1016.4, 10.4, 180.0),        # the second juror's car
    6: (289.6, -318.2, 12.0, 0.0),           # Spand Express
    7: (490.9, 30.0, 10.9, 270.0),           # behind the Malibu
    8: (-232.6, -1359.2, 8.1, 90.0),         # the Colonel's yacht
    9: (460.7, -488.9, 11.1, 180.0),         # the car park of the deal
    10: (-1062.8, -476.2, 11.1, 0.0),        # the lock-up for the tank
    11: (11.1, 868.9, 10.9, 90.0),
    12: (34.0, 1074.3, 12.8, 180.0),         # the thief's hideout
    13: (-378.5, -537.3, 17.3, 0.0),         # Diaz' garden
    14: (-379.5, -646.2, 10.4, 180.0),       # his jetty
    15: (-379.5, -646.2, 10.4, 180.0),
    16: (-377.06, -545.43, 16.0, 345.0),     # the front door of the mansion
    17: (-825.2, 1164.8, 11.0, 180.0),       # the hospital in Downtown
    18: (133.5, 568.8, 15.5, 90.0),          # the golf course
    19: (226.1, -352.4, 10.9, 0.0),          # the building site
    20: (-970.0, 426.1, 10.8, 180.0),        # the funeral parlour
    21: (-829.2, -900.2, 11.1, 345.0),       # Cam Jones' hideout
    22: (-667.8, 1210.0, 10.3, 140.0),       # the shooting range
    23: (513.8, -73.9, 10.6, 180.0),
    24: (-826.6, -902.4, 11.1, 345.0),
    25: (-672.5, 961.6, 11.3, 0.0),
    26: (-1182.6, -664.2, 11.5, 270.0),      # the old army surgeon
    27: (-53.8, 941.7, 10.5, 270.0),         # the film studio
    28: (-342.8, 1087.5, 20.2, 180.0),
    29: (-53.6, 943.7, 10.9, 270.0),
    30: (-353.0, 990.0, 44.4, 102.5),        # the roof with the spotlight
    31: (379.3, 991.4, 17.0, 180.0),         # the door of the North Point Mall
    32: (395.0, -746.4, 10.9, 90.0),         # the Front Page
    33: (-379.2, -532.4, 17.3, 0.0),
    34: (-1055.6, -281.9, 11.3, 270.0),      # the print works
    35: (-1054.4, -281.9, 11.3, 270.0),
    51: (-753.4, 57.6, 11.1, 180.0),
    52: (-379.2, -532.4, 17.3, 0.0),
    53: (-595.5, 664.1, 10.6, 0.0),          # the Greasy Chopper
    54: (-611.0, 660.5, 10.9, 90.0),
    55: (-595.7, 658.5, 11.1, 0.0),
    56: (-73.7, 83.3, 9.7, 180.0),
    57: (-1160.2, -603.7, 11.6, 0.0),        # the Cafe Robina
    58: (-1160.5, -603.7, 11.6, 0.0),
    59: (-1133.0, 38.4, 18.2, 180.0),        # the Haitians' factory
    60: (-962.4, 138.5, 9.2, 180.0),         # Auntie Poulet's hut
    61: (-809.4, -162.1, 11.2, 0.0),
    62: (-909.9, 90.1, 16.0, 180.0),
    63: (-868.4, 1165.9, 11.1, 270.0),       # the recording studio
    64: (-860.6, 764.6, 10.9, 0.0),
    65: (-885.4, 1054.5, 13.6, 0.0),
    67: (-75.2, -1035.8, 10.3, 270.0),
    68: (423.2, 51.5, 11.2, 270.0),
    69: (-9.8, -1564.4, 10.3, 0.0),
    70: (-676.8, 1196.4, 11.1, 180.0),
    71: (-1369.0, -1258.0, 18.1, 0.0),       # the airport
    72: (-1431.7, -832.9, 14.1, 90.0),
    73: (-791.2, -12.6, 11.1, 180.0),
    74: (-1072.2, -1292.6, 11.3, 0.0),
}

HOSPITALS = ((493.5, 703.1, 11.1, 90.0), (-108.3, -974.4, 9.4, 283.9), (-822.7, 1157.9, 10.1, 4.0), (-885.2, -470.4, 12.1, 276.0))
POLICE = ((508.9, 506.8, 10.3, 174.0), (398.8, -469.7, 10.7, 323.0), (-659.5, 760.4, 10.5, 133.0), (-871.9, -682.3, 10.2, 328.1))


def nearest(places, x: float, y: float) -> Tuple[float, float, float, float]:
    return min(places, key=lambda p: (p[0] - x) ** 2 + (p[1] - y) ** 2)


def island_at(x: float, y: float) -> int:
    """Starfish Island counts as mainland and Prawn Island, in the north, as beach."""
    return BEACH if x > -60.0 or (y < -700.0 and x > -560.0) or (y > 700.0 and x > -300.0) else MAINLAND


def _check_endings() -> None:
    if sorted(ENDINGS) != sorted(SLOT):
        raise ValueError("every mission needs a place where it ends")
    for number, (x, y, z, _) in ENDINGS.items():
        for n in SLOT:
            s = spot(n)
            if all(abs(a - b) <= r + 0.5 for a, b, r in zip((x, y, z), s.where, s.reach)):
                raise ValueError(f"mission {number} would end on the marker of slot {n} and start the next one at once")


_check_endings()
