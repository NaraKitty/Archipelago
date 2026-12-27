"""Turns a player's settings into the changed files of the disc.

    settings = Settings(seed="...", seed_mark=1234, order={15: 40, ...})
    files = build(read_file, settings)      # read_file("DATA/MAIN.SCM") gives the original's bytes
"""
import json
import pkgutil
import re
import struct
import zlib
from dataclasses import MISSING, asdict, dataclass, field, fields
from random import Random
from typing import Callable, Collection, Dict, List, Sequence, Set, Tuple

try:
    from . import cosmetics, gamedata, gxt, missions, program, rides, scm, shuffle, world
    from .. import catalogue, story
except ImportError:
    import catalogue
    import cosmetics
    import gamedata
    import gxt
    import missions
    import program
    import rides
    import scm
    import shuffle
    import story
    import world

SCRIPT, TEXT = "DATA/MAIN.SCM", "TEXT/ENGLISH.GXT"
SAVE_FOLDER = (0x398660, b"/BASLUS-21423GTA30001")     # its last eight letters become the seed's own
COLOURS = {"normal": program.NORMAL, "random": program.STATIC, "random_on_reload": program.RELOAD, "rainbow": program.RAINBOW}

_WEAPONS = ("normal", "guns", "anything")
CHOICES = {
    "after_mission": (missions.AFTER_ENDING, missions.AFTER_MARKER, missions.AFTER_STAY),
    "player_model": ("normal", "random", "every_mission"), "mission_weapons": _WEAPONS, "gang_weapons": _WEAPONS,
    "police_weapons": _WEAPONS, "car_colours": ("normal", "random", "rainbow"), "hud_colours": tuple(COLOURS), "menu_colours": tuple(COLOURS),
    "marker_colours": tuple(COLOURS), "pickup_colours": tuple(COLOURS), "trail_colours": tuple(COLOURS), "explosion_colours": tuple(COLOURS),
    "laser_colours": tuple(COLOURS), "lamp_colours": tuple(COLOURS),
    "wake_up": (missions.WAKE_HOSPITAL, missions.WAKE_MARKER, missions.WAKE_NEAREST), "riots": tuple(cosmetics.RIOT_HOURS)}


