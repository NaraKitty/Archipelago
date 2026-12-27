"""What Archipelago adds to the world outside the missions: received items, hideout rewards behind items, rewards as items.

Items that need the game's own machinery (weapons need their model, cars need a road) are carried out by a small script
thread. The add-on writes an order into script variables, the thread does it and clears the order. Everything else is
done by the add-on itself.
"""
from typing import Collection, Optional, Sequence

try:
    from . import scm
    from .missions import CHAR, ON_MISSION, PLAYER, Code, State, drop
    from .. import catalogue, story
except ImportError:
    import catalogue
    import scm
    import story
    from missions import CHAR, ON_MISSION, PLAYER, Code, State, drop

# The orders. The numbers are the ITEM_... numbers of runtime/mailbox.h.
MONEY, WEAPON, HEALTH, ARMOUR, WANTED, CLEAN, WEATHER, CAR, SLOW, FAST, KILL, SHAKE, FIRE, DRUNK, DRESS = (
    1, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 17, 18)
# the player's body in each of the outfits, by the number of catalogue.OUTFITS
BODIES = ("PLAYER", "PLAYER2", "PLAYER3", "PLAYER4", "PLAYER5", "PLAYER6", "PLAYER7", "PLAYER8", "PLAYER9", "PLAY10", "PLAY11", "PLAY12")
FRANKIE = 1339                      # the handle of the outfit for 100 %
CHANGING = scm.variable(1167)       # the original's own mark while the player changes clothes
SECOND_HUNTER = 2085    # the car generator for a second Hunter, in Ocean Beach
UPGRADE = 24            # + the number in catalogue.UPGRADES as value
EFFECT_TIME = 30000     # how long a weather or time effect lasts, in the game's milliseconds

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


def any_clothes(script: scm.Script) -> None:
    """The soldiers of Fort Baxter and the officers in the police station take the player for one of theirs whatever he wears.
    In the original they want to see the uniform of a mission for that."""
    soldiers, = [o for o in script.main if o.at == 55032]
    officers, = [o for o in script.main if o.at == 113062]
    for o, negated in (soldiers, False), (officers, True):
        if o.code & 0x7FFF != scm.op("IS_PLAYER_WEARING").code or o.negated != negated:
            raise ValueError("the places that want a uniform ask for it in another way than expected")
        o.code, o.args, o.junk = o.code & 0x8000 | scm.op("IS_PLAYER_PLAYING").code, [PLAYER], {}


def outfits(script: scm.Script) -> None:
    """Missions take outfits away and put them back at their end - three of them all, but not the one that the mission itself brings
    once its marker is passed. Here any mission can be played at any marker, so that one would be gone for good: they put back whatever
    has been there. And the outfit for 100 % lies ready as soon as the mansion opens."""
    handle = lambda o: o.args[-1].value // 4
    for number, own, count in (6, 0, 1), (18, 244, 12), (21, 0, 12), (33, 268, 12):
        mission, doomed = script.missions[number], []
        back = [i for i, o in enumerate(mission) if o.name == "CREATE_CLOTHES_PICKUP" and mission[i - 1].name == "GOTO_IF_FALSE"]
        if len({handle(mission[i]) for i in back}) != count or len(back) != count or any(mission[i].labels for i in back):
            raise ValueError(f"mission {number} brings the outfits back in another way than expected")
        for i in back:
            for k in i - 5, i - 2:
                if own and mission[k].name == "IS_INT_VAR_EQUAL_TO_NUMBER" and mission[k].args[0].value == 4 * own:
                    doomed += mission[k - 1:k + 2]
        if len(doomed) != (3 if own else 0):
            raise ValueError(f"mission {number} leaves another outfit out than expected")
        for i in reversed(back):        # never two on top of each other
            mission.insert(i, scm.op("REMOVE_PICKUP", scm.variable(handle(mission[i]))))
        drop(mission, doomed)

    late, = [o for o in script.main if o.name == "CREATE_CLOTHES_PICKUP" and handle(o) == FRANKIE and o.at < 100000]
    asked, = [i for i, o in enumerate(script.main) if o.name == "HAS_PICKUP_BEEN_COLLECTED" and handle(o) == FRANKIE]
    ready, mission = script.main[asked - 3], script.missions[16]
    street, = [i for i, o in enumerate(mission) if o.name == "CREATE_CLOTHES_PICKUP"]
    if (ready.name, ready.args[0].value) != ("IS_INT_VAR_EQUAL_TO_NUMBER", 4 * 91) or handle(mission[street]) != 1284:
        raise ValueError("the outfits in the mansion are not where they are expected")
    ready.args[0] = scm.variable(1265)      # what marker 16 sets when it brings the other outfit in there
    mission.insert(street + 1, scm.op("CREATE_CLOTHES_PICKUP", *late.args))
    drop(script.main, [late])


