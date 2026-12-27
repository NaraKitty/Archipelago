"""Checked edits to the game's program file (SLUS_214.23, version 1.01).

Every edit names the word it expects to find. If the word is different the disc is
not the one this was written for, and nothing is patched.
"""
import struct
from random import Random
from typing import Dict, List, Mapping, NamedTuple, Sequence, Tuple

PROGRAM = "SLUS_214.23"
LOAD_ADDRESS = 0x100000
FILE_OFFSET = 0x1000
FILE_END = 0x3D93C4     # everything behind it is cleared by the game when it starts
HEADERS = 0x34          # the program headers: the game has one, and room for more behind it
HEADER_COUNT = 0x2C

HEAP = 0x673168         # where the game's own data ends and its memory manager used to begin
RESERVED = 0xF000       # what the add-on takes from it
ADDON_BASE = 0x673200
MAILBOX = 0x67EF00      # the add-on has to end before this
TABLES = 0x67F180       # behind the mailbox: the tables
CONFIG = struct.Struct("<8sII24s8I8B2I2I4BI5I")   # struct seed_config in runtime/mailbox.h
CHECK = struct.Struct("<2H")              # struct check
PLACE = struct.Struct("<2fI")             # struct place
SWAP = struct.Struct("<12s12s")           # struct swap and struct look
LOOKS = 120                               # one look of the player for each marker, by its number

AUTOSAVE, FIRST_BUY, COLLECT = 4, 8, 256                # OPTION_...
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


