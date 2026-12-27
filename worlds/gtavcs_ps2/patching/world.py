"""What Archipelago adds to the world outside the missions: received items, safe house weapons behind items, clothes,
rewards as items, and the notes for the checks the original keeps no note of.

Items that need the game's own machinery (weapons need their model, cars need a road) are carried out by a small script
thread. The add-on writes an order into script variables, the thread does it and clears the order. Everything else is
done by the add-on itself.
"""
from typing import Collection, Dict, Mapping, Sequence

try:
    from . import scm
    from .missions import CHECK_WORDS, FRAME, INSIDE, ON_MISSION, PLAYER, Code, State, copy, drop, is_, leads_to, put_before
    from .. import catalogue, story
except ImportError:
    import catalogue
    import scm
    import story
    from missions import CHECK_WORDS, FRAME, INSIDE, ON_MISSION, PLAYER, Code, State, copy, drop, is_, leads_to, put_before

# The orders. The numbers are the ITEM_... numbers of runtime/mailbox.h.
MONEY, WEAPON, HEALTH, ARMOUR, WANTED, CLEAN, WEATHER, CAR, SLOW, FAST, KILL, SHAKE, FIRE, DRUNK, SAVE, DRESS = (
    1, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 17, 18, 19)
UPGRADE = 24            # + the number in catalogue.UPGRADES as value
EFFECT_TIME = 30000     # how long a weather or time effect lasts, in the game's milliseconds

# The remote grenades have a detonator, and a part of the minigun turns: these weapons need two models in memory
# before the player gets them. (With one missing, the game loses count and throws away textures that it still draws.)
SECOND_PART = {13: 363, 35: 366}


def _load(c: Code, model) -> None:
    wait, ready = c.label("items"), c.label("items")
    c.add("REQUEST_MODEL", model)
    c.here(wait)
    c.test([("NOT HAS_MODEL_LOADED", model)], ready)
    c.add("WAIT", 0)
    c.add("GOTO", wait)
    c.here(ready)


# What the side jobs give for good: mission (0: the main script) -> commands and how often they stand there
JOB_REWARDS = {14: {"SET_PLAYER_NEVER_GETS_TIRED": 1}, 16: {"V04D4": 1}, 15: {"INCREASE_PLAYER_MAX_ARMOUR": 1}, 17: {"INCREASE_PLAYER_MAX_HEALTH": 1}, 19: {"SET_ALL_TAXIS_HAVE_NITRO": 1}}


def upgrades(script: scm.Script, state: State) -> None:
    """What the side jobs give for good is an item: the jobs no longer give it themselves."""
    for number, commands in JOB_REWARDS.items():
        part = script.missions[number] if number else script.main
        for name, times in commands.items():
            found = [o for o in part if o.name == name]
            if len(found) != times:
                raise ValueError(f"job {number} gives something else than expected ({name})")
            drop(part, found)
    # after a save was loaded, all of it is given again
    for i, command in enumerate(("SET_PLAYER_NEVER_GETS_TIRED", "V04D4", None, None, "SET_ALL_TAXIS_HAVE_NITRO")):
        for at in [n for n, o in enumerate(script.main) if o.name == command]:
            asked = script.main[at - 2]
            if asked.name not in ("IS_INT_GREATER", "IS_INT_EQUAL") or script.main[at - 1].name != "GOTO_IF_FALSE":
                raise ValueError("a saved game is loaded in another way than expected")
            new = scm.op("IS_INT_EQUAL", state[f"upgrade_{i}"], 1)
            asked.code, asked.args = new.code, new.args
    # the armour that can be bought, and the health after loading, go by the same two
    for i, name, variable, number in ((2, "IS_INT_EQUAL", 1110, 1), (3, "IS_INT_GREATER", 1102, 14)):
        after = ("SET_FLOAT", 820) if i == 2 else ("SET_CHAR_HEALTH", None)
        places = [n for n, o in enumerate(script.main[:-2]) if o.name == name and o.args[0] == scm.variable(variable)
                  and o.args[1].value == number and script.main[n + 2].name == after[0]
                  and (after[1] is None or script.main[n + 2].args[0] == scm.variable(after[1]))]
        if len(places) != 1:
            raise ValueError("the shops or a saved game go by other rules than expected")
        new = scm.op("IS_INT_EQUAL", state[f"upgrade_{i}"], 1)
        script.main[places[0]].code, script.main[places[0]].args = new.code, new.args