def outfits_change_looks(script: scm.Script, state: State, step: int) -> None:
    """The player looks like somebody else, whatever he wears. So the clothes that lie ready, and those that he has to fetch in a
    mission, make him somebody else again. The add-on needs one picture to see that the look is another one."""
    done = 0
    for part, wanted in [(script.main, lambda o: 172000 < o.at < 174000)] + [
            (mission, lambda o: o.args[1].value != "PLAYER") for mission in script.missions]:
        for o in [o for o in part if o.name == "UNDRESS_CHAR" and wanted(o)]:
            i = next(i for i, other in enumerate(part) if other is o) - 3
            if part[i].name != "ANDOR" or part[i + 1].name not in ("IS_CHAR_DEAD", "IS_PLAYER_PLAYING") or part[i + 2].name != "GOTO_IF_FALSE":
                raise ValueError("the player gets dressed in another way than expected")
            c = Code(script)
            c.add("ADD_VAL_TO_INT_VAR", state["look"], step)
            c.add("WAIT", 0)
            first, *rest = c.done()
            first.labels, part[i].labels = part[i].labels + first.labels, []
            part[i:i] = [first, *rest]
            done += 1
    if done != 22:
        raise ValueError(f"{done} outfits")


# What the side jobs give for good: mission (0: the main script) -> commands and how often they stand there
JOB_REWARDS = {76: {"SET_PLAYER_NEVER_GETS_TIRED": 2}, 77: {"MAKE_PLAYER_FIRE_PROOF": 1}, 78: {"INCREASE_PLAYER_MAX_ARMOUR": 1}, 92: {"INCREASE_PLAYER_MAX_HEALTH": 1}, 75: {"SET_ALL_TAXIS_HAVE_NITRO": 1}, 66: {"SET_PLAYER_FAST_RELOAD": 1}}


def upgrades(script: scm.Script, state: State) -> None:
    """What the side jobs give for good is an item: the jobs no longer give it themselves."""
    for number, commands in JOB_REWARDS.items():
        part = script.missions[number] if number else script.main
        for name, times in commands.items():
            found = [o for o in part if o.name == name]
            if len(found) != times:
                raise ValueError(f"job {number} gives something else than expected ({name})")
            drop(part, found)


