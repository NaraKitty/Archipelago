"""The Archipelago names and numbers of everything. Numbers never change once a version is out.

An item is what the game does when it arrives: `kind`, `value` and `extra` are what the client writes into the game's
mailbox (the ITEM_... numbers of runtime/mailbox.h).
"""
import re
from typing import Dict, List, NamedTuple, Tuple

from . import catalogue, story

GAME = "Grand Theft Auto Liberty City Stories PS2"
BASE = 2142300000   # the disc's serial number is SLUS-21423

MONEY, ADD, SET, WEAPON, HEALTH, ARMOUR, WANTED, CLEAN, WEATHER, CAR, SLOW, FAST, KILL, SHAKE, FIRE, RIOT, DRUNK, _, DRESS = range(1, 20)     # 18 is the add-on's own
UPGRADE, COLLECT = 24, 25
# What happens at one moment only: a save that is behind does not get these a second time.
MOMENTS = {WANTED, CLEAN, WEATHER, CAR, SLOW, FAST, SHAKE, FIRE, RIOT, DRUNK, DRESS}


class ItemData(NamedTuple):
    code: int
    group: str
    kind: int = 0
    value: int = 0
    extra: int = 0
    contact: str = ""
    weight: int = 0     # how often it fills a free place


GATES, REWARDS, OUTFITS, CASH, WEAPONS, HELP, VEHICLES, TRAPS, UPGRADES, COLLECTIBLES = (
    "Mission Progress", "Safe House Rewards", "Outfits", "Money", "Weapons", "Supplies", "Vehicles", "Traps", "Upgrades", "Collectibles")

PROGRESSIVE = "Progressive Mission"
CONTACT_ITEMS: Dict[str, str] = {c.key: f"Progressive {c.name}" for c in story.CONTACTS}
HIDEOUT_ITEMS: Tuple[str, ...] = tuple(name for name, kind, _ in catalogue.GRANTS if kind == catalogue.SAFE_HOUSE)
OUTFIT_ITEMS: Tuple[str, ...] = tuple(f"Outfit: {name}" for _, name, _ in catalogue.OUTFITS)
AMOUNTS = (50, 100, 250, 500, 750, 1000, 1500, 2000, 2500, 3000, 4000, 5000, 7500, 10000, 25000, 50000, 100000, 500000)


def cash(amount: int) -> str:
    return f"${amount:,}"


ITEMS: Dict[str, ItemData] = {PROGRESSIVE: ItemData(1, GATES)}
ITEMS.update({name: ItemData(10 + i, GATES, contact=key) for i, (key, name) in enumerate(CONTACT_ITEMS.items())})
# the value is the number of the switch in the game's script, see catalogue.GRANTS
ITEMS.update({name: ItemData(40 + i, REWARDS, value=i) for i, (name, _, _) in enumerate(catalogue.GRANTS)})
ITEMS.update({f"Outfit: {name}": ItemData(49 + number, OUTFITS, DRESS, number) for number, name, _ in catalogue.OUTFITS})
ITEMS.update({cash(amount): ItemData(100 + i, CASH, MONEY, amount) for i, amount in enumerate(AMOUNTS)})
for _i, (_name, _weapon, _ammo, _weight) in enumerate(catalogue.WEAPONS):
    ITEMS[_name] = ItemData(200 + _i, WEAPONS, WEAPON, _weapon, _ammo, weight=_weight)
ITEMS["Health"] = ItemData(230, HELP, HEALTH, 100, weight=8)
ITEMS["Body Armour"] = ItemData(231, HELP, ARMOUR, 100, weight=10)
ITEMS["Police Bribe"] = ItemData(232, HELP, CLEAN, weight=8)
for _i, (_name, _model, _weight) in enumerate((
        ("Banshee", 160, 2), ("Cheetah", 146, 2), ("Infernus", 142, 2), ("Stinger", 133, 2), ("Hellenbach GT", 185, 2), ("Phobos VT", 186, 2),
        ("V8 Ghost", 187, 2), ("Thunder-Rodd", 189, 2), ("PCJ-600", 205, 3), ("Sanchez", 210, 2), ("Patriot", 137, 1), ("Hearse", 156, 1),
        ("Rhino", 162, 1))):
    ITEMS[f"Vehicle: {_name}"] = ItemData(240 + _i, VEHICLES, CAR, _model, weight=_weight)
for _i, (_name, _kind, _value, _extra) in enumerate((
        ("Wanted Level Trap", WANTED, 3, 0), ("Slow Motion Trap", SLOW, 0, 0), ("Fast Forward Trap", FAST, 0, 0),
        ("Earthquake Trap", SHAKE, 300, 0), ("Burning Car Trap", FIRE, 0, 0), ("Fog Trap", WEATHER, 3, 0),
        ("Hurricane Trap", WEATHER, 5, 0), ("Riot Trap", RIOT, 45, 0), ("Boomshine Trap", DRUNK, 8, 0))):
    ITEMS[_name] = ItemData(300 + _i, TRAPS, _kind, _value, _extra)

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
FINALE = story.LAST # the last marker of the story
FINALE_CHECK = catalogue.story_check(FINALE)

GROUP_NAMES: Dict[str, str] = {
    catalogue.STORY: "Story Missions", catalogue.SIDE_MISSION: "Races And Side Missions",
    catalogue.PACKAGE: "Hidden Packages", catalogue.PACKAGE_REWARD: "Hidden Package Milestones", catalogue.RAMPAGE: "Rampages",
    catalogue.STUNT: "Unique Stunts", catalogue.IMPORT: "Love Media Car List", catalogue.SIDE_JOB: "Side Jobs",
    catalogue.STREET_WEAPON: "Street Weapons", catalogue.STREET_ITEM: "Street Pickups",
    catalogue.HIDEOUT: "Safe House Pickups", catalogue.GUN_SHOP: "Gun Shops", catalogue.OUTFIT: "Worn Outfits"}
# What the shops sell is an item as well, and so are the clothes: check -> the thing
GOODS: Dict[str, str] = {c.name: c.name.replace("Worn", "Outfit") if c.category == catalogue.OUTFIT else c.name.split(": ")[1]
                         for c in catalogue.CHECKS if c.category in (catalogue.GUN_SHOP, catalogue.OUTFIT)}
# the first steps of each side job; everything above takes long
SHORT_JOBS = {"Paramedic": 6, "Firefighter": 6, "Vigilante": 6, "Taxi Driver": 25, "Tour Guide": 6, "Car Salesman": 3, "Bike Salesman": 5}


def is_long_job(check: catalogue.Check) -> bool:
    """"Taxi Driver: 50 fares" is, "Taxi Driver: 25 fares" is not. A step without a number is the last one."""
    if check.category != catalogue.SIDE_JOB:
        return False
    job, _, step = check.name.partition(": ")
    number = re.search(r"\d+", step)
    return bool(step) and (not number or int(number[0]) > SHORT_JOBS[job])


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
