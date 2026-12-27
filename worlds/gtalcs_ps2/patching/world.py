"""What Archipelago adds to the world outside the missions: received items, safe house weapons behind items, clothes,
rewards as items, and the counters for the checks the original keeps no note of.

Items that need the game's own machinery (weapons need their model, cars need a road) are carried out by a small script
thread. The add-on writes an order into script variables, the thread does it and clears the order. Everything else is
done by the add-on itself.
"""
from typing import Collection, Optional, Sequence

try:
    from . import scm
    from .missions import CHAR, FRAME, ON_MISSION, PLAYER, Code, State, copy, drop, is_, leads_to, put_before
    from .. import catalogue, story
except ImportError:
    import catalogue
    import scm
    import story
    from missions import CHAR, FRAME, ON_MISSION, PLAYER, Code, State, copy, drop, is_, leads_to, put_before

# The orders. The numbers are the ITEM_... numbers of runtime/mailbox.h.
MONEY, WEAPON, HEALTH, ARMOUR, WANTED, CLEAN, WEATHER, CAR, SLOW, FAST, KILL, SHAKE, FIRE, DRUNK, SAVE, DRESS = (
    1, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 17, 18, 19)
UPGRADE = 24            # + the number in catalogue.UPGRADES as value
EFFECT_TIME = 30000     # how long a weather or time effect lasts, in the game's milliseconds
WORN = 517              # sixteen marks: which clothes hang in the wardrobe
WEARS = 533             # what the player wears
AT_WARDROBE = scm.variable(1081)        # 1 while the player chooses clothes, and while a help text has to stay

# The remote grenades have a detonator, and a part of the minigun turns: these weapons need two models in memory
# before the player gets them. (With one missing, the game loses count and throws away textures that it still draws.)
SECOND_PART = {13: 291, 33: 294}


def _load(c: Code, model) -> None:
    wait, ready = c.label("items"), c.label("items")
    c.add("REQUEST_MODEL", model)
    c.here(wait)
    c.test([("NOT HAS_MODEL_LOADED", model)], ready)
    c.add("WAIT", 0)
    c.add("GOTO", wait)
    c.here(ready)


ARMOUR_SHARE = scm.variable(1098)       # how much a body armour is, in percent
# What the side jobs give for good: mission (0: the main script) -> commands and how often they stand there
JOB_REWARDS = {11: {"SET_PLAYER_NEVER_GETS_TIRED": 1}, 14: {"MAKE_PLAYER_FIRE_PROOF": 1}, 12: {"INCREASE_PLAYER_MAX_ARMOUR": 1}, 21: {"INCREASE_PLAYER_MAX_HEALTH": 1}, 22: {"INCREASE_PLAYER_MAX_HEALTH": 1}, 0: {"SET_GET_OUT_OF_JAIL_FREE": 1}}


def upgrades(script: scm.Script, state: State) -> None:
    """What the side jobs give for good is an item: the jobs no longer give it themselves."""
    for number, commands in JOB_REWARDS.items():
        part = script.missions[number] if number else script.main
        for name, times in commands.items():
            found = [o for o in part if o.name == name]
            if len(found) != times:
                raise ValueError(f"job {number} gives something else than expected ({name})")
            drop(part, found)
    share = [o for o in script.missions[12] if o.name == "SET_VAR_FLOAT" and o.args[0].value == ARMOUR_SHARE.value]
    if len(share) != 1:
        raise ValueError("the armour of the vigilante is not what it should be")
    drop(script.missions[12], share)
    # after a save was loaded, all of it is given again
    asked = {214: 2, 215: 0, 216: 1, 262: 5, 276: 3, 443: 4}
    loading = [o for o in script.missions[8] if o.name == "IS_INT_VAR_EQUAL_TO_NUMBER" and o.args[0].value in asked and o.args[1].value == 1]
    if sorted(o.args[0].value for o in loading) != [214, 215, 216, 262, 276, 443, 443]:
        raise ValueError("a saved game is loaded in another way than expected")
    for o in loading:
        o.args[0] = state[f"upgrade_{asked[o.args[0].value]}"]


