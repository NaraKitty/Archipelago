"""What Archipelago adds to the world outside the missions: received items and rewards that became items.

Items that need the game's own machinery (weapons need their model, cars need a road) are carried out by a small script
thread. The add-on writes an order into script variables, the thread does it and clears the order. Everything else is
done by the add-on itself.
"""
import re
from random import Random
from typing import List, NamedTuple, Sequence, Tuple, Union

if __package__:
    from .. import catalogue, story
    from . import scm
    from .missions import CHAR, ON_MISSION, PLAYER, Code, State, drop
else:
    import catalogue
    import scm
    import story
    from missions import CHAR, ON_MISSION, PLAYER, Code, State, drop

# The orders. The numbers are the ITEM_... numbers of runtime/mailbox.h.
MONEY, WEAPON, HEALTH, ARMOUR, WANTED, CLEAN, WEATHER, CAR, SLOW, FAST, KILL, SHAKE, FIRE, DRUNK, SKILL, TYRES, JETPACK = (
    1, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 17, 18, 19, 20)
DRESS = 32              # + part of the body
JETPACK_MODEL = 370
UPGRADE = 24            # + the number in catalogue.UPGRADES as value
EFFECT_TIME = 30000     # how long a weather or time effect lasts, in the game's milliseconds

# The satchel charges have a detonator: this weapon needs two models in memory before the player gets it.
SECOND_PART = {39: 364}


# What the side jobs give for good: mission (0: the main script) -> commands and how often they stand there
JOB_REWARDS = {125: {"SET_PLAYER_NEVER_GETS_TIRED": 1}, 123: {"MAKE_PLAYER_FIRE_PROOF": 1}, 124: {"INCREASE_PLAYER_MAX_ARMOUR": 1}, 122: {"INCREMENT_FLOAT_STAT_NO_MESSAGE": 1}, 121: {"SET_ALL_TAXIS_HAVE_NITRO": 1}}


def upgrades(script: scm.Script, state: State) -> None:
    """What the side jobs give for good is an item: the jobs no longer give it themselves."""
    for number, commands in JOB_REWARDS.items():
        part = script.missions[number] if number else script.main
        for name, times in commands.items():
            found = [o for o in part if o.name == name]
            if len(found) != times:
                raise ValueError(f"job {number} gives something else than expected ({name})")
            drop(part, found)