# The game's memory manager starts 60 KB later, so that the add-on has a place of its own. The lower half of an address is a
# signed number in these instructions, so the upper half changes as well.
_OLD, _NEW = HEAP, HEAP + RESERVED
ROOM_EDITS = [
    Edit(0x1C6C28, 0x3C040000 | _OLD + 0x8000 >> 16, 0x3C040000 | _NEW + 0x8000 >> 16, "start of the heap"),
    Edit(0x1C6C30, 0x24840000 | _OLD & 0xFFFF, 0x24840000 | _NEW & 0xFFFF, "start of the heap"),
    Edit(0x14F31C, 0x3C040000 | _OLD + 0x8000 >> 16, 0x3C040000 | _NEW + 0x8000 >> 16, "start of the memory manager"),
    Edit(0x14F320, 0x24840000 | _OLD & 0xFFFF, 0x24840000 | _NEW & 0xFFFF, "start of the memory manager"),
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
    swaps: Mapping[str, str] = {}                   # special characters: name and whose file is loaded
    looks: Sequence[Tuple[str, str]] = ()           # LOOKS times the player's body, in the game and in films, or nothing
    riots: Sequence[int] = ()                       # places of the weather list (0 to 63) that are riots
    layout: int = 0                                 # which variables this build saves, never 0 on a real disc
    rides: Sequence[Sequence[int]] = ()             # side missions with other vehicles: the lists of patching/rides.py
    spots: Sequence[Tuple] = ()                     # and its parking spaces: x, y, z, reach, model, sign, list, drive in
    guns: Sequence[Tuple[int, int, str]] = ()       # what the gun shops hand over by chance: number, ammunition, text; () = what they sell
    trails: int = NORMAL                            # RELOAD or RAINBOW; the static colours stand in the game's data
    explosions: int = NORMAL
    lamps: int = NORMAL                             # the street lamps
    weapon_drops: bool = False                      # people drop other weapons than they had
    laser: int = NORMAL                             # the dot of the laser scope


# The calls of the colour constructor in the drawing of the display that get colours: texts, counters, stars. The white ones
# of the weapons' pictures and of the crosshairs are not among them.
HUD_COLOURS = (
    0x24051C, 0x240E20, 0x240E44, 0x2412E0, 0x241674, 0x241804, 0x241990, 0x241A3C, 0x241B70, 0x241CB8, 0x241D14, 0x241D94,
    0x242360, 0x242458, 0x2429F4, 0x242A9C, 0x242FB4, 0x242FD8, 0x2430E8, 0x243348, 0x24336C, 0x243718, 0x243A7C, 0x243B6C,
    0x244068, 0x244218, 0x244514, 0x2448C8, 0x245A64, 0x245A9C)
HEALTH_COLOURS = (0x244D40, 0x244E44, 0x244F3C, 0x244FDC)
ARMOUR_COLOURS = (0x245338, 0x24543C, 0x245534, 0x2455D4)
DIGITS_COLOUR = 0x2459BC        # the clock and the money
# the rectangles of the bars in the pause menu
MENU_BOXES = (0x342594, 0x3425BC, 0x342660)
_COLOUR = 0x2B9CF8              # the constructor

# The two riot cheats: what stands where our calls go, and where the function goes on
RIOT_CODE = {0x16D810: ((0x3C06000F, 0x24050004, 0x34C6FFFF, 0x93829A3F), 0x16D864, "cheat_riot"),
             0x16D8E4: ((0x24060004, 0x3C02003D, 0x8C427970, 0x00061880), 0x16D91C, "cheat_hate")}

# The places of the cheat codes, eight letters each. A code is written backwards and disguised in the same way everywhere, so
# the codes can trade places.
CHEAT_PLACES = [0x389258 + 16 * i for i in range(44)] + [0x389520, 0x389530]


def cheat_edits(program: bytes, rng: Random) -> List[Edit]:
    """Every cheat listens to the code of another one."""
    codes = [program[offset(p):offset(p) + 8] for p in CHEAT_PLACES]
    if len(set(codes)) != len(codes) or any(program[offset(p) + 8] or not all(0x20 < c < 0x7F for c in code)
                                            for p, code in zip(CHEAT_PLACES, codes)):
        raise ProgramError("the cheat codes are not where they should be")
    edits = []
    for place, old, new in zip(CHEAT_PLACES, codes, rng.sample(codes, len(codes))):
        words = zip(struct.unpack("<2I", old), struct.unpack("<2I", new))
        edits += [Edit(place + 4 * i, a, b, "cheats") for i, (a, b) in enumerate(words) if a != b]
    return edits


def addon_edits(symbols: Mapping[str, int], addon: Addon) -> List[Edit]:
    """Hooks that hand control to the add-on (see runtime/addon.c). Only what the options ask for is hooked."""
    def call(addresses: Sequence[int], old: int, new: str) -> List[Edit]:
        return [Edit(a, jal(old), jal(symbols[new]), new) for a in addresses]

    edits = ROOM_EDITS + call((0x1F5C44,), 0x2FBAF0, "frame") + call((0x1C8278,), 0x1C8500, "pickup_update")
    # the picture gets black when the player dies, not light grey. All of it 0 would mean a picture to the game
    edits += [Edit(at, word, word & 0xFFFF0000 | 1, "black fade") for at, word in (
        (0x205740, 0x240500C8), (0x205748, 0x240600C8), (0x205754, 0x240700C8), (0x262830, 0x240600C8), (0x262838, 0x240700C8), (0x262844, 0x240500C8))]
    edits += call((0x1F62F0,), 0x258008, "draw_logos")         # in front of the lights
    # not while the screen is black for the closing cutscenes
    edits += call((0x1F4B24,), 0x1658F8, "loading_sign") + call((0x18B7DC,), 0x18B728, "postcard")
    # other people's rocket launchers
    edits += [Edit(0x152034, 0x8E420530, jal(symbols["npc_rocket"]), "npc rocket"),
              Edit(0x152038, 0x10400037, 0, "npc rocket"),
              Edit(0x15203C, 0x4600C306, 0x10000039, "npc rocket"),     # b 0x152124
              Edit(0x152040, 0xC4410030, 0x27A60080, "npc rocket"),     # addiu a2, sp, 0x80
              # a rocket that hits after its shooter is gone
              Edit(0x152758, 0x24030002, jump(symbols["rocket_shooter"]), "rocket without a shooter"),
              Edit(0x15275C, 0xDCA20040, 0, "rocket without a shooter"),
              # an animation that the set of a weapon does not have
              Edit(0x1B9F40, 0x8C83000C, jump(symbols["anim_lookup"]), "missing animation"),
              Edit(0x1B9F44, 0x24060044, 0, "missing animation")]
    # two questions about what stands between two points, for lines that leave the map
    for at, prologue, new in ((0x1754F8, (0x27BDFF50, 0x3C02003E), "sight_clear"), (0x177778, (0x27BDFF60, 0x7FB00000), "sight_hit")):
        edits += [Edit(at, prologue[0], jump(symbols[new]), new), Edit(at + 4, prologue[1], 0, new)]
    # colours for the items in our messages: letters between two ~ that are no code of the game
    edits += [Edit(0x3AC4E0 + 4 * (ord(letter) - 0x42), 0x16695C, symbols["kind_hook"], "kinds of items") for letter in "]^_`"]
    # a file on the memory card that was made with another seed, or another build of this one, is not loaded
    if addon.variables:
        edits += call((0x2F6DE0,), 0x300C10, "save_check")
    # the two riot cheats change the table of enemies for good. Now they switch something of ours on and off
    for at, (old, end, new) in RIOT_CODE.items():
        done = [jal(symbols[new]), 0, 0x10000000 | (end - at - 12) >> 2, 0]
        edits += [Edit(at + 4 * i, a, b, "riot cheats") for i, (a, b) in enumerate(zip(old, done))]
    if addon.swaps or addon.looks:
        edits += call((0x1902D8,), 0x1450D8, "disguise_hook")
        edits += [Edit(0x26CDF0, 0x27BDFFF0, 0x08000000 | symbols["body_hook"] >> 2, "a body for a film"),
                  Edit(0x26CDF4, 0xFFB00000, 0, "a body for a film"),
                  Edit(0x146084, 0xA0800000, 0xAC800000, "nothing known of a bone yet"),
                  Edit(0x140008, 0xE6630020, 0x08000000 | symbols["moved_hook"] >> 2, "a bone that is moved")]
        edits += [Edit(0x1D0890, 0x27BDFFE0, 0x08000000 | symbols["person_hook"] >> 2, "a body for the films on the street"),
                  Edit(0x1D0894, 0xFFB00000, 0, "a body for the films on the street")]
        edits += call((0x146170,), 0x337E78, "lips_hook") + call((0x1D08D0,), 0x26CDF0, "plain_body")
    if addon.hud:
        edits += call(HUD_COLOURS, _COLOUR, "hud_colour") + call(HEALTH_COLOURS, _COLOUR, "health_colour")
        edits += call(ARMOUR_COLOURS, _COLOUR, "armour_colour")
    if addon.menu:
        edits += [Edit(0x166A90, 0x27BDFFF0, jump(symbols["font_hook"]), "menu colours"), Edit(0x166A94, 0x3C060041, 0, "menu colours")]
        edits += call(MENU_BOXES, 0x3219C0, "menu_box")
    if addon.hud or RELOAD in (addon.markers, addon.glow, addon.trails, addon.explosions, addon.laser, addon.lamps):
        edits += call((DIGITS_COLOUR,), _COLOUR, "digits_hook")        # it also notices when the display comes back
    if addon.markers:
        edits += call((0x115E58, 0x1163D0), 0x119AA0, "blip_colour")
        edits += call((0x11874C, 0x1188B0, 0x1519BC, 0x24B218, 0x24B28C, 0x24B2FC, 0x24B3D0, 0x273400, 0x2F3180), 0x249FF0,
                      "marker_hook")
    if addon.trails:
        edits += call((0x1F5E20,), 0x292AE0, "trails")
    if addon.explosions:
        edits += call((0x163CBC, 0x163D18, 0x163D68, 0x163E3C, 0x163EA0, 0x163EF4), 0x259778, "explosion_corona")
        edits += call((0x163C68, 0x163DE8), 0x2B2638, "explosion_light")
    if addon.lamps:         # only the calls of the function for the lights that belong to a building or an object
        edits += call((0x25A1D4, 0x25A23C), 0x259778, "lamp_corona") + call((0x25A324, 0x25A37C, 0x25A41C, 0x25A4DC), 0x2B2638, "lamp_light")
        edits += call((0x25A558, 0x25A5BC), 0x2DB8F0, "lamp_ground")
    if addon.laser:
        edits += call((0x240000,), 0x2E0498, "laser_dot")
    if addon.guns or addon.options & FIRST_BUY:
        edits += call((0x1C861C,), 0x1CB7E8, "shop_goods")
    if addon.weapon_drops:
        edits += call((0x1CB288,), 0x1C7350, "weapon_drop") + call((0x1CB2E8,), 0x1C72C0, "weapon_drop_new")
    if addon.vehicles:
        edits += call((0x136EF4, 0x1608B8, 0x17E2C8, 0x214AD0, 0x220BE8), 0x2B9248, "paint")
    if addon.voices:
        edits += call((0x1A8654,), 0x1A88D8, "ped_voice")
    if addon.npc_weapons:
        edits += call((0x352D8C, 0x352DC4, 0x352E00, 0x352E28, 0x352F14), 0x1E1158, "police_weapon")
        edits += call((0x352DD0, 0x352E34, 0x352F24), 0x1E1470, "police_choose")
    return edits


def scripted_pad_edits(symbols: Mapping[str, int]) -> List[Edit]:
    """Test discs only: let a script press the buttons through the mailbox."""
    return [Edit(0x170384, jal(0x360760), jal(symbols["pad_read"]), "pad read")]


def attach_addon(program: bytes, code: bytes, addon: Addon) -> bytes:
    """Load the add-on and its tables through a program header of their own, behind the game's only one."""
    first = struct.unpack_from("<8I", program, HEADERS)
    count, = struct.unpack_from("<H", program, HEADER_COUNT)
    if first[:3] != (1, FILE_OFFSET, LOAD_ADDRESS) or first[2] + first[5] != HEAP or count != 1 \
            or any(program[HEADERS + 0x20:HEADERS + 0x40]):
        raise ProgramError("the program header is not what it should be")
    key = addon.seed.encode("ascii")
    if len(key) > 23:
        raise ProgramError("seed key too long")
    if not 0 < addon.seed_mark < 1 << 31:
        raise ProgramError("the seed mark has to be a positive number")
    if len(code) % 16:
        raise ProgramError("the add-on has a wrong size")
    if len(addon.voices) not in (0, 128):
        raise ProgramError("the list of voices has a wrong length")
    blob = bytearray(code)
    if ADDON_BASE + len(blob) > MAILBOX:
        raise ProgramError("the add-on does not fit")
    blob.extend(bytes(TABLES - ADDON_BASE - len(blob)))     # with an empty mailbox
    checks = TABLES
    for check in addon.checks:
        blob += CHECK.pack(*check)
    places = ADDON_BASE + len(blob)
    for place in addon.places:
        blob += PLACE.pack(*place)
    voices = ADDON_BASE + len(blob)
    swaps = voices + len(addon.voices)
    blob += bytes(addon.voices)
    if len(addon.looks) not in (0, LOOKS):
        raise ProgramError("the list of the player's looks has a wrong length")
    for pair in list(addon.swaps.items()) + list(addon.looks):
        if max(map(len, pair)) > 11:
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
    if ADDON_BASE + len(blob) > HEAP + RESERVED:
        raise ProgramError("the tables do not fit")
    CONFIG.pack_into(blob, 0, b"GTALCSA\0", 2, addon.seed_mark, key, addon.variables, checks, len(addon.checks), addon.options,
                     places, len(addon.places), voices if addon.voices else 0, addon.check_variables,
                     addon.hud, addon.markers, addon.glow, addon.vehicles, addon.rainbow_speed, addon.npc_weapons,
                     addon.menu, bool(addon.looks), swaps, len(addon.swaps),
                     *(sum(1 << p % 32 for p in set(addon.riots) if p // 32 == word) for word in range(2)),
                     addon.trails, addon.explosions, addon.lamps, addon.laser, addon.layout,
                     rides if addon.rides else 0, spots, len(addon.spots), guns, len(addon.guns))
    blob.extend(bytes(HEAP + RESERVED - ADDON_BASE - len(blob)))
    data = bytearray(program)
    data.extend(bytes(-len(data) % 128))
    struct.pack_into("<H", data, HEADER_COUNT, 2)
    struct.pack_into("<8I", data, HEADERS + 0x20, 1, len(data), ADDON_BASE, ADDON_BASE, len(blob), len(blob), 7, 16)
    return bytes(data + blob)
