"""The story of Grand Theft Auto: San Andreas as places to start missions ("slots") and what each one needs.

This one table is read twice: the patcher writes the mission markers of the disc from it, and the
Archipelago world takes its logic from it. So the game and the logic cannot disagree.

A slot is a marker of the original game ("Sweet's third mission"). Its number is the number the original
mission has in MAIN.SCM. Which mission is played there is another matter: see `Shuffle` in options and
patching/missions.py.

Three things are not one marker, one mission in the original:
  * "Wu Zi Mu" and "Farewell, my love..." share the number 48. The second one is 148 here.
  * "High Stakes, Low-rider" (36) and the two races above are a cutscene or a drive and then a race (mission 35).
  * "End Of The Line" is three missions, 110 to 112.
Not slots: "First Date" (40, the way into the dating game), the driving school (71) and the pilot school (83);
these are checks of their own.

`needs` was read in the disc's own scripts: the marker scripts, the telephone scripts that open them,
and what every mission does when it is passed.
"""
from typing import Dict, List, NamedTuple, Tuple

LOS_SANTOS, COUNTRY, SAN_FIERRO, DESERT, LAS_VENTURAS = 1, 2, 3, 4, 5
REGIONS = {LOS_SANTOS: "Los Santos", COUNTRY: "The Countryside", SAN_FIERRO: "San Fierro", DESERT: "The Desert",
           LAS_VENTURAS: "Las Venturas"}
OUTSIDE, DRAGONS, CALIGULA = 0, 10, 1       # the areas markers are in; the game's own numbers


class Spot(NamedTuple):
    """Where the player has to stand to start a mission."""
    where: Tuple[float, float, float]
    reach: Tuple[float, float, float] = (1.2, 1.2, 2.0)
    heading: float = 0.0
    inside: int = OUTSIDE
    scene: int = 0x195d0        # the routine of the main script that shows how CJ walks in; this one only fades


class Contact(NamedTuple):
    key: str
    name: str
    icon: int                   # the game's variable that holds the number of the picture on the map
    blip_variable: int          # the game's own variable for the mark on the map
    region: int
    spot: Spot


# the marker scenes
_CJ, _SWEET, _RYDER, _SMOKE, _CRASH, _LOC, _PARTY, _CESAR = 0x16206, 0x162ba, 0x1636c, 0x1641e, 0x164be, 0x16570, 0x16610, 0x166b0
_TRUTH1, _TRUTH2, _GARAGE, _WANG, _WOOZIE, _CASINO, _HEIST, _FISH = 0x1671f, 0x167bf, 0x1685f, 0x168ff, 0x1699f, 0x16a3f, 0x16adf, 0x16b7f
_JIZZY, _RANCH, _AIRFIELD, _SALVATORE, _MANSION, _ZERO, _CABIN = 0x16c1f, 0x16cbf, 0x16dce, 0x16e3d, 0x16edd, 0x16f7d, 0x10245

_AT_SWEET = Spot((2515.07, -1673.98, 12.71), heading=60.0, scene=_SWEET)
_AT_PINE = Spot((-2043.34, -2525.99, 29.62), heading=50.0)
_AT_GARAGE = Spot((-2030.4, 148.83, 27.84), heading=270.0, scene=_GARAGE)
_AT_FIELD = Spot((327.45, 2530.09, 15.81), heading=180.0, scene=_AIRFIELD)
_AT_DRAGONS = Spot((1962.43, 974.67, 993.47), heading=180.0, inside=DRAGONS, scene=_CASINO)
_AT_MANSION = Spot((1253.79, -785.26, 91.03), heading=0.0, scene=_MANSION)
_BY_CAR = (4.0, 4.0, 3.0)