def item_thread(script: scm.Script, state: State, stashes: Sequence[scm.Op] = ()) -> scm.Label:
    """The script that carries out the add-on's orders. Returns the label to start. stashes: see `stash_items`."""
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
    c.add("ADD_VAL_TO_INT_VAR", s["alive"], 1)      # the add-on sees that the player can be given something

    # the stash weapons: 1 = the item came, 2 = the weapon lies there
    for i, made in enumerate(stashes):
        other = c.label("items")
        c.test([("IS_INT_VAR_EQUAL_TO_NUMBER", s.grant(i), 1)], other)
        c.add("SET_VAR_INT", s.grant(i), 2)
        c.put(made)
        c.here(other)

    # a jetpack waits until the player stands under the open sky
    other = c.label("items")
    c.test([("IS_INT_VAR_GREATER_THAN_NUMBER", s["jetpacks"], 0)], other)
    c.add("GET_CHAR_AREA_VISIBLE", CHAR, scm.local(1))
    c.test([("NOT IS_CHAR_IN_ANY_CAR", CHAR), ("NOT IS_CHAR_SWIMMING", CHAR), ("NOT IS_PLAYER_USING_JETPACK", PLAYER),
            ("IS_INT_LVAR_EQUAL_TO_NUMBER", scm.local(1), 0)], other)
    _load(c, scm.number(JETPACK_MODEL))
    c.test([("IS_PLAYER_PLAYING", PLAYER)], top)
    c.add("SUB_VAL_FROM_INT_VAR", s["jetpacks"], 1)
    c.add("TASK_JETPACK", CHAR)
    c.add("MARK_MODEL_AS_NO_LONGER_NEEDED", JETPACK_MODEL)
    c.here(other)

    # new clothes are seen when the player stands outside and has nothing to do
    other = c.label("items")
    c.test([("IS_INT_VAR_GREATER_THAN_NUMBER", s["dress"], 0)], other)
    c.add("GET_CHAR_AREA_VISIBLE", CHAR, scm.local(1))
    c.test([("IS_INT_VAR_EQUAL_TO_NUMBER", ON_MISSION, 0), ("IS_PLAYER_CONTROL_ON", PLAYER), ("NOT IS_CHAR_IN_ANY_CAR", CHAR),
            ("NOT IS_CHAR_SWIMMING", CHAR), ("NOT IS_PLAYER_USING_JETPACK", PLAYER), ("IS_INT_LVAR_EQUAL_TO_NUMBER", scm.local(1), 0)], other)
    c.add("SET_VAR_INT", s["dress"], 0)
    c.add("GIVE_PLAYER_CLOTHES", PLAYER, 0, 0, WHOLE)       # the suit of a job would hide them
    c.add("BUILD_PLAYER_MODEL", PLAYER)
    c.here(other)

    # a saved game does not remember this one
    other = c.label("items")
    c.test([("IS_INT_VAR_EQUAL_TO_NUMBER", s["upgrade_4"], 1)], other)
    c.add("SET_ALL_TAXIS_HAVE_NITRO", 1)
    c.here(other)

    # weather and time go back to normal after a while
    c.test([("IS_INT_VAR_GREATER_THAN_NUMBER", s["weather_until"], 0)], calm)
    c.add("GET_GAME_TIMER", scm.local(0))
    c.test([("IS_INT_LVAR_GREATER_THAN_INT_VAR", scm.local(0), s["weather_until"])], calm)
    c.add("SET_VAR_INT", s["weather_until"], 0)
    c.add("RELEASE_WEATHER")
    c.add("SET_TIME_SCALE", 1.0)
    c.test([("IS_INT_LVAR_EQUAL_TO_NUMBER", drunk, 1)], calm)
    c.add("SET_LVAR_INT", drunk, 0)
    c.add("SET_PLAYER_DRUNKENNESS", PLAYER, 0)
    c.add("SET_DRUNK_INPUT_DELAY", PLAYER, 0)
    c.here(calm)
    c.test([("IS_INT_VAR_GREATER_THAN_NUMBER", order, 0)], top)

    def on(kind: int, *does: Sequence) -> None:
        other = c.label("items")
        c.test([("IS_INT_VAR_EQUAL_TO_NUMBER", order, kind)], other)
        for made in does:
            c.add(*made)
        c.add("GOTO", busy)
        c.here(other)

    timer = [("GET_GAME_TIMER", s["weather_until"]), ("ADD_VAL_TO_INT_VAR", s["weather_until"], EFFECT_TIME)]
    on(MONEY, ("ADD_SCORE", PLAYER, value))
    on(HEALTH, ("SET_CHAR_HEALTH", CHAR, value))
    on(ARMOUR, ("ADD_ARMOUR_TO_CHAR", CHAR, value))
    on(WANTED, ("ALTER_WANTED_LEVEL_NO_DROP", PLAYER, value))
    on(CLEAN, ("CLEAR_WANTED_LEVEL", PLAYER))
    on(WEATHER, ("FORCE_WEATHER_NOW", value), *timer)
    on(SLOW, ("SET_TIME_SCALE", 0.5), *timer)
    on(FAST, ("SET_TIME_SCALE", 1.5), *timer)
    on(DRUNK, ("SET_PLAYER_DRUNKENNESS", PLAYER, value), ("SET_DRUNK_INPUT_DELAY", PLAYER, extra), ("SET_LVAR_INT", drunk, 1), *timer)
    on(SHAKE, ("SHAKE_CAM", value))
    on(JETPACK, ("ADD_VAL_TO_INT_VAR", s["jetpacks"], 1))
    on(SKILL, ("INCREMENT_FLOAT_STAT", value, extra))       # the client sends a number with a point in it

    # a piece of clothing, for the part of the body that stands in the order
    other, part = c.label("items"), scm.local(1)
    c.test([("IS_INT_VAR_GREATER_THAN_NUMBER", order, DRESS - 1)], other)
    c.add("SET_LVAR_INT_TO_VAR_INT", part, order)
    c.add("SUB_VAL_FROM_INT_LVAR", part, DRESS)
    c.add("GIVE_PLAYER_CLOTHES", PLAYER, value, extra, part)
    c.add("SET_VAR_INT", s["dress"], 1)
    c.add("GOTO", busy)
    c.here(other)

    # what the side jobs of the original give for good
    for i, does in enumerate((
        [("SET_PLAYER_NEVER_GETS_TIRED", PLAYER, 1)],
        [("MAKE_PLAYER_FIRE_PROOF", PLAYER, 1)],
        [("INCREASE_PLAYER_MAX_ARMOUR", PLAYER, 50)],
        [("INCREMENT_FLOAT_STAT_NO_MESSAGE", 24, 1000.0)],
        [("SET_ALL_TAXIS_HAVE_NITRO", 1)])):
        other = c.label("items")
        c.test([("IS_INT_VAR_EQUAL_TO_NUMBER", order, UPGRADE), ("IS_INT_VAR_EQUAL_TO_NUMBER", value, i)], other)
        for made in does:
            c.add(*made)
        c.add("SET_VAR_INT", s[f"upgrade_{i}"], 1)
        c.add("GOTO", busy)
        c.here(other)

    # a weapon: its model first
    other = c.label("items")
    c.test([("IS_INT_VAR_EQUAL_TO_NUMBER", order, WEAPON)], other)
    _load(c, model)
    for weapon, part in SECOND_PART.items():
        one = c.label("items")
        c.test([("IS_INT_VAR_EQUAL_TO_NUMBER", value, weapon)], one)
        _load(c, part)
        c.here(one)
    c.test([("IS_PLAYER_PLAYING", PLAYER)], top)    # died meanwhile: the order stays for later
    c.add("GIVE_WEAPON_TO_CHAR", CHAR, value, extra)
    c.add("MARK_MODEL_AS_NO_LONGER_NEEDED", model)
    for weapon, part in SECOND_PART.items():
        one = c.label("items")
        c.test([("IS_INT_VAR_EQUAL_TO_NUMBER", value, weapon)], one)
        c.add("MARK_MODEL_AS_NO_LONGER_NEEDED", part)
        c.here(one)
    c.add("GOTO", busy)
    c.here(other)

    # a car on the nearest road
    other = c.label("items")
    c.test([("IS_INT_VAR_EQUAL_TO_NUMBER", order, CAR)], other)
    _load(c, value)
    c.test([("IS_PLAYER_PLAYING", PLAYER)], top)
    x, y, z = scm.local(1), scm.local(2), scm.local(3)
    c.add("GET_CHAR_COORDINATES", CHAR, x, y, z)
    c.add("GET_CLOSEST_CAR_NODE", x, y, z, x, y, z)
    c.add("CREATE_CAR", value, x, y, z, scm.local(4))
    c.add("MARK_CAR_AS_NO_LONGER_NEEDED", scm.local(4))
    c.add("MARK_MODEL_AS_NO_LONGER_NEEDED", value)
    c.add("GOTO", busy)
    c.here(other)

    # somebody else died: the player's car blows up, or the player drops dead
    other, on_foot = c.label("items"), c.label("items")
    c.test([("IS_INT_VAR_EQUAL_TO_NUMBER", order, KILL)], other)
    c.test([("IS_CHAR_IN_ANY_CAR", CHAR)], on_foot)
    c.add("STORE_CAR_CHAR_IS_IN_NO_SAVE", CHAR, scm.local(4))
    c.add("EXPLODE_CAR", scm.local(4))
    c.add("GOTO", busy)
    c.here(on_foot)
    c.add("SET_CHAR_HEALTH", CHAR, 0)
    c.add("GOTO", busy)
    c.here(other)

    # the car the player sits in catches fire
    other, on_foot = c.label("items"), c.label("items")
    c.test([("IS_INT_VAR_EQUAL_TO_NUMBER", order, FIRE)], other)
    c.test([("IS_CHAR_IN_ANY_CAR", CHAR)], on_foot)
    c.add("STORE_CAR_CHAR_IS_IN_NO_SAVE", CHAR, scm.local(4))
    c.add("SET_CAR_HEALTH", scm.local(4), 240)
    c.add("GOTO", busy)
    c.here(on_foot)
    c.here(other)

    # the tires of the car the player sits in are flat
    other, on_foot, bike = c.label("items"), c.label("items"), c.label("items")
    c.test([("IS_INT_VAR_EQUAL_TO_NUMBER", order, TYRES)], other)
    c.test([("IS_CHAR_IN_ANY_CAR", CHAR), ("NOT IS_CHAR_IN_ANY_BOAT", CHAR), ("NOT IS_CHAR_IN_FLYING_VEHICLE", CHAR),
            ("NOT IS_CHAR_IN_ANY_TRAIN", CHAR)], on_foot)
    c.add("STORE_CAR_CHAR_IS_IN_NO_SAVE", CHAR, scm.local(4))
    c.add("BURST_CAR_TYRE", scm.local(4), 0)
    c.add("BURST_CAR_TYRE", scm.local(4), 1)
    c.test([("NOT IS_CHAR_ON_ANY_BIKE", CHAR)], bike)
    c.add("BURST_CAR_TYRE", scm.local(4), 2)
    c.add("BURST_CAR_TYRE", scm.local(4), 3)
    c.here(bike)
    c.add("GOTO", busy)
    c.here(on_foot)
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
    c.test([("IS_INT_VAR_EQUAL_TO_NUMBER", s["waking"], 1)], top)
    c.add("SET_VAR_INT", s["waking"], 2)
    c.add("OVERRIDE_NEXT_RESTART", s["cell_x"], s["cell_y"], s["cell_z"], s["cell_heading"])
    c.add("GOTO", top)
    script.main += c.done()
    return start