@dataclass
class Settings:
    """Everything the patcher has to know. It travels in the patch file as JSON."""
    job_rewards: bool = True            # what the side jobs give for good comes as items
    seed: str = "TEST"                  # seed and player, at most 23 letters; the client compares it
    seed_mark: int = 1                  # 1 ... 2^31-1, stands in the saved game
    random_seed: int = 1                # for everything that only changes how the game looks and plays
    order: Dict[int, int] = field(default_factory=dict)     # marker -> mission; empty = the original order
    gate_mode: int = 0
    free_slots: int = 1
    after_mission: str = missions.AFTER_ENDING
    wake_up: str = missions.WAKE_HOSPITAL   # after a death in a story mission
    hideout_items: bool = True          # rewards in the safe houses appear when their item was received
    open_wardrobe: bool = True          # all clothes hang there from the start, and items put them on
    paid_categories: List[str] = field(default_factory=list)    # categories whose cash is in the item pool
    # what is random
    mission_cars: bool = False
    job_cars: bool = False              # races, side missions and side jobs exchange the vehicle
    mission_peds: bool = False
    film_people: bool = False
    player_model: str = "normal"        # normal, random, every_mission
    mission_weapons: str = "normal"     # normal, guns, anything
    gang_weapons: str = "normal"
    police_weapons: str = "normal"
    rampage_weapons: bool = False
    weapon_drops: bool = False
    shop_weapons: bool = False          # a gun shop hands over any weapon
    shop_checks: List[str] = field(default_factory=list)    # shops whose goods are checks: the first purchase only sends it
    logos: List[str] = field(default_factory=lambda: list(catalogue.CATEGORIES))  # checks to pick up that this seed has
    street_pickups: bool = False
    collectible_items: List[str] = field(default_factory=list)      # what only counts when it was received
    parked_cars: bool = False
    traffic: bool = False
    street_people: bool = False
    voice_lines: bool = False
    ped_voices: bool = False
    weather: bool = False
    riots: str = "never"                # never, sometimes, often: how much of the weather is a riot
    sky: bool = False
    car_colours: str = "normal"         # normal, random, rainbow
    hud_colours: str = "normal"         # normal, random, random_on_reload, rainbow
    menu_colours: str = "normal"        # the pause menu
    marker_colours: str = "normal"
    pickup_colours: str = "normal"
    trail_colours: str = "normal"
    explosion_colours: str = "normal"
    laser_colours: str = "normal"       # the dot of the laser scope
    lamp_colours: str = "normal"        # the street lamps
    radar_icons: bool = False
    cheats: bool = False
    rainbow_speed: int = 12
    autosave: bool = True               # file 8, after every passed mission
    story_locks: bool = False           # side content opens where the original opens it, not at the start

    def to_json(self) -> str:
        return json.dumps(asdict(self), indent=1)

    @classmethod
    def from_json(cls, text: str) -> "Settings":
        data = json.loads(text)
        data.pop("fade_colours", None)      # a setting of version 0.2.0 that is gone: fades are always black
        data.pop("packages_anywhere", None) # one of version 0.3.0 that is gone
        data.setdefault("job_rewards", False)   # up to version 0.2.2 there were no such items
        data.setdefault("logos", [])
        known = {f.name for f in fields(cls)}
        if set(data) - known:
            raise ValueError(f"unknown settings: {sorted(set(data) - known)}")
        data["order"] = {int(k): int(v) for k, v in data.get("order", {}).items()}
        made = cls(**data)
        made.check()
        return made

    def check(self) -> None:
        """Fails if something does not belong here. The file may come from anybody."""
        for f in fields(self):
            value, normal = getattr(self, f.name), f.default if f.default is not MISSING else f.default_factory()
            if type(value) is not type(normal):
                raise ValueError(f"{f.name} is of the wrong kind")
            if f.name in CHOICES and value not in CHOICES[f.name]:
                raise ValueError(f"{f.name} cannot be {value!r}")
        if not re.fullmatch(r"[\w-]{1,23}", self.seed, re.ASCII) or not 0 < self.seed_mark < 1 << 31:
            raise ValueError("the seed has no proper name")
        if self.order and not sorted(self.order) == sorted(self.order.values()) == sorted(story.SLOT):
            raise ValueError("the order has to hold every story mission once")
        if self.gate_mode not in (story.GATE_OFF, story.GATE_STORY, story.GATE_CONTACT) or not 0 < self.free_slots <= len(story.SLOT):
            raise ValueError("the gates are not possible")
        if not set(self.paid_categories) | set(self.logos) | set(self.collectible_items) <= set(catalogue.CATEGORIES) or not 0 < self.rainbow_speed < 256:
            raise ValueError("a setting is out of range")


TEXTS = {"AP_LOCK": "This mission is locked. You need another progress item from the multiworld."}
# the original asks for the Overalls as well
REWORDED = {"SLATXT": "Come back here between the hours of 18:00 and 05:00 to play SlashTV."}


# what the jobs say when they are done; they promise what comes as an item now
LATE_PICKUP = 3871         # the Molotov Cocktails of Belleville Park
JOB_TEXTS = ("ANGCOM2", "A_COMP2", "C_COMP1", "FIREPRO", "NDL_WON", "PIZ_WON")
JOB_DONE = "Job complete! What it gives for good is an item in the multiworld."


def _random(settings: Settings, what: str) -> Random:
    return Random(f"{settings.random_seed} {what}")