def item_thread(script: scm.Script, state: State) -> scm.Label:
    """The script that carries out the add-on's orders. Returns the label to start."""
    c, s = Code(script), state
    start, top, dead, busy, calm = (c.label(f"items_{n}") for n in ("start", "top", "dead", "busy", "calm"))
    order, value, extra, model = s["order"], s["order_value"], s["order_extra"], s["order_model"]
    c.here(start)
    c.add("SCRIPT_NAME", "APITEMS")
    c.add("SET_VAR_INT", order, 0)
    drunk = scm.local(5)
    c.add("SET_LVAR_INT", drunk, 0)
    c.here(top)
    c.add("WAIT", 0)
    c.test([("IS_PLAYER_PLAYING", PLAYER)], dead)
    c.add("SET_VAR_INT", s["dead"], 0)
    jail = c.label("items")
    c.test([is_(s["upgrade_5"], 1)], jail)      # an arrest uses it up
    c.add("SET_GET_OUT_OF_JAIL_FREE", PLAYER, 1)
    c.here(jail)
    c.add("ADD_VAL_TO_INT_VAR", s["alive"], 1)      # the add-on sees that the player can be given something

    # weather and time go back to normal after a while
    c.test([("IS_INT_VAR_GREATER_THAN_NUMBER", s["weather_until"], 0)], calm)
    c.add("GET_GAME_TIMER", scm.local(0))
    c.test([("IS_INT_LVAR_GREATER_THAN_INT_VAR", scm.local(0), s["weather_until"])], calm)
    c.add("SET_VAR_INT", s["weather_until"], 0)
    c.add("RELEASE_WEATHER")
    c.add("SET_TIME_SCALE", 1.0)
    c.test([("IS_INT_LVAR_EQUAL_TO_NUMBER", drunk, 1)], calm)
    c.add("SET_LVAR_INT", drunk, 0)
    # the other effect of drinking, SET_PLAYER_DRUNKENNESS, was never finished in this game: the city stays invisible after it
    c.add("SET_DRUNK_INPUT_DELAY", PLAYER, 0)
    c.here(calm)
    c.test([("IS_INT_VAR_GREATER_THAN_NUMBER", order, 0)], top)

    def on(kind: int, *does: Sequence) -> None:
        other = c.label("items")
        c.test([is_(order, kind)], other)
        for made in does:
            c.add(*made)
        c.add("GOTO", busy)
        c.here(other)

    timer = [("GET_GAME_TIMER", s["weather_until"]), ("ADD_VAL_TO_INT_VAR", s["weather_until"], EFFECT_TIME)]
    on(MONEY, ("ADD_SCORE", PLAYER, value))
    on(HEALTH, ("SET_PLAYER_HEALTH", PLAYER, value))
    on(ARMOUR, ("ADD_ARMOUR_TO_PLAYER", PLAYER, value))
    on(WANTED, ("ALTER_WANTED_LEVEL_NO_DROP", PLAYER, value))
    on(CLEAN, ("CLEAR_WANTED_LEVEL", PLAYER))
    on(WEATHER, ("FORCE_WEATHER_NOW", value), *timer)
    on(SLOW, ("SET_TIME_SCALE", 0.5), *timer)
    on(FAST, ("SET_TIME_SCALE", 1.5), *timer)
    on(DRUNK, ("SET_DRUNK_INPUT_DELAY", PLAYER, value), ("SET_LVAR_INT", drunk, 1), *timer)
    on(SHAKE, ("SHAKE_CAM", value))
    on(DRESS, ("SET_VAR_INT_TO_VAR_INT", s["dress"], value))

    # what the side jobs of the original give for good
    for i, does in enumerate((
        [("SET_PLAYER_NEVER_GETS_TIRED", PLAYER, 1)],
        [("MAKE_PLAYER_FIRE_PROOF", PLAYER, 1)],
        [("INCREASE_PLAYER_MAX_ARMOUR", PLAYER, 50), ("SET_VAR_FLOAT", ARMOUR_SHARE, 150.0)],
        [("INCREASE_PLAYER_MAX_HEALTH", PLAYER, 25)],
        [("INCREASE_PLAYER_MAX_HEALTH", PLAYER, 25)],
        [("SET_GET_OUT_OF_JAIL_FREE", PLAYER, 1)])):
        other = c.label("items")
        c.test([is_(order, UPGRADE), is_(value, i)], other)
        for made in does:
            c.add(*made)
        c.add("SET_VAR_INT", s[f"upgrade_{i}"], 1)
        c.add("GOTO", busy)
        c.here(other)

    # a weapon: its model first
    other = c.label("items")
    c.test([is_(order, WEAPON)], other)
    _load(c, model)
    for weapon, part in SECOND_PART.items():
        one = c.label("items")
        c.test([is_(value, weapon)], one)
        _load(c, part)
        c.here(one)
    c.test([("IS_PLAYER_PLAYING", PLAYER)], top)    # died meanwhile: the order stays for later
    c.add("GIVE_WEAPON_TO_PLAYER", PLAYER, value, extra)
    c.add("MARK_MODEL_AS_NO_LONGER_NEEDED", model)
    for weapon, part in SECOND_PART.items():
        one = c.label("items")
        c.test([is_(value, weapon)], one)
        c.add("MARK_MODEL_AS_NO_LONGER_NEEDED", part)
        c.here(one)
    c.add("GOTO", busy)
    c.here(other)

    # a car on the nearest road
    other = c.label("items")
    c.test([is_(order, CAR)], other)
    _load(c, value)
    c.test([("IS_PLAYER_PLAYING", PLAYER)], top)
    x, y, z = scm.local(1), scm.local(2), scm.local(3)
    c.add("GET_PLAYER_COORDINATES", PLAYER, x, y, z)
    c.add("GET_CLOSEST_CAR_NODE", x, y, z, x, y, z)
    c.add("CREATE_CAR", value, x, y, z, scm.local(4))
    c.add("MARK_CAR_AS_NO_LONGER_NEEDED", scm.local(4))
    c.add("MARK_MODEL_AS_NO_LONGER_NEEDED", value)
    c.add("GOTO", busy)
    c.here(other)

    # somebody else died: the player's car blows up, or the player drops dead
    other, on_foot = c.label("items"), c.label("items")
    c.test([is_(order, KILL)], other)
    c.test([("IS_PLAYER_IN_ANY_CAR", PLAYER)], on_foot)
    c.add("STORE_CAR_PLAYER_IS_IN_NO_SAVE", PLAYER, scm.local(4))   # the other command only works in missions
    c.add("EXPLODE_CAR", scm.local(4))
    c.add("GOTO", busy)
    c.here(on_foot)
    c.add("EXPLODE_PLAYER_HEAD", PLAYER)
    c.add("GOTO", busy)
    c.here(other)

    # the car the player sits in catches fire
    other, on_foot = c.label("items"), c.label("items")
    c.test([is_(order, FIRE)], other)
    c.test([("IS_PLAYER_IN_ANY_CAR", PLAYER)], on_foot)
    c.add("STORE_CAR_PLAYER_IS_IN_NO_SAVE", PLAYER, scm.local(4))
    c.add("SET_CAR_HEALTH", scm.local(4), 240)
    c.add("GOTO", busy)
    c.here(on_foot)
    c.here(other)

    # before the add-on writes file 8: what the player carries, as the save points in the safe houses do it, and where they are
    other = c.label("items")
    c.test([is_(order, SAVE)], other)
    c.ops += _notes_for_a_save(script)
    c.add("GOTO", busy)
    c.here(other)

    c.here(busy)
    c.add("SET_VAR_INT", order, 0)
    c.add("GOTO", top)

    c.here(dead)
    arrested = c.label("items")
    c.test([("IS_PLAYER_DEAD", PLAYER)], arrested)
    c.add("SET_VAR_INT", s["dead"], 1)
    c.add("GOTO", top)
    c.here(arrested)    # in a mission the next wake-up is set to a hospital: the police have their own place
    c.test([is_(s["waking"], 1), ("HAS_PLAYER_BEEN_ARRESTED", PLAYER)], top)
    c.add("SET_VAR_INT", s["waking"], 2)
    c.add("OVERRIDE_NEXT_RESTART", s["cell_x"], s["cell_y"], s["cell_z"], s["cell_heading"])
    c.add("GOTO", top)
    script.main += c.done()
    return start