def item_thread(script: scm.Script, state: State) -> scm.Label:
    """The script that carries out the add-on's orders. Returns the label to start."""
    c, s = Code(script), state
    start, top, dead, busy, calm, sober = (c.label(f"items_{n}") for n in ("start", "top", "dead", "busy", "calm", "sober"))
    order, value, extra, model = s["order"], s["order_value"], s["order_extra"], s["order_model"]
    timer, car, drunk = scm.local(0), scm.local(4), scm.local(5)
    x, y, z = scm.local(1), scm.local(2), scm.local(3)
    alive = ("IS_CHAR_STILL_ALIVE", PLAYER)
    c.here(start)
    c.add("SCRIPT_NAME", "APITEMS")
    c.add("SET_INT", order, 0)
    c.add("SET_INT", drunk, 0)
    c.here(top)
    c.add("WAIT", 0)
    c.test([alive, ("NOT HAS_CHAR_BEEN_ARRESTED", PLAYER)], dead)
    c.add("SET_INT", s["dead"], 0)
    c.add("ADD_INT", s["alive"], 1)         # the add-on sees that the player can be given something
    healthy = c.label("items")
    c.test([is_(ON_MISSION, 0)], healthy)
    c.add("SET_INT", s["waking"], 0)        # awake again: the place to wake up was for the mission only
    c.here(healthy)

    # weather and time go back to normal after a while
    c.test([("IS_INT_GREATER", s["weather_until"], 0)], calm)
    c.add("GET_GAME_TIMER", timer)
    c.test([("IS_INT_GREATER_THAN_INT", timer, s["weather_until"])], calm)
    c.add("SET_INT", s["weather_until"], 0)
    c.add("RELEASE_WEATHER")
    c.add("SET_TIME_SCALE", 1.0)
    c.test([is_(drunk, 1)], calm)
    c.add("SET_INT", drunk, 0)
    c.add("SET_DRUNK_INPUT_DELAY", PLAYER, 0)
    c.here(calm)
    c.test([("IS_INT_GREATER", order, 0)], top)

    def on(kind: int, *does: Sequence) -> None:
        other = c.label("items")
        c.test([is_(order, kind)], other)
        for made in does:
            c.add(*made)
        c.add("GOTO", busy)
        c.here(other)

    until = [("GET_GAME_TIMER", s["weather_until"]), ("ADD_INT", s["weather_until"], EFFECT_TIME)]
    on(MONEY, ("ADD_SCORE", PLAYER, value))
    on(ARMOUR, ("ADD_ARMOUR_TO_CHAR", PLAYER, value))
    on(WANTED, ("ALTER_WANTED_LEVEL_NO_DROP", PLAYER, value))
    on(CLEAN, ("CLEAR_WANTED_LEVEL", PLAYER))
    on(WEATHER, ("FORCE_WEATHER_NOW", value), *until)
    on(SLOW, ("SET_TIME_SCALE", 0.5), *until)
    on(FAST, ("SET_TIME_SCALE", 1.5), *until)
    on(DRUNK, ("SET_DRUNK_INPUT_DELAY", PLAYER, value), ("SET_INT", drunk, 1), *until)
    on(SHAKE, ("SHAKE_CAM", value))
    on(DRESS, ("SET_INT_TO_INT", s["dress"], value))

    # health: who has more than that already (the reward for the fire engine) keeps it
    other = c.label("items")
    c.test([is_(order, HEALTH)], other)
    c.test([("NOT IS_CHAR_HEALTH_GREATER", PLAYER, value)], busy)
    c.add("SET_CHAR_HEALTH", PLAYER, value)
    c.add("GOTO", busy)
    c.here(other)

    # what the side jobs of the original give for good
    for i, does in enumerate((
        [("SET_PLAYER_NEVER_GETS_TIRED", PLAYER, 1)],
        [("V04D4", 1)],
        [("INCREASE_PLAYER_MAX_ARMOUR", PLAYER, 50)],
        [("INCREASE_PLAYER_MAX_HEALTH", PLAYER, 50)],
        [("SET_ALL_TAXIS_HAVE_NITRO", 1)])):
        other = c.label("items")
        c.test([is_(order, UPGRADE), is_(value, i)], other)
        for made in does:
            c.add(*made)
        c.add("SET_INT", s[f"upgrade_{i}"], 1)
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
    c.test([alive], top)        # died meanwhile: the order stays for later
    c.add("GIVE_WEAPON_TO_CHAR", PLAYER, value, extra)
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
    c.test([alive], top)
    c.add("GET_CHAR_COORDINATES", PLAYER, x, y, z)
    c.add("GET_CLOSEST_CAR_NODE", x, y, z, x, y, z)
    c.add("CREATE_CAR", value, x, y, z, car)
    c.add("MARK_CAR_AS_NO_LONGER_NEEDED", car)
    c.add("MARK_MODEL_AS_NO_LONGER_NEEDED", value)
    c.add("GOTO", busy)
    c.here(other)

    # somebody else died: the player's car blows up, or the player drops dead
    other, on_foot = c.label("items"), c.label("items")
    c.test([is_(order, KILL)], other)
    c.test([("IS_CHAR_IN_ANY_CAR", PLAYER)], on_foot)
    c.add("STORE_CAR_PLAYER_IS_IN_NO_SAVE", PLAYER, car)    # the other command only works in missions
    c.add("EXPLODE_CAR", car)
    c.add("GOTO", busy)
    c.here(on_foot)
    c.add("EXPLODE_CHAR_HEAD", PLAYER)
    c.add("GOTO", busy)
    c.here(other)

    # the car the player sits in catches fire
    other = c.label("items")
    c.test([is_(order, FIRE)], other)
    c.test([("IS_CHAR_IN_ANY_CAR", PLAYER)], busy)
    c.add("STORE_CAR_PLAYER_IS_IN_NO_SAVE", PLAYER, car)
    c.add("SET_CAR_HEALTH", car, 240)
    c.add("GOTO", busy)
    c.here(other)

    # before the add-on writes file 8: what the player carries, as the save points in the safe houses do it, and where they are
    c.test([is_(order, SAVE)], busy)
    _notes_for_a_save(script, c)

    c.here(busy)
    c.add("SET_INT", order, 0)
    c.add("GOTO", top)

    c.here(dead)
    arrested = c.label("items")
    c.test([("NOT IS_CHAR_STILL_ALIVE", PLAYER)], arrested)
    c.add("SET_INT", s["dead"], 1)
    c.add("GOTO", top)
    c.here(arrested)    # in a mission the next wake-up is set to a hospital: the police have their own place
    c.test([is_(s["waking"], 1)], top)
    c.add("SET_INT", s["waking"], 2)
    c.add("OVERRIDE_NEXT_RESTART", s["cell_x"], s["cell_y"], s["cell_z"], s["cell_heading"])
    c.add("GOTO", top)
    script.main += c.done()
    return start


