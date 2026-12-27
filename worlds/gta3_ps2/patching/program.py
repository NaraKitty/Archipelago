"""Checked edits to the game's program file (SLUS_200.62).

Every edit names the word it expects to find. If the word is different the disc is
not the one this was written for, and nothing is patched.
"""
import struct
from random import Random
from typing import Dict, List, Mapping, NamedTuple, Sequence, Tuple

PROGRAM = "SLUS_200.62"
LOAD_ADDRESS = 0x100000
FILE_OFFSET = 0x80
FILE_END = 0x415B80     # everything behind it is cleared by the game when it starts
EMPTY_ENTRY = 0x54      # a program header the game ships without contents

HEAP = 0x6AF480         # where the game's memory manager used to begin
RESERVED = 0x10000      # what the add-on takes from it
ADDON_BASE = 0x6AF4C0   # the game's start code clears the first 16 bytes behind its own data, so not right at HEAP
MAILBOX = 0x6BEC00      # the add-on and its tables have to end before this
CONFIG = struct.Struct("<8sII24s8I8B2I2I4BI5I")   # struct seed_config in runtime/mailbox.h
CHECK = struct.Struct("<2H")              # struct check
PLACE = struct.Struct("<2fI")             # struct place
SWAP = struct.Struct("<8s8s")             # struct swap and struct look

NO_PACKAGE_MONEY, KEEP_WEAPONS, AUTOSAVE, FIRST_BUY, NO_PRIZE, COLLECT = 1, 2, 4, 8, 16, 256     # OPTION_...
NORMAL, STATIC, RELOAD, RAINBOW = range(4)   # COLOUR_...


class ProgramError(ValueError):
    pass


class Edit(NamedTuple):
    address: int
    old: int
    new: int
    why: str


def offset(address: int) -> int:
    if not LOAD_ADDRESS <= address < FILE_END:
        raise ProgramError(f"{address:x} is not part of the program file")
    return address - LOAD_ADDRESS + FILE_OFFSET


def apply_edits(program: bytes, edits: Sequence[Edit]) -> bytes:
    data = bytearray(program)
    if data[:4] != b"\x7fELF":
        raise ProgramError("not a PS2 program file")
    seen: Dict[int, str] = {}
    for edit in edits:
        if edit.address in seen:
            raise ProgramError(f"{edit.why} and {seen[edit.address]} change the same word")
        seen[edit.address] = edit.why
        found = struct.unpack_from("<I", data, offset(edit.address))[0]
        if found != edit.old:
            raise ProgramError(f"{edit.why}: expected {edit.old:08x} at {edit.address:x}, found {found:08x}")
        struct.pack_into("<I", data, offset(edit.address), edit.new)
    return bytes(data)


def jal(target: int) -> int:
    return 0x0C000000 | target >> 2


def jump(target: int) -> int:
    return 0x08000000 | target >> 2


# The game's memory manager starts 64 KB later, so that the add-on has a place of its own.
ROOM_EDITS = [
    Edit(0x10006C, 0x3C04006B, 0x3C04006C, "start of the heap"),
    Edit(0x1002B0, 0x3C02006B, 0x3C02006C, "size of the heap"),
    Edit(0x3EE884, HEAP, HEAP + RESERVED, "first free byte"),
]


SPOT = struct.Struct("<3iHHHBB")                    # struct spot in runtime/addon.c
GUN = struct.Struct("<HH36s")                       # struct gun