def _load(c: Code, model: scm.Arg) -> None:
    wait, ready = c.label("items"), c.label("items")
    c.add("REQUEST_MODEL", model)
    c.here(wait)
    c.test([("NOT HAS_MODEL_LOADED", model)], ready)
    c.add("WAIT", 0)
    c.add("GOTO", wait)
    c.here(ready)


# ---------------------------------------------------------------- rewards that became items
def _collections(script: scm.Script) -> Tuple[int, int]:
    """Where the script stands that hands out the rewards for the four collections."""
    main = script.main
    begin = next(i for i, o in enumerate(main) if o.name == "SCRIPT_NAME" and o.args[0].value == "COLLS")
    return begin, next(i for i in range(begin + 1, len(main)) if main[i].name in ("SCRIPT_NAME", "TERMINATE_THIS_SCRIPT"))


def stash_items(script: scm.Script) -> List[scm.Op]:
    """Tags, snapshots and horseshoes bring four weapons each. They appear when their item was received, not when the
    collection is complete. Returns the instructions that put them there, in the order of the catalogue."""
    begin, end = _collections(script)
    part = script.main[begin:end]
    made = {o.args[0].value: o for o in part if o.name == "CREATE_PICKUP_WITH_AMMO"}
    told = [o for o in part if o.name == "PRINT_HELP" and o.args[0].value in ("LUCK100", "FOTO100", "TAG_100")]
    stashes = []
    for place, name, model, ammo, spot in catalogue.STASHES:
        o = made.get(model)
        if o is None or o.args[2].value != ammo or any(int(a.value * 8) != int(b * 8) for a, b in zip(o.args[3:6], spot)):
            raise ValueError(f"{place}: {name} is not what it should be")
        stashes.append(o)
    if len(made) != len(stashes) or len(told) != 3:
        raise ValueError("the rewards of the collections are not what they should be")
    drop(script.main, stashes + told)
    return stashes