CONTACTS: List[Contact] = [
    Contact("home", "The Johnson House", 441, 439, LOS_SANTOS, Spot((2495.21, -1687.03, 12.51), heading=0.0, scene=_CJ)),
    Contact("ryder", "Ryder", 443, 436, LOS_SANTOS, Spot((2459.55, -1687.75, 12.56), (1.6, 1.2, 2.0), 0.0, scene=_RYDER)),
    Contact("sweet", "Sweet", 442, 435, LOS_SANTOS, _AT_SWEET),
    Contact("smoke", "Big Smoke", 445, 434, LOS_SANTOS, Spot((2070.87, -1703.01, 12.55), heading=270.0, scene=_SMOKE)),
    Contact("ogloc", "OG Loc", 446, 437, LOS_SANTOS, Spot((790.54, -1627.91, 12.39), heading=90.0, scene=_LOC)),
    Contact("crash", "C.R.A.S.H.", 444, 438, LOS_SANTOS, Spot((1042.85, -1338.62, 12.55), heading=0.0, scene=_CRASH)),
    Contact("cesar", "Cesar Vialpando", 447, 440, LOS_SANTOS, Spot((1801.08, -2117.92, 12.56), _BY_CAR, 0.0, scene=_CESAR)),
    Contact("catalina", "Catalina", 487, 483, COUNTRY, Spot((868.34, -29.55, 62.33), heading=160.0, scene=_CABIN)),
    Contact("truth", "The Truth", 488, 486, COUNTRY, Spot((-2198.87, -2261.2, 29.64), heading=230.0, scene=_TRUTH1)),
    Contact("garage", "The Doherty Garage", 537, 533, SAN_FIERRO, _AT_GARAGE),
    Contact("jizzy", "Jizzy B", 535, 526, SAN_FIERRO, Spot((-2623.5, 1405.66, 6.1), (1.2, 1.2, 2.5), 200.0, scene=_JIZZY)),
    Contact("woozie", "Wu Zi Mu", 534, 524, SAN_FIERRO, Spot((-2154.21, 645.33, 51.35), heading=270.0, scene=_WOOZIE)),
    Contact("wang", "Wang Cars", 536, 525, SAN_FIERRO, Spot((-2031.26, 179.25, 27.84), heading=270.0, scene=_WANG)),
    Contact("zero", "Zero", 539, 527, SAN_FIERRO, Spot((-2245.66, 128.89, 34.32), heading=90.0, scene=_ZERO)),
    Contact("toreno", "Mike Toreno", 586, 580, DESERT, Spot((-685.22, 923.22, 11.15), heading=90.0, scene=_RANCH)),
    Contact("casino", "The Four Dragons Casino", 588, 582, LAS_VENTURAS, _AT_DRAGONS),
    Contact("salvatore", "Salvatore Leone", 590, 585, LAS_VENTURAS,
            Spot((2270.63, 1635.6, 1007.37), heading=180.0, inside=CALIGULA, scene=_SALVATORE)),
    Contact("heist", "The Heist", 594, 595, LAS_VENTURAS, Spot((1962.4, 1060.96, 993.47), heading=0.0, inside=DRAGONS, scene=_HEIST)),
    Contact("maddogg", "Madd Dogg", 624, 622, LOS_SANTOS, _AT_MANSION),
    Contact("grove", "Grove Street Families", 625, 623, LOS_SANTOS, _AT_SWEET),
]
CONTACT: Dict[str, Contact] = {c.key: c for c in CONTACTS}
WANG, ZERO, AIRSTRIP = 0, 1, 2      # places in PROPERTIES


class Slot(NamedTuple):
    number: int
    name: str
    contact: str
    title: str                  # the key of its title in the game's text; it is registered with it too
    needs: Tuple[int, ...]      # the slots that have to be passed first
    money: int = 0
    respect: int = 0
    counter: int = 0            # the game's own variable that counts this row of missions
    buy: int = -1               # the property that has to be bought first