# ---------------------------------------------------------------- what is open from the start
def _notes_for_a_save(script: scm.Script) -> list:
    """A copy of what the safe houses do before the game is saved, with the place where the player stands now."""
    main = script.main
    first, = [i for i, o in enumerate(main) if any(label.name == "main_177b9" for label in o.labels)]
    last = next(i for i in range(first, len(main)) if main[i].name == "STORE_WANTED_LEVEL")
    ops = main[first:last + 1]
    places = [i for i, o in enumerate(ops) if o.name == "SET_VAR_FLOAT_TO_VAR_FLOAT"]
    if last - first != 60 or places != [1, 2, 3] or [ops[i].args[0].value for i in places] != [7, 8, 9] or ops[0].args[0].value != 6:
        raise ValueError(f"the save point is not what it should be ({last - first})")
    made, own = copy(ops), {label.name: script.new_label("notes") for o in ops for label in o.labels}
    for o, new in zip(ops, made):       # the copy jumps to its own places
        new.labels = [own[label.name] for label in o.labels]
        for i, arg in enumerate(new.args):
            if isinstance(arg.value, scm.Label):
                new.args[i] = scm.op("GOTO", own[arg.value.name]).args[0]
    made[1:4] = [scm.op("GET_PLAYER_COORDINATES", PLAYER, *(scm.variable(n) for n in (7, 8, 9)))]
    made.append(scm.op("GET_TIME_OF_DAY", scm.variable(1876), scm.variable(1875)))
    made[0].labels = []
    return made


