"""Checked edits to the game's program file (SLUS_209.46, version 1.03).

Every edit names the word it expects to find. If the word is different the disc is
not the one this was written for, and nothing is patched.
"""
import struct
from random import Random
from typing import Dict, List, Mapping, NamedTuple, Sequence, Tuple

PROGRAM = "SLUS_209.46"
LOAD_ADDRESS = 0x100000
FILE_OFFSET = 0x180
FILE_END = 0x66B180     # everything behind it is cleared by the game when it starts
EMPTY_ENTRY = 0x154     # a program header the game ships without contents

HEAP = 0x8A5100         # where the game's memory manager used to begin
RESERVED = 0xD000       # what the add-on takes from it
ADDON_BASE = 0x8A5140   # the game's start code clears the first bytes behind its own data, so not right at HEAP
MAILBOX = 0x8B1E00      # the add-on and its tables have to end before this
CONFIG = struct.Struct("<8sII24s8I8B2I2I4BI5I")   # struct seed_config in runtime/mailbox.h
CHECK = struct.Struct("<2H")              # struct check
PLACE = struct.Struct("<3hH")             # struct place
SWAP = struct.Struct("<8s8s")             # struct swap and struct look

AUTOSAVE, FIRST_BUY, NO_PRIZE, COLLECT = 4, 8, 16, 256     # OPTION_...
NORMAL, STATIC, RELOAD, RAINBOW = range(4)   # COLOUR_...
MONEY_SNAPSHOT, MONEY_OYSTER, MONEY_HORSESHOE = 0x2E0518, 0x2E0648, 0x2E0764   # where the game adds the 100 dollars
PRIZES = (0x2E0598, 0x2E0690, 0x2E07AC)     # and 100000 for all snapshots, oysters or horseshoes
# What the player comes across is no collectible any more: nothing is counted, no text and no prize. By their numbers in
# catalogue.COLLECTIBLES. The received ones are counted by the add-on.
NOT_COUNTED: Tuple[Tuple[Tuple[int, int, int], ...], ...] = (
    ((0x4C1B80, 0x8F85144C, 0x3C03006B),    # the number of tags is script variable 801, not the number of sprayed walls:
     (0x4C1B84, 0xAF801450, 0x8C632C74),    # lui v1, 0x6b; lw v1, 0x2c74(v1); jr ra; sw v1, 0x1450(gp)
     (0x4C1B88, 0x00A0182D, 0x03E00008),
     (0x4C1B8C, 0x10600012, 0xAF831450),
     (0x4C16E8, 0x12000017, 0x10000017)),   # no text
    ((0x2E0528, 0x3C023F80, 0x3C020000),    # counts 0 instead of 1
     (0x2E0550, 0x45000015, 0x10000021)),   # past the texts and the prize
    ((0x2E071C, 0x3C023F80, 0x3C020000),
     (0x2E0734, 0x3C02447A, 0x3C020000),    # luck
     (0x2E0784, 0x4500000E, 0x1000001A)),
    ((0x2E062C, 0x3C023F80, 0x3C020000),
     (0x2E0668, 0x4500000D, 0x10000019)))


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
    Edit(0x1001D0, 0x3C04008A, _HIGH, "start of the heap"),
    Edit(0x1001D8, 0x24845100, _LOW, "start of the heap"),
    Edit(0x100254, 0x3C04008A, _HIGH, "size of the heap"),
    Edit(0x100260, 0x24845100, _LOW, "size of the heap"),
    Edit(0x62941C, HEAP, _NEW, "first free byte"),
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
    places: Sequence[Tuple[int, int, int, int]] = ()     # x, y, z in steps of 1/8 and the number of the check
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
    lamps: int = NORMAL
    weapon_drops: bool = False                      # people drop other weapons than they had
    rc_car: int = 0                                 # 1 = the RC missions use ordinary vehicles, which leave wrecks
    laser: int = NORMAL                             # the dot of the laser scope
    unpaid: Sequence[int] = ()                      # collectibles whose money is in the item pool: MONEY_...


# The cheats: a table with the sums of the codes, in the order of the cheats
CHEAT_SUMS, CHEAT_COUNT = 0x64A640, 92