SLOTS: List[Slot] = [
    Slot(11, "Big Smoke", "home", "INTRO_1", (), 0, 3, 448),
    Slot(12, "Ryder", "ryder", "INTRO_2", (11,), 0, 3, 448),
    Slot(13, "Tagging up Turf", "sweet", "SWEET_1", (12,), 200, 3, 452),
    Slot(14, "Cleaning the Hood", "sweet", "SWEET1B", (13,), 0, 3, 452),
    Slot(15, "Drive-thru", "sweet", "SWEET_3", (14,), 200, 5, 452),
    Slot(16, "Nines and AK's", "sweet", "SWEET_2", (15,), 0, 4, 452),
    Slot(17, "Drive-By", "sweet", "SWEET_4", (16,), 500, 6, 452),
    Slot(18, "Sweet's Girl", "sweet", "SWEET_5", (17,), 0, 7, 452),
    Slot(19, "Cesar Vialpando", "sweet", "SWEET_6", (18,), 1000, 0, 452),
    Slot(20, "Los Sepulcros", "sweet", "SWEET_7", (21,), 0, 10, 452),
    Slot(21, "Doberman", "sweet", "CRASH_2", (19, 22), 0, 40, 452),
    Slot(22, "Burning Desire", "crash", "CRASH_1", (32,), 0, 0, 456),
    Slot(23, "Gray Imports", "crash", "CRASH_3", (22,), 0, 0, 456),
    Slot(24, "Home Invasion", "ryder", "RYDER_1", (17,), 0, 3, 453),
    Slot(25, "Catalyst", "ryder", "RYDER_3", (24,), 0, 7, 453),
    Slot(26, "Robbing Uncle Sam", "ryder", "RYDER_2", (25,), 0, 10, 453),
    Slot(27, "OG Loc", "smoke", "SMOKE_1", (16,), 0, 5, 454),
    Slot(28, "Running Dog", "smoke", "SMOKE_2", (27,), 0, 3, 454),
    Slot(29, "Wrong Side of the Tracks", "smoke", "SMOKE_3", (28,), 0, 5, 454),
    Slot(30, "Just Business", "smoke", "SMOKE_4", (29,), 0, 10, 454),
    Slot(31, "Life's a Beach", "ogloc", "STRAP_1", (27,), 0, 3, 455),
    Slot(32, "Madd Dogg's Rhymes", "ogloc", "STRAP_2", (31,), 0, 4, 455),
    Slot(33, "Management Issues", "ogloc", "STRAP_3", (32,), 0, 5, 455),
    Slot(34, "House Party", "ogloc", "STRAP_4", (33,), 0, 10, 455),
    Slot(36, "High Stakes, Low-rider", "cesar", "CESAR_1", (19,), 1000, 0, 457),
    Slot(37, "Reuniting the Families", "sweet", "LA1FIN1", (20, 30, 34, 26, 23, 36), 0, 15, 458),
    Slot(38, "The Green Sabre", "sweet", "LA1FIN2", (37,), 0, 0, 458),
    Slot(39, "Badlands", "crash", "BCRASH1", (23, 38), 0, 0, 493),
    Slot(41, "Local Liquor Store", "catalina", "CAT_1", (39,), 1000, 0, 64),
    Slot(42, "Small Town Bank", "catalina", "CAT_2", (41,), 10000, 0, 64),
    Slot(43, "Tanker Commander", "catalina", "CAT_3", (42,), 5000, 0, 64),
    Slot(44, "Against All Odds", "catalina", "CAT_4", (43,), 2000, 0, 64),
    Slot(45, "King in Exile", "cesar", "AP_KING", (36, 46), 0, 0),
    Slot(46, "Body Harvest", "truth", "TRUTH_1", (41,), 0, 5, 491),
    Slot(47, "Are you going to San Fierro?", "truth", "TRUTH_2", (46, 44, 148), 0, 15, 491),
    Slot(48, "Wu Zi Mu", "cesar", "BCESAR4", (45, 42), 5000, 0),
    Slot(148, "Farewell, my love...", "cesar", "BCES4_2", (48, 44), 0, 0),
    Slot(49, "Wear Flowers in your Hair", "garage", "GAR_1", (47,), 0, 0, 541),
    Slot(50, "Deconstruction", "garage", "GAR_2", (49, 51), 0, 0, 541),
    Slot(51, "555 WE TIP", "crash", "SCRA_1", (39, 49), 0, 0, 546),
    Slot(52, "Snail Trail", "crash", "SCRA_2", (51, 60), 0, 0, 546),
    Slot(53, "Mountain Cloud Boys", "woozie", "WUZI_1", (59,), 5000, 10, 543),
    Slot(54, "Ran Fa Li", "woozie", "FAR_4", (53,), 6000, 15, 543),
    Slot(55, "Lure", "woozie", "FAR_5", (54,), 8000, 20, 543),
    Slot(56, "Amphibious Assault", "woozie", "WUZI_2", (55,), 11000, 25, 543),
    Slot(57, "The Da Nang Thang", "woozie", "WUZI_4", (56,), 15000, 30, 543),
    Slot(58, "Photo Opportunity", "garage", "SYND_1", (50,), 0, 15, 545),
    Slot(59, "Jizzy", "jizzy", "SYND_2", (58,), 3000, 20, 545),
    Slot(60, "Outrider", "garage", "SYND_3", (58, 66), 9000, 25, 545),
    Slot(61, "Ice Cold Killa", "garage", "SYND_4", (60, 52), 12000, 30, 545),
    Slot(62, "Toreno's Last Flight", "garage", "SYND_6", (64,), 18000, 50, 545),
    Slot(63, "Yay Ka-Boom-Boom", "garage", "SYND_7", (62, 57), 25000, 60, 545),
    Slot(64, "Pier 69", "garage", "SYND_5", (61,), 15000, 40, 545),
    Slot(65, "T-Bone Mendez", "jizzy", "FAR_2", (59,), 5000, 20, 545),
    Slot(66, "Mike Toreno", "jizzy", "FAR_3", (65,), 7000, 25, 545),
    Slot(67, "Zeroing In", "wang", "STEAL_1", (63,), 5000, 5, 544, buy=WANG),
    Slot(68, "Test Drive", "wang", "STEAL_2", (67,), 5000, 5, 544),
    Slot(69, "Customs Fast Track", "wang", "STEAL_4", (68,), 10000, 5, 544),
    Slot(70, "Puncture Wounds", "wang", "STEAL_5", (69,), 5000, 5, 544),
    Slot(72, "Air Raid", "zero", "ZERO_1", (49,), 3000, 0, 542, buy=ZERO),
    Slot(73, "Supply Lines...", "zero", "ZERO_2", (72,), 5000, 0, 542),
    Slot(74, "New Model Army", "zero", "ZERO_4", (73,), 7000, 0, 542),
    Slot(75, "Monster", "toreno", "DESERT1", (63,), 5000, 0, 593),
    Slot(76, "Highjack", "toreno", "DESERT2", (75,), 7000, 0, 593),
    Slot(77, "Interdiction", "toreno", "DESERT3", (76,), 1000, 0, 593),
    Slot(78, "Verdant Meadows", "toreno", "DESERT4", (77,), 0, 0, 593),
    Slot(79, "N.O.E.", "toreno", "DESERT6", (78,), 15000, 0, 593, buy=AIRSTRIP),
    Slot(80, "Stowaway", "toreno", "DESERT9", (79,), 20000, 0, 593),
    Slot(81, "Black Project", "toreno", "DESERT8", (80,), 0, 0, 593),
    Slot(82, "Green Goo", "toreno", "DESER10", (81,), 20000, 0, 593),
    Slot(84, "Fender Ketchup", "casino", "CASINO1", (78,), 5000, 10, 597),
    Slot(85, "Explosive Situation", "casino", "CASEEN2", (84,), 7000, 15, 597),
    Slot(86, "You've had your Chips", "casino", "CASINO3", (85,), 10000, 20, 597),
    Slot(87, "Fish in a Barrel", "casino", "CASINO7", (88, 90), 0, 0, 597),
    Slot(88, "Don Peyote", "casino", "CASINO4", (86,), 0, 5, 597),
    Slot(89, "Intensive Care", "salvatore", "CASINO5", (88,), 5000, 5, 597),
    Slot(90, "The Meat Business", "salvatore", "CASINO6", (89,), 8000, 25, 597),
    Slot(91, "Freefall", "salvatore", "CASINO9", (90, 87), 15000, 30, 597),
    Slot(92, "Saint Mark's Bistro", "salvatore", "CASIN10", (91, 94, 95, 82), 20000, 35, 597),
    Slot(93, "Misappropriation", "crash", "VCRASH1", (52, 89), 0, 0, 598),
    Slot(94, "High Noon", "crash", "VCRASH2", (93, 91), 0, 0, 598),
    Slot(95, "Madd Dogg", "maddogg", "DOC_2", (90,), 0, 10, 599),
    Slot(96, "Architectural Espionage", "heist", "HEIST_1", (85,), 0, 10, 600),
    Slot(97, "Key to her Heart", "heist", "HEIST_3", (96,), 0, 15, 600),
    Slot(98, "Dam and Blast", "heist", "HEIST_2", (97,), 0, 5, 600),
    Slot(99, "Cop Wheels", "heist", "HEIST_4", (98,), 0, 20, 600),
    Slot(100, "Up, Up and Away!", "heist", "HEIST_5", (99,), 0, 25, 600),
    Slot(101, "Breaking the Bank at Caligula's", "heist", "HEIST_9", (100, 92), 100000, 100, 600),
    Slot(102, "A Home In The Hills", "maddogg", "MAN_1", (95, 92), 0, 40, 626),
    Slot(103, "Vertical Bird", "maddogg", "MAN_2", (102,), 50000, 0, 626),
    Slot(104, "Home Coming", "maddogg", "MAN_3", (103,), 0, 40, 626),
    Slot(105, "Cut Throat Business", "maddogg", "MAN_5", (104,), 0, 50, 626),
    Slot(106, "Beat Down on B Dup", "home", "GROVE_1", (11, 104), 0, 40, 627),
    Slot(107, "Grove 4 Life", "grove", "GROVE_2", (106,), 10000, 40, 627),
    Slot(108, "Riot", "grove", "RIOT_1", (107, 105), 0, 0, 629),
    Slot(109, "Los Desperados", "grove", "RIOT_2", (108,), 0, 60, 629),
    Slot(110, "End Of The Line, Part 1", "grove", "RIOT_4", (109,), 0, 0, 629),
    Slot(111, "End Of The Line, Part 2", "grove", "RIOT_4", (110,), 0, 0, 629),
    Slot(112, "End Of The Line, Part 3", "grove", "RIOT_4", (111,), 250000, 150, 629),
]
SLOT: Dict[int, Slot] = {s.number: s for s in SLOTS}
FIRST, LAST = 11, 112