# ---------------------------------------------------------------- what is open from the start
def _notes_for_a_save(script: scm.Script, c: Code) -> None:
    """What the safe houses note before the game is saved (main_c65a), with the place where the player stands now. The add-on
    saves right after it and takes the first two marks back: they tell the script that a saved game was loaded."""
    routine = {label.name: label for o in script.main for label in o.labels}
    v = scm.variable
    here, kept = (v(678), v(679), v(680)), (v(174), v(175), v(176))
    old = script.main[script.main.index(next(o for o in script.main if any(l.name == "main_c65a" for l in o.labels))):][:13]
    wanted = [scm.op("SET_INT", ON_MISSION, 1), scm.op("SET_INT", v(4), 1),
              *(scm.op("SET_FLOAT_TO_FLOAT", a, b) for a, b in zip(kept, here))]
    if [str(o) for o in old[:5]] != [str(o) for o in wanted] or not leads_to(old[7], "main_c5e4") or not leads_to(old[8], "main_c4c3"):
        raise ValueError("the save point is not what it should be")
    c.add("GET_CHAR_COORDINATES", PLAYER, *here)
    c.add("GET_CHAR_HEADING", PLAYER, v(177))
    for nowhere in (171, 172, 2301):        # not in a safe house, nor in one of the player's businesses
        c.add("SET_INT", v(nowhere), -1)
    for made in wanted:
        c.add(made.name, *made.args)
    c.call(routine["main_c5e4"], *here, INSIDE, frame=8)
    c.call(routine["main_c4c3"], frame=8)
    for made in old[9:12]:                  # the weapon in hand, the armour, the money
        c.add(made.name, *made.args)
    c.add("GET_TIME_OF_DAY", v(1582), v(1581))


def _between(main: list, first: int, end: int, *names: str) -> list:
    """The instructions of the original between two places. The names say what has to be there."""
    ops = [o for o in main if first <= o.at < end]
    if not ops or ops[0].at != first or [o.name for o in ops[:len(names)]] != list(names):
        raise ValueError(f"there is something else at {first} than expected: {[o.name for o in ops[:4]]}")
    return ops


def _single(main: list, at: int, name: str) -> scm.Op:
    found, = _between(main, at, at + 1, name)
    return found


ASK, ABOVE, BELOW, SKIP = "IS_INT_EQUAL", "IS_INT_GREATER", "IS_NUMBER_GREATER_THAN_INT", "GOTO_IF_FALSE"