def item_thread(script: scm.Script, state: State, next_look: int = 0) -> scm.Label:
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
    c.add("ADD_VAL_TO_INT_VAR", s["alive"], 1)      # the add-on sees that the player can be given something

    # the three parked vehicles: 1 = the item came, 2 = it stands there
    for i, (variable, _) in enumerate(catalogue.HIDEOUT_GRANTS):
        if variable not in catalogue.PARKED_NAMES:
            continue
        other = c.label("items")
        c.test([("IS_INT_VAR_EQUAL_TO_NUMBER", s.grant(i), 1)], other)
        c.add("SET_VAR_INT", s.grant(i), 2)
        if catalogue.PARKED_NAMES[variable][0] == "Hunter":     # the end of the story brings one too: then a second
            second = c.label("items")
            c.test([("IS_INT_VAR_EQUAL_TO_NUMBER", scm.variable(2084), 0)], second)
            c.add("SET_VAR_INT", scm.variable(2084), 1)
            c.add("SWITCH_CAR_GENERATOR", scm.variable(variable), 101)
            c.add("GOTO", other)
            c.here(second)
            c.add("SWITCH_CAR_GENERATOR", scm.variable(SECOND_HUNTER), 101)
        else:
            c.add("SWITCH_CAR_GENERATOR", scm.variable(variable), 101)
        c.here(other)

    # clothes wait until the player stands somewhere and has nothing to do
    other = c.label("items")
    c.test([("IS_INT_VAR_GREATER_THAN_NUMBER", s["dress"], 0)], other)
    calmly = [("IS_INT_VAR_EQUAL_TO_NUMBER", ON_MISSION, 0), ("IS_INT_VAR_EQUAL_TO_NUMBER", CHANGING, 0), ("NOT IS_CHAR_IN_ANY_CAR", CHAR)]
    c.test(calmly, other)
    if next_look:       # `outfits_change_looks`
        c.add("ADD_VAL_TO_INT_VAR", s["look"], next_look)
        c.add("WAIT", 0)
        c.test(calmly, other)
    for number, body in enumerate(BODIES, 1):
        wrong = c.label("items")
        c.test([("IS_INT_VAR_EQUAL_TO_NUMBER", s["dress"], number)], wrong)
        c.add("UNDRESS_CHAR", CHAR, scm.text(body))
        c.here(wrong)
    c.add("LOAD_ALL_MODELS_NOW")
    c.test([("IS_PLAYER_PLAYING", PLAYER)], top)
    c.add("DRESS_CHAR", CHAR)
    c.add("SET_VAR_INT", s["dress"], 0)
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
    on(HEALTH, ("SET_PLAYER_HEALTH", PLAYER, value))
    on(ARMOUR, ("ADD_ARMOUR_TO_PLAYER", PLAYER, value))
    on(WANTED, ("ALTER_WANTED_LEVEL_NO_DROP", PLAYER, value))
    on(CLEAN, ("CLEAR_WANTED_LEVEL", PLAYER))
    on(WEATHER, ("FORCE_WEATHER_NOW", value), *timer)
    on(SLOW, ("SET_TIME_SCALE", 0.5), *timer)
    on(FAST, ("SET_TIME_SCALE", 1.5), *timer)
    on(DRUNK, ("SET_PLAYER_DRUNKENNESS", PLAYER, value), ("SET_DRUNK_INPUT_DELAY", PLAYER, extra), ("SET_LVAR_INT", drunk, 1), *timer)
    on(SHAKE, ("SHAKE_CAM", value))
    on(DRESS, ("SET_VAR_INT_TO_VAR_INT", s["dress"], value))

    # what the side jobs of the original give for good
    for i, does in enumerate((
        [("SET_PLAYER_NEVER_GETS_TIRED", PLAYER, 1)],
        [("MAKE_PLAYER_FIRE_PROOF", PLAYER, 1)],
        [("INCREASE_PLAYER_MAX_ARMOUR", PLAYER, 50)],
        [("INCREASE_PLAYER_MAX_HEALTH", PLAYER, 50)],
        [("SET_ALL_TAXIS_HAVE_NITRO", 1)],
        [("SET_PLAYER_FAST_RELOAD", PLAYER, 1)])):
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
    c.add("GIVE_WEAPON_TO_PLAYER", PLAYER, value, extra)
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
    # (Vice City has no HAS_PLAYER_BEEN_ARRESTED any more. Neither playing nor dead is the same.)
    c.test([("IS_INT_VAR_EQUAL_TO_NUMBER", s["waking"], 1)], top)
    c.add("SET_VAR_INT", s["waking"], 2)
    c.add("OVERRIDE_NEXT_RESTART", s["cell_x"], s["cell_y"], s["cell_z"], s["cell_heading"])
    c.add("GOTO", top)
    script.main += c.done()
    return start