# Slots that start somewhere else than their contact's usual place
SPOTS: Dict[int, Spot] = {
    21: Spot((1365.25, -1280.12, 12.55), heading=90.0),
    34: Spot((2486.61, -1649.42, 12.48), heading=180.0, scene=_PARTY),
    39: _AT_PINE,
    41: Spot((681.59, -478.79, 15.33), heading=180.0),
    45: _AT_PINE,
    47: Spot((-922.51, -1719.4, 76.57), heading=100.0, scene=_TRUTH2),
    48: Spot((1552.78, 39.3, 23.14), _BY_CAR, 100.0),
    148: Spot((-513.94, -188.31, 77.46), _BY_CAR, 0.0),
    51: _AT_GARAGE,
    52: _AT_GARAGE,
    64: Spot((-1717.05, 1280.91, 6.23), heading=45.0),
    79: _AT_FIELD, 80: _AT_FIELD, 81: _AT_FIELD, 82: _AT_FIELD,
    88: Spot((2026.6, 1007.74, 9.81), heading=270.0, scene=_FISH),
    93: Spot((1598.56, 2667.83, 9.82), heading=0.0),
    94: Spot((-378.75, 2235.85, 41.42), heading=90.0),
    95: Spot((2090.0, 1451.0, 9.8), heading=90.0),
    102: _AT_DRAGONS,
    108: _AT_MANSION,
}
BY_CAR = {36, 48, 148}      # the player may come in a car

