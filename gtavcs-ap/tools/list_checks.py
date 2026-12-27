"""Write docs/checks.md: every check and every item of the world, read from the world's own tables.

    python tools/list_checks.py            write the list
    python tools/list_checks.py --check    only say whether the list is up to date
"""
import importlib
import os
import sys
import types

HERE = os.path.dirname(os.path.abspath(__file__))
WORLD = os.path.join(HERE, "..", "..", "worlds", "gtavcs_ps2")
PAGE = os.path.join(HERE, "..", "docs", "checks.md")


def _load():
    """The tables alone, without the world's __init__, which needs Archipelago."""
    package = types.ModuleType("tables")
    package.__path__ = [WORLD]
    sys.modules["tables"] = package
    return tuple(importlib.import_module(f"tables.{n}") for n in ("catalogue", "names", "story"))


ABOUT = {
    "STORY": "Pass the mission that starts at this marker, whichever it is. The numbers count the markers of one contact.",
    "SIDE_MISSION": "Win the race, or finish the event. They start where the original starts them.",
    "PACKAGE": "Shoot or run into the red balloon that floats at this place. It sends what this place holds; your own red balloons are items.",
    "PACKAGE_REWARD": "Have this many red balloons. With Randomize Red Balloons, the ones you receive count.",
    "RAMPAGE": "Finish the rampage.",
    "STUNT": "Land the jump.",
    "IMPORT": "Bring the vehicle to the docks in Viceport, a boat to the jetty there. The cars are wanted in three lists of eight, one after the other.",
    "SIDE_JOB": "Get this far in the side job.",
    "EMPIRE": "Build up your business empire. It begins with the third part of the story.",
    "STREET_WEAPON": "Pick up what lies at this place, once.",
    "STREET_ITEM": "Pick up what lies at this place, once.",
    "HIDEOUT": "Pick up what appears in a safe house, once. With Randomize Safe House Rewards it appears when you receive its item.",
    "OUTFIT": "Take it out of the wardrobe and put it on, once.",
    "GUN_SHOP": "Buy it. The first purchase only sends the check, from the second one on you get it.",
    "VEHICLE_SHOP": "Buy it once from the seller on the street.",
}
KINDS = {
    "Mission Progress": "Open story markers, see Mission Progression Gates",
    "Safe House Rewards": "Make this weapon appear in the safe houses",
    "Outfits": "You wear them as soon as you stand somewhere and no mission is running",
    "Unlocks": "Puts the helicopter for Skywolf on its place at the airport",
    "Money": "Pays this amount",
    "Weapons": "Gives the weapon with ammunition, as soon as its place among your weapons is free",
    "Supplies": "Work at once, health and armour as soon as there is room",
    "Vehicles": "Puts the vehicle beside you",
    "Traps": "Work at once, for a while",
    "Upgrades": "What a side job gives for good in the original",
    "Collectibles": "One more of them. Only the ones you receive count, see Randomize Red Balloons",
}


def _needs(check, markers) -> str:
    """What has to be there first. A star: only with Story Locks."""
    found = [markers.get(check.after, ""), check.needs_item]
    if check.story and check.story != check.after:
        found.append(markers[check.story] + " *")
    return ", ".join(x for x in found if x)


def page() -> str:
    catalogue, names, story = _load()
    out = ["# Every check and item", "",
           "Made by `tools/list_checks.py` from the world's own tables. Do not edit it by hand.", "",
           "## Checks", "", "| Group | Checks |", "|---|---|"]
    for category in catalogue.CATEGORIES:
        out.append(f"| {names.GROUP_NAMES[category]} | {sum(c.category == category for c in catalogue.CHECKS)} |")
    out += [f"| **Together** | **{len(catalogue.CHECKS)}** |", "",
            f'"{names.FINALE_CHECK}" is the last marker of the story. With the goal "last mission" passing it wins the '
            f"game, so it is not a check then.", "",
            "A marker with a star has to be passed first only with the setting Story Locks, which is on unless you turn it off.", ""]
    markers = {c.number: c.name for c in catalogue.CHECKS if c.category == catalogue.STORY}
    about = {getattr(catalogue, key): text for key, text in ABOUT.items()}
    for category in catalogue.CATEGORIES:
        checks = [c for c in catalogue.CHECKS if c.category == category]
        out += [f"### {names.GROUP_NAMES[category]}", "", about[category], ""]
        place, money = any(len(c.places) == 1 for c in checks), any(c.reward for c in checks)
        needs = any(c.after or c.story or c.needs_item for c in checks) and category != catalogue.HIDEOUT
        out.append("| Check | Island |" + (" Place (x, y) |" if place else "") + (" Paid in the original |" if money else "")
                   + (" Needs |" if needs else ""))
        out.append("|---|---|" + ("---|" if place else "") + ("---|" if money else "") + ("---|" if needs else ""))
        for c in checks:
            where = f" {c.places[0][0]:.0f}, {c.places[0][1]:.0f} |" if len(c.places) == 1 else " |"
            out.append(f"| {c.name} | {story.ISLANDS.get(c.island, 'Everywhere')} |" + (where if place else "")
                       + ((f" ${c.reward:,} |" if c.reward else " |") if money else "")
                       + (f" {_needs(c, markers)} |".replace("  |", " |") if needs else ""))
        out.append("")
    out += ["## Items", ""]
    groups = {}
    for name, item in names.ITEMS.items():
        groups.setdefault(item.group, []).append(name)
    if set(groups) != set(KINDS):
        raise SystemExit("KINDS in this file does not fit the items any more")
    out += ["| Group | What they do | Items |", "|---|---|---|"]
    out += [f"| {group} | {KINDS[group]} | {', '.join(items)} |" for group, items in groups.items()]
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    text = page()
    if "--check" in sys.argv:
        with open(PAGE, encoding="utf8") as f:
            same = f.read() == text
        print("up to date" if same else "docs/checks.md is out of date: run this without --check")
        sys.exit(not same)
    with open(PAGE, "w", encoding="utf8", newline="\n") as f:
        f.write(text)
    print(f"{len(text.splitlines())} lines written")