def open_shops(script: scm.Script, state: State, with_story: bool = False) -> None:
    """The routine that puts the world in order asks how far the story is. Its answers for the end of the story are used from
    the start: the safe houses in the city are open (the army's barracks belong to the story), so are the shooting range, the
    golf club, the races and the docks, and every side mission can be started. The gun shops are open. As in the original two
    weapons come later: the rocket launcher and the minigun (catalogue.IN_STOCK).

    with_story: the side content opens where the original opens it. The slots that were passed decide, not the acts and the
    counters, because some things go away again when an act of the original is over."""
    main = script.main
    launcher, minigun = (state[f"passed_{catalogue.IN_STOCK[name]}"] for name in ("Rocket Launcher", "Minigun"))
    asks = _between(main, 157082, 157147, ASK, SKIP, "CALL", "CALL", "ANDOR", ASK, ABOVE, ASK, SKIP)
    asks[4].args = scm.op("ANDOR", 22).args
    asks[6].code, asks[6].args = (new := scm.op(ASK, launcher, 1)).code, new.args       # or the mission that is about it
    _single(main, 157173, ASK).args = scm.op(ASK, minigun, 1).args
    drop(main, asks[:4] + [asks[7]])
    doomed: list = []
    for first, end, *names in (
            (138428, 138439, ABOVE, SKIP),      # Viceport
            (138557, 138568, ABOVE, SKIP),      # Little Haiti
            (138688, 138700, ASK, SKIP),        # Vice Point
            (138746, 138817, BELOW, SKIP),      # the golf club
            (138835, 138846, ABOVE, SKIP),      # the shooting range
            (138922, 138933, ABOVE, SKIP),      # the races
            (139011, 139081, BELOW, SKIP),
            (139099, 139139, ASK, SKIP),        # cars and boats for the docks
            (140119, 140161, "SWITCH_CAR_GENERATOR", ASK, SKIP),        # the coach for Mashin' Up The Mall
            (141604, 141668, "SET_INT", ASK, SKIP),                     # the minigun in the mall
            (157020, 157065, BELOW, SKIP),      # the gun shops of the second island
            (157244, 157308, ASK, SKIP)):       # Stonewall J's
        doomed += _between(main, first, end, *names)
    for first, count in ((179505, 1), (180218, 0), (180423, 0), (180571, 0), (180741, 0), (181209, 0), (181359, 0), (181511, 0), (181650, 0),
                         (181778, 0), (182334, 0)):
        ops = _between(main, first, first + 60, "CALL", ASK, SKIP)      # the side missions: "is this the third act?"
        doomed += ops[:1] if with_story else ops[:3]
        if with_story:
            ops[1].args = scm.op(ASK, state[f"passed_{catalogue.opened_after(dict(_THIRD_ACT)[first])}"], 1).args
        if count:
            doomed += _between(main, 179528, 179553, "CALL", ABOVE, SKIP)
    # what the vehicle sellers have: everything but the weapons and the concert, which stay with the story
    doomed += _between(main, 104187, 104234, "CALL", ASK, SKIP, "CALL", ABOVE, SKIP)
    doomed += _between(main, 104246, 104264, "CALL", SKIP)
    doomed += _between(main, 104276, 104295, "GOTO", ASK, SKIP)
    doomed += _between(main, 104307, 104326, "GOTO", ASK, SKIP)
    doomed += _between(main, 104398, 104423, "CALL", ABOVE, SKIP)
    doomed += _between(main, 104466, 104491, "CALL", ABOVE, SKIP)
    doomed += _between(main, 104503, 104528, "CALL", ABOVE, SKIP)
    doomed += _between(main, 104540, 104553, ASK, SKIP)
    doomed += _between(main, 110798, 110799, "CALL")        # "The Minigun is now in stock": it always is
    if with_story:
        seller = _between(main, 104540, 104553, ASK, SKIP)      # one of them wants to know the winner of Beach Patrol
        doomed = [o for o in doomed if not any(o is kept for kept in seller)]
    drop(main, doomed)
    if with_story:
        _lock_side_content(script, state)


# With the story, once the questions of the original are gone: (what opens something, how the names of its checks begin, what is
# done instead while it is closed)
_OPENED = ((138817, "Swinger's Club", 138830), (138846, "Phil's Shooting Range", 138917), (138933, "Street Race", 139006),
           (139081, "Watersports", 139094), (139139, "Boat Collection", 139158), (139210, "Car Collection", 139223),
           (140161, "Crash! on Prawn Island", 140174), (157308, "Stonewall J's", 157327))
# The side missions that ask for the third act: (the place of the question, how the names of their checks begin)
_THIRD_ACT = ((179505, "Crash! on Prawn Island"), (180218, "Mashin' Up The Mall"), (180423, "Beach Patrol"), (180571, "Vice Sights"),
              (180741, "Fire Copter"), (181209, "Skywolf"), (181359, "Crims On Wings: Biplane"), (181511, "Crims On Wings: Skimmer"),
              (181650, "Land, Sea And Air Ace in Ocean Beach"), (181778, "Land, Sea And Air Ace at the Airport"),
              (182334, "Harbor Hover Race"))
_SELLERS = {4: 104423, 5: 104338, 6: 104326, 7: 104491, 8: 104234, 9: 104528, 10: 104553, 12: 104295, 13: 104350, 14: 104362,
            15: 104374, 16: 104386, 17: 104264}         # the vehicles for sale, and where each one is offered


def _lock_side_content(script: scm.Script, state: State) -> None:
    main = script.main
    at = {o.at: o for o in main if o.at >= 0}
    follows = {id(o): following for o, following in zip(main, main[1:])}

    def gate(place: int, begins: str, closed: scm.Label) -> None:
        slot = catalogue.opened_after(begins)
        if not slot:
            raise ValueError(f"{begins} is open from the start")
        c = Code(script)
        c.test([is_(state[f"passed_{slot}"], 1)], closed)
        put_before(main, at[place], c.done())

    drop(main, _between(main, 139163, 139210, "CALL", "CALL", "ANDOR", ASK, ABOVE, SKIP))      # the cars: how far Lance is
    for place, begins, closed in _OPENED:
        gate(place, begins, at[closed].labels[0])
    for kind, place in _SELLERS.items():
        if at[place].name != "CALL" or at[place].args[-1].value != kind:
            raise ValueError(f"vehicle {kind} is offered somewhere else")
        behind = script.new_label("seller")
        follows[id(at[place])].labels.append(behind)
        gate(place, catalogue.sale_name(kind), behind)


# ---------------------------------------------------------------- behind items
def hideout_items(script: scm.Script, state: State) -> None:
    """Each reward in the safe houses appears when its item was received, not when it was earned. The original's messages
    about it go."""
    main = script.main
    asked = _single(main, 131618, "IS_INT_GREATER")
    if asked.args[0] != scm.Arg(scm.GLOBALS, (1399, 1, 10)):
        raise ValueError("the rewards in the safe houses are not what they should be")
    if [i for i, (_, kind, _) in enumerate(catalogue.GRANTS) if kind == catalogue.SAFE_HOUSE] != list(range(10)):
        raise ValueError("the switches of the ten rewards do not stand in a row")
    asked.args[0] = scm.Arg(scm.GLOBALS, (state.grants, 1, 10))
    drop(main, _between(main, 110280, 110409, "SET_INT", BELOW, SKIP, BELOW))