def _part(script: scm.Script, name: str) -> list:
    """The instructions of one routine of the main script, from its label to its RETURN."""
    main = script.main
    start = next(i for i, o in enumerate(main) if any(label.name == name for label in o.labels))
    end = next(i for i in range(start, len(main)) if main[i].name == "RETURN")
    return main[start:end + 1]


def _thread(script: scm.Script, name: str) -> list:
    """The instructions of one script of the main part."""
    main = script.main
    start = next(i for i, o in enumerate(main) if o.name == "SCRIPT_NAME" and o.args[0].value == name)
    end = next((i for i in range(start + 1, len(main)) if main[i].name == "SCRIPT_NAME"), len(main))
    return main[start:end]


def open_shops(script: scm.Script, state: State) -> None:
    """The routine that stocks the shops asks the story's counters. Its answers for the end of the story are used from the
    start: every shop is on the map, every safe house is open, and the harbour's roads are in use. What the shops sell comes
    with the story as in the original, but the slots that were passed decide, not the parts of the story."""
    part = _part(script, "main_13605")
    marks = [o for o in part if o.name == "CALL" and leads_to(o, "main_edc3") and o.args[3].value == 3]
    if [o.args[2].value for o in marks] != [1, 2, 18, 3, 4, 5, 12, 13, 14]:
        raise ValueError("the marks of the shops are not what they should be")
    for o in marks[:6]:
        o.args[3] = scm.number(1)
    drop(script.main, marks[6:])
    houses = [o for o in part if o.name == "SET_VAR_INT" and o.args[0].value in (513, 514, 515) and o.args[1].value == 0]
    asked = [o for o in part if o.name == "IS_INT_VAR_EQUAL_TO_NUMBER" and o.args[0].value == 243]
    if len(houses) != 3 or len(asked) != 1:
        raise ValueError("the safe houses open in another way than expected")
    for o in houses:
        o.args[1] = scm.number(1)
    asked[0].args = [scm.variable(1119), scm.number(1)]
    counted = []
    for thread in ("INDAMMU", "PHIAMMU"):
        slot = 0
        for o in _thread(script, thread):
            if o.name == "IS_INT_VAR_GREATER_THAN_NUMBER" and o.args[0].value in _STOCK:
                slot = _STOCK[o.args[0].value]
                counted.append(slot)
            elif not (slot and o.name == "IS_INT_VAR_EQUAL_TO_NUMBER" and o.args[0].value in (1119, 1120, 240, 246, 301, 304, 451)):
                slot = slot if o.name == "ANDOR" else 0
                continue
            new = scm.op("IS_INT_VAR_EQUAL_TO_NUMBER", state[f"passed_{slot}"], 1)
            o.code, o.args, o.junk = new.code, new.args, {}
    if counted != list(_STOCK.values()):
        raise ValueError("the shops choose their stock in another way than expected")


# Side content: (the script or routine that asks, the contact's counter and the number it asks for, the slot that brings the
# counter there, how often it asks). Each question goes on with "or the next island is open", and here all of them always are.
_SIDE_CONTENT = (("main_13605", 241, 3, 49, 1), ("main_13605", 253, 3, 78, 1), ("main_13605", 250, 3, 73, 2),
                 ("ANGM", 244, 3, 55, 1), ("SLAH", 241, 7, 53, 1), ("FIREM", 305, 3, 101, 1))


def lock_side_content(script: scm.Script, state: State) -> None:
    """Side content opens after the marker where the original opens it."""
    if {slot for *_, slot, _ in _SIDE_CONTENT} != {slot for _, slot in catalogue.WITH_STORY}:
        raise ValueError("the patcher and the logic lock different things")
    for place, counter, number, slot, times in _SIDE_CONTENT:
        part = _part(script, place) if place.startswith("main_") else _thread(script, place)
        asked = [i for i, o in enumerate(part) if o.name in ("IS_INT_VAR_GREATER_THAN_NUMBER", "IS_INT_VAR_GREATER_OR_EQUAL_TO_NUMBER")
                 and [a.value for a in o.args] == [counter, number]]
        if len(asked) != times:
            raise ValueError(f"{place} asks {len(asked)} times for {counter} and {number}")
        for i in asked:
            first = next(k for k in range(i, -1, -1) if part[k].name == "ANDOR")
            end = next(k for k in range(i, len(part)) if part[k].name == "GOTO_IF_FALSE")
            islands = [o for o in part[first + 1:end] if o.args[0].value in (1119, 1120)]
            if not islands:
                raise ValueError(f"{place} does not ask for an island")
            for o in islands:
                new = scm.op("IS_INT_VAR_EQUAL_TO_NUMBER", state[f"passed_{slot}"], 1)
                o.code, o.args, o.junk = new.code, new.args, {}