def cheat_edits(program: bytes, rng: Random) -> List[Edit]:
    """Every cheat listens to the code of another one."""
    sums = struct.unpack_from(f"<{CHEAT_COUNT}I", program, offset(CHEAT_SUMS))
    codes = [i for i, s in enumerate(sums) if s]
    if len(codes) < 80 or len({sums[i] for i in codes}) != len(codes):
        raise ProgramError("the cheat codes are not where they should be")
    return [Edit(CHEAT_SUMS + 4 * i, sums[i], sums[other], "cheats")
            for i, other in zip(codes, rng.sample(codes, len(codes))) if i != other]


# Who draws what on the picture: the game's function, ours in front of it, and the calls (display, messages, map)
WIDE_CALLS = (
    (0x2A6E20, "wide_text", (
        0x2A6DF8, 0x2AA290, 0x2AA4E8, 0x2AA6F4, 0x2AA79C, 0x2AB400, 0x2AB9C4, 0x2ABD1C, 0x2ABE3C, 0x2ABF3C, 0x2AC0B0, 0x2AC198,
        0x2AC280, 0x2AC368, 0x2AC4C4, 0x2AC74C, 0x2AD934, 0x2ADBA8, 0x2ADBD8, 0x2ADD58, 0x2ADE20, 0x2AE56C, 0x2AE730, 0x2AEB14,
        0x2AED44, 0x2AEEC4, 0x2AEF78, 0x2AEFC0, 0x2AEFF4, 0x2AF410, 0x2AF820, 0x2AF8D0, 0x2AFBEC,             # the display
        0x2D16A0, 0x2D16F0, 0x2E8188, 0x2E81F0, 0x2E8224, 0x566010)),                       # rampages, garages, radio station
    (0x2B0B00, "wide_bar", (
        0x2A9910, 0x2A9A30, 0x2A9CE8, 0x2ABDAC, 0x2ABECC, 0x2AC058, 0x2AC140, 0x2AC228, 0x2AC310, 0x2AC3F8, 0x2ADDF0, 0x2AE948,
        0x2AEADC)),
    (0x2B2090, "wide_box", (
        0x26CC0C, 0x26CD00, 0x2AAC28, 0x2ACAC4, 0x2ACC2C,
        0x2470FC, 0x247124, 0x247158, 0x247180, 0x2471A4, 0x2471CC)),                       # the black around a rifle scope
    (0x2B0960, "wide_picture", (
        0x26D3C4, 0x2A9F28, 0x2AAC94, 0x2AACD4, 0x2AAD14, 0x2AAD50, 0x2AAE00, 0x2AAE4C, 0x2AAE98, 0x2AAEE4, 0x2AC53C, 0x2AC588,
        0x2AC5D4, 0x2AC620, 0x2AC6A4, 0x2ACC78, 0x2ACCC4, 0x2ACD10, 0x2ACD5C)),
    (0x11DA20, "wide_icon", (0x2A9E74,)),
    (0x11DA20, "wide_scope", (0x2AB1A0, 0x2AB1EC, 0x2AB238, 0x2AB274)),
    (0x2B1FD0, "wide_mask", (0x26EDB0, 0x26EF90)),
    (0x2B1E80, "wide_map", (0x26E224, 0x26E278, 0x26E2C0, 0x26E7A4)),
    (0x2B2200, "wide_spot", (0x26957C, 0x2695C0)),
    (0x2B09D0, "wide_arrow", (0x26D230, 0x2AC9E8)),
    (0x2B0A40, "wide_shape", (0x26C7F8, 0x26C8F8, 0x26CA00, 0x26CB00)),
    (0x111F50, "wide_camera", (0x2468A4, 0x246924, 0x246A24)),
)