CLOTHES_OPEN, CLOTHES_NAMES, NUMBER_OF_CLOTHES = 234, 1450, 14      # one of these is 1 while the clothes are locked
AT_WARDROBE = scm.variable(812)         # 1 while the player chooses clothes


def any_clothes(script: scm.Script) -> None:
    """The gates of Fort Baxter open for everybody, and the soldiers take the player for one of theirs until he fires at them.
    In the original both ask for the army uniform."""
    for at, negated in (50159, True), (129285, False), (129863, False):
        o, = [o for o in script.main if o.at == at]
        if o.code & 0x7FFF != scm.op("IS_INT_EQUAL").code or o.negated != negated or o.args != [scm.variable(WEARS), scm.number(0)]:
            raise ValueError("the army base asks for clothes in another way than expected")
        o.code, o.args = o.code & 0x8000 | scm.op("IS_CHAR_STILL_ALIVE").code, [PLAYER]


def _clothes_of_the_story(main: list, state: State) -> None:
    """Three outfits come with the story. The original gives each of them only during one act; here the slot decides."""
    act = [(107091, "CALL", ASK, SKIP), (107267, ASK, SKIP), (107360, ASK, SKIP)]
    ends = {107091: 107113, 107267: 107279, 107360: 107372}
    doomed = [o for first, *names in act for o in _between(main, first, ends[first], *names)]
    doomed += [_single(main, place, "GOTO") for place in (107260, 107353)]
    for first, question, name in ((107186, 107199, "Trailer Trash"), (107279, 107292, "Cuban Style"), (107372, 107385, "Pastel Suit")):
        doomed.append(_single(main, first, "CALL"))
        asked = _single(main, question, ABOVE if name != "Cuban Style" else ASK)
        new = scm.op(ASK, state[f"passed_{catalogue.OUTFITS_OF_THE_STORY[name]}"], 1)
        asked.code, asked.args = new.code, new.args
    drop(main, doomed)


def dressing_script(script: scm.Script, state: State, clothes: bool, hunter: bool, with_story: bool = False) -> scm.Label:
    """A script of its own that hangs all clothes into the wardrobe, puts on what was received as soon as the player stands somewhere
    and has nothing to do, notes what was worn, and puts the received helicopter on its pad. with_story: the original hangs up the
    clothes, one after the other."""
    main = script.main
    routine = {label.name: label for o in main for label in o.labels}
    if clothes:
        if with_story:
            _clothes_of_the_story(main, state)
        else:           # the original's own reasons for new clothes
            drop(main, _between(main, 109880, 109926, "CALL_NOT", SKIP, "CALL"))
        taken = Code(script)    # the player pressed the button for "these", so they count even if an item had put them on
        taken.add("SET_INT", state["dressed"], 0)
        put_before(main, _single(main, 34806, "V03B0"), taken.done(), take_labels=False)
    if hunter:
        _single(main, 139376, ASK).args[:] = [state.grant(catalogue.GRANT[catalogue.HUNTER]), scm.number(1)]

    c = Code(script)
    start, top = c.label("dress"), c.label("dress")
    flying, number = scm.local(0), scm.local(1)
    c.here(start)
    c.add("SCRIPT_NAME", "APDRESS")
    c.add("SET_INT", flying, 0)
    c.here(top)
    c.add("WAIT", 1000)
    # clothes that are only looked at do not count
    c.test([("IS_CHAR_STILL_ALIVE", PLAYER), is_(ON_MISSION, 0), is_(AT_WARDROBE, 0)], top)
    if hunter:
        other = c.label("dress")
        c.test([is_(flying, 0), is_(state.grant(catalogue.GRANT[catalogue.HUNTER]), 1)], other)
        c.add("SWITCH_CAR_GENERATOR", scm.variable(1014), 101)
        c.add("SET_INT", flying, 1)
        c.here(other)
    if clothes:
        if [n for n, _ in catalogue.OUTFITS] != list(range(2, 14)):
            raise ValueError("the clothes do not stand in a row")
        bit = _in_a_row([catalogue.worn_name(n) for n, _ in catalogue.OUTFITS])
        name = scm.Arg(scm.GLOBALS, (CLOTHES_NAMES, number.value, NUMBER_OF_CLOTHES))
        given, dressed, other = state["dress"], state["dressed"], c.label("dress")
        c.test([("IS_INT_GREATER", given, 0), ("NOT IS_CHAR_IN_ANY_CAR", PLAYER)], other)
        c.call(routine[CHANGE], given, 0, frame=4)
        c.add("SET_INT_TO_INT", dressed, given)
        c.add("SET_INT", given, 0)
        c.here(other)
        # what an item put on is no check until something else was worn
        other = c.label("dress")
        c.test([("IS_INT_GREATER", dressed, 0)], other)
        c.add("SET_INT_TO_INT", number, dressed)
        c.test([("NOT IS_PLAYER_WEARING", PLAYER, name)], other)
        c.add("SET_INT", dressed, 0)
        c.here(other)

        again, plain, on = c.label("dress"), c.label("dress"), c.label("dress")
        c.add("SET_INT", number, 2)
        c.here(again)
        if not with_story:
            c.test([is_(scm.Arg(scm.GLOBALS, (CLOTHES_OPEN, number.value, NUMBER_OF_CLOTHES)), 1)], plain)
            c.call(routine["main_853e"], number, frame=4)
        c.here(plain)
        c.test([("IS_PLAYER_WEARING", PLAYER, name), ("NOT IS_INT_EQUAL_TO_INT", number, dressed)], on)
        c.add("SET_INT_TO_INT", scm.local(2), number)
        c.add("ADD_INT", scm.local(2), bit - 2)
        c.call(marks(script, state), scm.local(2), frame=4)
        c.here(on)
        c.add("ADD_INT", number, 1)
        c.test([("IS_INT_GREATER_OR_EQUAL", number, 14)], again)
    c.add("GOTO", top)
    main += c.done()
    return start