# ---------------------------------------------------------------- behind items
SAFE_HOUSE_THREADS = ("INSAFEW", "COSAFEW", "SUSAFEW")


def hideout_items(script: scm.Script, state: State) -> None:
    """Each reward in the safe houses appears when its item was received, not when it was earned. The original's messages
    about it go, and so do the pickups that appear at once if the player is just there."""
    main = script.main
    models = [row[1] for row in catalogue.HIDEOUT_PICKUPS]
    for thread in SAFE_HOUSE_THREADS:
        changed = []
        for o in _thread(script, thread):
            if not o.name.startswith("CREATE_PICKUP"):
                continue
            number = models.index(o.args[0].value)
            end = main.index(o) - 1
            first = end
            while main[first - 1].name == "ANDOR" or main[first - 1].name.startswith("IS_INT_VAR"):
                first -= 1
            asked = main[first:end]
            if main[end].name != "GOTO_IF_FALSE" or not asked or len(asked) not in (1, 5):
                raise ValueError(f"{thread} is not what it should be")
            put_before(main, asked[0], [scm.op("IS_INT_VAR_EQUAL_TO_NUMBER", state.grant(number), 1)])
            drop(main, asked)
            changed.append(number)
        if sorted(changed) != list(range(len(models))):
            raise ValueError(f"{thread} creates other things than expected: {changed}")
    gone = []
    for thread in ("H_PACKS", "RAMPAGE"):
        gone += [o for o in _thread(script, thread) if o.name.startswith("CREATE_PICKUP") and o.args[0].value in models
                 or o.name == "PRINT_HELP" and str(o.args[0].value).startswith("PAGEB") and o.args[0].value != "PAGEB10"]
    if len([o for o in gone if o.name == "PRINT_HELP"]) != 9 or len(gone) != 9 + 3 * 10:
        raise ValueError(f"the rewards are not what they should be ({len(gone)})")
    drop(main, gone)


def clothes(script: scm.Script, state: State, change: scm.Label, with_story: bool = False) -> scm.Label:
    """All clothes hang in the wardrobe from the start, or each after the slot or the side mission that brings it in the original;
    the routine that brought them one by one is empty. A script of its own puts on what was received, as soon as the player
    stands somewhere and has nothing to do. change: the original's routine that puts clothes on."""
    main = script.main
    old = _part(script, "main_132e9")
    numbers = {o.args[2].value for o in old if o.name == "CALL" and leads_to(o, "main_126cc")}
    mine = [number for number, _, _ in catalogue.OUTFITS]
    if not numbers <= set(mine) or set(mine) - numbers - {7, 5}:
        raise ValueError(f"the wardrobe holds other clothes than expected: {sorted(numbers)}")
    drop(main, old[:-1])

    c = Code(script)
    start, top = c.label("clothes"), c.label("clothes")
    c.here(start)
    c.add("SCRIPT_NAME", "APDRESS")
    later = {number: state[f"passed_{way}"] if isinstance(way, int) else scm.variable(catalogue.CHECK_BY_NAME[way].variable)
             for number, _, way in catalogue.OUTFITS if with_story and way}
    for number in mine:
        if number not in later:
            c.add("SET_VAR_INT", scm.variable(WORN + number), 1)
    c.here(top)
    c.add("WAIT", 500)
    for number, passed in later.items():        # the original's way to hang one up tells the player as well
        closed = c.label("clothes")
        c.test([is_(passed, 1), is_(scm.variable(WORN + number), 0), is_(ON_MISSION, 0), is_(AT_WARDROBE, 0),
                ("IS_PLAYER_PLAYING", PLAYER)], closed)
        c.call(next(label for o in main for label in o.labels if label.name == "main_126cc"), number, frame=FRAME)
        c.here(closed)
    c.test([("IS_INT_VAR_GREATER_THAN_NUMBER", state["dress"], 0), is_(ON_MISSION, 0), is_(AT_WARDROBE, 0),
            ("IS_PLAYER_PLAYING", PLAYER), ("NOT IS_PLAYER_IN_ANY_CAR", PLAYER)], top)
    c.call(change, state["dress"], 0, frame=FRAME)
    c.add("SET_VAR_INT", state["dress"], 0)
    c.add("GOTO", top)
    main += c.done()
    return start


