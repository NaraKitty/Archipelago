"""Checked edits to the game's program file (SLUS_215.90, version 1.00).

Every edit names the word it expects to find. If the word is different the disc is
not the one this was written for, and nothing is patched.
"""
import struct
from random import Random
from typing import Dict, List, Mapping, NamedTuple, Sequence, Tuple

PROGRAM = "SLUS_215.90"
LOAD_ADDRESS = 0x100000
FILE_OFFSET = 0x1000
FILE_END = 0x4CD0A8     # everything behind it is cleared by the game when it starts
HEADERS = 0x34          # the program headers: the game has one, and room for more behind it
HEADER_COUNT = 0x2C

HEAP = 0x74DF54         # where the game's own data ends and its memory manager used to begin
RESERVED = 0xF000       # what the add-on takes from it
ADDON_BASE = 0x74E000
MAILBOX = 0x758C00, 0x758E80   # in the middle of the add-on: its variables stand behind it, and then come the tables
CONFIG = struct.Struct("<8sII24s8I8B2I8I4BI5I")   # struct seed_config in runtime/mailbox.h
CHECK = struct.Struct("<2H")              # struct check
PLACE = struct.Struct("<2fI")             # struct place
SWAP = struct.Struct("<12s12s")           # struct swap
LOOK = struct.Struct("<12s")              # struct look
VOICES = 160
LOOKS = 120                               # one look of the player for each marker, by its number

AUTOSAVE, FIRST_BUY = 4, 8                              # OPTION_...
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
    Edit(0x1DD868, 0x3C040000 | _OLD + 0x8000 >> 16, 0x3C040000 | _NEW + 0x8000 >> 16, "start of the heap"),
    Edit(0x1DD870, 0x24840000 | _OLD & 0xFFFF, 0x24840000 | _NEW & 0xFFFF, "start of the heap"),
    Edit(0x2BB6C4, 0x3C040000 | _OLD + 0x8000 >> 16, 0x3C040000 | _NEW + 0x8000 >> 16, "start of the memory manager"),
    Edit(0x2BB6CC, 0x24840000 | _OLD & 0xFFFF, 0x24840000 | _NEW & 0xFFFF, "start of the memory manager"),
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
    voices: Sequence[int] = ()                      # VOICES ped models, or nothing
    options: int = 0
    hud: int = NORMAL
    markers: int = NORMAL
    glow: int = NORMAL
    vehicles: int = NORMAL
    rainbow_speed: int = 12
    npc_weapons: int = 0
    swaps: Mapping[str, str] = {}                   # actors of the films: name and whose file is loaded
    looks_by_clothes: bool = False                  # those stand for the clothes in the wardrobe, not for the markers
    looks: Sequence[str] = ()                       # LOOKS times the player's double in films, or nothing
    riots: Sequence[int] = ()                       # places of the weather list (0 to 255) that are riots
    layout: int = 0                                 # which variables this build saves, never 0 on a real disc
    rides: Sequence[Sequence[int]] = ()             # side missions with other vehicles: the lists of patching/rides.py
    spots: Sequence[Tuple] = ()                     # and its parking spaces: x, y, z, reach, model, sign, list, drive in
    guns: Sequence[Tuple[int, int, str]] = ()       # what the gun shops hand over by chance: number, ammunition, text; () = what they sell
    trails: int = NORMAL                            # RELOAD or RAINBOW; the static colours stand in the game's data
    explosions: int = NORMAL
    weapon_drops: bool = False                      # people drop other weapons than they had
    lamps: int = NORMAL                             # the street lamps
    laser: int = NORMAL                             # the dot of the laser scope
    menu: int = NORMAL                              # the pause menu


# The calls of the colour constructor in the drawing of the display that get colours: the stars, and the bars beside a timer.
# Those of the weapons' pictures and of the crosshairs are not among them. The texts get theirs in font_colour.
HUD_COLOURS = (0x31F08C, 0x31F0C4, 0x321260, 0x321358)
HEALTH_COLOURS = (0x31DD78, 0x31DEB8, 0x31DFF4)
ARMOUR_COLOURS = (0x31E728, 0x31E868, 0x31E9A4)
DIGITS_COLOUR = 0x31EF74        # the clock and the money
_COLOUR = 0x3287D8              # the constructor
NAME_COLOURS = (0x320690, 0x320970, 0x3226EC)   # the names of districts and vehicles, with a second constructor
_COLOUR_2 = 0x470E40

# The two riot cheats: what stands where our calls go, and where the function goes on
RIOT_CODE = {0x282348: ((0x3C070049, 0x24050004, 0x34C6FFFF, 0x91027A70), 0x282394, "cheat_riot"),
             0x282444: ((0x3C070049, 0x24060004, 0x00000000, 0x8CE2A038), 0x282478, "cheat_hate")}

