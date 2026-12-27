"""What the mailbox, the slot data and the received items mean. Pure functions: no files, no network."""
import unicodedata
from collections import Counter
from typing import Any, Dict, List, Mapping, NamedTuple, Optional, Sequence, Set, Tuple

from .. import catalogue, names, story
from ..patching.missions import GRANTS, STATE_FIELDS
from .mailbox import ITEM_NOTHING, TEXT_BIG, TEXT_HELP, TEXT_SIZE, TEXT_SUBTITLE, Mailbox

ALL_MISSIONS = 1        # value of the option goal in the slot data
IMPORTANT = 0b111       # flags of an item that is progression, useful or a trap
COUNTER = TEXT_BIG + 5   # the kind of large text the game counts tags and horseshoes with, "Horseshoe 3 of 50"
# Where the game shows what a check sent. All others use the box at the top.
TEXT_STYLES = {catalogue.STORY: TEXT_SUBTITLE, catalogue.SIDE_MISSION: TEXT_SUBTITLE, catalogue.RACE: TEXT_SUBTITLE,
               catalogue.SCHOOL: TEXT_SUBTITLE, catalogue.SCHOOL_GOLD: TEXT_SUBTITLE, catalogue.SIDE_JOB: TEXT_SUBTITLE,
               catalogue.TAG_CHECK: COUNTER, catalogue.SNAPSHOT: COUNTER, catalogue.HORSESHOE: COUNTER,
               catalogue.OYSTER: COUNTER, catalogue.COLLECTION: COUNTER, catalogue.STUNT: COUNTER, catalogue.IMPORT: COUNTER}
TEXT_STYLES.update({c.category: COUNTER for c in catalogue.CHECKS if c.places})     # whatever lies there as a logo
CATEGORY_OF = {names.BASE + c.code: c.category for c in catalogue.CHECKS}
STORY_BITS = {c.number: i for i, c in enumerate(catalogue.CHECKS) if c.category == catalogue.STORY}
BOUGHT_BITS = {c.number: i for i, c in enumerate(catalogue.CHECKS) if c.category == catalogue.PROPERTY}


# ---------------------------------------------------------------- checks
def steady(before: Optional[Mailbox], old: int, now: Mailbox, bits: int, refreshes: int) -> int:
    """The checks two looks agree on. `refreshes` is the game's counter as read just before `now`; if it has not moved
    since the first look, both may show the same half written state."""
    if before is None or not before.in_game or not now.in_game or refreshes == before.refreshed:
        return 0
    return old & bits


def location_ids(done: int) -> Set[int]:
    return {names.BASE + c.code for i, c in enumerate(catalogue.CHECKS) if done >> i & 1}


def passed(done: int) -> Set[int]:
    """The markers of the story whose mission is passed."""
    return {number for number, i in STORY_BITS.items() if done >> i & 1}


def goal_reached(slot: Mapping[str, Any], done: int) -> bool:
    if slot["goal"] == ALL_MISSIONS:
        return len(passed(done)) == len(STORY_BITS)
    return names.FINALE in passed(done)


# ---------------------------------------------------------------- items
class Order(NamedTuple):
    kind: int
    value: int
    extra: int


NOTHING = Order(ITEM_NOTHING, 0, 0)


def item_order(item: int, variables: int, repeated: bool = False) -> Order:
    """What to write into the game's window for an item. variables: the first of our own script variables.
    repeated: the item did its work before, and this save is older than that."""
    name = names.ITEM_NAMES.get(item)
    if name is None:
        return NOTHING      # made by another version of the world; the count has to go on
    data = names.ITEMS[name]
    if data.group == names.GATES:
        return Order(names.ADD, variables + STATE_FIELDS.index(f"gate_{data.contact or 'story'}"), 0)
    if data.group == names.REWARDS:
        assert data.value < GRANTS
        return Order(names.SET, variables + len(STATE_FIELDS) + data.value, 0)
    if repeated and (data.kind in names.MOMENTS or data.group == names.CLOTHES):
        return NOTHING
    return Order(data.kind, data.value, data.extra)


# ---------------------------------------------------------------- what can be played
def open_markers(slot: Mapping[str, Any], items: Sequence[int], done: int) -> Tuple[List[int], Dict[int, Tuple[str, int]]]:
    """The markers whose mission can be started now, and those that wait for an item: marker -> (item, how many more)."""
    owned, over = Counter(items), passed(done)
    mode, free = slot["mission_gates"], slot["starting_missions"] if slot["mission_gates"] == story.GATE_STORY else 1
    ready, locked = [], {}
    for number in story.STORY_ORDER:
        if number in over or not set(story.SLOT[number].needs) <= over:
            continue
        kind, count = story.gate_need(mode, number, free)
        if kind:
            name = names.PROGRESSIVE if kind == "story" else names.CONTACT_ITEMS[kind]
            missing = count - owned[names.ITEM_IDS[name]]
            if missing > 0:
                locked[number] = name, missing
                continue
        ready.append(number)
    return ready, locked


def still_to_do(number: int, done: int) -> str:
    """What an open marker waits for apart from items and missions."""
    buy = story.SLOT[number].buy
    if buy >= 0 and not done >> BOUGHT_BITS[buy] & 1:
        hint = "; not for sale yet? Pass the driving school" if buy == story.WANG else ""
        return f"buy {story.PROPERTIES[buy].name} first{hint}"
    return ""