def any_clothes(script: scm.Script) -> None:
    """Slash TV and the Avenging Angels take the player whatever he wears."""
    overalls, = [o for o in script.missions[47] if o.name == "IS_PLAYER_WEARING"]
    entrance, = [o for o in script.main if o.at == 132077]
    angel, = [o for o in script.main if o.at == 228941]
    for o, number in (entrance, 2), (angel, 3):
        if o.name != "IS_INT_VAR_EQUAL_TO_NUMBER" or o.args != [scm.variable(WEARS), scm.number(number)]:
            raise ValueError("the side missions ask for clothes in another way than expected")
    for o in (overalls, entrance, angel):
        o.code, o.args, o.junk = scm.op("IS_PLAYER_PLAYING").code, [PLAYER], {}


# ---------------------------------------------------------------- counting what the original does not
_SHOPS = {catalogue.AMMU1: "INDAMMU", catalogue.AMMU2: "COMAMMU", catalogue.PHIL: "PHIAMMU"}
_GOODS = {12: "Grenades", 17: "Pistol", 19: "Shotgun", 23: "Micro SMG", 26: "M4", 27: "AK-47", 28: "Sniper Rifle", 30: "Rocket Launcher",
          31: "Flamethrower", 33: "Minigun"}


# 1 = it costs nothing, because a mission is about it (the flamethrower has a purchase of its own for that)
_PRESENTS = {("INDAMMU", "Pistol"): scm.variable(1948), ("PHIAMMU", "Rocket Launcher"): scm.variable(1094)}
# The stock grows with the story: the original's counter for somebody's missions, and the slot after which it has got there
_STOCK = {241: 50, 247: 64, 302: 95, 305: 102, 452: 114}


def _sell(script: scm.Script, start: int, end: int, given: scm.Op, bought: scm.Arg, state: State, first: bool, any_gun: bool,
          present: Optional[scm.Arg] = None) -> int:
    """A thing on sale changes hands somewhere between these two places. With `first`, the first purchase of it only sends the
    check; with `any_gun`, the add-on hands over a random weapon in its place. What is a `present` in a story mission stays as
    it is. Returns how many instructions were put in."""
    main, gun = script.main, given.name == "GIVE_WEAPON_TO_PLAYER"
    if not first and not (any_gun and gun):
        return 0
    gives = [i for i in range(start, end) if main[i].name == given.name and (not gun or main[i].args[1] == given.args[1])
             and main[i + 1].name != "GOTO"]        # that one is a present
    last = gives[-1] + (main[gives[-1] + 1].name == "SET_CURRENT_PLAYER_WEAPON")
    if not gives or last >= end or any(o.name in ("ADD_SCORE", "WAIT") for o in main[gives[0]:last]):
        raise ValueError("a shop hands its goods over in another way than expected")
    c = Code(script)
    behind, usual = c.label("sold"), c.label("sold")
    if present:
        c.test([("IS_INT_VAR_EQUAL_TO_NUMBER", present, 0)], usual)
    if first:
        c.test([("IS_INT_VAR_EQUAL_TO_NUMBER", bought, 1)], behind)
    if any_gun and gun:
        c.add("SET_VAR_INT", state["shop_gun"], 1)
        c.add("GOTO", behind)
    new = c.done()
    main[last + 1].labels.append(behind)
    new[0].labels += main[gives[0]].labels
    main[gives[0]].labels = [usual]
    main[gives[0]:gives[0]] = new
    return len(new)


