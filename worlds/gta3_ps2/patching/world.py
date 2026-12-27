"""What Archipelago adds to the world outside the missions: received items, hideout rewards behind items, rewards as items.

Items that need the game's own machinery (weapons need their model, cars need a road) are carried out by a small script
thread. The add-on writes an order into script variables, the thread does it and clears the order. Everything else is
done by the add-on itself.
"""
from typing import Sequence

try:
    from . import scm
    from .missions import PLAYER, Code, State, drop
    from .. import catalogue
except ImportError:
    import catalogue
    import scm
    from missions import PLAYER, Code, State, drop

# The orders. The numbers are the ITEM_... numbers of runtime/mailbox.h.
MONEY, WEAPON, HEALTH, ARMOUR, WANTED, CLEAN, WEATHER, CAR, SLOW, FAST, KILL, SHAKE, FIRE = 1, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15
UPGRADE = 24            # + the number in catalogue.UPGRADES as value
EFFECT_TIME = 30000     # how long a weather or time effect lasts, in the game's milliseconds


# What the side jobs give for good: mission (0: the main script) -> commands and how often they stand there
JOB_REWARDS = {11: {"SET_PLAYER_NEVER_GETS_TIRED": 1}, 13: {"SET_GET_OUT_OF_JAIL_FREE": 1}}


def upgrades(script: scm.Script, state: State) -> None:
    """What the side jobs give for good is an item: the jobs no longer give it themselves."""
    for number, commands in JOB_REWARDS.items():
        part = script.missions[number] if number else script.main
        for name, times in commands.items():
            found = [o for o in part if o.name == name]
            if len(found) != times:
                raise ValueError(f"job {number} gives something else than expected ({name})")
            drop(part, found)


def item_thread(script: scm.Script, state: State) -> scm.Label:
    """The script that carries out the add-on's orders. Returns the label to start."""
    c, s = Code(script), state
    start, top, dead, busy, calm = (c.label(f"items_{n}") for n in ("start", "top", "dead", "busy", "calm"))
    order, value, extra, model = s["order"], s["order_value"], s["order_extra"], s["order_model"]
    c.here(start)
    c.add("SCRIPT_NAME", "APITEMS")
    c.add("SET_VAR_INT", order, 0)
    c.here(top)
    c.add("WAIT", 0)
    c.test([("IS_PLAYER_PLAYING", PLAYER)], dead)
    c.add("SET_VAR_INT", s["dead"], 0)
    c.add("ADD_VAL_TO_INT_VAR", s["alive"], 1)      # the add-on sees that the player can be given something

    # weather and time go back to normal after a while
    c.test([("IS_INT_VAR_GREATER_THAN_NUMBER", s["weather_until"], 0)], calm)
    c.add("GET_GAME_TIMER", scm.local(0))
    c.test([("IS_INT_LVAR_GREATER_THAN_INT_VAR", scm.local(0), s["weather_until"])], calm)
    c.add("SET_VAR_INT", s["weather_until"], 0)
    c.add("RELEASE_WEATHER")
    c.add("SET_TIME_SCALE", 1.0)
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
    on(HEALTH, ("SET_PLAYER_HEALTH", PLAYER, value))
    on(ARMOUR, ("ADD_ARMOUR_TO_PLAYER", PLAYER, value))
    on(WANTED, ("ALTER_WANTED_LEVEL_NO_DROP", PLAYER, value))
    on(CLEAN, ("CLEAR_WANTED_LEVEL", PLAYER))
    on(WEATHER, ("FORCE_WEATHER_NOW", value), *timer)
    on(SLOW, ("SET_TIME_SCALE", 0.5), *timer)
    on(FAST, ("SET_TIME_SCALE", 1.5), *timer)
    on(SHAKE, ("SHAKE_CAM", value), ("SHAKE_PAD", 0, 2000, 200))

    # what the side jobs of the original give for good
    for i, does in enumerate((
        [("SET_PLAYER_NEVER_GETS_TIRED", PLAYER, 1)],
        [("SET_GET_OUT_OF_JAIL_FREE", PLAYER, 1)])):
        other = c.label("items")
        c.test([("IS_INT_VAR_EQUAL_TO_NUMBER", order, UPGRADE), ("IS_INT_VAR_EQUAL_TO_NUMBER", value, i)], other)
        for made in does:
            c.add(*made)
        c.add("SET_VAR_INT", s[f"upgrade_{i}"], 1)
        c.add("GOTO", busy)
        c.here(other)

    # a weapon: its model first
    other, wait, ready = c.label("items"), c.label("items"), c.label("items")
    c.test([("IS_INT_VAR_EQUAL_TO_NUMBER", order, WEAPON)], other)
    c.add("REQUEST_MODEL", model)
    c.here(wait)
    c.test([("NOT HAS_MODEL_LOADED", model)], ready)
    c.add("WAIT", 0)
    c.add("GOTO", wait)
    c.here(ready)
    c.test([("IS_PLAYER_PLAYING", PLAYER)], top)    # died meanwhile: the order stays for later
    c.add("GIVE_WEAPON_TO_PLAYER", PLAYER, value, extra)
    c.add("MARK_MODEL_AS_NO_LONGER_NEEDED", model)
    c.add("GOTO", busy)
    c.here(other)

    # a car on the nearest road
    other, wait, ready = c.label("items"), c.label("items"), c.label("items")
    c.test([("IS_INT_VAR_EQUAL_TO_NUMBER", order, CAR)], other)
    c.add("REQUEST_MODEL", value)
    c.here(wait)
    c.test([("NOT HAS_MODEL_LOADED", value)], ready)
    c.add("WAIT", 0)
    c.add("GOTO", wait)
    c.here(ready)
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
    c.test([("IS_INT_VAR_EQUAL_TO_NUMBER", order, KILL)], other)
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
    c.test([("IS_INT_VAR_EQUAL_TO_NUMBER", order, FIRE)], other)
    c.test([("IS_PLAYER_IN_ANY_CAR", PLAYER)], on_foot)
    c.add("STORE_CAR_PLAYER_IS_IN_NO_SAVE", PLAYER, scm.local(4))
    c.add("SET_CAR_HEALTH", scm.local(4), 240)
    c.add("GOTO", busy)
    c.here(on_foot)
    c.add("SHAKE_PAD", 0, 500, 200)
    c.here(other)

    c.here(busy)
    c.add("SET_VAR_INT", order, 0)
    c.add("GOTO", top)

    c.here(dead)
    c.test([("IS_PLAYER_DEAD", PLAYER)], top)
    c.add("SET_VAR_INT", s["dead"], 1)
    c.add("GOTO", top)
    script.main += c.done()
    return start


