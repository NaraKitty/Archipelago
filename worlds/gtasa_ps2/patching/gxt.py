"""The game's text file (TEXT/AMERICAN.GXT): tables of keys and the 8-bit texts they point to.

The file does not hold the keys themselves but a number made from each (`number_of`). Tables are dictionaries from
these numbers to texts. The game always has the table MAIN in memory, and the table of the mission that runs.
"""
import re
import struct
import zlib
from typing import Dict, Tuple, Union

HEAD = b"\4\0\x08\0"        # version 4, 8 bits for a letter
Texts = Dict[int, bytes]


def number_of(key: Union[str, int]) -> int:
    """What the game looks a key up by."""
    return key if isinstance(key, int) else zlib.crc32(key.upper().encode("latin-1")) ^ 0xFFFFFFFF


def parse(data: bytes) -> Dict[str, Texts]:
    """Every table with its texts, without the closing zero."""
    if data[:8] != HEAD + b"TABL":
        raise ValueError("not a text file of this game")
    size, = struct.unpack_from("<I", data, 8)
    tables: Dict[str, Texts] = {}
    for at in range(12, 12 + size, 12):
        name, where = struct.unpack_from("<8sI", data, at)
        if tables:              # all but the first repeat their name
            if data[where:where + 8] != name:
                raise ValueError("the text file is not what it should be")
            where += 8
        tables[name.split(b"\0")[0].decode("latin-1")] = _table(data, where)[0]
    if next(iter(tables)) != "MAIN":
        raise ValueError("the text file is not what it should be")
    return tables


def _table(data: bytes, at: int) -> Tuple[Texts, int]:
    size, = struct.unpack_from("<I", data, at + 4)
    if data[at:at + 4] != b"TKEY" or data[at + 8 + size:at + 12 + size] != b"TDAT":
        raise ValueError("the text file is not what it should be")
    start, texts = at + 16 + size, {}
    for entry in range(at + 8, at + 8 + size, 8):
        where, number = struct.unpack_from("<II", data, entry)
        texts[number] = data[start + where:data.index(b"\0", start + where)]
    return texts, start


def build(tables: Dict[str, Texts]) -> bytes:
    names = list(tables)
    if names[0] != "MAIN":
        raise ValueError("the table MAIN comes first")
    index, body = bytearray(), bytearray()
    start = 12 + 12 * len(names)
    for i, name in enumerate(names):
        index += struct.pack("<8sI", name.encode("latin-1"), start + len(body))
        if i:
            body += struct.pack("<8s", name.encode("latin-1"))
        body += _build_table(tables[name])
    return HEAD + b"TABL" + struct.pack("<I", len(index)) + index + body


def _build_table(texts: Texts) -> bytes:
    keys, body, seen = bytearray(), bytearray(), {}
    for number in sorted(texts):
        text = texts[number]
        if text not in seen:
            seen[text] = len(body)
            body += text + b"\0"
        keys += struct.pack("<II", seen[text], number)
    body += bytes(-len(body) % 4)
    return b"TKEY" + struct.pack("<I", len(keys)) + keys + b"TDAT" + struct.pack("<I", len(body)) + body


def encode(text: str) -> bytes:
    return text.encode("ascii", "replace")


def decode(text: bytes) -> str:
    return text.decode("latin-1")


def without_colour(text: bytes) -> bytes:
    """A text without the white, yellow and other colours it brings along, such as ~w~. Marks for buttons and new lines stay."""
    return re.sub(rb"~[bghlprswy]~", b"", text)