def count_goods(script: scm.Script, state: State, checks: Collection[str] = (), any_gun: bool = False) -> None:
    """Notes every kind of thing the player buys in the shops: right after the money is taken. If their goods are checks, the
    first purchase only sends the check."""
    main = script.main
    for shop, thread in _SHOPS.items():
        goods = {(g[2], g[3]): g[0] for g in catalogue.SHOP_GOODS if g[1] == shop}
        part, counted, start = _thread(script, thread), set(), None
        for i, o in enumerate(part):
            if o.name != "ADD_SCORE":
                continue
            given = next(q for q in reversed(part[:i]) if q.name in ("GIVE_WEAPON_TO_PLAYER", "ADD_ARMOUR_TO_PLAYER"))
            what = "Body Armour" if given.name == "ADD_ARMOUR_TO_PLAYER" else _GOODS.get(given.args[1].value)
            code = goods.get((what, -o.args[1].value))
            if code is None:
                raise ValueError(f"{shop} sells {what} for {-o.args[1].value}")
            at, bought = main.index(o), state[catalogue.good(code)]
            at += _sell(script, main.index(part[0]) if start is None else start, at, given, bought, state,
                        catalogue.GUN_SHOP in checks, any_gun, _PRESENTS.get((thread, what)))
            main.insert(at + 1, scm.op("SET_VAR_INT", bought, 1))
            start = at + 2
            counted.add(code)
        if counted != set(goods.values()):
            raise ValueError(f"{shop} does not sell everything it should")


def count_jobs(script: scm.Script, state: State) -> None:
    """The best level of three jobs, the races that were won, and the clothes that were worn."""
    for mission, command, own in ((11, "REGISTER_AMBULANCE_LEVEL", "level_ambulance"), (14, "REGISTER_FIRE_LEVEL", "level_fire"),
                                  (12, "REGISTER_VIGILANTE_LEVEL", "level_vigilante")):
        ops = script.missions[mission]
        done, = [o for o in ops if o.name == command]
        c = Code(script)
        kept = c.label("level")
        c.test([("IS_INT_VAR_GREATER_THAN_INT_VAR", done.args[0], state[own])], kept)
        c.add("SET_VAR_INT_TO_VAR_INT", state[own], done.args[0])
        after = ops[ops.index(done) + 1]
        after.labels.append(kept)
        put_before(ops, after, c.done(), take_labels=False)
    for number, mission in enumerate(range(36, 42), 1):
        ops = script.missions[mission]
        paid, = [o for o in ops if o.name == "ADD_SCORE"]
        i = ops.index(paid)
        won = ops[i - 5:i - 2]
        if [o.name for o in won] != ["PLAY_MISSION_PASSED_TUNE", "CLEAR_WANTED_LEVEL", "IS_INT_VAR_EQUAL_TO_NUMBER"]:
            raise ValueError(f"race {number} is won in another way than expected")
        ops.insert(i - 4, scm.op("SET_VAR_INT", state[f"race_{number}"], 1))
    # the wardrobe: the player pressed the button for "these"
    main = script.main
    chosen, = [o for o in main if any(label.name == "main_12ebe" for label in o.labels)]
    dress = main[main.index(chosen) + 5]
    if dress.name != "CALL" or not leads_to(dress, "main_73f4"):
        raise ValueError("the wardrobe is not what it should be")
    c = Code(script)
    plain, clothes = c.label("worn"), scm.local(17)     # the first one the wardrobe does not use itself
    c.add("SET_LVAR_INT_TO_VAR_INT", clothes, scm.variable(WEARS))
    c.test([("IS_INT_VAR_GREATER_THAN_NUMBER", scm.variable(WEARS), 1)], plain)
    first = state.index["worn_2"]
    if [state.index[f"worn_{n}"] - first for n in range(2, 16)] != list(range(14)):
        raise ValueError("the marks for the clothes do not stand in a row")
    c.add("SET_VAR_INT", scm.Arg(scm.GLOBALS, (first - 2, clothes.value, 16)), 1)
    after = main[main.index(dress) + 1]
    after.labels.append(plain)
    put_before(main, after, c.done(), take_labels=False)


def rewards_as_items(script: scm.Script, categories: Sequence[str]) -> None:
    """The original's cash for packages, rampages and stunt jumps goes into the item pool instead. What races and jobs pay
    stays: they can be done again and again."""
    main = script.main

    def take(thread: str, wanted: Sequence, shown: int) -> None:
        part = _thread(script, thread)
        paid = [o for o in part if o.name == "ADD_SCORE" and o.args[1] in wanted]
        text = [o for o in part if o.name == "PRINT_WITH_NUMBER_BIG" and o.args[0].value == "REWARD" and o.args[1] in wanted]
        if len(paid) != len(wanted) or len(text) != shown:
            raise ValueError(f"{thread} pays in another way than expected")
        drop(main, paid + text)
    if catalogue.PACKAGE in categories:
        take("H_PACKS", [scm.number(250)], 0)
    if catalogue.PACKAGE_REWARD in categories:
        take("H_PACKS", [scm.number(50000)], 0)
    if catalogue.RAMPAGE in categories:
        take("RAMPAGE", [scm.variable(2602)], 1)
    if catalogue.STUNT in categories:
        take("USJ", [scm.variable(209), scm.number(10000)], 2)