# where the player comes out of the houses with markers in them
DOORS = {DRAGONS: (2034.0, 1012.0, 9.8, 270.0), CALIGULA: (2187.0, 1680.0, 10.1, 90.0)}
ENTRANCES = {DRAGONS: (2026.6, 1007.73), CALIGULA: (2187.28, 1678.46)}      # where the marks on the map point to


def spot(number: int) -> Spot:
    return SPOTS.get(number) or CONTACT[SLOT[number].contact].spot


def mission_of(number: int) -> int:
    """The number in MAIN.SCM."""
    return 48 if number == 148 else number


# ---------------------------------------------------------------- what can be bought
class Property(NamedTuple):
    index: int                  # its place in the game's own lists
    key: str
    name: str
    price: int
    x: float
    y: float

    @property
    def flag(self) -> int:
        """The game's variable that says it is bought (for the first three only on our discs)."""
        return 728 + self.index


PROPERTIES: List[Property] = [
    Property(0, "wang", "Wang Cars", 50000, -1969.3, 282.5),
    Property(1, "zero", "Zero's RC Shop", 30000, -2243.6, 133.2),
    Property(2, "airstrip", "Verdant Meadows Airstrip", 80000, 426.5, 2530.7),
    Property(3, "santa_maria", "Santa Maria Beach", 30000, 316.1, -1772.6),
    Property(4, "rockshore", "Rockshore West", 20000, 2441.0, 695.1),
    Property(5, "fort_carson", "Fort Carson", 30000, -366.2, 1166.0),
    Property(6, "prickle_pine", "Prickle Pine", 50000, 1283.8, 2528.7),
    Property(7, "whitewood", "Whitewood Estates", 30000, 922.4, 2011.9),
    Property(8, "palomino", "Palomino Creek", 35000, 2236.9, 162.8),
    Property(9, "redsands", "Redsands West", 30000, 1402.3, 1902.0),
    Property(10, "el_corona", "El Corona", 10000, 1688.0, -2100.6),
    Property(11, "calton", "Calton Heights", 100000, -2106.6, 900.6),
    Property(12, "mulholland", "Mulholland", 120000, 1331.2, -630.5),
    Property(13, "paradiso", "Paradiso", 20000, -2695.7, 818.5),
    Property(14, "hashbury", "Hashbury", 40000, -2456.9, -131.3),
    Property(15, "verona", "Verona Beach", 10000, 892.7, -1639.7),
    Property(16, "pirates", "Pirates in Men's Pants", 6000, 1969.9, 1623.2),
    Property(17, "camel", "The Camel's Toe", 6000, 2234.9, 1285.7),
    Property(18, "chinatown", "Chinatown", 20000, -2213.9, 723.6),
    Property(19, "whetstone", "Whetstone", 100000, -1439.0, -1540.6),
    Property(20, "doherty", "Doherty", 20000, -2027.8, -44.0),
    Property(21, "queens", "Queens", 50000, -2419.7, 334.2),
    Property(22, "angel_pine", "Angel Pine", 20000, -2079.1, -2309.9),
    Property(23, "el_quebrados", "El Quebrados", 20000, -1534.2, 2650.3),
    Property(24, "tierra_robada", "Tierra Robada", 20000, -1045.8, 1553.0),
    Property(25, "dillimore", "Dillimore", 40000, 793.6, -514.4),
    Property(26, "jefferson", "Jefferson", 10000, 2103.3, -1288.3),
    Property(27, "old_strip", "Old Venturas Strip", 6000, 2370.5, 2165.5),
    Property(28, "clowns_pocket", "The Clown's Pocket", 6000, 2220.6, 1837.3),
    Property(29, "creek", "Creek", 10000, 2819.1, 2149.4),
    Property(30, "willowfield", "Willowfield", 10000, 2483.0, -2001.1),
    Property(31, "blueberry", "Blueberry", 10000, 206.8, -112.1),
]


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
    11, 12, 13, 14, 15, 16, 17, 27, 18, 24, 28, 25, 19, 36, 31, 29, 30, 26, 32, 22, 21, 20, 33, 23, 34, 37, 38,
    39, 41, 46, 45, 42, 48, 43, 44, 148, 47,
    49, 51, 50, 58, 72, 59, 53, 65, 54, 73, 66, 60, 55, 52, 61, 56, 64, 74, 62, 57, 63, 67, 75, 68, 76, 69, 77, 70, 78,
    84, 79, 85, 80, 86, 88, 81, 89, 82, 90, 95, 87, 96, 91, 93, 97, 94, 98, 92, 99, 100, 101,
    102, 103, 104, 106, 105, 107, 108, 109, 110, 111, 112)