class Addon(NamedTuple):
    """What the add-on is told: struct seed_config and the tables behind it."""
    seed: str
    seed_mark: int
    variables: int                                  # our first script variable
    check_variables: int
    checks: Sequence[Tuple[int, int]] = ()          # variable and least value, (0, 0) for a pickup
    places: Sequence[Tuple[float, float, int]] = ()     # x, y and number of the check
    voices: Sequence[int] = ()                      # 128 ped models, or nothing
    options: int = 0
    hud: int = NORMAL
    menu: int = NORMAL
    markers: int = NORMAL
    glow: int = NORMAL
    vehicles: int = NORMAL
    rainbow_speed: int = 12
    npc_weapons: int = 0
    widescreen: bool = False
    swaps: Mapping[str, str] = {}                   # special characters: name and whose file is loaded
    looks: Sequence[Tuple[str, str]] = ()           # 80 times body and head of the player, by marker, or nothing
    riots: Sequence[int] = ()                       # places of the weather list (0 to 63) that are riots
    layout: int = 0                                 # scm.layout() of the script, never 0 on a real disc
    rides: Sequence[Sequence[int]] = ()             # side missions with other vehicles: the lists of patching/rides.py
    spots: Sequence[Tuple] = ()                     # and its parking spaces: x, y, z, reach, model, sign, list, drive in
    guns: Sequence[Tuple[int, int, str]] = ()       # what the gun shops hand over by chance: number, ammunition, text; () = what they sell
    trails: int = NORMAL                            # RELOAD or RAINBOW; the static colours stand in TIMECYC.DAT
    explosions: int = NORMAL
    lamps: int = NORMAL
    weapon_drops: bool = False                      # people drop other weapons than they had
    rc_car: int = 0                                 # the model that the RC missions use, 0 for the RC Bandit
    cheats: Sequence[int] = ()                      # cheat_order(), or nothing


# the calls of the colour constructor in CHud::Draw and CHud::DrawAfterFade
HUD_COLOURS = (
    0x2CEA3C, 0x2CEAA0, 0x2CEAC0, 0x2CEE14, 0x2CEE54, 0x2CEF00, 0x2CEF48, 0x2CF210, 0x2CF258, 0x2CF54C, 0x2CF598, 0x2CF7EC,
    0x2CF954, 0x2CF9D4, 0x2CFA60, 0x2CFAEC, 0x2CFC48, 0x2CFC88, 0x2CFE34, 0x2CFF60, 0x2D015C, 0x2D020C, 0x2D03B8, 0x2D0464,
    0x2D0588, 0x2D0628, 0x2D0A3C, 0x2D0A84, 0x2D0E50, 0x2D0E98, 0x2D0F5C, 0x2D0F9C, 0x2D10E4, 0x2D1144, 0x2D11B0, 0x2D1210,
    0x2D1330, 0x2D1370, 0x2D13B0, 0x2D140C, 0x2D1468, 0x2D1538, 0x2D1578, 0x2D170C, 0x2D17D0, 0x2D188C, 0x2D18A4, 0x2D18BC,
    0x2D18D4, 0x2D1C60, 0x2D1CD4, 0x2D1CF4, 0x2D1E14, 0x2D2000, 0x2D2048, 0x2D21F8, 0x2D2244,
    # the messages of rampages, of garages (hidden packages among them) and the name of the radio station
    0x2FEB3C, 0x2FEC44, 0x2FED5C, 0x2FED9C, 0x2FEE14, 0x2FEE54, 0x2FEF98, 0x30D7B8, 0x30D83C, 0x30D8E8, 0x30D960,
    0x2F6A0C, 0x2F6A54, 0x2F6A78)
# the bars in the pause menu
MENU_BOXES = (
    0x382948, 0x382964, 0x382978, 0x382B54, 0x382B74, 0x382B90, 0x382BA4, 0x382DD0,
    0x382DFC, 0x382E2C, 0x3830CC, 0x3830F8, 0x383128, 0x383470, 0x38349C, 0x3834CC, 0x3836C8, 0x3836F4, 0x383724)


def _gangs_from_the_start() -> List[Edit]:
    """The Purple Nines bug: "Rumble" says that the Hoods are only Red Jacks from now on, and a new game kept that. The
    game's CGangs::Initialise forgets this one field; here it is again, shorter, with the field for the seven real gangs."""
    first, gangs = 0x322090, 0x67D030
    cars = (0x86, 0x84, 0x89, 0x88, 0x87, 0x8A, 0x8B, -1, -1)
    before = [word for gang, car in enumerate(cars[:8])
              for word in (0x24030000 | car & 0xFFFF, 0x3C010068, 0xAC23D030 + 16 * gang)] + [0x3C010068, 0x03E00008, 0xAC23D0B0]
    code, low = [0x3C010000 | (gangs + 0x8000) >> 16], gangs - ((gangs + 0x8000) >> 16 << 16)
    now = None
    for gang, car in enumerate(cars):
        if car != now:
            code.append(0x24030000 | car & 0xFFFF)                                  # addiu v1, zero, car
            now = car
        code.append(0xAC230000 | (low + 16 * gang) & 0xFFFF)                        # sw v1, gang(at)
    code += [0xA0230000 | (low + 16 * gang + 4) & 0xFFFF for gang in range(7)]      # sb v1, gang + 4(at): any of its people
    code += [0x03E00008, 0]
    return [Edit(first + 4 * i, was, new, "Purple Nines") for i, (was, new) in enumerate(zip(before, code, strict=True))]


