"""The Archipelago names and numbers of everything. Numbers never change once a version is out.

An item is what the game does when it arrives: `kind`, `value` and `extra` are what the client writes into the game's
mailbox (the ITEM_... numbers of runtime/mailbox.h).
"""
from typing import Dict, List, NamedTuple, Tuple

from . import catalogue, story

GAME = "Grand Theft Auto Vice City Stories PS2"
BASE = 215900000    # the disc's serial number is SLUS-21590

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


GATES, REWARDS, OUTFITS, UNLOCKS, CASH, WEAPONS, HELP, VEHICLES, TRAPS, UPGRADES, COLLECTIBLES = (
    "Mission Progress", "Safe House Rewards", "Outfits", "Unlocks", "Money", "Weapons", "Supplies", "Vehicles", "Traps", "Upgrades",
    "Collectibles")
GRANTED = (REWARDS, UNLOCKS)      # these turn on one of the switches in catalogue.GRANTS

PROGRESSIVE = "Progressive Mission"
CONTACT_ITEMS: Dict[str, str] = {c.key: f"Progressive {c.name}" for c in story.CONTACTS}
HIDEOUT_ITEMS: Tuple[str, ...] = tuple(name for name, kind, _ in catalogue.GRANTS if kind == catalogue.SAFE_HOUSE)
OUTFIT_ITEMS: Tuple[str, ...] = tuple(f"Outfit: {name}" for _, name in catalogue.OUTFITS)
AMOUNTS = (50, 100, 250, 500, 750, 1000, 1500, 2000, 2500, 3000, 4000, 5000, 7500, 10000, 25000, 50000, 100000, 500000)


def cash(amount: int) -> str:
    return f"${amount:,}"


ITEMS: Dict[str, ItemData] = {PROGRESSIVE: ItemData(1, GATES)}
ITEMS.update({name: ItemData(10 + i, GATES, contact=key) for i, (key, name) in enumerate(CONTACT_ITEMS.items())})
# the value is the number of the switch in the game's script, see catalogue.GRANTS
ITEMS.update({name: ItemData(40 + i, REWARDS, value=i) if kind == catalogue.SAFE_HOUSE else ItemData(62, UNLOCKS, value=i)
              for i, (name, kind, _) in enumerate(catalogue.GRANTS)})
ITEMS.update({f"Outfit: {name}": ItemData(48 + number, OUTFITS, DRESS, number) for number, name in catalogue.OUTFITS})
ITEMS.update({cash(amount): ItemData(100 + i, CASH, MONEY, amount) for i, amount in enumerate(AMOUNTS)})
for _i, (_name, _weapon, _ammo, _weight) in enumerate(catalogue.WEAPONS):
    ITEMS[_name] = ItemData(200 + _i, WEAPONS, WEAPON, _weapon, _ammo, weight=_weight)
ITEMS["Health"] = ItemData(230, HELP, HEALTH, 100, weight=8)
ITEMS["Body Armour"] = ItemData(231, HELP, ARMOUR, 100, weight=10)
ITEMS["Police Bribe"] = ItemData(232, HELP, CLEAN, weight=8)
for _i, (_name, _model, _weight) in enumerate((
        ("Banshee", 175, 2), ("Cheetah", 172, 2), ("Infernus", 270, 2), ("Stinger", 254, 2), ("Comet", 266, 2), ("Phoenix", 256, 2),
        ("Sabre Turbo", 273, 2), ("Deluxo", 187, 2), ("PCJ-600", 212, 3), ("Sanchez", 205, 2), ("Streetfighter", 252, 2), ("Patriot", 209, 1),
        ("Rhino", 246, 1))):
    ITEMS[f"Vehicle: {_name}"] = ItemData(240 + _i, VEHICLES, CAR, _model, weight=_weight)
for _i, (_name, _kind, _value, _extra) in enumerate((
        ("Wanted Level Trap", WANTED, 3, 0), ("Slow Motion Trap", SLOW, 0, 0), ("Fast Forward Trap", FAST, 0, 0),
        ("Earthquake Trap", SHAKE, 300, 0), ("Burning Car Trap", FIRE, 0, 0), ("Fog Trap", WEATHER, 3, 0),
        ("Hurricane Trap", WEATHER, 5, 0), ("Riot Trap", RIOT, 45, 0), ("Drunk Trap", DRUNK, 8, 0))):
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
FINALE = story.LAST     # the last marker of the story
FINALE_CHECK = catalogue.story_check(FINALE)

GROUP_NAMES: Dict[str, str] = {
    catalogue.STORY: "Story Missions", catalogue.SIDE_MISSION: "Races And Side Missions",
    catalogue.PACKAGE: "Red Balloons", catalogue.PACKAGE_REWARD: "Red Balloon Milestones", catalogue.RAMPAGE: "Rampages",
    catalogue.STUNT: "Unique Stunts", catalogue.IMPORT: "Car And Boat Collection", catalogue.SIDE_JOB: "Side Jobs",
    catalogue.EMPIRE: "Vice City Empire", catalogue.STREET_WEAPON: "Street Weapons", catalogue.STREET_ITEM: "Street Pickups",
    catalogue.HIDEOUT: "Safe House Pickups", catalogue.GUN_SHOP: "Gun Shops",
    catalogue.VEHICLE_SHOP: "Vehicle Sellers", catalogue.OUTFIT: "Worn Outfits"}
# What the shops sell is an item as well, and so are the clothes: check -> the thing
GOODS: Dict[str, str] = {c.name: c.name.replace("Worn", "Outfit") if c.category == catalogue.OUTFIT else c.name.split(": ")[1]
                         for c in catalogue.CHECKS if c.category in (catalogue.GUN_SHOP, catalogue.OUTFIT)}
# the first steps of each side job; everything above takes long
SHORT_JOBS = {"Paramedic": 6, "Fire Fighter": 6, "Vigilante": 6, "Air Rescue": 6, "Taxi Driver": 25}


def is_long(check: catalogue.Check) -> bool:
    """"Taxi Driver: 50 fares" is, "Taxi Driver: 25 fares" is not. In the empire it is the highest titles and more than 15 sites."""
    if check.category == catalogue.EMPIRE:
        return check.least > (15 if check.variable == catalogue.SITES else 1)
    if check.category != catalogue.SIDE_JOB:
        return False
    return check.least > SHORT_JOBS[check.name.partition(": ")[0]]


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