STORY_PLACE: Dict[int, int] = {number: place for place, number in enumerate(STORY_ORDER)}
# The parts of the finale: when one is passed, the next one begins by itself, so one item opens them all
FOLLOWED = {110: 111, 111: 112}
ONE_GATE = {111: 110, 112: 110}


def everything_before(number: int) -> frozenset:
    """All slots that have to be passed before this one can start."""
    seen, left = set(), list(SLOT[number].needs)
    while left:
        n = left.pop()
        if n not in seen:
            seen.add(n)
            left += SLOT[n].needs
    return frozenset(seen)


def bought_before(number: int) -> frozenset:
    """The properties that have to be bought before this slot can start."""
    return frozenset(SLOT[n].buy for n in (number, *everything_before(number)) if SLOT[n].buy >= 0)


def check_table() -> None:
    """Fails loudly if the table contradicts itself."""
    wanted = set(range(11, 113)) - {35, 40, 71, 83} | {148}
    if set(SLOT) != wanted or len(SLOTS) != len(wanted) or sorted(STORY_ORDER) != sorted(SLOT):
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
    if not everything_before(LAST) >= set(SLOT) - {LAST} - {67, 68, 69, 70, 72, 73, 74, 96, 97, 98, 99, 100, 101}:
        raise ValueError("the last mission can be reached past the story")
    if [p.index for p in PROPERTIES] != list(range(32)):
        raise ValueError("the properties are not in the game's order")


check_table()


# ---------------------------------------------------------------- the gates
GATE_OFF, GATE_STORY, GATE_CONTACT = 0, 1, 2