# Where the game compares the last buttons with a cheat code: the instruction that loads the code's place and the one that
# loads its length, and what they load. The last three codes stand somewhere else and can only trade places among themselves.
CHEAT_CODES = (
    (0x28214C, 0x282154, 0x2445B770, 12), (0x28229C, 0x2822A4, 0x2445B780, 12), (0x28231C, 0x282324, 0x2445B790, 12),
    (0x282374, 0x28237C, 0x2445B7A0, 12), (0x282414, 0x28241C, 0x2445B7B0, 10), (0x2824AC, 0x2824B4, 0x2445B7C0, 10),
    (0x282508, 0x282510, 0x2445B7D0, 8), (0x282558, 0x282560, 0x2445B7E0, 8), (0x2825A8, 0x2825B0, 0x2445B7F0, 8),
    (0x2825F8, 0x282600, 0x2445B800, 8), (0x282648, 0x282650, 0x2445B810, 12), (0x282820, 0x282828, 0x2445B820, 12),
    (0x282874, 0x28287C, 0x2445B830, 12), (0x282948, 0x282950, 0x2445B840, 10), (0x282AE4, 0x282AEC, 0x2445B850, 9),
    (0x282B74, 0x282B7C, 0x2445B860, 9), (0x282C04, 0x282C0C, 0x2445B870, 8), (0x282D90, 0x282D98, 0x2445B880, 8),
    (0x282DE4, 0x282DEC, 0x2445B890, 8), (0x282E38, 0x282E40, 0x2445B8A0, 10),
    (0x282C54, 0x282C5C, 0x27859338, 7), (0x282CC8, 0x282CD0, 0x27859340, 7), (0x282D3C, 0x282D44, 0x27859348, 7))
CHEATS_APART = 3


def cheat_order(rng: Random) -> List[int]:
    """Which code each cheat listens to now."""
    first = len(CHEAT_CODES) - CHEATS_APART
    return rng.sample(range(first), first) + rng.sample(range(first, len(CHEAT_CODES)), CHEATS_APART)


# Who draws what on the picture: the game's function, ours in front of it, and the calls (HUD, messages, map)
WIDE_CALLS = (
    (0x2CD3D0, "wide_text", (
        0x2CFC70, 0x2CFCAC, 0x2CFF88, 0x2D0184, 0x2D01F4, 0x2D0230, 0x2D02A0, 0x2D03DC, 0x2D044C, 0x2D0488, 0x2D04F8, 0x2D05B0,
        0x2D0648, 0x2D0A64, 0x2D0AA8, 0x2D0E78, 0x2D0EBC, 0x2D0F84, 0x2D0FC4, 0x2D110C, 0x2D116C, 0x2D11F8, 0x2D1238, 0x2D1398,
        0x2D13D8, 0x2D1560, 0x2D159C, 0x2D1840, 0x2D1B1C, 0x2D1D1C, 0x2D2024, 0x2D206C, 0x2D2220, 0x2D226C,     # CHud::Draw
        0x2CEB0C, 0x2CECBC, 0x2CEE3C, 0x2CEE7C, 0x2CEF30, 0x2CEF70, 0x2CF240, 0x2CF280, 0x2CF574, 0x2CF5BC,     # DrawAfterFade
        0x2FEB70, 0x2FEC78, 0x2FED84, 0x2FEDC4, 0x2FEE3C, 0x2FEE7C, 0x2FF004,                                   # rampages
        0x30D824, 0x30D864, 0x30D8D0, 0x30D910, 0x30D948, 0x30D994,                                             # garages
        0x27F464, 0x27F514, 0x2F6A30, 0x2F6A9C)),                                               # controller, radio station
    (0x2D2810, "wide_box", (
        0x2D1450, 0x2D14D4, 0x2D1B98, 0x2CED38, 0x27C578, 0x27C5A8, 0x27C5DC, 0x27C60C, 0x27C638, 0x27C66C,
        0x298D74, 0x298E6C, 0x2994FC, 0x2995F4, 0x299CEC, 0x299DE4, 0x29A484, 0x29A57C)),
    (0x2D42F0, "wide_part", (0x2CF854, 0x2CF9BC, 0x2CFA48, 0x2CFAD4, 0x2CFB5C, 0x2CFEB4, 0x2D1790)),
    (0x2D4270, "wide_fade", (0x2D1920,)),
    (0x2D4370, "wide_picture", (0x2D1BD8, 0x2CED78, 0x2987F4, 0x298F8C, 0x299714, 0x299F04, 0x29A69C)),
    (0x2D2FC0, "wide_mask", (0x2962C4,)),
    (0x2D3050, "wide_map", (0x296630,)),
    (0x2D4200, "wide_arrow", (0x297038,)),
    (0x183AF0, "wide_camera", (0x27CB60, 0x27CC34)),
    (0x18D260, "wide_scope", (0x2CF934,)),              # the sight of the rocket launcher
)