def hideout_items(script: scm.Script, state: State) -> None:
    """Each package reward in the hideouts appears when its item was received, not when it was earned. The original's
    messages about it go, and its three parked vehicles wait for their items too (`item_thread`)."""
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
    if changed != 3 * len(catalogue.HIDEOUT_NAMES):
        raise ValueError(f"changed {changed} hideout rewards")
    begin = next(i for i, o in enumerate(main) if o.name == "SCRIPT_NAME" and o.args[0].value == "PACKAGE")
    told = [o for o in main[begin:begin + 150] if o.name == "PRINT_HELP" and o.args[0].value in {f"PICK{i}" for i in range(1, 11)} | {"APACHE"}]
    parked = [o for o in main[begin:begin + 150] if o.name == "SWITCH_CAR_GENERATOR" and o.args[1].value == 101 and o.args[0].kind == scm.GLOBAL
              and o.args[0].value // 4 in (*catalogue.PARKED_NAMES, SECOND_HUNTER)]
    if len(told) != 11 or len(parked) != 4:
        raise ValueError("the package rewards are not what they should be")
    drop(main, told + parked)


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
    extra = 0
    for o in main[gives[0] - 6:gives[0]]:       # a tool shop refuses to sell what the player has in the hand: not here
        if o.name == "IS_CURRENT_PLAYER_WEAPON" and o.negated:
            new = scm.op("IS_INT_VAR_EQUAL_TO_NUMBER", bought, 0)
            if any_gun:
                new = scm.op("IS_INT_VAR_GREATER_THAN_NUMBER", bought, -1)
                o.code, o.args, o.junk = new.code, new.args, {}
            else:
                at = main.index(o)
                if main[at - 1].name != "ANDOR" or main[at - 1].args[0].value:
                    raise ValueError("a shop asks for more than expected")
                main[at - 1].args = scm.op("ANDOR", 21).args
                main.insert(at + 1, new)
                gives = [i + 1 for i in gives]
                last, extra = last + 1, 1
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
    return len(new) + extra


def count_goods(script: scm.Script, state: State, checks: Collection[str] = (), any_gun: bool = False) -> None:
    """Notes every kind of thing the player buys in the shops: right after the money is taken. In the shops whose goods are
    checks the first purchase only sends the check."""
    main = script.main
    for shop, thread in _SHOPS.items():
        goods = [g for g in catalogue.SHOP_GOODS if g[1] == shop]
        begin = next(i for i, o in enumerate(main) if o.name == "SCRIPT_NAME" and o.args[0].value == thread)
        end = next(i for i in range(begin + 1, len(main)) if main[i].name == "SCRIPT_NAME")
        paid = [o for o in main[begin:end] if o.name == "ADD_SCORE"]
        if len(paid) != len(goods):
            raise ValueError(f"{shop} sells {len(paid)} things")
        first = (catalogue.GUN_SHOP if shop.endswith("Ammu-Nation") else catalogue.TOOL_SHOP) in checks
        for o, (code, _, name, price, _) in zip(paid, goods):
            i = main.index(o, begin)
            given = next(q for q in reversed(main[begin:i]) if q.name in ("GIVE_WEAPON_TO_PLAYER", "ADD_ARMOUR_TO_PLAYER"))
            what = "Body Armour" if given.name == "ADD_ARMOUR_TO_PLAYER" else _GOODS.get(given.args[1].value)
            if what != name or o.args[1].value != -price:
                raise ValueError(f"{shop} sells {what} for {-o.args[1].value} and not {name}")
            i += _sell(script, begin, i, given, state[catalogue.good(code)], state, first, any_gun)
            main.insert(i + 1, scm.op("SET_VAR_INT", state[catalogue.good(code)], 1))
            begin = i + 2


_SHOPS = {catalogue.AMMU1: "AMMU1", catalogue.AMMU2: "AMMU2", catalogue.AMMU3: "AMMU3", catalogue.HARD1: "HARD1",
          catalogue.HARD2: "HARD2", catalogue.HARD3: "HARD3"}
_GOODS = {2: "Screwdriver", 5: "Knife", 6: "Baseball Bat", 7: "Hammer", 8: "Meat Cleaver", 9: "Machete", 10: "Katana", 11: "Chainsaw",
          12: "Grenades", 17: "Pistol", 18: "Python", 19: "Shotgun", 20: "SPAS-12", 21: "Stubby Shotgun", 23: "Uzi", 24: "Ingram",
          25: "MP5", 26: "M4", 27: "Kruger", 28: "Sniper Rifle", 29: "PSG-1"}


def count_cars(script: scm.Script, state: State) -> None:
    """Sunshine Autos forgets each list when it is done. A counter for each of the six places on the board remembers how
    many lists that place was filled in: list 2's third car is done when the third counter reaches 2."""
    main = script.main
    added = [i for i, o in enumerate(main) if o.name == "ADD_VAL_TO_INT_VAR" and o.args[0].value // 4 == 1092 and o.args[1].value == 1]
    asked = [o.args[1].value for o in main if o.name == "HAS_IMPORT_GARAGE_SLOT_BEEN_FILLED"]
    if len(added) != 6 or asked != [1, 2, 3, 4, 5, 6]:
        raise ValueError("Sunshine Autos counts in another way than expected")
    for place, i in reversed(list(enumerate(added, 1))):
        main.insert(i + 1, scm.op("ADD_VAL_TO_INT_VAR", state[f"cars_{place}"], 1))


def count_stores(script: scm.Script) -> None:
    """The game counts the robbed stores, and puts the counter below zero as soon as all of them are done. It stays high instead."""
    done, = [o for o in script.main if o.name == "SET_VAR_INT" and o.args[0].value == 4 * catalogue.STORES_ROBBED and o.args[1].value == -1]
    done.args[1] = scm.number(100)


def rewards_as_items(script: scm.Script, categories: Sequence[str]) -> None:
    """The original's cash for rampages and stunt jumps goes into the item pool instead. What races and jobs pay stays:
    they can be done again and again, and somebody has to pay for the Malibu Club."""
    main = script.main
    for category, variable, last in ((catalogue.STUNT, 790, 10000), (catalogue.RAMPAGE, 1388, 1000)):
        if category not in categories:
            continue
        paid = [i for i, o in enumerate(main) if o.name == "ADD_SCORE" and o.args[1].kind == scm.GLOBAL and o.args[1].value // 4 == variable]
        if len(paid) != 1:
            raise ValueError("a reward is not paid once")
        near = main[paid[0] - 3:paid[0] + 14]
        big = [o for o in near if o.name == "ADD_SCORE" and o.args[1].value == last]
        shown = [o for o in near if o.name == "PRINT_WITH_NUMBER_BIG" and o.args[0].value == "REWARD"]
        if len(big) != 1 or len(shown) != 2:
            raise ValueError("a reward is not shown once")
        drop(main, [main[paid[0]], *big, *shown])


def property_prices(script: scm.Script, percent: int) -> None:
    """The first instruction that names a price sets it."""
    for p in story.PROPERTIES:
        row = [o for o in script.main if o.name == "SET_VAR_INT" and o.args[0].value // 4 == p.price_variable]
        if len(row) != 1 or row[0].args[1].value != p.price:
            raise ValueError(f"{p.name} has another price than expected")
        row[0].args[1] = scm.number(p.price * percent // 100)


def dress_player(script: scm.Script, mission: list) -> None:
    """The player gets the look of this mission before anything else. The screen is dark at this point. Somebody who
    sits in a car must not get dressed: the way they sit belongs to the old model, and the game goes on using it."""
    i = next(i for i, o in enumerate(mission) if o.name == "SCRIPT_NAME") + 1
    if any(o.name == "WARP_PLAYER_INTO_CAR" for o in mission[:i]):      # the taxi company's missions
        i = next(i for i, o in enumerate(mission) if o.name == "REQUEST_MODEL")
    c = Code(script)
    c.add("GET_PLAYER_CHAR", PLAYER, CHAR)
    c.add("UNDRESS_CHAR", CHAR, "PLAYER")
    c.add("LOAD_ALL_MODELS_NOW")
    c.add("DRESS_CHAR", CHAR)
    mission[i:i] = c.done()


def _replace(script: scm.Script, ops: list, old: scm.Op, new: tuple) -> None:
    made = Code(script).add(*new)
    made.labels, old.labels = old.labels, []
    ops[ops.index(old)] = made
