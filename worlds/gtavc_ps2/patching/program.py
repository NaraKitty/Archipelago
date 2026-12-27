"""Checked edits to the game's program file (SLUS_205.52, version 1.40).

Every edit names the word it expects to find. If the word is different the disc is
not the one this was written for, and nothing is patched.
"""
import struct
from random import Random
from typing import Dict, List, Mapping, NamedTuple, Sequence, Tuple

PROGRAM = "SLUS_205.52"
LOAD_ADDRESS = 0x100000
FILE_OFFSET = 0x80
FILE_END = 0x4B0100     # everything behind it is cleared by the game when it starts
EMPTY_ENTRY = 0x54      # a program header the game ships without contents

HEAP = 0x6CE880         # where the game's memory manager used to begin
RESERVED = 0xD000       # what the add-on takes from it
ADDON_BASE = 0x6CE8C0   # the game's start code clears the first bytes behind its own data, so not right at HEAP
MAILBOX = 0x6DB600      # the add-on and its tables have to end before this
CONFIG = struct.Struct("<8sII24s8I8B2I2I4BI6I")   # struct seed_config in runtime/mailbox.h
CHECK = struct.Struct("<2H")              # struct check
PLACE = struct.Struct("<2fI")             # struct place
SWAP = struct.Struct("<8s8s")             # struct swap and struct look

NO_PACKAGE_MONEY, AUTOSAVE, FIRST_BUY, NO_PRIZE, COLLECT = 1, 4, 8, 16, 256     # OPTION_...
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