# ---------------------------------------------------------------- noting what the original does not
MARKS = "mark"


def marks(script: scm.Script, state: State) -> scm.Label:
    """The routine that notes a check: it sets the bit with the number it is given in the row that the add-on and the client
    read (State.checks)."""
    for o in script.main:
        for label in o.labels:
            if label.name == MARKS:
                return label
    c = Code(script)
    start, more, done = scm.Label(MARKS), c.label("mark"), c.label("mark")
    bit, word, whole, mask = (scm.local(i) for i in range(4))
    row = scm.Arg(scm.GLOBALS, (state.checks, word.value, CHECK_WORDS))
    c.here(start)
    c.add("SET_INT_TO_INT", word, bit)
    c.add("DIV_INT", word, 32)
    c.add("SET_INT_TO_INT", whole, word)
    c.add("MULT_INT", whole, 32)
    c.add("SUB_INT_FROM_INT", bit, whole)
    c.add("SET_INT", mask, 1)
    c.here(more)
    c.test([("IS_INT_GREATER", bit, 0)], done)
    c.add("ADD_INT_TO_INT", mask, mask)
    c.add("SUB_INT", bit, 1)
    c.add("GOTO", more)
    c.here(done)
    c.add("V048D", mask, row, row)
    c.add("RETURN")
    script.main += c.done()
    return start


def _in_a_row(names: Sequence[str]) -> int:
    """The bit of the first of these checks. The others have to follow it."""
    bits = [catalogue.BIT[name] for name in names]
    if bits != list(range(bits[0], bits[0] + len(bits))):
        raise ValueError("these checks do not stand in a row")
    return bits[0]


PRESENT = scm.variable(3479)     # 1 = what lies on the shelf costs nothing, because a mission is about it


def count_goods(script: scm.Script, state: State, checks: Collection[str] = (), any_gun: bool = False) -> None:
    """Notes every kind of thing the player buys: in the gun shops and from the vehicle sellers, right after paying. If the
    goods of the gun shops are checks, the first purchase of each only sends the check."""
    main = script.main
    c = Code(script)
    good, sale = c.label("good"), c.label("sale")
    shelf, bit = scm.local(0), scm.local(1)
    goods = _in_a_row([catalogue.good_name(row[0]) for row in catalogue.SHOP_GOODS])
    c.here(good)            # the shelf in the shop the player is in
    c.add("SET_INT_TO_INT", bit, scm.variable(3458))
    c.add("MULT_INT", bit, 6)
    c.add("ADD_INT_TO_INT", bit, shelf)
    c.add("ADD_INT", bit, goods)
    c.call(marks(script, state), bit, frame=4)
    c.add("RETURN")

    # Has it been bought before? The mark of the check is set once more, and nothing changes. A present counts as bought.
    known = c.label("known")
    word, whole, mask, row, both = (scm.local(i) for i in range(2, 7))
    more, there, new = c.label("known"), c.label("known"), c.label("known")
    c.here(known)
    c.add("SET_INT", state["known"], 1)
    c.test([(ASK, PRESENT, 0)], new)
    c.add("SET_INT_TO_INT", bit, scm.variable(3458))
    c.add("MULT_INT", bit, 6)
    c.add("ADD_INT_TO_INT", bit, shelf)
    c.add("ADD_INT", bit, goods)
    c.add("SET_INT_TO_INT", word, bit)
    c.add("DIV_INT", word, 32)
    c.add("SET_INT_TO_INT", whole, word)
    c.add("MULT_INT", whole, 32)
    c.add("SUB_INT_FROM_INT", bit, whole)
    c.add("SET_INT", mask, 1)
    c.here(more)
    c.test([("IS_INT_GREATER", bit, 0)], there)
    c.add("ADD_INT_TO_INT", mask, mask)
    c.add("SUB_INT", bit, 1)
    c.add("GOTO", more)
    c.here(there)
    c.add("SET_INT_TO_INT", row, scm.Arg(scm.GLOBALS, (state.checks, word.value, CHECK_WORDS)))
    c.add("V048D", mask, row, both)
    c.test([("NOT IS_INT_EQUAL_TO_INT", row, both)], new)
    c.add("SET_INT", state["known"], 0)
    c.here(new)
    c.add("RETURN")

    kinds = [row[0] for row in catalogue.VEHICLES_FOR_SALE]
    if kinds != [4, 5, 6, 7, 8, 9, 10, 12, 13, 14, 15, 16, 17]:
        raise ValueError("other vehicles are for sale than expected")
    first = _in_a_row([catalogue.sale_name(k) for k in kinds])
    kind, low, out = scm.local(0), c.label("sale"), c.label("sale")
    c.here(sale)            # what the seller sells: 1 to 3 and 11 are other things
    c.test([("IS_INT_GREATER", kind, 3), ("NOT IS_INT_EQUAL", kind, 11)], out)
    c.test([("IS_INT_GREATER", kind, 11)], low)
    c.add("SUB_INT", kind, 1)
    c.here(low)
    c.add("ADD_INT", kind, first - 4)
    c.call(marks(script, state), kind, frame=4)
    c.here(out)
    c.add("RETURN")
    main += c.done()

    first = catalogue.GUN_SHOP in checks
    for at, name in ((163230, "GIVE_WEAPON_TO_CHAR"), (163297, "ADD_ARMOUR_TO_CHAR"), (163339, "GIVE_WEAPON_TO_CHAR")):
        gun = name == "GIVE_WEAPON_TO_CHAR"
        given = _between(main, at, at + (17 if gun else 7), name, *(["SET_CURRENT_CHAR_WEAPON"] if gun else []))
        if not first and not (any_gun and gun):
            continue
        c = Code(script)
        behind, usual = c.label("sold"), c.label("sold")
        if first:
            c.call(known, scm.local(0), frame=12)
            c.test([(ASK, state["known"], 1)], behind)
        if any_gun and gun:
            c.test([(ASK, PRESENT, 0)], usual)
            c.add("SET_INT", state["shop_gun"], 1)
            c.add("GOTO", behind)
        i = main.index(given[-1]) + 1
        main[i].labels.append(behind)
        made = c.done()
        made[0].labels += given[0].labels
        given[0].labels = [usual]
        i = main.index(given[0])
        main[i:i] = made

    for at in (163247, 163304, 163356):
        paid = _single(main, at, "CALL")
        if not leads_to(paid, "main_2787a"):
            raise ValueError("the gun shops sell in another way than expected")
        main.insert(main.index(paid) + 1, _call(good, scm.local(0), frame=paid.args[0].value[2]))
    paid = _single(main, 100915, "ADD_SCORE")
    main.insert(main.index(paid) + 1, _call(sale, scm.Arg(scm.GLOBALS, (2520, 0, 25)), frame=6))