# ---------------------------------------------------------------- messages in the game
MAX_TEXT = TEXT_SIZE - 1
ITEM_LETTERS = 60       # these two and the longest sentence stay below MAX_TEXT
PLAYER_LETTERS = 40
LARGE_LETTERS = 44
# What the game's font has. Everything else is another letter there or nothing; ~ begins a colour code.
DRAWABLE = set("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789 !\"$%&'()*+,-./:;<=>?\\")
LOOKALIKES = {"\u2019": "'", "\u2018": "'", "\u201c": '"', "\u201d": '"', "`": "'", "\u2013": "-", "\u2014": "-",
              "_": " ", "~": "-", "|": "/", "^": "", "[": "(", "]": ")", "{": "(", "}": ")", "@": "(at)",
              "*": "", "#": "*",        # the font shows * as #
              "\u00df": "ss", "\u00e6": "ae", "\u00c6": "Ae", "\u00f8": "o", "\u00d8": "O", "\u0153": "oe", "\u0142": "l", "\u0141": "L"}


def clean(name: str, limit: int) -> str:
    """A name with only the letters the game can draw, at most `limit` of them."""
    out = []
    for letter in unicodedata.normalize("NFKC", name):
        if letter in LOOKALIKES:
            out.append(LOOKALIKES[letter])
        elif letter in DRAWABLE:
            out.append(letter)
        elif not unicodedata.category(letter).startswith("C"):
            plain = "".join(c for c in unicodedata.normalize("NFKD", letter) if c in DRAWABLE)
            out.append(plain or "?")
    return " ".join("".join(out).split())[:limit].strip() or "?"


# The colour of an item is its kind, as everywhere in Archipelago: purple = important, blue = useful, turquoise = junk,
# red = a trap. The add-on knows these letters, see kind_colours in addon.c. The rest of a message is white, because the
# colours the game would give it are random, or so dark that nobody can read them.
KIND_COLOURS = ((0b001, "~]~"), (0b010, "~^~"), (0b100, "~`~"), (0, "~_~"))


def kind_colour(flags: int) -> str:
    return next(code for bit, code in KIND_COLOURS if flags & bit or not bit)


def received(item: str, player: str = "", flags: int = 0) -> str:
    """flags: what kind of item the server says it is."""
    if not player:
        return f"~w~You found your {kind_colour(flags)}{clean(item, ITEM_LETTERS)}"
    return f"~w~You received {kind_colour(flags)}{clean(item, ITEM_LETTERS)} ~w~from {clean(player, PLAYER_LETTERS)}"


def collected(items: Sequence[int], position: int, player: str = "", flags: int = 0) -> str:
    """The item at this position is a collectible: the text that the game shows for each of them, with how many the player has."""
    name = names.ITEM_NAMES[items[position]]
    item = f"{kind_colour(flags)}{name}"
    have = f"{min(items[:position + 1].count(items[position]), names.COLLECTIBLE[name].count)} of {names.COLLECTIBLE[name].count}"
    if not player:
        return f"~w~You found your {item}~w~: {have}"
    return f"{item} ~w~{have} from {clean(player, LARGE_LETTERS // 2)}"


def received_many(count: int, important: Sequence[Tuple[str, int]]) -> str:
    """One message for a lot of items. The names of the important ones, given with their flags, are added as long as there is
    room."""
    text = f"~w~You received {count} items"
    names_of = [f"{kind_colour(flags)}{clean(name, ITEM_LETTERS)}{f' x{c}' if c > 1 else ''}"
                for (name, flags), c in Counter(important).items()]
    fits = 0
    while fits < len(names_of) and len(f"{text}: {', '.join(names_of[:fits + 1])}, ...") <= MAX_TEXT:
        fits += 1
    if fits:
        text += f": {', '.join(names_of[:fits])}{', ...' if fits < len(names_of) else ''}"
    return text


def text_style(location: int) -> int:
    """Where the game shows what this location held."""
    return TEXT_STYLES.get(CATEGORY_OF.get(location, ""), TEXT_HELP)


def sent(item: str, player: str = "", style: int = TEXT_HELP, flags: int = 0) -> str:
    """What a check held. player: who gets it, or nothing if it is the player's own. For a large text the game has room for
    about a hundred letters."""
    large = style >= TEXT_BIG
    item = f"{kind_colour(flags)}{clean(item, LARGE_LETTERS if large else ITEM_LETTERS)}"
    if not player:
        return f"~w~You found your {item}"
    return f"~w~Sent {item} ~w~to {clean(player, LARGE_LETTERS // 2 if large else PLAYER_LETTERS)}"


def sent_many(count: int, own: int = 0) -> str:
    """One message for a lot of checks: how many items other players got, and how many were the player's own."""
    if not count:
        return f"~w~You found {own} items of your own"
    return f"~w~Sent {count} items to other players" + (f" and found {own} of your own" if own else "")


def death(cause: str, source: str) -> str:
    return f"Death link: {clean(cause or f'{source} died', 120)}"


def message(text: str) -> bytes:
    """A finished message for the mailbox, padded so that nothing of an older one is left."""
    return text.encode("ascii", "replace")[:MAX_TEXT].ljust(TEXT_SIZE, b"\0")
