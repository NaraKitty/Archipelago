"""The game's text file (TEXT/AMERICAN.GXT): a sorted list of 8-letter keys and the 16-bit texts they point to."""
import re
import struct
from typing import Dict


def parse(data: bytes) -> Dict[str, bytes]:
    """Every text with its key. The texts stay as they are, without the closing zero."""
    if data[:4] != b"TKEY":
        raise ValueError("not a text file of this game")
    size, = struct.unpack_from("<I", data, 4)
    if data[8 + size:12 + size] != b"TDAT":
        raise ValueError("the text file is not what it should be")
    start, texts = 16 + size, {}
    for at in range(8, 8 + size, 12):
        where, key = struct.unpack_from("<I8s", data, at)
        end = where = start + where
        while data[end:end + 2] != b"\0\0":
            end += 2
        texts[key.split(b"\0")[0].decode("latin-1")] = data[where:end]
    return texts


def build(texts: Dict[str, bytes]) -> bytes:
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