def addon_edits(symbols: Mapping[str, int], addon: Addon) -> List[Edit]:
    """Hooks that hand control to the add-on (see runtime/addon.c). Only what the options ask for is hooked."""
    def call(addresses: Sequence[int], old: int, new: str) -> List[Edit]:
        return [Edit(a, jal(old), jal(symbols[new]), new) for a in addresses]

    edits = ROOM_EDITS + call((0x2466FC,), 0x243370, "frame") + call((0x2D9674, 0x2D96E4), 0x2D9D50, "pickup_update")
    edits += call((0x246EB8,), 0x297040, "draw_logos")         # in front of the lights
    edits += call((0x247278,), 0x2B0230, "after_fade")         # "Loading..." on the black picture
    edits += call((0x4C0F08,), 0x27DF60, "undressed") + call((0x4C0F78,), 0x19DDF0, "dressed")      # who the player looks like
    edits += call((0x2E0530,), 0x2D2A10, "photo_hook") + call((0x4D03C4, 0x4D0A58), 0x4D0480, "start_machine")
    edits += [Edit(at, 0x24420064, 0x24420000, "money for a collectible") for at in addon.unpaid]
    if addon.options & NO_PRIZE:
        edits += [Edit(at, 0x00831821, 0x00801821, "money for all collectibles") for at in PRIZES]     # move v1, a0
    for i, places in enumerate(NOT_COUNTED):
        if addon.options & COLLECT << i:
            edits += [Edit(*place, "what lies around does not count") for place in places]
    # The shops' list has a mark for everything the player owns, no matter where from. 3 = bought in the shop, 1 = given
    edits += [Edit(0x4F2B98, 0x24040001, 0x24040003, "bought in a shop"),
              Edit(0x4F3504, 0x24040001, 0x00621821, "given"),          # addu v1, v1, v0
              Edit(0x4F3508, 0x2463B2F0, 0x9064B2F0, "given"),          # lbu a0, -0x4d10(v1)
              Edit(0x4F350C, 0x00621821, 0x34840001, "given"),          # ori a0, a0, 1
              Edit(0x4F3510, 0xA0640000, 0xA064B2F0, "given")]          # sb a0, -0x4d10(v1)
    # After a load the game takes the colours of the gangs' territories off the map just when the gang wars are on, a slip of the
    # original: they stay away until the next gang war or death. The map itself looks whether the wars are on
    edits += [Edit(0x3C6E14, 0x938416B4, 0x0000202D, "territories on the map")]         # move a0, zero
    # colours for the items in our messages: letters between two ~ that are no code of the game
    edits += [Edit(0x64D400 + 4 * (ord(letter) - 0x3C), 0x2A8518, symbols["kind_hook"], "kinds of items") for letter in "]^_`"]
    if addon.widescreen:
        for old, new, places in WIDE_CALLS:
            edits += call(places, old, new)
        edits += [Edit(0x1130E0, 0x3C023FE3, 0x3C023FAA, "shape of the picture"),       # 4/3, because the game aims with it;
                  Edit(0x1130E4, 0x34428E39, 0x3442AAAB, "shape of the picture"),       # wide_camera uses the true 16/9
                  Edit(0x11D1E4, 0x46010002, jal(symbols["wide_sprite"]), "size of lights"),
                  Edit(0x11D1E8, 0xE6600000, 0, "size of lights"),
                  Edit(0x21EE08, 0xE7B400D0, jal(symbols["wide_planes"]), "sides of the view"),
                  Edit(0x21EE3C, 0x4600A047, 0x46002847, "sides of the view"),          # neg.s f1, f5
                  Edit(0x2DE454, 0x3C023F80, 0x3C023F40, "width of prices")]
    if addon.menu:
        edits += [Edit(0x2A8900, 0x3C01007C, jump(symbols["font_hook"]), "menu colours"), Edit(0x2A8904, 0x3C03437F, 0, "menu colours")]
    if addon.hud or RELOAD in (addon.markers, addon.glow, addon.trails, addon.lamps):    # it also notices when the display comes back
        edits += call((0x2B00AC,), 0x2AB300, "money_display")
    if addon.hud or addon.markers:      # marks have the display's colours, and are to keep theirs if only the display changes
        edits += call((0x268760, 0x26877C, 0x268790, 0x269068, 0x269B10, 0x26A6AC), 0x26CD40, "blip_colour")
    if addon.markers:
        edits += call((0x2F7680,), 0x2F6C50, "marker")
    if addon.glow:
        edits += call((0x2DCA10, 0x2DDA74, 0x2DE114), 0x299380, "pickup_corona")
    if addon.lamps:     # the lights that belong to things of the map: their glow, what they throw on people and on the ground
        edits += call((0x29AB20,), 0x2993F0, "lamp_corona") + call((0x29AE54, 0x29AFB4, 0x29B0F0), 0x2A39D0, "lamp_light")
        edits += call((0x29B3C4,), 0x113780, "lamp_ground")
    if addon.trails:
        edits += call((0x243628,), 0x278180, "hour_colours")
    if addon.guns or addon.options & FIRST_BUY:
        edits += (call((0x4F2AD0,), 0x4F22A0, "shop_price") + call((0x4F2DDC,), 0x2D29D0, "shop_paid")
                  + call((0x4F2E64,), 0x199050, "shop_gun") + call((0x4F2E7C,), 0x1992E0, "shop_hold"))
    if addon.weapon_drops:
        edits += call((0x2DED34, 0x2DEDF4), 0x2D9740, "weapon_drop")
    if addon.npc_weapons:
        edits += call((0x18F2A0, 0x18F2F8, 0x18F33C, 0x18F38C, 0x18F3DC, 0x18F440, 0x18F498), 0x198EE0, "police_weapon")
        edits += call((0x18F348, 0x18F398, 0x18F3E8), 0x1993B0, "police_choose")
        edits += [Edit(0x1993B0, 0x27BDFFD0, jump(symbols["choose_hook"]), "police takes a weapon"),
                  Edit(0x1993B4, 0xFFBF0020, 0, "police takes a weapon")]
    return edits