def addon_edits(symbols: Mapping[str, int], addon: Addon) -> List[Edit]:
    """Hooks that hand control to the add-on (see runtime/addon.c). Only what the options ask for is hooked."""
    def call(addresses: Sequence[int], old: int, new: str) -> List[Edit]:
        return [Edit(a, jal(old), jal(symbols[new]), new) for a in addresses]

    edits = ROOM_EDITS + call((0x27CA04,), 0x27A6F0, "frame") + call((0x307150, 0x307214), 0x3056F0, "pickup_update")
    # the picture gets black when the player dies, not light grey. All of it 0 would mean a picture to the game
    edits += [Edit(at, word, word & 0xFFFF0000 | 1, "black fade") for at, word in (
        (0x2CA44C, 0x240500C8), (0x2CA6F0, 0x240500C8), (0x366B28, 0x240500C8))]
    edits += call((0x27C718,), 0x2C0840, "draw_logos")         # in front of the lights
    edits += call((0x27CE68,), 0x2CE5C0, "after_fade")         # "Loading..." on the black picture
    edits += call((0x3354A4, 0x3354DC), 0x280910, "skip_pad")  # a cutscene is skipped once
    # music of a film that never began
    edits += [Edit(0x2460C0, 0x3C02004E, jump(symbols["stop_music"]), "film music"), Edit(0x2460C4, 0x2447EF00, 0, "film music")]
    # somebody of the story in the place of somebody who is still there
    edits += call((0x2DDD04,), 0x2B2750, "place_cleared") + call((0x2DDD68,), 0x2E1F00, "place_taken")
    # other people's sniper rifles and rocket launchers
    edits += call((0x1A317C,), 0x19D700, "npc_sniper") + _gangs_from_the_start()
    edits += call((0x1E4480,), 0x2D6590, "look_at_bone")
    edits += [Edit(0x1A31F0, 0x8E420350, 0x8E4204B8, "npc rocket")]    # not at somebody close by, whom the game had forgotten here
    edits += [Edit(0x199848, 0x8E620350, jal(symbols["npc_rocket"]), "npc rocket"),
              Edit(0x19984C, 0x1040002E, 0, "npc rocket"),
              Edit(0x199850, 0x27A40060, 0x1000002F, "npc rocket"),     # b 0x199910
              Edit(0x199854, 0xC44D0038, 0, "npc rocket")]
    # colours for the items in our messages: letters between two ~ that are no code of the game
    edits += [Edit(0x2CC81C, 0x10000059, jump(symbols["kind_hook"]), "kinds of items")]
    # a file on the memory card that was made with another seed, or another build of this one, is not loaded
    if addon.variables:
        edits += call((0x327540,), 0x1080B8, "save_check")
    # the two riot cheats change the table of enemies for good. Now they switch something of ours on and off
    for at, old, new in ((0x282B1C, (0x3C030045, 0x24669830, 0x3C03000F, 0x24070004, 0x10000008), "cheat_riot"),
                         (0x282BAC, (0x3C030045, 0x24060004, 0x1000000A, 0x24659830), "cheat_hate")):
        done = [jal(symbols[new]), 0, 0x10000000 | (0x282E64 - at - 12) >> 2, 0]
        edits += [Edit(at + 4 * i, a, b, "riot cheats") for i, (a, b) in enumerate(zip(old, done))]
    for cheat, code in enumerate(addon.cheats):
        if cheat != code:
            (at, at_length, old, length), (_, _, new, new_length) = CHEAT_CODES[cheat], CHEAT_CODES[code]
            edits.append(Edit(at, old, new, "cheats"))
            if length != new_length:
                edits.append(Edit(at_length, 0x24060000 | length, 0x24060000 | new_length, "cheats"))
    if addon.options & AUTOSAVE:
        edits += call((0x328174,), 0x2CA0C0, "save_time")
    if addon.swaps or addon.looks:
        edits += call((0x2DDC44,), 0x2ADF40, "disguise_hook")
        edits += call((0x2DDCFC,), 0x33B840, "find_person")
        edits += call((0x33B808,), 0x1824E0, "own_head_hook")
        edits.append(Edit(0x41275C, 0x33B4A0, symbols["draw_head"], "heads in films"))
    if addon.widescreen:
        for old, new, places in WIDE_CALLS:
            edits += call(places, old, new)
        edits += [Edit(0x18E088, 0x46010002, jal(symbols["wide_sprite"]), "size of lights"),
                  Edit(0x18E08C, 0xE6400000, 0, "size of lights"),
                  Edit(0x253A5C, 0xE7B403C8, jal(symbols["wide_planes"]), "sides of the view"),
                  Edit(0x253A78, 0x4600A0C7, 0x460020C7, "sides of the view"),      # neg.s f3, f4
                  Edit(0x253EA8, 0x10600011, 0x10000011, "distance of details")]
    if addon.menu:
        edits += [Edit(0x2CC630, 0x27BDFFF0, jump(symbols["font_hook"]), "menu colours"), Edit(0x2CC634, 0x7FBF0000, 0, "menu colours")]
        edits += call(MENU_BOXES, 0x2D2810, "menu_box")
    if addon.menu:       # the bar of the loading screens
        edits += call((0x27D614, 0x27D66C), 0x2CC390, "bar_colour")
    if addon.hud or RELOAD in (addon.markers, addon.glow, addon.trails, addon.explosions, addon.lamps):    # it also notices when the display comes back
        edits += call(HUD_COLOURS, 0x2CC390, "hud_colour")
    if addon.markers:
        edits += call((0x298948, 0x2990EC, 0x2998DC, 0x29A058), 0x297070, "blip_colour")
        edits += call((0x2982B0, 0x29836C, 0x298434, 0x3196C0, 0x319704, 0x319744), 0x319790, "marker_hook")
    if addon.trails:
        edits += call((0x27CD94,), 0x247390, "trails")
    if addon.explosions:
        edits += call((0x196EFC, 0x196F4C, 0x196F94, 0x197034, 0x197084, 0x1970CC), 0x2BFF10, "explosion_corona")
        edits += call((0x196EB4, 0x196FEC), 0x2CBFF0, "explosion_light")
    if addon.lamps:
        edits += call((0x2BF4B8, 0x2BF510), 0x2BFF10, "lamp_corona") + call((0x2BF61C, 0x2BF74C, 0x2BF8B8, 0x2BF8F0), 0x2CBFF0, "lamp_light")
        edits += call((0x2BFB04, 0x2BFB68), 0x189660, "lamp_ground")
    if addon.guns or addon.options & FIRST_BUY:
        edits += call((0x306110,), 0x3024C0, "shop_goods")
    if addon.weapon_drops:
        edits += call((0x302A1C,), 0x306B80, "weapon_drop")
    if addon.rc_car:
        edits += call((0x32EE98,), 0x1B7190, "rc_car")
    if addon.vehicles:
        edits += call((0x1A8CF0, 0x1BB534), 0x2B06B0, "paint")
    if addon.voices:
        edits += call((0x23A0C4,), 0x2395A0, "ped_voice")
    if addon.npc_weapons:
        edits += call((0x1CB6B4, 0x1CB71C, 0x1CB784), 0x1D8950, "police_weapon")
        edits += call((0x1CB6C0, 0x1CB728, 0x1CB7A0), 0x1D8810, "police_choose")
    return edits


