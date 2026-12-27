"""The story of Grand Theft Auto III as places to start missions ("slots") and what each one needs.

This one table is read twice: the patcher writes the mission markers of the disc from it, and the
Archipelago world takes its logic from it. So the game and the logic cannot disagree.

A slot is a marker of the original game ("Joey's third mission"). Its number is the number the original
mission has in MAIN.SCM. Which mission is played there is another matter: see `Shuffle` in options and
patching/missions.py.

`needs` was read in the disc's own scripts: the mission that starts a marker's script when it is passed.
"""
from typing import Dict, List, NamedTuple, Tuple

PORTLAND, STAUNTON, SHORESIDE = 1, 2, 3
ISLANDS = {PORTLAND: "Portland", STAUNTON: "Staunton Island", SHORESIDE: "Shoreside Vale"}


class Contact(NamedTuple):
    key: str
    name: str
    where: Tuple[float, float, float]   # where the player has to stand
    reach: Tuple[float, float, float]
    blip: Tuple[float, float, float]    # -100 hides the marker on the ground, as in the original
    sprite: int
    blip_variable: int                  # the game's own variable for the blip
    island: int
    phone: int = 0                      # the variable of the phone that rings, 0 for none
    area: Tuple[float, ...] = ()        # a second place that counts too
    heading: float = 0.0


CONTACTS: List[Contact] = [
    # On the Callahan Bridge, where the intro ends. The original shows no blip here; this one does, to find it again.
    Contact("start", "Callahan Bridge", (811.875, -939.9375, 35.75), (3.5, 3.5, 3.0), (811.875, -939.9375, 35.75), 7, 0, PORTLAND, heading=180.0),
    Contact("luigi", "Luigi", (892.75, -425.75, 13.875), (1.5, 2.0, 2.0), (892.75, -425.75, 13.875), 13, 211, PORTLAND, heading=90.0),
    Contact("marty", "Marty Chonks", (1224.5625, -840.25, 15.0), (1.0, 1.0, 2.0), (1224.5625, -840.25, 15.0), 0, 0, PORTLAND, phone=301),
    Contact("joey", "Joey Leone", (1191.6875, -870.0, 15.0), (1.0, 1.0, 2.0), (1191.6875, -870.0, -100.0), 10, 212, PORTLAND, heading=230.0),
    Contact("toni", "Toni Cipriani", (1219.75, -319.6875, 27.375), (1.0, 2.0, 2.0), (1219.5625, -321.0, 26.375), 19, 213, PORTLAND, heading=180.0),
    Contact("salvatore", "Salvatore Leone", (1455.6875, -187.25, 55.5625), (1.0, 1.0, 2.0), (1455.6875, -187.25, -100.0), 16, 214, PORTLAND,
            area=(1466.1875, -175.0, 50.0, 1452.875, -172.0625, 60.0, 11.5625), heading=180.0),
    Contact("eightball", "8-Ball (bombs)", (1272.1875, -92.875, 13.75), (1.0, 1.0, 2.0), (1272.1875, -92.875, -100.0), 7, 222, PORTLAND, heading=90.0),
    Contact("burro", "El Burro", (938.375, -230.5, 3.875), (1.0, 1.0, 2.0), (938.375, -230.5, -100.0), 8, 215, PORTLAND, phone=298),
    Contact("asuka", "Asuka Kasen", (523.6875, -639.0, 16.0625), (1.0, 4.5, 2.0), (523.6875, -643.0, 16.0625), 1, 216, STAUNTON, heading=180.0),
    Contact("kenji", "Kenji Kasen", (459.0625, -1413.0, 26.0625), (1.5, 1.5, 2.0), (459.0625, -1413.0, 26.0625), 11, 217, STAUNTON),
    Contact("ray", "Ray Machowski", (38.75, -725.375, 22.75), (1.1875, 1.1875, 2.0), (38.75, -725.375, -100.0), 15, 218, STAUNTON, heading=90.0),
    Contact("love", "Donald Love", (87.25, -1548.5625, 28.25), (2.0, 1.0, 2.0), (86.0625, -1548.6875, 28.25), 6, 219, STAUNTON, heading=90.0),
    Contact("courtney", "King Courtney", (120.6875, -272.0625, 16.0625), (1.0, 1.0, 2.0), (120.6875, -272.0625, 16.0625), 12, 220, STAUNTON, phone=302),
    Contact("maria", "Asuka's Building Site", (367.25, -328.0625, 19.5), (1.0, 1.0, 2.0), (366.9375, -328.0, 20.25), 1, 0, STAUNTON),
    Contact("dice", "D-Ice", (-443.5, -6.0625, 3.75), (1.0, 1.0, 2.0), (-443.5, -6.0625, 3.75), 9, 223, SHORESIDE, phone=309),
    Contact("catalina", "Catalina", (-362.75, 246.5, 60.0), (4.5, 4.5, 2.0), (-362.75, 245.875, 60.0), 3, 221, SHORESIDE, heading=180.0),
]
CONTACT: Dict[str, Contact] = {c.key: c for c in CONTACTS}