# The places of the cheat codes, eight letters each. A code is written backwards and disguised in the same way everywhere, so
# the codes can trade places.
CHEAT_PLACES = [0x481A70 + 16 * i for i in range(36)]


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

    edits = ROOM_EDITS + call((0x21E9D0,), 0x3BA8D8, "frame") + call((0x1DEAE8,), 0x1DED90, "pickup_update")
    # the picture gets black when the player dies, not light grey. All of it 0 would mean a picture to the game
    edits += [Edit(at, word, word & 0xFFFF0000 | 1, "black fade") for at, word in (
        (0x24C54C, 0x240500C8), (0x24C554, 0x240600C8), (0x24C560, 0x240700C8), (0x22DE5C, 0x240600C8), (0x22DE64, 0x240700C8), (0x22DE70, 0x240500C8))]
    edits += call((0x21F268,), 0x27C418, "draw_logos")         # in front of the lights
    # not in the black moments of the ending
    edits += call((0x21D958,), 0x3F3D10, "loading_sign") + call((0x3C6E00,), 0x21E590, "postcard")
    # other people's rocket launchers
    edits += [Edit(0x17FE50, 0x3C013F80, 0x0200202D, "npc rocket"),                 # move a0, s0
              Edit(0x17FE54, 0x4481A800, jal(symbols["npc_rocket"]), "npc rocket"),
              Edit(0x17FE58, jal(0x218990), 0x0040282D, "npc rocket"),              # move a1, v0
              Edit(0x17FE5C, 0x0240202D, 0x10000168, "npc rocket"),                 # b 0x180400
              Edit(0x17FE60, 0xC4410030, 0, "npc rocket"),
              # an animation that the set of a weapon does not have
              Edit(0x1CF9D0, 0x27BDFFE0, jump(symbols["anim_lookup"]), "missing animation"),
              Edit(0x1CF9D4, 0xFFB20010, 0, "missing animation")]
    # two questions about what stands between two points, for lines that leave the map
    for at, prologue, new in ((0x1918E8, (0x27BDFF50, 0x3C0C004D), "sight_clear"), (0x1944B8, (0x27BDFF60, 0x7FB00000), "sight_hit")):
        edits += [Edit(at, prologue[0], jump(symbols[new]), new), Edit(at + 4, prologue[1], 0, new)]
    # colours for the items in our messages: letters between two ~ that are no code of the game
    edits += [Edit(0x4AE9B0 + 4 * (ord(letter) - 0x59), 0x2620F8, 0x261F88, "kinds of items") for letter in "]^_`"]
    edits += call((0x261F94,), 0x262398, "kind_colour")
    # a file on the memory card that was made with another seed, or another build of this one, is not loaded
    if addon.variables:
        edits += call((0x3ADC08,), 0x25A348, "save_check")
    # the two riot cheats change the table of enemies for good. Now they switch something of ours on and off
    for at, (old, end, new) in RIOT_CODE.items():
        done = [jal(symbols[new]), 0, 0x10000000 | (end - at - 12) >> 2, 0]
        edits += [Edit(at + 4 * i, a, b, "riot cheats") for i, (a, b) in enumerate(zip(old, done))]
    if addon.swaps or addon.looks:
        edits += call((0x3C8540,), 0x1754C0, "disguise_hook")
        edits += [Edit(0x1072E0, 0x27BDFFF0, 0x08000000 | symbols["body_hook"] >> 2, "a body for a film"),
                  Edit(0x1072E4, 0xFFB00000, 0, "a body for a film"),
                  Edit(0x1783C4, 0xA0800000, 0xAC800000, "nothing known of a bone yet"),
                  Edit(0x155290, 0x6BA20017, 0x08000000 | symbols["moved_hook"] >> 2, "a bone that is moved"),
                  Edit(0x155294, 0x6FA20010, 0, "a bone that is moved"),
                  Edit(0x328DA0, 0x27BDFFC0, 0x08000000 | symbols["person_hook"] >> 2, "a body for the films on the street"),
                  Edit(0x328DA4, 0xFFB40020, 0, "a body for the films on the street")]
        edits += call((0x1784AC,), 0x401AD8, "lips_hook") + call((0x328E34,), 0x1072E0, "plain_body")
    if addon.hud:
        edits += call(HUD_COLOURS, _COLOUR, "hud_colour") + call(HEALTH_COLOURS, _COLOUR, "health_colour")
        edits += call(ARMOUR_COLOURS, _COLOUR, "armour_colour") + call(NAME_COLOURS, _COLOUR_2, "hud_colour")
    if addon.hud or addon.menu:
        edits += [Edit(0x3F4020, 0x3C020071, jump(symbols["font_hook"]), "text colours"), Edit(0x3F4024, 0x24471F30, 0, "text colours")]
    if addon.hud:
        edits += call((0x31CB54, 0x31D514), 0x3F3C30, "large_text")
    if addon.menu:
        edits += call((0x25CE00, 0x26DF28, 0x26E354, 0x26E548, 0x272F40), 0x3F3C30, "menu_text")
        edits += [Edit(0x3E0B10, 0x27BDFFF0, jump(symbols["rectangle_hook"]), "menu colours"), Edit(0x3E0B14, 0x00C0482D, 0, "menu colours")]
    if addon.hud or RELOAD in (addon.markers, addon.glow, addon.trails, addon.explosions, addon.laser, addon.lamps):
        edits += call((DIGITS_COLOUR,), _COLOUR, "digits_hook")        # it also notices when the display comes back
    if addon.markers:
        edits += call((0x111338, 0x11190C, 0x11204C, 0x112324, 0x1143C0, 0x119D18), 0x116928, "blip_colour")
        edits += call((0x1142C0, 0x1145A8, 0x16EBC8, 0x16EC1C, 0x16ECF0, 0x17C608, 0x17C69C, 0x256414, 0x256464, 0x405DBC, 0x405EF0,
                       0x406478), 0x16C4B0, "marker_hook")
    if addon.trails:
        edits += call((0x21EC1C,), 0x37BF10, "trails")
    if addon.explosions:
        edits += call((0x2E28F4, 0x2E2954, 0x2E2A74, 0x2E2ADC, 0x2E2B34), 0x27DD80, "explosion_corona")
        edits += call((0x2E289C, 0x2E2A1C), 0x40E1D0, "explosion_light")
    if addon.lamps:         # two copies of the function for the lights of the city
        edits += call((0x27E8C4, 0x27E930, 0x32EBE4, 0x32EC50), 0x27DD80, "lamp_corona")
        edits += call((0x27EA18, 0x27EA70, 0x27EB10, 0x27EBD0, 0x32ED38, 0x32ED90, 0x32EE30, 0x32EEF0), 0x40E1D0, "lamp_light")
        edits += call((0x27EC4C, 0x27ECB0, 0x32F008, 0x32F06C), 0x3899B0, "lamp_ground")
    if addon.laser:
        edits += call((0x323C18,), 0x3A03A8, "laser_dot")
    if addon.weapon_drops:
        edits += call((0x1E1A48,), 0x1DDED0, "weapon_drop") + call((0x1E1AA4,), 0x1DDE40, "weapon_drop_new")
    if addon.vehicles:
        edits += call((0x132160, 0x14C368, 0x19ED0C, 0x2E99D0, 0x343F84, 0x3F80AC, 0x4324D4), 0x395190, "paint")
    if addon.voices:
        edits += call((0x1C221C,), 0x1C2448, "ped_voice")
    if addon.npc_weapons:
        edits += call((0x324D9C, 0x324DD4, 0x324E10, 0x324E38, 0x324E94), 0x1FFE68, "police_weapon")
        edits += call((0x324DE0, 0x324E44, 0x324EA4), 0x200238, "police_choose")
    return edits