def received_tags(script: scm.Script) -> None:
    """The script counts the walls that are sprayed. The add-on counts the received tags in the same variable, which is saved."""
    begin, end = _collections(script)
    asks = [o for o in script.main[begin:end] if o.name == "FIND_NUMBER_TAGS_TAGGED"]
    if len(asks) != 1 or asks[0].args[0].value != 801 * 4:
        raise ValueError("the gang tags are counted in another way than expected")
    drop(script.main, asks)


def count_cars(script: scm.Script, state: State) -> None:
    """The board at the docks is wiped when its ten cars are delivered. A counter for each of the ten lines remembers how often
    that line was filled in: the second list's third car is done when the third counter reaches 2."""
    main = script.main
    found = [i for i, o in enumerate(main) if o.name == "SET_VAR_INT" and o.args[0].kind == scm.GLOBAL_LIST
             and o.args[0].value[0] == 1060 * 4 and o.args[1].value == 1]
    if len(found) != 1:
        raise ValueError(f"the export cars are counted in another way than expected ({len(found)})")
    line = main[found[0]].args[0]
    counter = scm.Arg(line.kind, (state.index["cars_0"] * 4, *line.value[1:]))
    main.insert(found[0] + 1, scm.op("ADD_VAL_TO_INT_VAR", counter, 1))


