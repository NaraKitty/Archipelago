"""Turns a player's settings into the changed files of the disc.

    settings = Settings(seed="...", seed_mark=1234, order={15: 40, ...})
    files = build(read_file, settings, read_piece)  # read_file("DATA/SCRIPT/MAIN.SCM") gives the original's bytes,
                                                    # read_piece("MODELS/GTA3.IMG", start, size) a part of them
"""
import json
import pkgutil
import re
import struct
from dataclasses import MISSING, asdict, dataclass, field, fields
from functools import partial
from random import Random
from typing import Callable, Collection, Dict, List, Sequence, Set, Tuple, Union

try:
    from . import cosmetics, gxt, missions, people, program, radio, rides, scm, shuffle, world
    from .. import catalogue, story
except ImportError:
    import catalogue
    import cosmetics
    import gxt
    import missions
    import people
    import program
    import radio
    import rides
    import scm
    import shuffle
    import story
    import world

SCRIPT, STREAMS, TEXT, DATA = "DATA/SCRIPT/MAIN.SCM", "DATA/SCRIPT/SCRIPT.IMG", "TEXT/AMERICAN.GXT", "DATA/"
FILMS, ACTORS, MODELS = "ANIM/CUTS.IMG", "MODELS/CUTSCENE.IMG", "MODELS/GTA3.IMG"
COLOURS = {"normal": program.NORMAL, "random": program.STATIC, "random_on_reload": program.RELOAD, "rainbow": program.RAINBOW}

