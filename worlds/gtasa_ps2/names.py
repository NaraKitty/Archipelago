"""The Archipelago names and numbers of everything. Numbers never change once a version is out.

An item is what the game does when it arrives: `kind`, `value` and `extra` are what the client writes into the game's
mailbox (the ITEM_... numbers of runtime/mailbox.h).
"""
import struct
from typing import Dict, List, NamedTuple, Tuple

from . import catalogue, clothes, story

GAME = "Grand Theft Auto San Andreas PS2"
BASE = 2094600000   # the disc's serial number is SLUS-20946

MONEY, ADD, SET, WEAPON, HEALTH, ARMOUR, WANTED, CLEAN, WEATHER, CAR, SLOW, FAST, KILL, SHAKE, FIRE, RIOT, DRUNK, SKILL, TYRES, JETPACK = range(1, 21)
UPGRADE, COLLECT = 24, 25
DRESS = 32      # + part of the body
# What happens at one moment only: a save that is behind does not get these a second time.
MOMENTS = {WANTED, CLEAN, WEATHER, CAR, SLOW, FAST, SHAKE, FIRE, RIOT, DRUNK, TYRES, JETPACK}


class ItemData(NamedTuple):
    code: int
    group: str
    kind: int = 0
    value: int = 0
    extra: int = 0
    contact: str = ""
    weight: int = 0     # how often it fills a free place


GATES, REWARDS, CASH, WEAPONS, HELP, FOOD, CLOTHES, SKILLS, VEHICLES, TRAPS, UPGRADES, COLLECTIBLES = (
    "Mission Progress", "Stash Weapons", "Money", "Weapons", "Supplies", "Food", "Clothes", "Skills", "Vehicles", "Traps", "Upgrades",
    "Collectibles")

PROGRESSIVE = "Progressive Mission"
CONTACT_ITEMS: Dict[str, str] = {c.key: f"Progressive {catalogue.contact_name(c.key)}" for c in story.CONTACTS}
STASH_ITEMS: Tuple[str, ...] = catalogue.STASH_GRANTS
AMOUNTS = (100, 500, 1000, 2000, 3000, 5000, 7000, 10000, 15000, 20000, 25000, 50000, 100000, 250000, 1000000)


def cash(amount: int) -> str:
    return f"${amount:,}"


def as_word(value: float) -> int:
    """A number with a point the way it stands in the game's memory."""
    return struct.unpack("<I", struct.pack("<f", value))[0]


ITEMS: Dict[str, ItemData] = {PROGRESSIVE: ItemData(1, GATES)}
ITEMS.update({name: ItemData(10 + i, GATES, contact=key) for i, (key, name) in enumerate(CONTACT_ITEMS.items())})
ITEMS.update({name: ItemData(40 + i, REWARDS, value=i) for i, name in enumerate(STASH_ITEMS)})
ITEMS.update({cash(amount): ItemData(100 + i, CASH, MONEY, amount) for i, amount in enumerate(AMOUNTS)})
for _i, (_name, _weapon, _ammo, _weight) in enumerate(catalogue.WEAPONS):
    ITEMS[_name] = ItemData(200 + _i, WEAPONS, WEAPON, _weapon, _ammo, weight=_weight)
ITEMS["Health"] = ItemData(240, HELP, HEALTH, 100, weight=8)
ITEMS["Body Armor"] = ItemData(241, HELP, ARMOUR, 100, weight=10)
ITEMS["Police Bribe"] = ItemData(242, HELP, CLEAN, weight=8)
ITEMS["Jetpack"] = ItemData(243, HELP, JETPACK, weight=2)
# These two are only there with the shops that sell them, one of each. The names of clothes begin with the shop.
ITEMS.update({f"{shop} {name}" if name == "Salad Meal" else name: ItemData(400 + i, FOOD, HEALTH, 100)
              for i, (_, shop, name, _) in enumerate(row for row in catalogue.GOODS if row[1] in (catalogue.CLUCKIN, catalogue.PIZZA, catalogue.BURGER))})
