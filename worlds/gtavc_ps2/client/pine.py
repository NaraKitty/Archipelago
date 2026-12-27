"""Small asyncio client for PINE, the link PCSX2 offers to read and write the memory of the running game.

    request   u32 total size, then commands back to back
    reply     u32 total size, u8 result (0 = OK, 0xFF = refused), then the results in order

What the PCSX2 server does, and what follows from it:
* It serves one client at a time and never answers a second one, so every wait has a time limit.
* Bytes sent behind a complete request can get lost, so a lock allows one request at a time.
* After a missing or broken reply the stream is out of step: the connection is closed, connect() again.
* Memory that is not mapped reads as 0 and still reports OK.
* Requests are not in step with the game. Write data first and its counter in a later request.
"""
import asyncio
import os
import struct
import sys
from typing import List, Optional, Sequence, Tuple

HOST = "127.0.0.1"
DEFAULT_SLOT = 28011
RAM_SIZE = 0x02000000
MAX_REPLY = 450000

READ, WRITE = 0x00, 0x04  # plus 0, 1, 2 or 3 for 1, 2, 4 or 8 bytes
TITLE, SERIAL, STATUS = 0x0B, 0x0C, 0x0F
SHUTDOWN = 2  # STATUS: no game is loaded
WIDTHS = (8, 4, 2, 1)


class PineError(Exception):
    """PCSX2 cannot be reached or stopped answering. The connection is closed."""


class PineRefused(Exception):
    """PCSX2 answered "no", usually because no game is running. The connection stays usable."""


def pieces(address: int, length: int) -> List[Tuple[int, int]]:
    """Cover a range with the widest aligned accesses, as (address, size)."""
    end = address + length
    if address < 0 or end > RAM_SIZE:
        raise ValueError(f"{address:#x}+{length:#x} is outside the console's memory")
    result = []
    while address < end:
        size = next(s for s in WIDTHS if address % s == 0 and address + s <= end)
        result.append((address, size))
        address += size
    return result


def read_request(ranges: Sequence[Tuple[int, int]]) -> bytes:
    return b"".join(struct.pack("<BI", READ + size.bit_length() - 1, at)
                    for address, length in ranges for at, size in pieces(address, length))


def write_request(address: int, data: bytes) -> bytes:
    return b"".join(struct.pack("<BI", WRITE + size.bit_length() - 1, at) + data[at - address:][:size]
                    for at, size in pieces(address, len(data)))


def socket_path(slot: int) -> str:
    """Linux and macOS use a socket file instead of a port."""
    folder = os.environ.get("TMPDIR" if sys.platform == "darwin" else "XDG_RUNTIME_DIR") or "/tmp"
    path = os.path.join(folder, "pcsx2.sock")
    return path if slot == DEFAULT_SLOT else f"{path}.{slot}"


class Pine:
    def __init__(self, slot: int = DEFAULT_SLOT, timeout: float = 3.0) -> None:
        self.slot = slot
        self.timeout = timeout
        self._streams: Optional[Tuple[asyncio.StreamReader, asyncio.StreamWriter]] = None
        self._lock = asyncio.Lock()

    @property
    def connected(self) -> bool:
        return self._streams is not None

    async def connect(self) -> None:
        """Connect and make sure PCSX2 answers. Does nothing when already connected."""
        if self._streams:
            return
        opening = (asyncio.open_connection(HOST, self.slot) if sys.platform == "win32"
                   else asyncio.open_unix_connection(socket_path(self.slot)))
        try:
            self._streams = await asyncio.wait_for(opening, self.timeout)
        except (OSError, ValueError, OverflowError, asyncio.TimeoutError) as error:
            raise PineError(f"nothing answers on PINE slot {self.slot}") from error
        await self.request(b"")

    def close(self) -> None:
        if self._streams:
            self._streams[1].transport.abort()
            self._streams = None

    async def request(self, commands: bytes) -> bytes:
        async with self._lock:
            try:
                reply = await asyncio.wait_for(self._round_trip(commands), self.timeout)
            except (OSError, asyncio.IncompleteReadError, asyncio.TimeoutError) as error:
                self.close()
                raise PineError("PCSX2 stopped answering") from error
            except BaseException:
                self.close()  # cancelled half way: the late reply must not reach the next request
                raise
        if reply[0]:
            raise PineRefused
        return reply[1:]

    async def _round_trip(self, commands: bytes) -> bytes:
        if not self._streams:
            raise ConnectionError
        reader, writer = self._streams
        writer.write(struct.pack("<I", 4 + len(commands)) + commands)
        await writer.drain()
        size = struct.unpack("<I", await reader.readexactly(4))[0]
        if not 5 <= size < MAX_REPLY:
            raise ConnectionError
        return await reader.readexactly(size - 4)

    async def read(self, *ranges: Tuple[int, int]) -> List[bytes]:
        """Read several (address, length) ranges in one request."""
        data = await self.request(read_request(ranges))
        if len(data) != sum(length for _, length in ranges):
            self.close()
            raise PineError("PCSX2 sent a reply of the wrong length")
        result, at = [], 0
        for _, length in ranges:
            result.append(data[at:at + length])
            at += length
        return result

    async def write(self, address: int, data: bytes) -> None:
        await self.request(write_request(address, data))

    async def write32(self, address: int, value: int) -> None:
        await self.write(address, struct.pack("<I", value))

    async def game(self) -> Optional[Tuple[str, str]]:
        """Title and serial of the running game, or None."""
        if struct.unpack("<I", (await self.request(bytes([STATUS])))[:4])[0] == SHUTDOWN:
            return None
        title, serial = [(await self.request(bytes([what])))[4:].split(b"\0")[0].decode("utf8", "replace")
                         for what in (TITLE, SERIAL)]
        return title, serial
