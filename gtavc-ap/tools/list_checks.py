"""Write docs/checks.md: every check and every item of the world, read from the world's own tables.

    python tools/list_checks.py            write the list
    python tools/list_checks.py --check    only say whether the list is up to date
"""
import importlib
import os
import sys
import types

HERE = os.path.dirname(os.path.abspath(__file__))
WORLD = os.path.join(HERE, "..", "..", "worlds", "gtavc_ps2")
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
    "PROPERTY": "Buy it. The houses are for sale from the start.",
    "PACKAGE": "Pick up what lies at this place. It sends what this place holds; your own hidden packages are items.",
    "PACKAGE_REWARD": "Have this many hidden packages. With Randomize Hidden Packages, the ones you receive count.",
    "RAMPAGE": "Finish the rampage.",
    "STUNT": "Land the jump.",
    "ROBBERY": "Point a gun at the shopkeeper until the till is empty.",
    "IMPORT": "Bring the vehicle to the garage at Sunshine Autos, which you have to own. The next list opens when one is full.",
    "SIDE_JOB": "Get this far in the side job.",
    "STREET_WEAPON": "Pick up what lies at this place, once.",
    "STREET_ITEM": "Pick up what lies at this place, once. What is for sale costs a little money.",
    "HIDEOUT": "Pick up what appears in this hideout, once. With Randomize Hideout Rewards it appears when you receive its item.",
    "GUN_SHOP": "Buy it. The first purchase only sends the check, from the second one on you get it.",
    "TOOL_SHOP": "Buy it. The first purchase only sends the check, from the second one on you get it.",
    "OUTFIT": "Put it on once.",
}
KINDS = {
    "Mission Progress": "Open story markers, see Mission Progression Gates",
    "Hideout Rewards": "Make this weapon appear in the hideouts, or park this vehicle where the original has it",
    "Money": "Pays this amount",
    "Weapons": "Gives the weapon with ammunition, as soon as its place among your weapons is free",
    "Clothes": "You wear them as soon as you stand somewhere and no mission is running",
    "Supplies": "Work at once, health and armour as soon as there is room",
    "Vehicles": "Puts the vehicle beside you",
    "Traps": "Work at once, for a while",
    "Upgrades": "What a side job gives for good in the original",
    "Collectibles": "One more of them. Only the ones you receive count, see Randomize Hidden Packages",
}


def page() -> str:
    catalogue, names, story = _load()
    out = ["# Every check and item", "",
           "Made by `tools/list_checks.py` from the world's own tables. Do not edit it by hand.", "",
           "## Checks", "", "| Group | Checks |", "|---|---|"]
    for category in catalogue.CATEGORIES:
        out.append(f"| {names.GROUP_NAMES[category]} | {sum(c.category == category for c in catalogue.CHECKS)} |")
    out += [f"| **Together** | **{len(catalogue.CHECKS)}** |", "",
            f'"{names.FINALE_CHECK}" is the last marker of the story. With the goal "last mission" passing it wins the '
            f"game, so it is not a check then.", ""]
    markers = {c.number: c.name for c in catalogue.CHECKS if c.category == catalogue.STORY}
    bought = {c.number: c.name for c in catalogue.CHECKS if c.category == catalogue.PROPERTY}
    about = {getattr(catalogue, key): text for key, text in ABOUT.items()}
    for category in catalogue.CATEGORIES:
        checks = [c for c in catalogue.CHECKS if c.category == category]
        out += [f"### {names.GROUP_NAMES[category]}", "", about[category], ""]
        place, money = any(len(c.places) == 1 for c in checks), any(c.reward for c in checks)
        needs = any(c.after or c.owned for c in checks)
        out.append("| Check | Island |" + (" Place (x, y) |" if place else "") + (" Paid in the original |" if money else "")
                   + (" Only after |" if needs else ""))
        out.append("|---|---|" + ("---|" if place else "") + ("---|" if money else "") + ("---|" if needs else ""))
        for c in checks:
            where = f" {c.places[0][0]:.0f}, {c.places[0][1]:.0f} |" if len(c.places) == 1 else " |"
            out.append(f"| {c.name} | {story.ISLANDS.get(c.island, 'Everywhere')} |" + (where if place else "")
                       + ((f" ${c.reward:,} |" if c.reward else " |") if money else "")
                       + (" |".join((" " * bool(c.after or c.owned) + ", ".join(
                           name for name in (markers.get(c.after), bought.get(c.owned)) if name), "")) if needs else ""))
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