def scripted_pad_edits(symbols: Mapping[str, int]) -> List[Edit]:
    """Test discs only: let a script press the buttons through the mailbox."""
    return [Edit(0x2811E8, jal(0x11F2E8), jal(symbols["pad_read"]), "pad read")]


def attach_addon(program: bytes, code: bytes, addon: Addon) -> bytes:
    """Load the add-on and its tables through the empty program header."""
    header = struct.unpack_from("<8I", program, EMPTY_ENTRY)
    if header[0] != 1 or header[2] != HEAP or header[4] or header[5]:
        raise ProgramError("the empty load entry is not where it should be")
    key = addon.seed.encode("ascii")
    if len(key) > 23:
        raise ProgramError("seed key too long")
    if not 0 < addon.seed_mark < 1 << 31:
        raise ProgramError("the seed mark has to be a positive number")
    if len(code) % 16:
        raise ProgramError("the add-on has a wrong size")
    if len(addon.voices) not in (0, 128):
        raise ProgramError("the list of voices has a wrong length")
    checks = ADDON_BASE + len(code)
    places = checks + CHECK.size * len(addon.checks)
    voices = places + PLACE.size * len(addon.places)
    swaps = voices + len(addon.voices)
    blob = bytearray(code)
    for check in addon.checks:
        blob += CHECK.pack(*check)
    for place in addon.places:
        blob += PLACE.pack(*place)
    blob += bytes(addon.voices)
    if len(addon.looks) not in (0, 80):
        raise ProgramError("the list of the player's looks has a wrong length")
    for pair in list(addon.swaps.items()) + list(addon.looks):
        if max(map(len, pair)) > 7:
            raise ProgramError(f"name too long: {pair}")
        blob += SWAP.pack(*(name.encode("ascii") for name in pair))
    rides = ADDON_BASE + len(blob)
    for pool in addon.rides:
        blob += struct.pack(f"<{1 + len(pool)}H", len(pool), *pool)
    blob.extend(bytes(-len(blob) % 4))
    spots = ADDON_BASE + len(blob)
    for x, y, z, reach, *rest in addon.spots:
        blob += SPOT.pack(*(round(16 * a) for a in (x, y, z, reach)), *rest)
    blob.extend(bytes(-len(blob) % 4))
    guns = ADDON_BASE + len(blob)
    for weapon, ammunition, text in addon.guns:
        if len(text) > 35:
            raise ProgramError(f"text too long: {text}")
        blob += GUN.pack(weapon, ammunition, text.encode("ascii"))
    blob.extend(bytes(-len(blob) % 16))
    if ADDON_BASE + len(blob) > MAILBOX:
        raise ProgramError("the add-on and its tables do not fit")
    CONFIG.pack_into(blob, 0, b"GTA3AP\0\0", 2, addon.seed_mark, key, addon.variables, checks, len(addon.checks), addon.options,
                     places, len(addon.places), voices if addon.voices else 0, addon.check_variables,
                     addon.hud, addon.markers, addon.glow, addon.vehicles, addon.rainbow_speed, addon.npc_weapons,
                     addon.menu, bool(addon.looks), swaps, len(addon.swaps),
                     *(sum(1 << p % 32 for p in set(addon.riots) if p // 32 == word) for word in range(2)),
                     addon.trails, addon.explosions, addon.rc_car, addon.lamps, addon.layout,
                     rides if addon.rides else 0, spots, len(addon.spots), guns, len(addon.guns))
    blob.extend(bytes(HEAP + RESERVED - ADDON_BASE - len(blob)))  # an empty mailbox
    data = bytearray(program)
    data.extend(bytes(-len(data) % 128))
    struct.pack_into("<8I", data, EMPTY_ENTRY, 1, len(data), ADDON_BASE, ADDON_BASE, len(blob), len(blob), 7, 16)
    return bytes(data + blob)
