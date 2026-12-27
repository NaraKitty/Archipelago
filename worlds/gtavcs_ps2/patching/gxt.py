"""The game's text file (ENGLISH.GXT and the other languages): tables of 7-letter keys and the 16-bit texts they point to.

The game always has the table MAIN in memory, and the table of the mission that runs. A key stands in one table only.
"""
import re
import struct
from typing import Dict, Tuple

Texts = Dict[str, bytes]


def parse(data: bytes) -> Dict[str, Texts]:
    """Every table with its texts. The texts stay as they are, without the closing zero."""
    if data[:4] != b"TABL":
        raise ValueError("not a text file of this game")
    size, = struct.unpack_from("<I", data, 4)
    tables: Dict[str, Texts] = {}
    for at in range(8, 8 + size, 12):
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
    for entry in range(at + 8, at + 8 + size, 12):
        where, key = struct.unpack_from("<I8s", data, entry)
        end = where = start + where
        while data[end:end + 2] != b"\0\0":
            end += 2
        texts[key.split(b"\0")[0].decode("latin-1")] = data[where:end]
    return texts, start


def build(tables: Dict[str, Texts]) -> bytes:
    names = list(tables)
    if names[0] != "MAIN":
        raise ValueError("the table MAIN comes first")
    index, body = bytearray(), bytearray()
    start = 8 + 12 * len(names)
    for i, name in enumerate(names):
        index += struct.pack("<8sI", name.encode("latin-1"), start + len(body))
        if i:
            body += struct.pack("<8s", name.encode("latin-1"))
        body += _build_table(tables[name])
    return b"TABL" + struct.pack("<I", len(index)) + index + body


def _build_table(texts: Texts) -> bytes:
    keys, body, seen = bytearray(), bytearray(), {}
    for key in sorted(texts, key=lambda k: k.encode("latin-1")):
        name, text = key.encode("latin-1"), texts[key]
        if not 0 < len(name) < 8:
            raise ValueError(f"{key}: a key has 1 to 7 letters")
        if text not in seen:
            seen[text] = len(body)
            body += text + b"\0\0"
        keys += struct.pack("<I8s", seen[text], name)
    body += bytes(-len(body) % 4)
    return b"TKEY" + struct.pack("<I", len(keys)) + keys + b"TDAT" + struct.pack("<I", len(body)) + body


def encode(text: str) -> bytes:
    return text.encode("ascii", "replace").decode("ascii").encode("utf-16-le")


def decode(text: bytes) -> str:
    return text.decode("utf-16-le", "replace")


def without_colour(text: bytes) -> bytes:
    """A text without the colour it begins with, such as ~w~, and without the white at its end."""
    return re.sub(r"^~[a-zA-Z]~|~w~$", "", text.decode("utf-16-le", "surrogatepass")).encode("utf-16-le", "surrogatepass")