def build(read: Callable[[str], bytes], settings: Settings) -> Dict[str, bytes]:
    """Every file of the disc that changes. Raises an error if anything is not as it should be."""
    files: Dict[str, bytes] = {}
    files[SCRIPT], state, subtitles, large = _script(read(SCRIPT), settings)
    files[TEXT] = _texts(read(TEXT), subtitles, large if settings.hud_colours != "normal" else (), settings.job_rewards)
    changes: List[Callable[[bytearray], None]] = []
    if settings.traffic:
        changes.append(lambda data: gamedata.traffic(data, _random(settings, "traffic")))
    if settings.street_people:
        changes.append(lambda data: gamedata.street_people(data, _random(settings, "street people")))
    if settings.car_colours == "random":
        changes.append(lambda data: gamedata.car_colours(data, _random(settings, "car colours")))
    if settings.sky:
        changes.append(lambda data: gamedata.weather_colours(data, _random(settings, "sky"), gamedata.SKY))
    if settings.trail_colours == "random":
        changes.append(lambda data: gamedata.weather_colours(data, _random(settings, "trails"), gamedata.TRAILS, changes=1))
    if settings.hud_colours != "normal":
        changes.append(gamedata.white_display)
    if changes:
        data = gamedata.unpack(read(gamedata.FILE))
        for change in changes:
            change(data)
        files[gamedata.FILE] = gamedata.pack(data)
    files[program.PROGRAM] = _program(read(program.PROGRAM), settings, state, layout(files[SCRIPT]))
    return files


def layout(script: bytes) -> int:
    """A number for what the saved variables of a built script mean."""
    names = json.dumps([missions.STATE_FIELDS, missions.GRANTS, [c.code for c in catalogue.CHECKS]])
    return zlib.crc32(names.encode(), zlib.crc32(script[:8])) & 0x7FFFFFFF or 1


def _texts(original: bytes, subtitles: Sequence[shuffle.NewText], large: Collection[str], job_rewards: bool) -> bytes:
    tables = gxt.parse(original)
    known = {key for texts in tables.values() for key in texts}
    if known & (set(TEXTS) | {new.key for new in subtitles}):
        raise ValueError("a text exists already")
    found = [tables[new.old_table].get(new.old_key) or tables["MAIN"][new.old_key] for new in subtitles]
    for new, text in zip(subtitles, found):
        tables[new.table][new.key] = text
    for key, value in TEXTS.items():
        tables["MAIN"][key] = gxt.encode(value)
    for key, value in REWORDED.items():
        if key not in tables["MAIN"]:
            raise ValueError(f"the text {key} is not there")
        tables["MAIN"][key] = gxt.encode(value)
    for key in (JOB_TEXTS if job_rewards else ()):
        homes = [texts for texts in tables.values() if key in texts]
        if not homes:
            raise ValueError(f"the text {key} is not there")
        for texts in homes:
            texts[key] = gxt.encode(JOB_DONE)
    for texts in tables.values():       # large texts bring a colour of their own, and the display's takes its place
        for key in set(large) & set(texts):
            texts[key] = gxt.without_colour(texts[key])
    return gxt.build(tables)