# The game's memory manager starts 52 KB later, so that the add-on has a place of its own.
_NEW = HEAP + RESERVED
_HIGH, _LOW = 0x3C040000 | _NEW + 0x8000 >> 16, 0x24840000 | _NEW & 0xFFFF
ROOM_EDITS = [
    Edit(0x10006C, 0x3C04006D, _HIGH, "start of the heap"),
    Edit(0x100074, 0x2484E880, _LOW, "start of the heap"),
    Edit(0x1002F4, 0x3C04006D, _HIGH, "size of the heap"),
    Edit(0x100300, 0x2484E880, _LOW, "size of the heap"),
    Edit(0x42DE74, HEAP, _NEW, "first free byte"),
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
    trails: int = NORMAL                            # RELOAD or RAINBOW; the static colours stand in TIMECYC.DAT
    explosions: int = NORMAL
    weapon_drops: bool = False                      # people drop other weapons than they had
    rc_car: int = 0                                 # 1 = the RC missions use ordinary vehicles, which leave wrecks
    rides: Sequence[Sequence[int]] = ()             # side jobs with other vehicles: the lists of patching/rides.py
    spots: Sequence[Tuple] = ()                     # and its parking spaces: x, y, z, reach, model, sign, list, drive in
    guns: Sequence[Tuple[int, int, str]] = ()       # what the gun shops hand over by chance: number, ammunition, text; () = what they sell
    laser: int = NORMAL                             # the dot of the laser scope
    lamps: int = NORMAL                             # the street lamps


# the calls of the colour constructor in CHud::Draw and CHud::DrawAfterFade, without the white ones: those belong to the
# pictures of the weapons and to the crosshairs
HUD_COLOURS = (
    0x2D0504, 0x2D0524, 0x2D05DC, 0x2D05FC, 0x2D08C0, 0x2D08E0, 0x2D0C38, 0x2D0C6C, 0x2D0C98, 0x2D195C, 0x2D1984, 0x2D1E38,
    0x2D1E60, 0x2D1F84, 0x2D20DC, 0x2D216C, 0x2D2294, 0x2D2318, 0x2D2470, 0x2D24D4, 0x2D252C, 0x2D2728, 0x2D2758, 0x2D277C,
    0x2D2C58, 0x2D2C88, 0x2D309C, 0x2D30C4, 0x2D3188, 0x2D31CC, 0x2D335C, 0x2D339C, 0x2D340C, 0x2D342C, 0x2D35A0, 0x2D35C0,
    0x2D36D0, 0x2D3724, 0x2D3770, 0x2D3838, 0x2D3858, 0x2D38F0, 0x2D3998, 0x2D39B0, 0x2D39C8, 0x2D39E0, 0x2D3E38, 0x2D3E78,
    0x2D3F4C, 0x2D4444, 0x2D44B0, 0x2D44D0, 0x2D4644, 0x2D4834, 0x2D4860, 0x2D4A1C, 0x2D4A48,
    # the name of the radio station, the messages of rampages and of garages (hidden packages among them)
    0x300930, 0x300974, 0x30099C, 0x3094B0, 0x3095A0, 0x3096B8, 0x3096FC, 0x309778, 0x3097BC, 0x3098F4, 0x32175C, 0x321784)


# The two riot cheats: what stands where our calls go
RIOT_CODE = {0x277D24: (0x24060004, 0x24050010, 0x3C03000F, 0x3C04004E), 0x277E24: (0x24060004, 0x24070010, 0x3C05004E, 0x24A53520)}

# The places of the cheat codes, 16 bytes each, and three of 8 bytes. A code is written backwards and disguised in the same
# way everywhere, so the codes can trade places.
CHEAT_PLACES = (
    [first + 16 * i for first, count in (
        (0x4974C0, 6), (0x433E18, 6), (0x434030, 7), (0x43C0B8, 3), (0x43F908, 7), (0x43B708, 10), (0x43B078, 5), (0x43FD68, 3),
        (0x4385E0, 5)) for i in range(count)],
    [0x4AE820, 0x4AE828, 0x4AE830])


def cheat_edits(program: bytes, rng: Random) -> List[Edit]:
    """Every cheat listens to the code of another one."""
    edits = []
    for places, size in zip(CHEAT_PLACES, (16, 8)):
        codes = [program[offset(p):offset(p) + size] for p in places]
        for code in codes:
            if not 6 <= len(code.rstrip(b"\0")) < size or not all(0x20 < c < 0x7F for c in code.rstrip(b"\0")):
                raise ProgramError("the cheat codes are not where they should be")
        for place, old, new in zip(places, codes, rng.sample(codes, len(codes))):
            words = zip(struct.unpack(f"<{size // 4}I", old), struct.unpack(f"<{size // 4}I", new))
            edits += [Edit(place + 4 * i, a, b, "cheats") for i, (a, b) in enumerate(words) if a != b]
    return edits


# Who draws what on the picture: the game's function, ours in front of it, and the calls (HUD, messages, map)
WIDE_CALLS = (
    (0x2CE6A0, "wide_text", (
        0x2D19B4, 0x2D1E90, 0x2D210C, 0x2D2190, 0x2D22B8, 0x2D233C, 0x2D2490, 0x2D24F4, 0x2D254C, 0x2D27A8, 0x2D2824, 0x2D3200,
        0x2D33C4, 0x2D3454, 0x2D3634, 0x2D38D4, 0x2D3CEC, 0x2D3F0C, 0x2D3FA4, 0x2D451C, 0x2D4884, 0x2D4A6C,     # CHud::Draw
        0x2D039C, 0x2D054C, 0x2D0624, 0x2D0908, 0x2D0CBC,                                                       # DrawAfterFade
        0x3094E0, 0x3095D0, 0x3096E4, 0x309728, 0x3097A4, 0x3097E8, 0x30995C,                                   # rampages
        0x3217EC, 0x321858, 0x321888, 0x300950, 0x3009BC,                                           # garages, radio station
        0x2CECA8)),                                                                                 # names of places and cars
    (0x2CE6A0, "wide_label", (0x313A90, 0x32D868)),                                                 # what a pickup costs, money that rises
    (0x2D5A20, "wide_box", (
        0x2D370C, 0x2D3758, 0x2D37CC, 0x2D3D6C, 0x2D041C, 0x271A50, 0x271A80, 0x271AB4, 0x271AE4, 0x271B10, 0x271B44,
        0x292624, 0x292660)),
    (0x2D7030, "wide_part", (0x2D1150, 0x2D11D0, 0x2D1290, 0x2D132C, 0x2D1544, 0x2D15C0, 0x2D1638, 0x2D16A8, 0x2D1D2C)),
    (0x2D6FB0, "wide_fade", (0x2D3A28, 0x2D3AD0)),
    (0x2D70A0, "wide_picture", (0x2D3DB0, 0x2D0460, 0x291CA8)),
    (0x2D5F20, "wide_mask", (0x290C44,)),
    (0x2D5F90, "wide_map", (0x2910C0, 0x291100)),
    (0x2D6F40, "wide_arrow", (0x291E98,)),
    (0x131610, "wide_camera", (0x271F10, 0x271FB4, 0x272154)),
    (0x13BF70, "wide_icon", (0x2D1C70,)),                                                           # every weapon but the fist
    (0x13BF70, "wide_scope", (0x2D1400,)),
    (0x13BF70, "wide_dot", (0x2D17E4,)),                                                            # goes on to laser_dot
)


# the calls of the colour constructor in the menu: its texts, then what is selected, bars and arrows
MENU_COLOURS = (
    0x2604FC, 0x263D90, 0x263E88, 0x2675F4, 0x2677C4, 0x267CE8, 0x268344, 0x2684AC, 0x26855C, 0x26895C, 0x26B334, 0x26B38C,
    0x269B84, 0x26A0D0, 0x26A250, 0x26B820, 0x26BDA4, 0x26BF30, 0x2610D8, 0x261138,
    0x26B07C, 0x26B178, 0x26C100, 0x26C164, 0x26C1C4, 0x26C228)


def addon_edits(symbols: Mapping[str, int], addon: Addon) -> List[Edit]:
    """Hooks that hand control to the add-on (see runtime/addon.c). Only what the options ask for is hooked."""
    def call(addresses: Sequence[int], old: int, new: str) -> List[Edit]:
        return [Edit(a, jal(old), jal(symbols[new]), new) for a in addresses]

    edits = ROOM_EDITS + call((0x271DDC,), 0x26F760, "frame") + call((0x317EC4, 0x317F74), 0x315970, "pickup_update")
    # the picture gets black when the player dies, not light grey. All of it 0 would mean a picture to the game
    edits += [Edit(at, word, word & 0xFFFF0000 | 1, "black fade") for at, word in (
        (0x2CB05C, 0x240500C8), (0x2CB484, 0x240500C8), (0x36C084, 0x240500C8))]
    edits += call((0x271C00,), 0x2BDB30, "draw_logos")         # in front of the lights
    edits += call((0x2721C8,), 0x2D0190, "after_fade")         # "Loading..." on the black picture
    edits += call((0x4144CC,), 0x260630, "loading_box")        # and no grey box over it
    edits += call((0x344FF8, 0x345030), 0x275EB0, "skip_pad")  # a cutscene is skipped once
    # music of a film that never began
    edits += [Edit(0x239EC0, 0x27BDFFE0, jump(symbols["stop_music"]), "film music"), Edit(0x239EC4, 0x3C07005B, 0, "film music")]
    # other people's rocket launchers
    edits += [Edit(0x149990, 0x8E4203B8, jal(symbols["npc_rocket"]), "npc rocket"),
              Edit(0x149994, 0x1040002E, 0, "npc rocket"),
              Edit(0x149998, 0x27A400A0, 0x1000002F, "npc rocket"),     # b 0x149a58
              Edit(0x14999C, 0xC44D0038, 0, "npc rocket"),
              # a rocket that hits after its shooter is gone: the original asks nobody whether they are a car
              Edit(0x148F80, 0, 0x8E250004, "rocket without a shooter"),            # lw a1, 4(s1)
              Edit(0x148F84, 0x8E250004, 0x10A0000D, "rocket without a shooter")]   # beqz a1, 0x148fbc
    # two questions about what stands between two points, for lines that leave the map
    for at, prologue, new in ((0x2A4710, 0x27BDFF60, "sight_clear"), (0x2A7410, 0x27BDFF50, "sight_hit")):
        edits += [Edit(at, prologue, 0x08000000 | symbols[new] >> 2, new), Edit(at + 4, 0xFFBF0090, 0, new)]
    # colours for the items in our messages: letters between two ~ that are no code of the game
    edits += [Edit(0x2CDAB0, 0x100000A4, jump(symbols["kind_hook"]), "kinds of items")]
    # a file on the memory card that was made with another seed, or another build of this one, is not loaded
    if addon.variables:
        edits += call((0x406D18,), 0x107D50, "save_check")
    # the two riot cheats change the table of enemies for good. Now they switch something of ours on and off
    for at, end, new in ((0x277D24, 0x277DCC, "cheat_riot"), (0x277E24, 0x277F00, "cheat_hate")):
        done = [jal(symbols[new]), 0, 0x10000000 | (end - at - 12) >> 2, 0]
        edits += [Edit(at + 4 * i, a, b, "riot cheats") for i, (a, b) in enumerate(zip(RIOT_CODE[at], done))]
    if addon.options & AUTOSAVE:
        edits += call((0x406F48,), 0x2CAB30, "save_time")
    if addon.swaps or addon.looks:
        edits += call((0x2E00E4,), 0x2AA8B0, "disguise_hook")
        edits += call((0x2E0198,), 0x346CB0, "find_person")
    if addon.rides:       # the jingle of the ice cream van
        edits += [Edit(0x1855A0, 0x84830054, 0x08000000 | symbols["siren_hook"] >> 2, "jingle"), Edit(0x1855A4, 0x240200EC, 0, "jingle")]
    if addon.widescreen:
        for old, new, places in WIDE_CALLS:
            edits += call(places, old, new)
        edits += [Edit(0x13D034, 0x46010002, jal(symbols["wide_sprite"]), "size of lights"),
                  Edit(0x13D038, 0xE6400000, 0, "size of lights"),
                  Edit(0x241A90, 0xE7B40070, jal(symbols["wide_planes"]), "sides of the view"),
                  Edit(0x241AA4, 0x4600A047, 0x46002847, "sides of the view")]      # neg.s f1, f5
    if addon.menu:
        edits += call(MENU_COLOURS, 0x2CD430, "menu_made")
    if addon.menu:       # the bar of the loading screens
        edits += call((0x272844, 0x27289C, 0x2728F0), 0x2CD430, "bar_colour")
    if addon.hud or RELOAD in (addon.markers, addon.glow, addon.trails, addon.explosions, addon.laser, addon.lamps):    # it also notices when the display comes back
        edits += call(HUD_COLOURS, 0x2CD430, "hud_colour")
    if addon.markers:
        edits += call((0x294A98, 0x295100), 0x291EE0, "blip_colour")
        edits += call((0x293394, 0x293488, 0x293558, 0x32C430, 0x32C474, 0x32C4B4), 0x32C500, "marker_hook")
    if addon.trails:
        edits += call((0x2720FC,), 0x241320, "trails")
    if addon.lamps:
        edits += call((0x2BB8F8, 0x2BB968), 0x2BC700, "lamp_corona") + call((0x2BBAD4, 0x2BBB10, 0x2BBC30, 0x2BBD6C), 0x2CCFF0, "lamp_light")
        edits += call((0x2BBFAC, 0x2BC014), 0x138290, "lamp_ground")
    if addon.explosions:
        edits += call((0x146B6C, 0x146BCC, 0x146C20, 0x146CC8, 0x146D24, 0x146D78), 0x2BC700, "explosion_corona")
        edits += call((0x146B18, 0x146C74), 0x2CCFF0, "explosion_light")
    if addon.laser and not addon.widescreen:
        edits += call((0x2D17E4,), 0x13BF70, "laser_dot")
    if addon.guns or addon.options & FIRST_BUY:
        edits += call((0x316AC4,), 0x3125C0, "shop_goods")
    if addon.weapon_drops:
        edits += call((0x313078,), 0x3179F0, "weapon_drop")
    if addon.vehicles:
        edits += call((0x15DA74, 0x17A8AC, 0x38BF98), 0x2ACB90, "paint")
    if addon.voices:
        edits += call((0x2287F4,), 0x2271F0, "ped_voice")
    if addon.npc_weapons:
        edits += call((0x19B964, 0x19B9B4, 0x19BA0C, 0x19BA64), 0x1B33D0, "police_weapon")
        edits += call((0x19B9C0, 0x19BA18, 0x19BA70), 0x1B2E60, "police_choose")
    return edits


def scripted_pad_edits(symbols: Mapping[str, int]) -> List[Edit]:
    """Test discs only: let a script press the buttons through the mailbox."""
    return [Edit(0x2767E0, jal(0x1221B8), jal(symbols["pad_read"]), "pad read")]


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
    CONFIG.pack_into(blob, 0, b"GTAVCAP\0", 2, addon.seed_mark, key, addon.variables, checks, len(addon.checks), addon.options,
                     places, len(addon.places), voices if addon.voices else 0, addon.check_variables,
                     addon.hud, addon.markers, addon.glow, addon.vehicles, addon.rainbow_speed, addon.npc_weapons,
                     addon.menu, bool(addon.looks), swaps, len(addon.swaps),
                     *(sum(1 << p % 32 for p in set(addon.riots) if p // 32 == word) for word in range(2)),
                     addon.trails, addon.explosions, addon.rc_car, addon.laser, addon.layout, rides if addon.rides else 0, spots, len(addon.spots), guns, len(addon.guns), addon.lamps)
    blob.extend(bytes(HEAP + RESERVED - ADDON_BASE - len(blob)))  # an empty mailbox
    data = bytearray(program)
    data.extend(bytes(-len(data) % 128))
    struct.pack_into("<8I", data, EMPTY_ENTRY, 1, len(data), ADDON_BASE, ADDON_BASE, len(blob), len(blob), 7, 16)
    return bytes(data + blob)