def _call(label: scm.Label, *values, frame: int) -> scm.Op:
    return scm.op("CALL", (len(values), 0, frame), label, *values)


def count_jobs(script: scm.Script, state: State) -> None:
    """The best level of four jobs, the races that were won, and the cars that were brought to the docks."""
    for mission, command, own in ((14, "REGISTER_AMBULANCE_LEVEL", "level_ambulance"), (16, "REGISTER_FIRE_LEVEL", "level_fire"),
                                  (15, "REGISTER_VIGILANTE_LEVEL", "level_vigilante"), (17, "V0514", "level_air")):
        ops = script.missions[mission]
        done, = [o for o in ops if o.name == command]
        c = Code(script)
        kept = c.label("level")
        c.test([("IS_INT_GREATER_THAN_INT", done.args[0], state[own])], kept)
        c.add("SET_INT_TO_INT", state[own], done.args[0])
        after = ops[ops.index(done) + 1]
        after.labels.append(kept)
        put_before(ops, after, c.done(), take_labels=False)

    main, c = script.main, Code(script)
    race, car = c.label("race"), c.label("car")
    number, which = scm.local(0), scm.local(1)
    c.here(race)
    c.add("ADD_INT", number, _in_a_row([catalogue.race_name(i) for i in range(9)]))
    c.call(marks(script, state), number, frame=4)
    c.add("RETURN")
    c.here(car)             # the round, and the place in its list
    c.add("MULT_INT", number, 8)
    c.add("ADD_INT_TO_INT", number, which)
    c.add("ADD_INT", number, _in_a_row([catalogue.import_name(m) for cars in catalogue.IMPORT_CARS for m, _ in cars]))
    c.call(marks(script, state), number, frame=4)
    c.add("RETURN")
    main += c.done()

    won = [i for i, o in enumerate(script.missions[36]) if o.name == "REGISTER_ODDJOB_MISSION_PASSED"]
    before = script.missions[36][won[0] - 2]
    if len(won) != 1 or before.name != ASK or before.args[0] != scm.variable(5862):
        raise ValueError("the races are won in another way than expected")
    script.missions[36].insert(won[0], _call(race, scm.local(8), frame=15))
    delivered = _single(main, 153844, "SET_INT")
    if delivered.args[0] != scm.Arg(scm.GLOBALS, (1117, 25, 8)):
        raise ValueError("cars are delivered in another way than expected")
    main.insert(main.index(delivered) + 1, _call(car, scm.variable(1133), scm.local(25), frame=32))