# ---------------------------------------------------------------- the script
def _script(original: bytes, settings: Settings) -> Tuple[bytes, missions.State, List[shuffle.NewText], Set[str]]:
    script = scm.Script.parse(original)
    order = settings.order or {n: n for n in story.SLOT}
    exact_places(script)
    always_there(script)

    # first what only changes contents, because it looks for the original's instructions
    if settings.street_pickups:
        shuffle.street_pickups(script, _random(settings, "pickups"))
    if settings.mission_cars:
        shuffle.mission_cars(script, _random(settings, "mission cars"))
    if settings.parked_cars:
        shuffle.parked_cars(script, _random(settings, "parked cars"))
    if settings.mission_peds:
        shuffle.mission_peds(script, _random(settings, "mission people"))
    if settings.rampage_weapons:
        shuffle.rampage_weapons(script, _random(settings, "rampages"))
    subtitles = shuffle.voice_lines(script, _random(settings, "voice lines")) if settings.voice_lines else []

    patch = missions.StoryPatch(script, order, settings.gate_mode, settings.free_slots,
                                pay=catalogue.STORY not in settings.paid_categories, after=settings.after_mission,
                                wake_up=settings.wake_up, seed_key=settings.seed_mark)
    world.open_shops(script, patch.state)
    world.count_goods(script, patch.state, settings.shop_checks, settings.shop_weapons)
    world.count_jobs(script, patch.state)
    if settings.hideout_items:
        world.hideout_items(script, patch.state)
    world.any_clothes(script)
    if settings.story_locks:
        world.lock_side_content(script, patch.state)
    if settings.open_wardrobe:
        patch.extra_threads.append(world.clothes(script, patch.state, patch.routine[missions.CHANGE], settings.story_locks))
    if settings.job_rewards:
        world.upgrades(script, patch.state)
    world.rewards_as_items(script, settings.paid_categories)
    if catalogue.PACKAGE in settings.collectible_items:
        world.packages_as_items(script, patch.state, catalogue.PACKAGE_REWARD in settings.paid_categories)
    patch.extra_threads.append(world.item_thread(script, patch.state))
    if settings.job_cars:
        rides.apply(script, patch.state)
    state = patch.apply()
    if settings.mission_weapons != "normal":        # loads its models in front of the mission, so it comes after the frames
        shuffle.mission_weapons(script, _random(settings, "mission weapons"), settings.mission_weapons == "anything")
    if settings.player_model == "every_mission":
        for number in story.SLOT:
            world.dress_player(script, script.missions[number], patch.routine[missions.CHANGE])
    if settings.gang_weapons != "normal":
        shuffle.gang_weapons(script, _random(settings, "gangs"), settings.gang_weapons == "anything")
    if settings.radar_icons:
        shuffle.radar_icons(script, _random(settings, "radar icons"))
    return script.build(), state, subtitles, shuffle.large_texts(script)


# ---------------------------------------------------------------- the program
def _file(name: str) -> bytes:
    """A file beside this one. The world is a zip file when it is played, so there may be no path to open."""
    data = pkgutil.get_data(__name__, name)
    if data is None:
        raise FileNotFoundError(name)
    return data


def always_there(script: scm.Script) -> None:
    """One street weapon appears only after the mission Karmageddon in the original. As its place may hold something else here,
    or it may lie elsewhere, it is there from the start like all the others."""
    streets, karmageddon = script.missions[3], script.missions[13]
    made = [[i for i, o in enumerate(part) if o.name.startswith("CREATE_PICKUP") and o.args[-1] == scm.variable(LATE_PICKUP)]
            for part in (streets, karmageddon)]
    if [len(x) for x in made] != [1, 1] or [o.name for o in streets[made[0][0] - 2:made[0][0]]] != ["IS_INT_VAR_EQUAL_TO_NUMBER", "GOTO_IF_FALSE"]:
        raise ValueError("the late street weapon is not where it should be")
    del streets[made[0][0] - 2:made[0][0]], karmageddon[made[1][0]]


def exact_places(script: scm.Script) -> None:
    """The add-on recognizes a pickup by its coordinates, to the last bit. One that is a check has to be in the script."""
    known = {(o.args[-4].value, o.args[-3].value) for part in [script.main] + script.missions for o in part
             if o.name.startswith("CREATE_PICKUP") and o.args[-4].kind == scm.FLOAT}
    lost = [c.name for c in catalogue.CHECKS for x, y, _ in c.places
            if struct.unpack("<2f", struct.pack("<2f", x, y)) not in known]
    if lost:
        raise ValueError(f"these are not where they should be: {lost[:5]}")


