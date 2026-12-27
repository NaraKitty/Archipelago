"""The memory the add-on shares with the client. Keep in step with runtime/mailbox.h (a test compares them)."""
import struct
from typing import NamedTuple, Tuple

ADDON = 0x006AF4C0      # struct seed_config stands at its start
ADDRESS = 0x006BEC00    # struct mailbox
MAGIC = 0x31334147      # "GA31"
VERSION = 1
CONFIG_MAGIC = b"GTA3AP\0\0"
CONFIG_FORMAT = 2       # 1: up to version 0.2.2
CHECK_WORDS = 24
TEXT_SIZE = 160
WRAP = 1 << 32          # every counter is a u32

STATE_MENU, STATE_BUSY, STATE_FREE, STATE_MISSION = range(4)
ITEM_NOTHING = 0
TEXT_HELP, TEXT_SUBTITLE, TEXT_BIG = range(3)     # TEXT_BIG + n: the large text of kind n


class Mailbox(NamedTuple):
    """The start of the mailbox, in order. `seed` has 24 bytes, everything else is one 32-bit word."""
    magic: int
    version: int
    frames: int
    state: int
    seed: str
    save_seed: int
    items: int
    refreshed: int
    goal: int
    item_put: int
    item_kind: int
    item_value: int
    item_extra: int
    text_put: int
    text_got: int
    deaths: int
    kill_put: int
    kill_got: int
    pad_key: int
    pad_buttons: int
    pad_sticks: int
    mission: int
    seed_mark: int
    text_style: int
    wide: int

    @property
    def ready(self) -> bool:
        return self.magic == MAGIC and self.version == VERSION

    @property
    def in_game(self) -> bool:
        """A game of this very seed is running, so its numbers mean something."""
        return self.state != STATE_MENU and self.save_seed == self.seed_mark != 0

    @property
    def takes_items(self) -> bool:
        return self.in_game and self.state in (STATE_FREE, STATE_MISSION)


HEADER = struct.Struct("<4I24s20I")
ITEM = struct.Struct("<3I")     # item_kind, item_value, item_extra
CONFIG = struct.Struct("<8sII24sI")
SEED = Mailbox._fields.index("seed")
OFFSETS = {name: 4 * i + (20 if i > SEED else 0) for i, name in enumerate(Mailbox._fields)}
ITEM_TEXT, TEXT, CHECKS = 0x80, 0x120, 0x1C0


class Config(NamedTuple):
    """What the patcher wrote into the add-on."""
    magic: bytes
    format: int
    seed_mark: int
    seed: str
    variables: int      # the number of the first of our own script variables

    @property
    def ours(self) -> bool:
        return self.magic == CONFIG_MAGIC


def _text(data: bytes) -> str:
    return data.split(b"\0")[0].decode("ascii", "replace")


def unpack_mailbox(data: bytes) -> Mailbox:
    words = list(HEADER.unpack(data))
    words[SEED] = _text(words[SEED])
    return Mailbox(*words)


def unpack_config(data: bytes) -> Config:
    magic, form, mark, seed, variables = CONFIG.unpack(data)
    return Config(magic, form, mark, _text(seed), variables)


def address_of(field: str) -> int:
    return ADDRESS + OFFSETS[field]


CONFIG_RANGE: Tuple[int, int] = (ADDON, CONFIG.size)
HEADER_RANGE: Tuple[int, int] = (ADDRESS, HEADER.size)
CHECKS_RANGE: Tuple[int, int] = (ADDRESS + CHECKS, 4 * CHECK_WORDS)