def balloons_as_items(script: scm.Script) -> None:
    """Red balloons are items: only the received ones count, and the add-on counts them. A balloon that bursts in the city keeps its
    own mark, and that is its check. What the original does at 10, 20 and so on looks at the number of received ones instead,
    whenever the script of the balloons goes round. So it does not matter how many come at once."""
    main = script.main
    burst, last = _single(main, 185739, "ADD_INT"), _single(main, 186138, "RETURN")
    said = _between(main, 185787, 185845, BELOW, SKIP, "PRINT_WITH_2_NUMBERS_BIG", "GOTO", "PRINT_WITH_NUMBER_BIG")
    given = _between(main, 185845, 186138, *([ASK, SKIP, "PLAYER_MADE_PROGRESS", "SET_INT", "GOTO"] * 10)[:-1])
    amounts = [check.amount for check in catalogue.CHECKS if check.collects == "Red Balloon"]
    rewards = [o.args[0] for o in given if o.name == "SET_INT"]
    if burst.args[0] != scm.variable(catalogue.BURST) or [o.args for o in given if o.name == ASK] != [
            [scm.variable(catalogue.BURST), scm.number(amount)] for amount in amounts] or not last.labels:
        raise ValueError("the red balloons are not what they should be")
    c = Code(script)
    received = c.here(c.label("received"))
    for amount, reward in zip(amounts, rewards):
        other = c.label("received")
        c.test([("IS_INT_GREATER_OR_EQUAL", scm.variable(catalogue.BURST), amount), is_(reward, 0)], other)
        c.add("PLAYER_MADE_PROGRESS", 1)
        c.add("SET_INT", reward, 1)
        c.here(other)
    c.add("RETURN")
    # the script went away with the last one, but there may be balloons left when all have been received
    first = _between(main, 182546, 182563, ASK, SKIP, "TERMINATE_THIS_SCRIPT", "RETURN")
    again = _between(main, 185715, 185728, BELOW, SKIP)
    put_before(main, _single(main, 185260, "V042E"), [scm.op("GOSUB", received)])
    drop(main, [burst, _single(main, 185769, "V04D9"), *said, *given, *first, *again])
    main += c.done()


def rewards_as_items(script: scm.Script, categories: Sequence[str]) -> None:
    """The original's cash for balloons, rampages and stunt jumps goes into the item pool instead. What races and jobs pay
    stays: they can be done again and again."""
    main = script.main
    if catalogue.PACKAGE in categories:
        drop(main, [_single(main, 185773, "ADD_SCORE")])
    if catalogue.RAMPAGE in categories:
        drop(main, [_single(main, 223131, "ADD_SCORE"), _single(main, 223148, "PRINT_WITH_NUMBER_BIG")])
        text = _single(main, 223180, "PRINT_WITH_NUMBER_BIG")       # "All rampages complete" with the sum
        drop(main, [text])
    if catalogue.STUNT in categories:
        drop(main, [_single(main, at, name) for at, name in (
            (218362, "PRINT_WITH_NUMBER_BIG"), (218380, "ADD_SCORE"), (218420, "PRINT_WITH_NUMBER_BIG"), (218436, "ADD_SCORE"))])


CHANGE, WEARS = "main_8488", 262        # the routine that puts clothes on, and the number of what is worn
CLOTHES_LIST = "main_81fb"              # the routine that names the model of each of the clothes


def other_clothes(script: scm.Script, bodies: Sequence[str]) -> None:
    """Somebody else in each of the clothes, always the same one: the game only knows them by the name of the model."""
    routine = {label.name: i for i, o in enumerate(script.main) for label in o.labels}
    rows = script.main[routine[CLOTHES_LIST]:][:NUMBER_OF_CLOTHES]
    if [o.args[2].value for o in rows] != list(range(NUMBER_OF_CLOTHES)) or rows[1].args[3].value != "PLR2" \
            or len({b.upper() for b in bodies[:NUMBER_OF_CLOTHES]}) != NUMBER_OF_CLOTHES:
        raise ValueError("the list of the clothes is not what it should be")
    for o, body in zip(rows, bodies):
        o.args[3] = scm.text(body)


def dress_for_missions(script: scm.Script, order: Mapping[int, int], bodies: Sequence[str]) -> None:
    """The player looks like somebody else in the mission of each marker, and until the next one. What is worn at that moment
    gets the new look, everything else in the wardrobe its own again. The names have to stand in the main script: the game
    remembers where they are. The screen is dark while a mission begins."""
    routine = {label.name: label for o in script.main for label in o.labels}
    c = Code(script)
    change, worn = c.label("look"), scm.local(0)
    begin: Dict[int, scm.Label] = {}
    for slot in sorted(order):
        begin[slot] = c.label("look")
        c.here(begin[slot])
        c.call(routine[CLOTHES_LIST], frame=1)
        c.add("SET_INT_TO_INT", worn, scm.variable(WEARS))
        c.add("SET_TEXT", scm.Arg(scm.GLOBALS, (CLOTHES_NAMES, worn.value, NUMBER_OF_CLOTHES)), bodies[slot])
        c.add("GOTO", change)
    c.here(change)
    c.call(routine[CHANGE], worn, 0, frame=1)
    c.add("RETURN")
    script.main += c.done()
    for slot, number in order.items():
        mission = script.missions[number]
        i = next((i for i, o in enumerate(mission) if o.name == "SCRIPT_NAME"), -1) + 1
        made = _call(begin[slot], frame=FRAME)
        made.labels, mission[i].labels = mission[i].labels, []
        mission.insert(i, made)