def scripted_pad_edits(symbols: Mapping[str, int]) -> List[Edit]:
    """Test discs only: let a script press the buttons through the mailbox."""
    return [Edit(0x2848A8, jal(0x449488), jal(symbols["pad_read"]), "pad read")]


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
    if len(addon.voices) not in (0, VOICES):
        raise ProgramError("the list of voices has a wrong length")
    if ADDON_BASE + len(code) < MAILBOX[1] or any(code[MAILBOX[0] - ADDON_BASE:MAILBOX[1] - ADDON_BASE]):
        raise ProgramError("the add-on has no room for the mailbox")
    blob = bytearray(code)
    checks = ADDON_BASE + len(blob)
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
    for names, form in [(pair, SWAP) for pair in addon.swaps.items()] + [((name,), LOOK) for name in addon.looks]:
        if max(map(len, names)) > 11:
            raise ProgramError(f"name too long: {names}")
        blob += form.pack(*(name.encode("latin-1") for name in names))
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
    CONFIG.pack_into(blob, 0, b"GTAVCSA\0", 2, addon.seed_mark, key, addon.variables, checks, len(addon.checks), addon.options,
                     places, len(addon.places), voices if addon.voices else 0, addon.check_variables,
                     addon.hud, addon.markers, addon.glow, addon.vehicles, addon.rainbow_speed, addon.npc_weapons,
                     addon.menu, bool(addon.looks) and 1 + addon.looks_by_clothes, swaps, len(addon.swaps),
                     *(sum(1 << p % 32 for p in set(addon.riots) if p // 32 == word) for word in range(8)),
                     addon.trails, addon.explosions, addon.lamps, addon.laser, addon.layout,
                     rides if addon.rides else 0, spots, len(addon.spots), guns, len(addon.guns))
    blob.extend(bytes(HEAP + RESERVED - ADDON_BASE - len(blob)))
    data = bytearray(program)
    data.extend(bytes(-len(data) % 128))
    struct.pack_into("<H", data, HEADER_COUNT, 2)
    struct.pack_into("<8I", data, HEADERS + 0x20, 1, len(data), ADDON_BASE, ADDON_BASE, len(blob), len(blob), 7, 16)
    return bytes(data + blob)