def _program(original: bytes, settings: Settings, state: missions.State, saved: int) -> bytes:
    code, symbols = _file("addon.bin"), json.loads(_file("addon.json"))["symbols"]
    checks, places = check_tables(state, settings.logos)
    addon = program.Addon(
        seed=settings.seed, seed_mark=settings.seed_mark, variables=state.base, check_variables=state.checks, layout=saved,
        checks=checks, places=places,
        voices=shuffle.ped_voices(_random(settings, "ped voices")) if settings.ped_voices else (),
        options=(program.AUTOSAVE if settings.autosave else 0)
                | (program.FIRST_BUY if catalogue.GUN_SHOP in settings.shop_checks else 0)
                | sum(program.COLLECT << i for i, c in enumerate(catalogue.COLLECTIBLES) if c.category in settings.collectible_items),
        hud=COLOURS[settings.hud_colours], menu=COLOURS[settings.menu_colours], markers=COLOURS[settings.marker_colours], glow=COLOURS[settings.pickup_colours],
        trails=program.NORMAL if settings.trail_colours == "random" else COLOURS[settings.trail_colours],
        vehicles=program.RAINBOW if settings.car_colours == "rainbow" else program.NORMAL,
        explosions=COLOURS[settings.explosion_colours], lamps=COLOURS[settings.lamp_colours], weapon_drops=settings.weapon_drops,
        laser=COLOURS[settings.laser_colours], rainbow_speed=settings.rainbow_speed, rides=rides.LISTS if settings.job_cars else (), spots=rides.SPOTS if settings.job_cars else (),
        guns=[(number, ammunition, f"You got ~h~{name}") for name, number, ammunition, _ in catalogue.WEAPONS]
        if settings.shop_weapons else (),
        swaps=shuffle.film_people(_random(settings, "films")) if settings.film_people else {},
        looks=(shuffle.player_looks(_random(settings, "player"), settings.player_model == "every_mission")
               if settings.player_model != "normal" else ()),
        riots=cosmetics.riot_places(_random(settings, "riots"), settings.riots),
        npc_weapons={"normal": 0, "guns": 1, "anything": 2}[settings.police_weapons])
    edits = program.addon_edits(symbols, addon) + save_folder(settings.seed_mark)
    if settings.cheats:
        edits += program.cheat_edits(original, _random(settings, "cheats"))
    if settings.weather:
        words = cosmetics.weather_words(_random(settings, "weather"))
        old = struct.unpack_from(f"<{len(words)}I", original, program.offset(cosmetics.WEATHER_TABLE))
        edits += [program.Edit(cosmetics.WEATHER_TABLE + 4 * i, a, b, "weather") for i, (a, b) in enumerate(zip(old, words)) if a != b]
    return program.attach_addon(program.apply_edits(original, edits), code, addon)


# the places of what the game does not always let the player take: walking into it is enough as long as it is a check
ALWAYS_TAKEN = (catalogue.PACKAGE, catalogue.STREET_WEAPON, catalogue.STREET_ITEM, catalogue.HIDEOUT)


def check_tables(state: missions.State, logos: Sequence[str] = ()) -> Tuple[List[Tuple[int, int]], List[Tuple[float, float, int]]]:
    """For every check the variable the add-on watches and its least value, or the places where it is picked up."""
    checks, places = [], []
    for number, check in enumerate(catalogue.CHECKS):
        if check.places:
            checks.append((0, 0))
            logo = 1 << 31 if check.category in logos else 0
            logo |= logo >> 1 if check.category in ALWAYS_TAKEN else 0
            places += [(x, y, number | logo) for x, y, _ in check.places]
        else:
            checks.append((state.index[check.own] if check.own else check.variable, check.least))
    if len(checks) > 32 * missions.CHECK_WORDS or any(not v for (v, _), c in zip(checks, catalogue.CHECKS) if not c.places):
        raise ValueError("the checks are not what they should be")
    return checks, places


def save_folder(seed_mark: int) -> List[program.Edit]:
    """Each seed gets a folder of its own on the memory card: the saves of the normal game, and of other seeds,
    are neither shown nor overwritten."""
    where, old = SAVE_FOLDER
    new = old[:-8] + b"AP%06X" % (seed_mark % (1 << 24))
    pad = -len(old) % 4
    pairs = zip(struct.iter_unpack("<I", old + bytes(pad)), struct.iter_unpack("<I", new + bytes(pad)))
    return [program.Edit(where + 4 * i, a, b, "save folder") for i, ((a,), (b,)) in enumerate(pairs) if a != b]