def stock_the_shops(script: scm.Script, state: State) -> None:
    """Ammu-Nation's stock grows with the story, as in the original. There the shop looks at how often the player has worked for
    somebody; here it looks at the markers after which the original has the same stock (catalogue.IN_STOCK)."""
    shop = script.streams[60]
    begin = next((i for i, o in enumerate(shop) if o.name == "IS_INT_VAR_GREATER_THAN_NUMBER" and o.args[0].value == 597 * 4), None)
    if begin is None:
        raise ValueError("Ammu-Nation chooses its stock in another way than expected")
    asks = [o for o in shop[begin:begin + 160] if o.args and any(a.kind == scm.GLOBAL and a.value // 4 in _WORKED for a in o.args)]
    if [next(a.value // 4 for a in o.args if a.kind == scm.GLOBAL) for o in asks] != list(_WORKED):
        raise ValueError("Ammu-Nation chooses its stock in another way than expected")
    slots = sorted(catalogue.IN_STOCK.items(), reverse=True)
    for o, (_, slot) in zip(asks, slots):
        new = scm.op("IS_INT_VAR_EQUAL_TO_NUMBER", state[f"passed_{slot}"], 1)
        o.code, o.args = new.code, new.args
    asks[-1].args[0] = scm.number(9999)         # the first six things are always there


# the variables the original looks at: from the full stock down to the first one
_WORKED = (597, 593, 545, 543, 545, 491, 717, 455, 454, 453, 458)


def rewards_as_items(script: scm.Script, categories: Sequence[str]) -> None:
    """The original's cash for unique stunts goes into the item pool instead. What races and jobs pay stays: they can be done again
    and again, and somebody has to pay for the houses. (The cash for collectibles is the add-on's business.)"""
    if catalogue.STUNT not in categories:
        return
    jumps = [o for part in script.missions for o in part if o.name == "ADD_STUNT_JUMP"]
    if len(jumps) != len(catalogue.STUNTS) or any(o.args[-1].value != 500 for o in jumps):
        raise ValueError("the unique stunts are not what they should be")
    for o in jumps:
        o.args[-1] = scm.number(0)


def property_prices(script: scm.Script, percent: int) -> None:
    """The one instruction that names a price sets it."""
    places = {(1653 + p.index) * 4 for p in story.PROPERTIES}
    prices = [o for part in [script.main, *script.missions] for o in part
              if len(o.args) == 2 and o.args[0].value in places and o.args[0].kind == scm.GLOBAL and o.name == "SET_VAR_INT"]
    for p in story.PROPERTIES:
        row = [o for o in prices if o.args[0].value == (1653 + p.index) * 4]
        if len(row) != 1 or row[0].args[1].value != p.price:
            raise ValueError(f"{p.name} has another price than expected")
        row[0].args[1] = scm.number(p.price * percent // 100)


# ---------------------------------------------------------------- the player's clothes
class Clothes(NamedTuple):
    texture: str
    model: str
    part: int


TORSO, HEAD, LEGS, SHOES, NECK, WATCH, GLASSES, HAT, WHOLE = 0, 1, 2, 3, 13, 14, 15, 16, 17
_SOMETIMES = {NECK: 0.5, WATCH: 0.5, GLASSES: 0.4, HAT: 0.4}


def wardrobe(shopping: bytes) -> List[Clothes]:
    """Everything the shops and barbers sell, from SHOPPING.DAT. Whole costumes are left out: missions ask for them."""
    found, section = [], ""
    for line in shopping.decode("latin-1").replace("\r", "").split("\n"):
        fields = [f for f in re.split(r"[,\s]+", line.split("#")[0]) if f]
        if fields[:2] == ["section", "shops"]:
            break
        if fields and fields[0] in ("section", "end"):
            section = fields[1].lower() if len(fields) > 1 else ""
        elif len(fields) > 4 and section in ("clothes", "haircuts") and fields[3].isdigit() and int(fields[3]) in (
                TORSO, HEAD, LEGS, SHOES, *_SOMETIMES):
            piece = Clothes(fields[0].upper(), fields[2].upper(), int(fields[3]))
            if max(len(piece.texture), len(piece.model)) < 16:      # the script's commands cannot take a longer name: the game
                found.append(piece)                                 # would look for clothes that do not exist, and stand still
    if len(found) < 200 or {c.part for c in found} != {TORSO, HEAD, LEGS, SHOES, *_SOMETIMES}:
        raise ValueError(f"the shops sell other clothes than expected ({len(found)})")
    return found


def outfit(clothes: Sequence[Clothes], rng: Random) -> List[tuple]:
    """The instructions that dress the player in something new, from head to foot."""
    made = []
    for part in (TORSO, LEGS, SHOES, HEAD, *_SOMETIMES):
        if rng.random() < _SOMETIMES.get(part, 1):
            texture, model, _ = rng.choice([c for c in clothes if c.part == part])
            made.append(("GIVE_PLAYER_CLOTHES_OUTSIDE_SHOP", PLAYER, texture, model, part))
        else:
            made.append(("GIVE_PLAYER_CLOTHES", PLAYER, 0, 0, part))
    made.append(("GIVE_PLAYER_CLOTHES", PLAYER, 0, 0, WHOLE))   # the suit of a job would hide all of it
    return made


def first_clothes(script: scm.Script, clothes: Sequence[Clothes], rng: Random) -> None:
    """The clothes the game begins with."""
    given = [o for o in script.main if o.name == "GIVE_PLAYER_CLOTHES_OUTSIDE_SHOP"][:4]
    if [o.args[3].value for o in given] != [TORSO, LEGS, SHOES, HEAD]:
        raise ValueError("the player does not get dressed as expected")
    for o in given:
        texture, model, _ = rng.choice([c for c in clothes if c.part == o.args[3].value])
        o.args[1:3] = [scm.text(texture), scm.text(model)]


GUISE = 9               # the special character the player's look is loaded as. No mission uses this one
GUISE_MODEL = 289 + GUISE


def looks_like(state: State, somebody: Union[int, str]) -> List[tuple]:
    """The instructions that note who the player looks like: a number of a model, or a name. `look_thread` does the rest."""
    if isinstance(somebody, int):
        return [("SET_VAR_INT", state["guise"], somebody)]
    name = scm.Arg(scm.GLOBAL_TEXT, state["guise_name"].value)
    return [("SET_VAR_TEXT_LABEL", name, scm.text(somebody)), ("SET_VAR_INT", state["guise"], GUISE_MODEL)]


def look_thread(script: scm.Script, state: State) -> scm.Label:
    """Loads whoever the player shall look like and has the player put together again. The add-on makes the game take the other
    body then (dressed() in runtime/addon.c); without one that is loaded, and inside houses, the player is CJ, so clothes can be
    tried on. The look is kept in the saved game, and is there again after loading."""
    c, s = Code(script), state
    start, top, street, wait_name, wait_street, ready, given, done = (c.label("look") for _ in range(8))
    name = scm.Arg(scm.GLOBAL_TEXT, s["guise_name"].value)
    who, area = scm.local(0), scm.local(1)
    himself = [("IS_PLAYER_PLAYING", PLAYER), ("NOT IS_CHAR_IN_ANY_CAR", CHAR), ("IS_CHAR_MODEL", CHAR, 0),
               ("IS_PLAYER_CONTROL_ON", PLAYER), ("NOT GET_FADING_STATUS",)]      # while a film is loaded it would stop the game
    c.here(start)
    c.add("SCRIPT_NAME", "APLOOK")
    c.here(top)
    c.add("WAIT", 100)
    c.test([("IS_INT_VAR_GREATER_THAN_NUMBER", s["guise"], 0), *himself], top)
    c.add("GET_AREA_VISIBLE", area)
    c.test([("IS_INT_LVAR_EQUAL_TO_NUMBER", area, 0)], top)
    c.add("SET_LVAR_INT_TO_VAR_INT", who, s["guise"])
    c.test([("IS_INT_LVAR_EQUAL_TO_NUMBER", who, GUISE_MODEL)], street)
    c.add("LOAD_SPECIAL_CHARACTER", GUISE, name)
    c.here(wait_name)
    c.add("WAIT", 0)
    c.test([("HAS_SPECIAL_CHARACTER_LOADED", GUISE)], wait_name)
    c.add("GOTO", ready)
    c.here(street)
    c.add("REQUEST_MODEL", who)
    c.here(wait_street)
    c.add("WAIT", 0)
    c.test([("HAS_MODEL_LOADED", who)], wait_street)
    c.here(ready)
    c.test(himself, given)
    c.add("BUILD_PLAYER_MODEL", PLAYER)
    c.here(given)           # what somebody wears is not thrown away
    c.test([("IS_INT_LVAR_EQUAL_TO_NUMBER", who, GUISE_MODEL)], done)
    c.add("UNLOAD_SPECIAL_CHARACTER", GUISE)
    c.add("GOTO", top)
    c.here(done)
    c.add("MARK_MODEL_AS_NO_LONGER_NEEDED", who)
    c.add("GOTO", top)
    script.main += c.done()
    return start


def dress_player(script: scm.Script, mission: List[scm.Op], state: State, look: List[tuple], somebody: Union[int, str, None]) -> None:
    """The player gets other clothes, or another body, before a mission begins. The screen is dark at this point. Nobody changes
    clothes in a car."""
    i = next(i for i, o in enumerate(mission) if o.name == "SCRIPT_NAME") + 1
    c = Code(script)
    sits = c.label("clothes")
    c.test([("IS_PLAYER_PLAYING", PLAYER), ("NOT IS_CHAR_IN_ANY_CAR", CHAR)], sits)
    c.add("SET_VAR_INT", state["guise"], 0)
    for instruction in look:
        c.add(*instruction)
    if somebody is None:
        c.add("BUILD_PLAYER_MODEL", PLAYER)
    else:                   # loaded here and now, before the mission loads its film
        for instruction in looks_like(state, somebody):
            c.add(*instruction)
        wait = c.label("clothes")
        named = isinstance(somebody, str)
        c.add(*(("LOAD_SPECIAL_CHARACTER", GUISE, scm.text(somebody)) if named else ("REQUEST_MODEL", somebody)))
        c.here(wait)
        c.add("WAIT", 0)
        c.test([("HAS_SPECIAL_CHARACTER_LOADED", GUISE) if named else ("HAS_MODEL_LOADED", somebody)], wait)
        c.test([("IS_PLAYER_PLAYING", PLAYER)], sits)
        c.add("BUILD_PLAYER_MODEL", PLAYER)
        c.add(*(("UNLOAD_SPECIAL_CHARACTER", GUISE) if named else ("MARK_MODEL_AS_NO_LONGER_NEEDED", somebody)))
    made = c.done()
    mission[i].labels.append(sits)
    mission[i:i] = made