HOODS, EITHER_MODEL = 6, -1


def keep_purple_nines(script: scm.Script) -> None:
    """After "Rumble" the original has no Purple Nines any more. Here "Uzi Money", which wants twenty of them, may come
    later. (A new game kept that too, the famous bug: program.py takes care of it.)"""
    orders = [o for mission in script.missions for o in mission if o.name == "SET_GANG_PED_MODEL_PREFERENCE"]
    if [[a.value for a in o.args] for o in orders] != [[HOODS, 0]]:
        raise ValueError("Rumble is not what it should be")
    orders[0].args[1] = scm.number(EITHER_MODEL)


def hideout_items(script: scm.Script, state: State) -> None:
    """Each reward in the hideouts appears when its item was received, not when it was earned."""
    main, changed = script.main, 0
    grants = {variable: i for i, (variable, _) in enumerate(catalogue.HIDEOUT_GRANTS)}
    for i, o in enumerate(main):
        if not o.name.startswith("CREATE_PICKUP") or o.args[-1].value // 4 not in grants:
            continue
        jump, asked = main[i - 1], main[i - 2]
        if jump.name != "GOTO_IF_FALSE" or not asked.name.startswith("IS_INT_VAR_") or main[i - 3].name != "ANDOR":
            raise ValueError("the hideout script is not what it should be")
        c = Code(script)
        made = c.add("IS_INT_VAR_EQUAL_TO_NUMBER", state.grant(grants[o.args[-1].value // 4]), 1)
        made.labels, asked.labels = asked.labels, []
        main[i - 2] = made
        changed += 1
    if changed != 3 * len(grants):
        raise ValueError(f"changed {changed} hideout rewards")


def rewards_as_items(script: scm.Script, categories: Sequence[str]) -> None:
    """The original's cash for side missions, rampages, stunts and the crane goes into the item pool instead."""
    if catalogue.SIDE_MISSION in categories:
        for number, reward in ((7, 20000), (8, 30000), (9, 40000), (10, 30000)):
            mission = script.missions[number]
            paid = [o for o in mission if o.name == "ADD_SCORE" and o.args[1].value == reward]
            shown = [o for o in mission if o.name == "PRINT_WITH_NUMBER_BIG" and o.args[0].value == "M_PASS"]
            if len(paid) != 1 or len(shown) != 1:
                raise ValueError(f"mission {number} pays in another way than expected")
            _replace(script, mission, shown[0], ("PRINT_BIG", "AP_PASS", 5000, 1))
            drop(mission, paid)
    main = script.main
    for category, variable in ((catalogue.STUNT, 777), (catalogue.RAMPAGE, 839)):
        if category not in categories:
            continue
        paid = [i for i, o in enumerate(main) if o.name == "ADD_SCORE" and o.args[1].kind == scm.GLOBAL and o.args[1].value // 4 == variable]
        if len(paid) != 1:
            raise ValueError("a reward is not paid once")
        big = next(i for i in range(paid[0], paid[0] + 40) if main[i].name == "ADD_SCORE" and main[i].args[1].value == 1000000)
        near = range(paid[0] - 6, paid[0] + 7)
        shown = [main[i] for i in near if main[i].name == "PRINT_WITH_NUMBER_BIG" and main[i].args[0].value == "REWARD"
                 and main[i].args[1].kind == scm.GLOBAL and main[i].args[1].value // 4 == variable]
        shown += [main[i] for i in range(big - 3, big + 4) if main[i].name == "PRINT_WITH_NUMBER_BIG" and main[i].args[1].value == 1000000]
        if len(shown) != 2:
            raise ValueError("a reward is not shown once")
        drop(main, [main[paid[0]], main[big]] + shown)
    if catalogue.IMPORT in categories:
        paid = [o for o in main if o.name == "ADD_SCORE" and o.args[1].value == 200000]
        if len(paid) != 1:
            raise ValueError("the crane does not pay once")
        drop(main, paid)


def dress_player(script: scm.Script, mission: list) -> None:
    """The player gets the look of this mission before anything else. The screen is dark at this point."""
    i = next(i for i, o in enumerate(mission) if o.name == "SCRIPT_NAME")
    c = Code(script)
    c.add("GET_PLAYER_CHAR", PLAYER, scm.variable(11))
    c.add("UNDRESS_CHAR", scm.variable(11), "PLAYER")
    c.add("LOAD_ALL_MODELS_NOW")
    c.add("DRESS_CHAR", scm.variable(11))
    mission[i + 1:i + 1] = c.done()


def _replace(script: scm.Script, ops: list, old: scm.Op, new: tuple) -> None:
    made = Code(script).add(*new)
    made.labels, old.labels = old.labels, []
    ops[ops.index(old)] = made