def gate_need(mode: int, number: int, free: int = 1) -> Tuple[str, int]:
    """How many items of which kind a marker asks for: ("story", 5) or ("sweet", 2); ("", 0) for none.

    free: how many slots are open without an item in story mode. In contact mode only the first slot is free, so its contact
    has one item less than slots. The three parts of the finale ask for the same items."""
    number = ONE_GATE.get(number, number)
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
# last enemy falls get the place where that fight begins; those that end on the water or in the air the nearest
# firm ground of the mission; those that end inside get the door.
ENDINGS: Dict[int, Tuple[float, float, float, float]] = {
    11: (2487.3, -1668.4, 12.3, 82.0),           # Grove Street
    12: (2468.4, -1687.4, 12.5, 290.0),          # Ryder's house
    13: (2511.4, -1672.1, 12.5, 180.0),          # Sweet's house
    14: (2517.5, -1678.5, 13.4, 324.0),
    15: (2066.5, -1695.4, 12.6, 90.0),           # Big Smoke's house
    16: (2244.5, -1664.1, 14.5, 357.0),          # Binco
    17: (2511.0, -1671.0, 12.5, 222.0),
    18: (2509.9, -1672.5, 12.5, 90.0),
    19: (1788.9, -1904.3, 12.4, 90.0),           # Unity Station
    20: (2501.6, -1674.1, 12.4, 253.0),
    21: (1921.2, -1127.4, 24.0, 119.0),          # Glen Park
    22: (2423.5, -1721.2, 12.9, 90.0),           # Denise's street
    23: (2183.4, -2293.2, 12.5, 0.0),            # the docks
    24: (2741.0, -2001.0, 12.6, 79.0),           # the lock-up
    25: (2471.3, -1684.3, 12.5, 238.0),
    26: (2452.3, -1971.7, 12.5, 153.0),          # Emmet's place
    27: (783.2, -1630.3, 12.2, 293.0),           # the Burger Shot
    28: (2354.1, -1355.5, 23.4, 0.0),
    29: (2072.7, -1694.4, 12.5, 272.0),
    30: (2822.4, -1540.3, 9.9, 87.0),            # the end of the storm drain
    31: (1643.4, -1524.7, 12.6, 179.0),          # the garage for the van
    32: (785.8, -1632.8, 12.4, 293.0),
    33: (828.8, -2036.8, 11.9, 180.0),           # the pier
    34: (2484.2, -1666.2, 12.3, 180.0),
    36: (369.9, -2031.9, 6.8, 180.0),            # Santa Maria Pier
    37: (2170.6, -1515.5, 22.9, 356.0),
    38: (-2011.4, -2501.3, 32.0, 79.0),          # above Angel Pine
    39: (-2044.1, -2522.4, 30.6, 48.0),
    41: (872.9, -30.3, 62.2, 246.0),             # Catalina's cabin
    42: (863.7, -30.9, 62.2, 70.0),
    43: (-74.3, -1130.5, 0.1, 135.0),            # RS Haul
    44: (872.8, -33.1, 62.2, 246.0),
    45: (-2042.1, -2528.8, 29.6, 284.0),
    46: (-1092.6, -1633.6, 75.4, 273.0),         # Leafy Hollow
    47: (-2028.9, 172.3, 27.8, 167.0),           # the garage in Doherty
    48: (-503.4, -186.1, 76.6, 53.0),            # the lumber yard
    148: (1559.8, 14.4, 23.2, 10.0),
    49: (-2028.0, 177.0, 28.2, 267.0),
    50: (-2049.7, 241.7, 34.7, 186.0),
    51: (-1741.8, 939.7, 23.9, 39.0),            # the Vank Hoff Hotel
    52: (383.4, -1930.4, 6.8, 180.0),            # Santa Maria Pier
    53: (-2150.2, 642.3, 51.2, 0.0),             # the betting shop
    54: (-1741.7, 1425.4, 6.2, 179.0),
    55: (-1571.4, -2742.1, 47.6, 55.0),          # the diner at the foot of Mount Chiliad
    56: (-1639.9, 1410.3, 6.2, 260.0),
    57: (-2597.8, 1388.3, 6.2, 226.0),
    58: (-2163.5, -2404.2, 29.6, 64.0),
    59: (-2031.3, 161.4, 28.0, 270.0),
    60: (-2127.1, -87.8, 34.3, 0.0),
    61: (-2597.8, 1388.3, 6.2, 226.0),           # the Pleasure Domes
    62: (-1704.3, 637.5, 23.9, 90.0),
    63: (-2029.6, 156.7, 27.8, 0.0),
    64: (-1639.9, 1410.3, 6.2, 270.0),           # Pier 69
    65: (-2624.3, 1410.9, 6.2, 194.0),
    66: (-2615.0, 1397.0, 6.0, 50.0),
    67: (-2032.5, 176.6, 27.8, 267.0),
    68: (-2027.2, 179.5, 27.8, 277.0),
    69: (-2027.2, 179.5, 27.8, 277.0),
    70: (-2027.2, 179.5, 27.8, 277.0),
    72: (-2244.4, 136.9, 34.3, 88.0),            # Zero's shop
    73: (-2244.4, 136.9, 34.3, 88.0),
    74: (-2244.7, 132.2, 34.3, 92.0),
    75: (-684.8, 948.1, 11.1, 124.0),            # the ranch
    76: (-2035.3, 180.5, 27.8, 277.0),
    77: (-389.8, 2230.7, 41.4, 270.0),           # the ghost town
    78: (-696.0, 948.1, 11.3, 33.0),
    79: (332.0, 2533.8, 15.8, 270.0),            # the airstrip
    80: (186.5, 1049.2, 20.7, 343.0),
    81: (-791.2, 2425.3, 156.2, 256.0),          # Arco del Oeste
    82: (402.9, 2531.6, 15.6, 224.0),
    84: (1903.3, 956.0, 9.8, 172.0),             # the Four Dragons
    85: (1028.2, 741.4, 9.8, 232.0),
    86: (1913.7, 962.0, 9.8, 100.0),
    87: (2034.0, 1017.3, 9.8, 270.0),
    88: (2187.0, 1680.0, 10.1, 90.0),            # Caligula's Palace
    89: (981.4, 2132.5, 9.8, 263.0),             # the abattoir
    90: (2171.5, 1687.4, 9.8, 94.0),
    91: (1476.2, 1463.6, 9.8, 179.0),            # the airport
    92: (1477.2, 1640.4, 9.9, 179.0),
    93: (-1314.1, 2555.3, 86.3, 182.0),          # Aldea Malvada
    94: (-338.0, 2218.6, 41.5, 89.0),
    95: (1878.5, 2240.8, 9.8, 0.0),              # the hospital
    96: (1913.7, 962.0, 9.8, 84.0),
    97: (2029.5, 2735.6, 9.8, 68.0),             # Millie's street
    98: (-596.3, 2015.6, 76.0, 0.0),             # the dam
    99: (1014.0, 1902.3, 9.8, 58.0),
    100: (388.0, 2532.5, 15.6, 270.0),
    101: (2034.0, 1017.3, 9.8, 270.0),
    102: (1248.9, -804.6, 83.1, 180.0),          # Madd Dogg's mansion
    103: (291.7, 2532.9, 15.8, 180.0),
    104: (2512.8, -1672.5, 12.5, 240.0),
    105: (1180.7, -1159.1, 22.9, 25.0),
    106: (2002.1, -1129.4, 24.5, 179.0),
    107: (2512.4, -1672.1, 12.5, 78.0),
    108: (2505.4, -1670.6, 12.1, 256.0),
    109: (1814.9, -2112.1, 12.4, 17.0),          # Cesar's street
    110: (2538.4, -1281.4, 34.3, 0.0),           # Big Smoke's palace
    111: (2538.4, -1281.4, 34.3, 0.0),
    112: (2494.5, -1684.6, 12.5, 3.0),
}

