"""The Archipelago names and numbers of everything. Numbers never change once a version is out.

An item is what the game does when it arrives: `kind`, `value` and `extra` are what the client writes into the game's
mailbox (the ITEM_... numbers of runtime/mailbox.h).
"""
from typing import Dict, List, NamedTuple, Tuple

from . import catalogue, story

GAME = "Grand Theft Auto III PS2"
BASE = 2006200000   # the disc's serial number is SLUS-20062

MONEY, ADD, SET, WEAPON, HEALTH, ARMOUR, WANTED, CLEAN, WEATHER, CAR, SLOW, FAST, KILL, SHAKE, FIRE, RIOT = range(1, 17)
UPGRADE, COLLECT = 24, 25
# What happens at one moment only: a save that is behind does not get these a second time.
MOMENTS = {WANTED, CLEAN, WEATHER, CAR, SLOW, FAST, SHAKE, FIRE, RIOT}


class ItemData(NamedTuple):
    code: int
    group: str
    kind: int = 0
    value: int = 0
    extra: int = 0
    contact: str = ""
    weight: int = 0     # how often it fills a free place


GATES, REWARDS, CASH, WEAPONS, HELP, VEHICLES, TRAPS, UPGRADES, COLLECTIBLES = (
    "Mission Progress", "Hideout Rewards", "Money", "Weapons", "Supplies", "Vehicles", "Traps", "Upgrades", "Collectibles")

PROGRESSIVE = "Progressive Mission"
CONTACT_ITEMS: Dict[str, str] = {c.key: f"Progressive {catalogue.contact_name(c.key)}" for c in story.CONTACTS if c.key != "start"}
HIDEOUT_ITEMS: Tuple[str, ...] = tuple(name for _, name in catalogue.HIDEOUT_GRANTS)
AMOUNTS = (500, 1000, 2000, 5000, 10000, 15000, 20000, 25000, 30000, 40000, 50000, 100000, 250000, 1000000)


def cash(amount: int) -> str:
    return f"${amount:,}"


ITEMS: Dict[str, ItemData] = {PROGRESSIVE: ItemData(1, GATES)}
ITEMS.update({name: ItemData(10 + i, GATES, contact=key) for i, (key, name) in enumerate(CONTACT_ITEMS.items())})
ITEMS.update({name: ItemData(40 + i, REWARDS, value=i) for i, name in enumerate(HIDEOUT_ITEMS)})
ITEMS.update({cash(amount): ItemData(100 + i, CASH, MONEY, amount) for i, amount in enumerate(AMOUNTS)})
for _i, (_name, _weapon, _ammo, _weight) in enumerate(catalogue.WEAPONS):
    ITEMS[_name] = ItemData(200 + _i, WEAPONS, WEAPON, _weapon, _ammo, weight=_weight)
ITEMS["Health"] = ItemData(220, HELP, HEALTH, 100, weight=8)
ITEMS["Body Armour"] = ItemData(221, HELP, ARMOUR, 100, weight=10)
ITEMS["Police Bribe"] = ItemData(222, HELP, CLEAN, weight=8)
for _i, (_name, _model, _weight) in enumerate((
        ("Banshee", 119, 3), ("Cheetah", 105, 3), ("Infernus", 101, 3), ("Stinger", 92, 3), ("Patriot", 96, 2),
        ("Mr Whoopee", 113, 1), ("Bus", 121, 1), ("Rhino", 122, 1))):
    ITEMS[f"Vehicle: {_name}"] = ItemData(240 + _i, VEHICLES, CAR, _model, weight=_weight)
for _i, (_name, _kind, _value) in enumerate((
        ("Wanted Level Trap", WANTED, 3), ("Slow Motion Trap", SLOW, 0), ("Fast Forward Trap", FAST, 0),
        ("Earthquake Trap", SHAKE, 300), ("Burning Car Trap", FIRE, 0), ("Fog Trap", WEATHER, 3), ("Rain Trap", WEATHER, 2),
        ("Riot Trap", RIOT, 45))):
    ITEMS[_name] = ItemData(300 + _i, TRAPS, _kind, _value)

# what the side jobs give for good
UPGRADE_ITEMS: Tuple[str, ...] = tuple(f"Upgrade: {name}" for name, _ in catalogue.UPGRADES)
UPGRADE_CHECKS = {check for _, check in catalogue.UPGRADES}
ITEMS.update({name: ItemData(350 + i, UPGRADES, UPGRADE, i) for i, name in enumerate(UPGRADE_ITEMS)})
# the collectibles themselves; the game counts them up to `extra`
COLLECTIBLE: Dict[str, catalogue.Collectible] = {c.item: c for c in catalogue.COLLECTIBLES}
ITEMS.update({c.item: ItemData(380 + i, COLLECTIBLES, COLLECT, i, c.count) for i, c in enumerate(catalogue.COLLECTIBLES)})

ITEM_IDS: Dict[str, int] = {name: BASE + d.code for name, d in ITEMS.items()}
ITEM_NAMES: Dict[int, str] = {code: name for name, code in ITEM_IDS.items()}
TRAP_ITEMS: Tuple[str, ...] = tuple(n for n, d in ITEMS.items() if d.group == TRAPS)
FILLERS: Tuple[str, ...] = tuple(n for n, d in ITEMS.items() if d.weight)

LOCATION_IDS: Dict[str, int] = {c.name: BASE + c.code for c in catalogue.CHECKS}
FINALE = 79         # the last marker of the story
FINALE_CHECK = catalogue.story_check(FINALE)

GROUP_NAMES: Dict[str, str] = {
    catalogue.STORY: "Story Missions", catalogue.SIDE_MISSION: "RC and Off-Road Missions", catalogue.PACKAGE: "Hidden Packages",
    catalogue.PACKAGE_REWARD: "Hidden Package Milestones", catalogue.RAMPAGE: "Rampages", catalogue.STUNT: "Unique Stunts",
    catalogue.IMPORT: "Import Garages and Crane", catalogue.SIDE_JOB: "Side Jobs", catalogue.STREET_WEAPON: "Street Weapons",
    catalogue.STREET_ITEM: "Street Pickups", catalogue.HIDEOUT: "Hideout Pickups", catalogue.GUN_SHOP: "Gun Shops"}
# What the shops sell is an item as well: check -> the thing that is on sale there
GOODS: Dict[str, str] = {c.name: c.name.split(": ")[1] for c in catalogue.CHECKS if c.category == catalogue.GUN_SHOP}
# the first steps of each side job; everything above takes long
SHORT_JOBS = {"Paramedic": 20, "Firefighter": 10, "Vigilante": 10, "Taxi": 25}


def is_long_job(check: catalogue.Check) -> bool:
    return check.category == catalogue.SIDE_JOB and check.number > SHORT_JOBS[check.name.split(":")[0]]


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