class Slot(NamedTuple):
    number: int
    name: str
    contact: str
    title: str               # the key of its title in the game's text
    record: str              # the key it is registered with when it is passed
    flags: Tuple[int, ...]   # the game's own "passed" variables; the first one says it all
    needs: Tuple[int, ...]   # the slots that have to be passed first
    money: int
    played_on: int           # the farthest island of the original mission


START_FLAG = -1  # slot 19 gets a new variable, because the safehouse door listens to the old one ($245)

SLOTS: List[Slot] = [
    Slot(15, "The Crook", "marty", "MEA1", "MEA1", (289,), (21,), 1000, 1),
    Slot(16, "The Thieves", "marty", "MEA2", "MEA2", (290,), (15,), 2000, 1),
    Slot(17, "The Wife", "marty", "MEA3", "MEA3", (291,), (16,), 2000, 1),
    Slot(18, "Her Lover", "marty", "MEA4", "MEA4", (292,), (17,), 4000, 1),
    Slot(19, "Give Me Liberty", "start", "AP_GML", "LM1", (START_FLAG,), (), 1500, 1),
    Slot(20, "Don't Spank Ma Bitch Up", "luigi", "LM2", "LM2", (249,), (19,), 4000, 1),
    Slot(21, "Drive Misty For Me", "luigi", "LM3", "LM3", (250,), (20,), 1000, 1),
    Slot(22, "Pump-Action Pimp", "luigi", "LM4", "LM4", (251,), (21,), 4000, 1),
    Slot(23, "The Fuzz Ball", "luigi", "LM5", "LM5", (252, 253), (22,), 4000, 1),
    Slot(24, "Mike Lips Last Lunch", "joey", "JM1", "JM1", (254,), (21,), 10000, 1),
    Slot(25, "Farewell 'Chunky' Lee Chong", "joey", "JM2", "JM2", (255,), (24,), 10000, 1),
    Slot(26, "Van Heist", "joey", "JM3", "JM3", (256,), (25,), 20000, 1),
    Slot(27, "Cipriani's Chauffeur", "joey", "JM4", "JM4", (257,), (26,), 3000, 1),
    Slot(28, "Dead Skunk In The Trunk", "joey", "JM5", "JM5", (258,), (27,), 10000, 1),
    Slot(29, "The Getaway", "joey", "JM6", "JM6", (259,), (28,), 30000, 1),
    Slot(30, "Taking Out The Laundry", "toni", "TM1", "TM1", (261,), (27,), 20000, 1),
    Slot(31, "The Pick-Up", "toni", "TM2", "TM2", (262,), (30,), 10000, 1),
    Slot(32, "Salvatore's Called A Meeting", "toni", "TM3", "TM3", (263,), (31,), 15000, 1),
    Slot(33, "Triads And Tribulations", "toni", "TM4", "TM4", (264,), (32, 35), 30000, 1),
    Slot(34, "Blow Fish", "toni", "TM5", "TM5", (265,), (33,), 30000, 1),
    Slot(35, "Chaperone", "salvatore", "FM1", "FM1", (267,), (32,), 10000, 1),
    Slot(36, "Cutting The Grass", "salvatore", "FM2", "FM2", (268,), (35,), 15000, 1),
    Slot(37, "Bomb Da Base: Act I", "salvatore", "FM21", "FM21", (269,), (36, 34), 0, 1),
    Slot(38, "Bomb Da Base: Act II", "eightball", "FM3", "FM3", (270,), (37,), 150000, 1),
    Slot(39, "Last Requests", "salvatore", "FM4", "FM4", (271,), (37, 38), 20000, 1),
    Slot(40, "Turismo", "burro", "DIAB1", "DIAB1", (278,), (26,), 10000, 1),
    Slot(41, "I Scream, You Scream", "burro", "DIAB2", "DIAB2", (279,), (40,), 6000, 1),
    Slot(42, "Trial By Fire", "burro", "DIAB3", "DIAB3", (280,), (41,), 10000, 1),
    Slot(43, "Big'N'Veiny", "burro", "DIAB4", "DIAB4", (281,), (42,), 20000, 1),
    Slot(44, "Sayonara Salvatore", "asuka", "AM1", "AM1", (316,), (39,), 25000, 2),
    Slot(45, "Under Surveillance", "asuka", "AM2", "AM2", (317,), (44,), 15000, 2),
    Slot(46, "Paparazzi Purge", "asuka", "AM3", "AM3", (318,), (45,), 10000, 2),
    Slot(47, "Payday For Ray", "asuka", "AM4", "AM4", (319,), (46,), 11000, 2),
    Slot(48, "Two-Faced Tanner", "asuka", "AM5", "AM5", (320,), (47,), 20000, 2),
    Slot(49, "Kanbu Bust-Out", "kenji", "KM1", "KM1", (329,), (45,), 30000, 2),
    Slot(50, "Grand Theft Auto", "kenji", "KM2", "KM2", (330,), (49,), 25000, 2),
    Slot(51, "Deal Steal", "kenji", "KM3", "KM3", (331,), (50,), 25000, 2),
    Slot(52, "Shima", "kenji", "KM4", "KM4", (332,), (51,), 10000, 2),
    Slot(53, "Smack Down", "kenji", "KM5", "KM5", (333,), (52,), 10000, 2),
    Slot(54, "Silence The Sneak", "ray", "RM1", "RM1", (322,), (47,), 30000, 2),
    Slot(55, "Arms Shortage", "ray", "RM2", "RM2", (323,), (54,), 10000, 2),
    Slot(56, "Evidence Dash", "ray", "RM3", "RM3", (324,), (55,), 10000, 2),
    Slot(57, "Gone Fishing", "ray", "RM4", "RM4", (325,), (56,), 15000, 2),
    Slot(58, "Plaster Blaster", "ray", "RM5", "RM5", (326,), (57,), 10000, 2),
    Slot(59, "Marked Man", "ray", "RM6", "RM6", (327,), (58, 62), 20000, 3),
    Slot(60, "Liberator", "love", "LOVE1", "LOVE1", (335,), (56,), 40000, 2),
    Slot(61, "Waka-Gashira Wipeout!", "love", "LOVE2", "LOVE2", (336,), (60,), 30000, 2),
    Slot(62, "A Drop In The Ocean", "love", "LOVE3", "LOVE3", (337,), (61,), 10000, 2),
    Slot(63, "Bling-Bling Scramble", "courtney", "YD1", "YD1", (339,), (44,), 10000, 2),
    Slot(64, "Uzi Rider", "courtney", "YD2", "YD2", (340,), (63,), 10000, 2),
    Slot(65, "Gangcar Round-Up", "courtney", "YD3", "YD3", (341,), (64,), 10000, 2),
    Slot(66, "Kingdom Come", "courtney", "YD4", "YD4", (342,), (65,), 10000, 2),
    Slot(67, "Grand Theft Aero", "love", "LOVE4", "LOVE4", (349,), (62,), 50000, 3),
    Slot(68, "Escort Service", "love", "LOVE5", "LOVE5", (350,), (67,), 40000, 3),
    Slot(69, "Decoy", "love", "LOVE6", "LOVE6", (351,), (68,), 35000, 3),
    Slot(70, "Love's Disappearance", "love", "LOVE7", "LOVE7", (352,), (69,), 0, 2),
    Slot(71, "Bait", "maria", "AS1", "AS1", (354,), (67,), 35000, 3),
    Slot(72, "Espresso-2-Go!", "maria", "AS2", "AS2", (355,), (71,), 40000, 3),
    Slot(73, "S.A.M.", "maria", "AS3", "AS3", (356,), (72,), 45000, 3),
    Slot(74, "Uzi Money", "dice", "HM_1", "HM_1", (359,), (62,), 10000, 3),
    Slot(75, "Toyminator", "dice", "HM_2", "HM_2", (360,), (74,), 10000, 3),
    Slot(76, "Rigged To Blow", "dice", "HM_3", "HM_3", (361,), (75,), 20000, 3),
    Slot(77, "Bullion Run", "dice", "HM_4", "HM_4", (362,), (76,), 25000, 3),
    Slot(78, "Rumble", "dice", "HM_5", "HM_5", (363,), (77,), 10000, 3),
    Slot(79, "The Exchange", "catalina", "CAT2", "CAT2", (368,), (73,), 0, 3),
]
SLOT: Dict[int, Slot] = {s.number: s for s in SLOTS}
FIRST, LAST = 19, 79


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
    19, 20, 21, 24, 25, 26, 15, 40, 27, 16, 22, 30, 41, 31, 17, 28, 32, 23, 42, 35, 33, 36, 29, 34, 18, 37, 43, 38, 39,
    44, 45, 63, 46, 49, 47, 64, 50, 54, 48, 55, 51, 65, 56, 60, 52, 57, 61, 66, 53, 58, 62,
    67, 74, 59, 68, 71, 75, 69, 72, 76, 70, 73, 77, 78, 79)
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
    if sorted(SLOT) != list(range(15, 80)) or sorted(STORY_ORDER) != sorted(SLOT):
        raise ValueError("the table or the story order does not hold every slot once")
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