# ---------------------------------------------------------------- the part for the memory card
CARD_MODULE, CARD_ADDRESS = "MC.NM", 0x88D880
SAVE_FOLDER = b"BASLUS-20946GTA50000"


def save_folder(data: bytes, seed_mark: int, count: int) -> bytes:
    """Each seed gets a folder of its own on the memory card: the saves of the normal game, and of other seeds, are neither
    shown nor overwritten."""
    if data.count(SAVE_FOLDER) != count:
        raise ProgramError("the name of the save folder is not where it should be")
    return data.replace(SAVE_FOLDER, SAVE_FOLDER[:-8] + b"AP%06X" % (seed_mark % (1 << 24)))


def card_module(module: bytes, symbols: Mapping[str, int], seed_mark: int) -> bytes:
    """Hooks in the module that reads and writes the memory card."""
    data = bytearray(save_folder(module, seed_mark, 34))
    if data[:4] != b"MWo3" or struct.unpack_from("<I", data, 8)[0] != CARD_ADDRESS:
        raise ProgramError("the memory card module is not what it should be")
    for at, old, new in ((0x893800, 0x3C6E40, "after_save"), (0x88F300, 0x88EEA0, "save_open"), (0x88F3C0, 0x88EDE0, "save_part"),
                         (0x88F448, 0x54E3B0, "save_sum")):
        if struct.unpack_from("<I", data, at - CARD_ADDRESS)[0] != jal(old):
            raise ProgramError(f"{new}: something else stands at {at:x}")
        struct.pack_into("<I", data, at - CARD_ADDRESS, jal(symbols[new]))
    return bytes(data)


def scripted_pad_edits(symbols: Mapping[str, int]) -> List[Edit]:
    """Test discs only: let a script press the buttons through the mailbox."""
    return [Edit(0x247EB0, jal(0x5325C8), jal(symbols["pad_read"]), "pad read")]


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
    CONFIG.pack_into(blob, 0, b"GTASAAP\0", 2, addon.seed_mark, key, addon.variables, checks, len(addon.checks), addon.options,
                     places, len(addon.places), voices if addon.voices else 0, addon.check_variables,
                     addon.hud, addon.markers, addon.glow, addon.vehicles, addon.rainbow_speed, addon.npc_weapons,
                     addon.menu, bool(addon.looks), swaps, len(addon.swaps),
                     *(sum(1 << p % 32 for p in set(addon.riots) if p // 32 == word) for word in range(2)),
                     addon.trails, addon.lamps, addon.rc_car, addon.laser, addon.layout,
                     rides if addon.rides else 0, spots, len(addon.spots), guns, len(addon.guns))
    blob.extend(bytes(HEAP + RESERVED - ADDON_BASE - len(blob)))  # an empty mailbox
    data = bytearray(program)
    data.extend(bytes(-len(data) % 128))
    struct.pack_into("<8I", data, EMPTY_ENTRY, 1, len(data), ADDON_BASE, ADDON_BASE, len(blob), len(blob), 7, 16)
    return bytes(data + blob)