_GOODS = {c.name: c for c in catalogue.CHECKS if c.category in (catalogue.GUN_SHOP, catalogue.FOOD_SHOP, catalogue.CLOTHES)}
ITEMS.update({name.replace(": ", " "): ItemData(1000 + c.number, CLOTHES, DRESS + clothes.PIECES[c.number][2], *clothes.PIECES[c.number][:2])
              for name, c in _GOODS.items() if c.category == catalogue.CLOTHES})
# the numbers of the game's statistics; 1000 is the most there can be
for _i, (_name, _number, _more) in enumerate((
        ("Stamina", 22, 100.0), ("Muscle", 23, 100.0), ("Lung Capacity", 225, 200.0), ("Driving Skill", 160, 200.0), ("Bike Skill", 229, 200.0),
        ("Cycling Skill", 230, 200.0), ("Pistol Skill", 69, 200.0), ("Shotgun Skill", 72, 200.0), ("Machine Pistol Skill", 75, 200.0),
        ("SMG Skill", 76, 200.0), ("AK-47 Skill", 77, 200.0), ("M4 Skill", 78, 200.0))):
    ITEMS[f"More {_name}"] = ItemData(250 + _i, SKILLS, SKILL, _number, as_word(_more), weight=1)
for _i, (_name, _model, _weight) in enumerate((
        ("Infernus", 411, 2), ("Cheetah", 415, 2), ("Banshee", 429, 2), ("Turismo", 451, 2), ("Bullet", 541, 2), ("Super GT", 506, 2),
        ("Sultan", 560, 2), ("Hotknife", 434, 1), ("Monster", 444, 1), ("NRG-500", 522, 3), ("PCJ-600", 461, 2), ("Sanchez", 468, 2),
        ("Quad", 471, 1), ("Vortex", 539, 1), ("Combine Harvester", 532, 1), ("Caddy", 457, 1), ("BMX", 481, 1), ("Rhino", 432, 1))):
    ITEMS[f"Vehicle: {_name}"] = ItemData(270 + _i, VEHICLES, CAR, _model, weight=_weight)
for _i, (_name, _kind, _value, _extra) in enumerate((
        ("Wanted Level Trap", WANTED, 3, 0), ("Slow Motion Trap", SLOW, 0, 0), ("Fast Forward Trap", FAST, 0, 0),
        ("Earthquake Trap", SHAKE, 300, 0), ("Burning Car Trap", FIRE, 0, 0), ("Flat Tires Trap", TYRES, 0, 0),
        ("Fast Food Trap", SKILL, 21, as_word(250.0)), ("Fog Trap", WEATHER, 9, 0), ("Thunderstorm Trap", WEATHER, 8, 0),
        ("Sandstorm Trap", WEATHER, 19, 0), ("Riot Trap", RIOT, 45, 0), ("Drunk Trap", DRUNK, 200, 5))):
    ITEMS[_name] = ItemData(300 + _i, TRAPS, _kind, _value, _extra)

# what the side jobs give for good
UPGRADE_ITEMS: Tuple[str, ...] = tuple(f"Upgrade: {name}" for name, _ in catalogue.UPGRADES)
UPGRADE_CHECKS = {check for _, check in catalogue.UPGRADES}
ITEMS.update({name: ItemData(350 + i, UPGRADES, UPGRADE, i) for i, name in enumerate(UPGRADE_ITEMS)})
# the collectibles themselves; the game counts them up to `extra`
COLLECTIBLE: Dict[str, catalogue.Collectible] = {c.item: c for c in catalogue.COLLECTIBLES}
ITEMS.update({c.item: ItemData(380 + i, COLLECTIBLES, COLLECT, i, c.count) for i, c in enumerate(catalogue.COLLECTIBLES)})
# These bring more than the weapons of their stash: respect and better guns for the Families, luck, lung capacity and girlfriends
HELPFUL = {"Gang Tag", "Horseshoe", "Oyster"}