HOSPITALS = ((2027.77, -1420.52, 15.98, 137.0), (1180.84, -1325.56, 12.57, 271.39), (1244.43, 331.22, 18.55, 7.54),
             (-2199.71, -2308.07, 29.61, 322.89), (-2670.28, 616.43, 13.45, 183.10), (-316.38, 1056.04, 18.73, 1.60),
             (-1514.82, 2527.11, 54.74, 2.35), (1578.44, 1770.68, 9.83, 99.75))
POLICE = ((1550.68, -1675.48, 14.51, 90.0), (632.23, -571.71, 15.35, 267.2), (-2163.82, -2387.81, 29.62, 134.2),
          (-1605.79, 716.85, 11.02, 355.29), (-212.18, 979.41, 18.32, 278.04), (-1393.07, 2633.11, 54.94, 86.04),
          (2337.08, 2453.80, 13.97, 90.76))


def nearest(places, x: float, y: float) -> Tuple[float, float, float, float]:
    return min(places, key=lambda p: (p[0] - x) ** 2 + (p[1] - y) ** 2)


def outside_of(spot: Spot) -> Tuple[float, float, float, float]:
    """The place on the map that belongs to a marker: the marker itself, or the door of the house it is in."""
    return DOORS[spot.inside] if spot.inside else (*spot.where, spot.heading)


def region_at(x: float, y: float) -> int:
    """Which of the five parts of the map a place lies in, by the lines the game's own map draws roughly."""
    if x > 40.0 and y < -770.0 or x > 0.0 and y < -1000.0:
        return LOS_SANTOS
    if x < -1270.0 and -480.0 < y < 1600.0 or x < -1100.0 and 200.0 < y < 1200.0:
        return SAN_FIERRO
    if x > 860.0 and y > 590.0:
        return LAS_VENTURAS
    return DESERT if y > 590.0 or x > -1000.0 and y > 480.0 else COUNTRY


def _check_endings() -> None:
    if sorted(ENDINGS) != sorted(SLOT):
        raise ValueError("every mission needs a place where it ends")
    for number, (x, y, z, _) in ENDINGS.items():
        for n in SLOT:
            s = spot(n)
            if all(abs(a - b) <= r + 0.5 for a, b, r in zip((x, y, z), s.where, s.reach)):
                raise ValueError(f"mission {number} would end on the marker of slot {n} and start the next one at once")


_check_endings()