PACKAGES = 561          # how many hidden packages the player has: the original's own counter
PACKAGE_FLAGS = range(11, 111)          # which ones were picked up. These are saved, the counter is not
ALL_PACKAGES = 120      # the reward for all of them was given


def packages_as_items(script: scm.Script, state: State, paid: bool) -> None:
    """Hidden packages are items: the add-on counts those that come, and nothing else moves the original's counter. What lies
    at their places is noted as picked up, so that it does not come back, and pays what the original pays for one.
    paid: the money for all of them together is an item."""
    places, main, counter = script.missions[1], script.main, scm.variable(PACKAGES)

    def expect(found: Sequence[scm.Op], *names: str) -> Sequence[scm.Op]:
        if [o.name for o in found] != list(names):
            raise ValueError(f"the hidden packages are counted in another way than expected: {found}")
        return found
    # Whenever the script starts it counts what was picked up, and leaves out all places once every reward was given. The number of
    # received ones takes the place of that, and each place that was not visited yet keeps its pickup.
    over = expect(places[1:5], "IS_INT_VAR_EQUAL_TO_NUMBER", "GOTO_IF_FALSE", "C05F0", "GOTO")
    adds = [o for o in places if o.name == "ADD_VAL_TO_INT_VAR" and o.args[0].value == PACKAGES]
    shown = expect(places[-2:], "C05F0", "TERMINATE_THIS_SCRIPT")[0]        # C05F0: the number in the statistics
    if over[0].args[0].value != ALL_PACKAGES or len(adds) != len(PACKAGE_FLAGS) or shown.args[0] != counter:
        raise ValueError("the hidden packages are not what they should be")
    drop(places, [*over, *adds])
    put_before(places, shown, [scm.op("SET_VAR_INT_TO_VAR_INT", counter, state["packages"])])

    # The script that watches them. What is picked up no longer counts and shows nothing, and the rewards for ten, twenty and so
    # on are looked at in every round: one at a time, as in the original.
    part = _thread(script, "H_PACKS")
    finished = expect(part[2:6], "IS_INT_VAR_GREATER_THAN_NUMBER", "GOTO_IF_FALSE", "WAIT", "TERMINATE_THIS_SCRIPT")
    top, playing = part[6], expect(part[7:9], "IS_PLAYER_PLAYING", "GOTO_IF_FALSE")[1]
    add, = [i for i, o in enumerate(part) if o.name == "ADD_VAL_TO_INT_VAR" and o.args[0].value == PACKAGES]
    again, *counted = expect(part[add - 1:add + 7], "GOTO", "ADD_VAL_TO_INT_VAR", "C05F0", "IS_NUMBER_GREATER_THAN_INT_VAR",
                             "GOTO_IF_FALSE", "PRINT_WITH_2_NUMBERS_BIG", "GOTO", "PRINT_BIG")
    first = next(o for o in part[add + 7:] if o.name != "ADD_SCORE")
    ends = expect(part[-3:], "WAIT", "TERMINATE_THIS_SCRIPT", "GOTO")
    loop, = top.labels
    if finished[0].args[0] != counter or top.name != "WAIT" or not again.labels or not leads_to(playing, again.labels[0].name) \
            or not leads_to(again, loop.name) or not leads_to(ends[2], loop.name) \
            or first.name != "IS_INT_VAR_EQUAL_TO_NUMBER" or first.args[0].value != ALL_PACKAGES - 9:
        raise ValueError("the hidden packages are watched in another way than expected")
    rewards = script.new_label("rewards")
    first.labels.append(rewards)
    playing.args[0], again.args[0] = scm.op("GOTO", loop).args[0], scm.op("GOTO", rewards).args[0]
    cash = [o for o in part if paid and o.name == "PRINT_HELP" and o.args[0].value == "PAGEB10"]    # it promises the money
    drop(main, [*finished, *counted, *ends[:2], *cash])


def dress_player(script: scm.Script, mission: list, change: scm.Label) -> None:
    """The player gets the look of this mission before anything else. The screen is dark at this point. change: the original's
    routine that puts clothes on; loading them is what brings the new look, see change_look in runtime/addon.c."""
    i = next(i for i, o in enumerate(mission) if o.name == "SCRIPT_NAME") + 1
    c = Code(script)
    c.call(change, scm.variable(WEARS), 0, frame=FRAME)
    mission[i:i] = c.done()