check_table()


# ---------------------------------------------------------------- the gates
GATE_OFF, GATE_STORY, GATE_CONTACT = 0, 1, 2


def gate_need(mode: int, number: int, free: int = 1) -> Tuple[str, int]:
    """How many items of which kind a marker asks for: ("story", 5) or ("joey", 2); ("", 0) for none.

    free: how many slots are open without an item in story mode. In contact mode only slot 19 is free."""
    if mode == GATE_STORY:
        count = STORY_PLACE[number] + 1 - free
        return ("story", count) if count > 0 else ("", 0)
    if mode == GATE_CONTACT and number != 19:
        s = SLOT[number]
        return s.contact, [x.number for x in contact_slots(s.contact)].index(number) + 1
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
# (x, y, z of the ground, heading). Read in the scripts: the last place a mission sends the player to, or puts him.
# Missions that end wherever the last enemy falls get the place where that fight begins.
ENDINGS: Dict[int, Tuple[float, float, float, float]] = {
    15: (1156.0, 38.0, -100.0, 180.0),          # the car crusher
    16: (1195.5625, -805.0, 13.6875, 180.0),    # the Bitchin' Dog Food factory
    17: (1205.6875, -789.1875, 13.875, 180.0),
    18: (1217.0, -794.0, 13.875, 180.0),
    19: (904.0, -426.0, 14.0, 90.0),            # Luigi's club
    20: (1089.5, -581.0, -100.0, 180.0),   # the garage for the car
    21: (1194.0, -872.5, 14.0, 230.0),          # Joey's garage
    22: (1065.0625, -398.5625, 14.9375, 90.0),  # Ammu-Nation
    23: (1003.0, -882.0, 13.75, 0.0),           # the old school hall
    24: (1345.0, -462.0, 49.0, 90.0),           # behind the bistro's hill
    25: (926.0, -686.0, 13.875, 90.0),          # Chunky's noodle stand
    26: (1445.0, -811.5, 10.875, 0.0),          # the lock-up in the harbour
    27: (1217.5, -328.75, 25.0, 180.0),         # Momma's restaurant
    28: (1156.0, 38.0, -100.0, 180.0),
    29: (1087.0, -226.0, -100.0, 0.0),          # the robbers' hideout
    30: (904.0, -579.0, -100.0, 0.0),           # the laundry vans' round
    31: (1219.5, -326.0, -100.0, 180.0),
    32: (1454.5625, -189.5, 55.0, 180.0),       # Salvatore's garden
    33: (946.0, -1076.0, -100.0, 90.0),        # the fish factory
    34: (946.0, -1076.0, -100.0, 90.0),
    35: (1443.5625, -188.25, 55.0, 90.0),
    36: (1475.0, -885.0, -100.0, 0.0),          # the harbour
    37: (1451.5, -190.0, 55.0, 180.0),
    38: (1526.5, -894.75, -100.0, 0.0),         # the ship
    39: (515.0625, -650.875, 16.0, 180.0),      # Staunton Island, by Asuka's condo
    40: (1050.0, -931.0, -100.0, 90.0),         # the end of the race
    41: (1219.6875, -1137.1875, -100.0, 0.0),   # the gang's warehouse
    42: (936.0, -836.0, 14.0, 90.0),            # Chinatown
    43: (978.25, -442.6875, 13.875, 90.0),
    44: (899.0, -426.1875, 13.875, 270.0),   # in front of Luigi's club
    45: (64.0, -1395.0, 25.25, 0.0),
    46: (535.0, -648.0, -100.0, 180.0),
    47: (39.0, -723.5, 22.0, 90.0),             # the park toilets
    48: (414.5, -1378.5, 25.5625, 180.0),       # the casino
    49: (105.5625, -1292.625, 25.125, 0.0),     # the dojo
    50: (372.0, -507.0, 25.0625, 90.0),         # the garage in Newport
    51: (426.75, -1486.375, 17.625, 0.0),
    52: (426.75, -1486.375, 17.625, 0.0),
    53: (41.0, -880.0, -100.0, 0.0),            # Belleville Park
    54: (372.0, -437.5, 21.0625, 90.0),         # the witness' hideout
    55: (137.0, 180.0, 10.5, 0.0),              # Phil Cassidy's army surplus
    56: (49.0625, -1550.5, -100.0, 90.0),
    57: (1588.0, -620.0, -100.0, 180.0),        # the lighthouse
    58: (176.0, -20.0, 16.0, 0.0),            # Carson hospital
    59: (230.1875, -996.4375, 21.0, 0.0),     # Ray's lock-up
    60: (49.0625, -1550.5, -100.0, 90.0),       # Love Media
    61: (260.0, -560.0, -100.0, 90.0),          # below the car park
    62: (81.25, -1548.875, 27.375, 90.0),
    63: (78.0, 50.0, -100.0, 180.0),
    64: (231.0, -531.0, -100.0, 0.0),
    65: (260.0, -790.0, -100.0, 0.0),           # Courtney's garage
    66: (-110.0, -1452.0, -100.0, 270.0),       # the car park in Bedford Point
    67: (81.25, -1548.875, 27.375, 90.0),
    68: (-1026.0, -73.5, -100.0, 0.0),          # the compound in Pike Creek
    69: (-1026.0, -73.5, -100.0, 0.0),
    70: (82.4375, -1548.4375, 28.0, 90.0),
    71: (-1185.0, 85.0, -100.0, 180.0),         # Cartel territory
    72: (-1255.0, -108.0, -100.0, 0.0),
    73: (373.75, -327.25, 17.1875, 270.0),      # the building site
    74: (-442.25, -14.0, -100.0, 90.0),         # Wichita Gardens
    75: (-682.0, 71.0, -100.0, 180.0),
    76: (-682.0, 71.0, -100.0, 180.0),          # D-Ice's garage
    77: (-845.0, -169.5, 32.75, 90.0),
    78: (-230.0, 262.0, -100.0, 180.0),         # the airstrip
    79: (-666.75, -1.75, -100.0, 180.0),        # the last hideout
}


def island_at(x: float, y: float) -> int:
    if x > 617.0:
        return PORTLAND
    return STAUNTON if x > -200.0 or (x > -285.0 and y < 0.0) else SHORESIDE


def _check_endings() -> None:
    if sorted(ENDINGS) != sorted(SLOT):
        raise ValueError("every mission needs a place where it ends")
    for number, (x, y, _, _) in ENDINGS.items():
        for c in CONTACTS:
            if abs(x - c.where[0]) <= c.reach[0] + 0.5 and abs(y - c.where[1]) <= c.reach[1] + 0.5:
                raise ValueError(f"mission {number} would end on the marker of {c.name} and start the next one at once")


_check_endings()