ITEM_IDS: Dict[str, int] = {name: BASE + d.code for name, d in ITEMS.items()}
ITEM_NAMES: Dict[int, str] = {code: name for name, code in ITEM_IDS.items()}
TRAP_ITEMS: Tuple[str, ...] = tuple(n for n, d in ITEMS.items() if d.group == TRAPS)
FILLERS: Tuple[str, ...] = tuple(n for n, d in ITEMS.items() if d.weight)

LOCATION_IDS: Dict[str, int] = {c.name: BASE + c.code for c in catalogue.CHECKS}
FINALE = story.LAST # the last marker of the story
FINALE_CHECK = catalogue.story_check(FINALE)

GROUP_NAMES: Dict[str, str] = {
    catalogue.STORY: "Story Missions", catalogue.SIDE_MISSION: "Side Missions", catalogue.RACE: "Races", catalogue.SCHOOL: "Schools",
    catalogue.SCHOOL_GOLD: "School Gold Medals", catalogue.SIDE_JOB: "Side Jobs", catalogue.PROPERTY: "Properties",
    catalogue.IMPORT: "Export Cars", catalogue.TAG_CHECK: "Gang Tags", catalogue.SNAPSHOT: "Snapshots", catalogue.HORSESHOE: "Horseshoes",
    catalogue.OYSTER: "Oysters", catalogue.COLLECTION: "Collection Milestones", catalogue.STUNT: "Unique Stunts",
    catalogue.STASH: "Stash Pickups", catalogue.STREET_WEAPON: "Street Weapons", catalogue.STREET_ITEM: "Street Pickups",
    catalogue.GUN_SHOP: "Gun Shops", catalogue.FOOD_SHOP: "Restaurants", catalogue.CLOTHES: "Clothing Shops", catalogue.GIRLFRIEND: "Girlfriends", catalogue.TERRITORY: "Territories"}
# What the shops sell is an item as well: check -> the thing that is on sale there
_CALLED = {"9mm": "Pistol", "Tec9": "Tec-9", "Sawnoff Shotgun": "Sawn-off Shotgun", "Silenced 9mm": "Silenced Pistol",
           "Remote Explosives": "Satchel Charges", "Rifle": "Country Rifle", "Sniper rifle": "Sniper Rifle", "AK47": "AK-47"}


def _good(check: catalogue.Check) -> str:
    whole, (_, name) = check.name.replace(": ", " "), check.name.split(": ")
    return whole if check.category == catalogue.CLOTHES or name == "Salad Meal" else _CALLED.get(name, name)


GOODS: Dict[str, str] = {name: _good(c) for name, c in _GOODS.items()}
# the first steps of each side job; everything above takes long
SHORT_JOBS = {"Taxi Driver": 20, "Paramedic": 6, "Firefighter": 6, "Vigilante": 6, "Burglary": 2500, "Pimping": 4, "Trucking": 3}
LONG_JOBS = {"Quarry: job 4", "Quarry: job 5", "Quarry: job 6", "Quarry: job 7", "Valet Parking: level 3", "Valet Parking: level 4",
             "Valet Parking: level 5", "Freight Train: level 2"}


def is_long_job(check: catalogue.Check) -> bool:
    job = check.name.split(":")[0]
    return check.category == catalogue.SIDE_JOB and (check.name in LONG_JOBS or job in SHORT_JOBS and check.number > SHORT_JOBS[job])


def contact_order(key: str) -> List[int]:
    return [s.number for s in story.contact_slots(key)]


def _check() -> None:
    if len(set(ITEM_IDS.values())) != len(ITEMS):
        raise ValueError("two items share a number")
    if not UPGRADE_CHECKS <= set(LOCATION_IDS):
        raise ValueError("a side job ends with a check that does not exist")
    if FINALE != story.STORY_ORDER[-1]:
        raise ValueError("the story should end with the finale")


_check()