_WEAPONS = ("normal", "guns", "anything")
CHOICES = {
    "after_mission": (missions.AFTER_ENDING, missions.AFTER_MARKER, missions.AFTER_STAY),
    "player_look": ("normal", "random_clothes", "random_people", "both"), "player_look_changes": ("at_the_start", "every_mission"),
    "mission_weapons": _WEAPONS, "gang_weapons": _WEAPONS,
    "police_weapons": _WEAPONS, "car_colours": ("normal", "random", "rainbow"), "hud_colours": tuple(COLOURS), "menu_colours": tuple(COLOURS),
    "marker_colours": tuple(COLOURS), "pickup_colours": tuple(COLOURS), "lamp_colours": tuple(COLOURS), "trail_colours": tuple(COLOURS),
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
    stash_items: bool = True            # the weapons for the collections appear when their item was received
    paid_categories: List[str] = field(default_factory=list)    # categories whose cash is in the item pool
    property_prices: int = 100          # percent of what the businesses and houses cost in the original
    # what is random
    mission_cars: bool = False
    job_cars: bool = False              # races, side missions and side jobs exchange the vehicle
    mission_peds: bool = False
    film_people: bool = False
    player_look: str = "normal"         # normal, random_clothes, random_people, both
    player_look_changes: str = "at_the_start"   # or every_mission
    mission_weapons: str = "normal"     # normal, guns, anything
    gang_weapons: str = "normal"
    police_weapons: str = "normal"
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
    radio_songs: bool = False           # every song of the radio plays in another one's place, on any station
    weather: bool = False
    riots: str = "never"                # never, sometimes, often: how much of the weather is a riot
    sky: bool = False
    car_colours: str = "normal"         # normal, random, rainbow
    hud_colours: str = "normal"         # normal, random, random_on_reload, rainbow
    menu_colours: str = "normal"        # the pause menu
    marker_colours: str = "normal"
    pickup_colours: str = "normal"
    lamp_colours: str = "normal"
    trail_colours: str = "normal"
    radar_icons: bool = False
    cheats: bool = False
    rainbow_speed: int = 12
    widescreen: bool = False
    autosave: bool = True               # file 8, after every passed mission
    story_locks: bool = False           # side content opens where the original opens it, not at the start

    def to_json(self) -> str:
        return json.dumps(asdict(self), indent=1)

    @classmethod
    def from_json(cls, text: str) -> "Settings":
        data = json.loads(text)
        data.pop("fade_colours", None)      # a setting of version 0.2.0 that is gone: fades are always black
        data.pop("horseshoes_anywhere", None)   # and one of version 0.3.0: horseshoes lie where the original has them
        data.setdefault("job_rewards", False)   # up to version 0.2.2 there were no such items
        data.setdefault("logos", [])
        clothes = data.pop("player_clothes", "normal")     # its name up to version 0.2.2
        data.setdefault("player_look", "normal" if clothes == "normal" else "random_clothes")
        data.setdefault("player_look_changes", "every_mission" if clothes == "every_mission" else "at_the_start")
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
        if not set(self.paid_categories) | set(self.logos) <= set(catalogue.CATEGORIES) or not 0 < self.rainbow_speed < 256 \
                or not 0 <= self.property_prices <= 100:
            raise ValueError("a setting is out of range")


TEXTS = {"AP_LOCK": "This mission is locked. You need another progress item from the multiworld.", "AP_KING": "King in Exile"}


# what the jobs say when they are done; they promise what comes as an item now
JOB_TEXTS = ("TX_NTRO", "A_COMP3", "C_COMP1")
JOB_DONE = "Job complete! What it gives for good is an item in the multiworld."


def _random(settings: Settings, what: str) -> Random:
    return Random(f"{settings.random_seed} {what}")


def build(read: Callable[[str], bytes], settings: Settings, piece: Callable[[str, int, int], bytes]) -> Dict[str, Union[bytes, people.Pieces]]:
    """Every file of the disc that changes; of the large archives only the pieces. Raises an error if anything is not as it should be."""
    files: Dict[str, Union[bytes, people.Pieces]] = {}
    files[SCRIPT], files[STREAMS], state, subtitles, large = _script(read, settings)
    files[TEXT] = _texts(read(TEXT), subtitles, large if settings.hud_colours != "normal" else (), settings.job_rewards)
    if settings.traffic:
        files[DATA + "CARGRP.DAT"] = cosmetics.traffic(read(DATA + "CARGRP.DAT"), read(DATA + "VEHICLES.IDE"), _random(settings, "traffic"))
    if settings.street_people:
        files[DATA + "PEDGRP.DAT"] = cosmetics.street_people(read(DATA + "PEDGRP.DAT"), _random(settings, "street people"))
    if settings.ped_voices:
        files[DATA + "PEDS.IDE"] = cosmetics.ped_voices(read(DATA + "PEDS.IDE"), _random(settings, "ped voices"))
    if settings.radio_songs:
        files[radio.TRACKS] = radio.shuffled(read(radio.TRACKS), _random(settings, "radio"))
    if settings.car_colours == "random":
        files[DATA + "CARCOLS.DAT"] = cosmetics.car_colours(read(DATA + "CARCOLS.DAT"), _random(settings, "car colours"))
    if settings.sky or settings.trail_colours == "random":
        for name in ("TIMECYC.DAT", "TIMECYCP.DAT"):    # the second one is for the progressive picture
            light = read(DATA + name)
            if settings.sky:
                light = cosmetics.weather_colours(light, _random(settings, "sky"), cosmetics.SKY)
            if settings.trail_colours == "random":
                light = cosmetics.weather_colours(light, _random(settings, "trails"), cosmetics.TRAILS, changes=1)
            files[DATA + name] = light
    others = settings.mission_peds or settings.player_look in ("random_people", "both")    # the films' actors are in the streets, too
    if settings.film_people or others:
        films, actors, street = (people.Archive(partial(piece, path)) for path in (FILMS, ACTORS, MODELS))
        if settings.film_people:
            files[FILMS], files[ACTORS] = people.cast(films, actors, street, shuffle.people_names(read(DATA + "PEDS.IDE")),
                                                      _random(settings, "films"))
            files[people.FILM_MODULE] = people.film_module(read(people.FILM_MODULE))
        if others:
            files[ACTORS] = {**files.get(ACTORS, {}), **people.film_actors_on_the_street(actors, street)}
    files[program.PROGRAM], files[program.CARD_MODULE] = _program(
        read(program.PROGRAM), read(program.CARD_MODULE), settings, state, scm.layout(files[SCRIPT]))
    return files


def _texts(original: bytes, subtitles: Sequence[shuffle.NewText], large: Collection[str], job_rewards: bool) -> bytes:
    tables = gxt.parse(original)
    known = {number for texts in tables.values() for number in texts}
    if known & {gxt.number_of(key) for key in [*TEXTS, *(new.key for new in subtitles)]}:
        raise ValueError("a text exists already")
    names = {name.upper(): name for name in tables}
    found = []
    for new in subtitles:
        number = gxt.number_of(new.old_key)
        found.append(tables[names[new.old_table.upper()]].get(number) or tables["MAIN"].get(number))
    if sum(text is None for text in found) > len(found) // 10:      # some lines have no subtitle in the original either
        raise ValueError("many subtitles are missing")
    for new, text in zip(subtitles, found):
        tables[names[new.table.upper()]][gxt.number_of(new.key)] = text or gxt.encode(" ")
    for key, value in TEXTS.items():
        tables["MAIN"][gxt.number_of(key)] = gxt.encode(value)
    for key in ([gxt.number_of(key) for key in JOB_TEXTS] if job_rewards else ()):
        homes = [texts for texts in tables.values() if key in texts]
        if not homes:
            raise ValueError(f"the text {key} is not there")
        for texts in homes:
            texts[key] = gxt.encode(JOB_DONE)
    for texts in tables.values():       # large texts bring a colour of their own, and the display's takes its place
        for key in {gxt.number_of(key) for key in large} & set(texts):
            texts[key] = gxt.without_colour(texts[key])
    return gxt.build(tables)


# ---------------------------------------------------------------- the script
def _script(read: Callable[[str], bytes], settings: Settings) -> Tuple[bytes, bytes, missions.State, List[shuffle.NewText], Set[str]]:
    script = scm.Script.parse(read(SCRIPT), read(STREAMS))
    order = settings.order or {n: n for n in story.SLOT}

    # first what only changes contents, because it looks for the original's instructions
    if settings.street_pickups:
        shuffle.street_pickups(script, _random(settings, "pickups"))
    if settings.mission_cars:
        shuffle.mission_cars(script, _random(settings, "mission cars"))
    if settings.mission_peds:
        shuffle.mission_peds(script, _random(settings, "mission people"), tuple(people.ONLY_IN_FILMS))
    if settings.mission_weapons != "normal":
        shuffle.mission_weapons(script, _random(settings, "mission weapons"), settings.mission_weapons == "anything")
    subtitles = shuffle.voice_lines(script, _random(settings, "voice lines")) if settings.voice_lines else []
    if settings.parked_cars:
        shuffle.parked_cars(script, _random(settings, "parked cars"))
    clothes = world.wardrobe(read(DATA + "SHOPPING.DAT")) if settings.player_look in ("random_clothes", "both") else []
    if clothes:
        world.first_clothes(script, clothes, _random(settings, "clothes"))

    patch = missions.StoryPatch(script, order, settings.gate_mode, settings.free_slots,
                                pay=catalogue.STORY not in settings.paid_categories, after=settings.after_mission,
                                wake_up=settings.wake_up, seed_key=settings.seed_mark)
    patch.story_locks = settings.story_locks
    stashes = world.stash_items(script) if settings.stash_items else []
    if catalogue.TAG_CHECK in settings.collectible_items:
        world.received_tags(script)
    world.count_cars(script, patch.state)
    world.stock_the_shops(script, patch.state)
    if settings.job_rewards:
        world.upgrades(script, patch.state)
    world.rewards_as_items(script, settings.paid_categories)
    world.property_prices(script, settings.property_prices)
    patch.extra_threads.append(world.item_thread(script, patch.state, stashes))
    if settings.gang_weapons != "normal":
        given = shuffle.gang_weapons(script, _random(settings, "gangs"), settings.gang_weapons == "anything")
        patch.extra_start += [(o.name, *o.args) for o in given]
    crowd = shuffle.crowd(read(DATA + "PEDS.IDE"), tuple(people.ONLY_IN_FILMS)) if settings.player_look in ("random_people", "both") else []
    every_mission = settings.player_look != "normal" and settings.player_look_changes == "every_mission"
    if crowd:
        patch.extra_threads.append(world.look_thread(script, patch.state))
        first = _random(settings, "the first look")
        if not clothes or first.random() < 0.5:
            patch.extra_start += world.looks_like(patch.state, first.choice(crowd))
    state = patch.apply()
    if settings.job_cars:
        rides.apply(script, state)
    if every_mission:
        looks = _random(settings, "clothes for missions")
        for number in story.SLOT:
            somebody = looks.choice(crowd) if crowd and (not clothes or looks.random() < 0.5) else None
            world.dress_player(script, script.missions[story.mission_of(number)], state, world.outfit(clothes, looks) if clothes else [], somebody)
    if settings.radar_icons:
        shuffle.radar_icons(script, _random(settings, "radar icons"))
    script.shorten(script.main)         # with everything switched on it would not fit any more
    for mission in script.missions:     # one of them nearly fills its place already in the original
        if scm.length(mission) > scm.MISSION_LIMIT * 9 // 10:
            script.shorten(mission)
    return (*script.build(), state, subtitles, shuffle.large_texts(script))


# ---------------------------------------------------------------- the program
def _file(name: str) -> bytes:
    """A file beside this one. The world is a zip file when it is played, so there may be no path to open."""
    data = pkgutil.get_data(__name__, name)
    if data is None:
        raise FileNotFoundError(name)
    return data


def _program(original: bytes, card: bytes, settings: Settings, state: missions.State, layout: int) -> Tuple[bytes, bytes]:
    """The program and its module for the memory card."""
    code, symbols = _file("addon.bin"), json.loads(_file("addon.json"))["symbols"]
    checks, places = check_tables(state, settings.logos)
    collectibles = {catalogue.SNAPSHOT: program.MONEY_SNAPSHOT, catalogue.OYSTER: program.MONEY_OYSTER,
                    catalogue.HORSESHOE: program.MONEY_HORSESHOE}
    addon = program.Addon(
        seed=settings.seed, seed_mark=settings.seed_mark, variables=state.base, check_variables=state.checks, layout=layout,
        checks=checks, places=places,
        options=(program.AUTOSAVE if settings.autosave else 0)
                | (program.FIRST_BUY if catalogue.GUN_SHOP in settings.shop_checks else 0)
                | (program.NO_PRIZE if catalogue.COLLECTION in settings.paid_categories else 0)
                | sum(program.COLLECT << i for i, c in enumerate(catalogue.COLLECTIBLES) if c.category in settings.collectible_items),
        unpaid=[at for category, at in collectibles.items() if category in settings.paid_categories],
        hud=COLOURS[settings.hud_colours], menu=COLOURS[settings.menu_colours], markers=COLOURS[settings.marker_colours], glow=COLOURS[settings.pickup_colours],
        lamps=COLOURS[settings.lamp_colours],
        trails=program.NORMAL if settings.trail_colours == "random" else COLOURS[settings.trail_colours],
        vehicles=program.RAINBOW if settings.car_colours == "rainbow" else program.NORMAL,
        weapon_drops=settings.weapon_drops,
        rainbow_speed=settings.rainbow_speed, widescreen=settings.widescreen,
        riots=cosmetics.riot_places(_random(settings, "riots"), settings.riots),
        rides=rides.LISTS if settings.job_cars else (), spots=rides.SPOTS if settings.job_cars else (),
        guns=[(number, ammunition, f"You got ~y~{name}") for name, number, ammunition, _ in catalogue.WEAPONS if name not in ("Flowers", "Spray Can", "Camera", "Parachute")]
        if settings.shop_weapons else (),
        npc_weapons={"normal": 0, "guns": 1, "anything": 2}[settings.police_weapons])
    edits = program.addon_edits(symbols, addon)
    if settings.cheats:
        edits += program.cheat_edits(original, _random(settings, "cheats"))
    if settings.weather:
        new = cosmetics.weather_lists(_random(settings, "weather"))
        start = program.offset(cosmetics.WEATHER_LISTS)
        pairs = zip(struct.iter_unpack("<I", original[start:start + len(new)]), struct.iter_unpack("<I", new))
        edits += [program.Edit(cosmetics.WEATHER_LISTS + 4 * i, a, b, "weather") for i, ((a,), (b,)) in enumerate(pairs) if a != b]
    changed = program.save_folder(program.apply_edits(original, edits), settings.seed_mark, 9)
    return program.attach_addon(changed, code, addon), program.card_module(card, symbols, settings.seed_mark)


# the places of what the game does not always let the player take: walking into it is enough as long as it is a check
ALWAYS_TAKEN = (catalogue.HORSESHOE, catalogue.OYSTER, catalogue.STREET_WEAPON, catalogue.STREET_ITEM, catalogue.STASH)


def check_tables(state: missions.State, logos: Sequence[str] = ()) -> Tuple[List[Tuple[int, int]], List[Tuple[int, int, int, int]]]:
    """For every check the variable the add-on watches and its least value, or the places where it is picked up. The game keeps the
    place of a pickup in steps of an eighth."""
    checks, places = [], []
    for number, check in enumerate(catalogue.CHECKS):
        if check.places:
            checks.append((0, 0))
            logo = 0x8000 if check.category in logos else 0
            logo |= logo >> 1 if check.category in ALWAYS_TAKEN else 0
            places += [(int(x * 8), int(y * 8), int(z * 8), number | logo) for x, y, z in check.places]
        elif check.own.startswith("bought_"):       # the game's own flag for a house
            checks.append((story.PROPERTIES[int(check.own[7:])].flag, 1))
        else:
            checks.append((state.index[check.own] if check.own else check.variable, check.least))
    if len(checks) > 32 * missions.CHECK_WORDS or any(not v for (v, _), c in zip(checks, catalogue.CHECKS) if not c.places):
        raise ValueError("the checks are not what they should be")
    return checks, places
