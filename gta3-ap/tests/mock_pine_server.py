"""A stand-in for PCSX2's PINE server, for tests. Standard library only.

    with MockPineServer() as server:
        server.memory[0x00400000] = 7
        pine = PineClient(server.slot)

It copies the behaviour of PCSX2 v2.8.2 that a client can trip over:

* clients are served one after another, never side by side
* bytes that arrive behind a complete request are thrown away
* a request size below 4 or above 650000 gets no reply at all
* a failed batch answers with 5 bytes, and its earlier writes stay applied
* without a game only the version, status and empty requests succeed
* memory outside EE RAM reads as 0 and ignores writes, yet reports OK

It does not model time, the game changing memory by itself, or save states (the
requested slots are only recorded).
"""

from __future__ import annotations

import socket
import struct
import threading

MAX_REQUEST = 650000
REPLY_LIMIT = 450000            # a reply has to stay below this
RAM_SIZE = 0x02000000

FAIL_REPLY = b"\x05\x00\x00\x00\xff"
RUNNING, PAUSED, SHUTDOWN = 0, 1, 2


class _Refused(Exception):
    """A command that makes PCSX2 answer FAIL."""


class MockPineServer:
    def __init__(self, slot: int = 0, *, serial: str = "SLUS-20062", crc: int = 0x1234ABCD,
                 title: str = "Mock Game", game_version: str = "1.00",
                 emulator_version: str = "PCSX2 mock") -> None:
        # what the emulator reports; tests may change these at any time
        self.serial = serial
        self.crc = crc
        self.title = title
        self.game_version = game_version
        self.emulator_version = emulator_version
        self.status = RUNNING                   # SHUTDOWN means that no game is loaded
        self.memory = bytearray(RAM_SIZE)

        # what the client did
        self.requests: list[bytes] = []         # request bodies without the size field
        self.state_requests: list[tuple[str, int]] = []
        self.clients_served = 0

        # faults to inject
        self.reply_chunk = 0                    # send replies in pieces of this many bytes
        self.silent_replies = 0                 # process this many requests without answering
        self.raw_replies: list[bytes] = []      # sent as they are instead of the real reply
        self.hang_up_after: int | None = None   # close after this many further requests

        self._listener = socket.create_server(("127.0.0.1", slot))
        self.slot: int = self._listener.getsockname()[1]
        self._client: socket.socket | None = None
        self._stopping = False
        self._thread = threading.Thread(target=self._serve, name="mock-pine", daemon=True)

    def __enter__(self) -> MockPineServer:
        self._thread.start()
        return self

    def __exit__(self, *_: object) -> None:
        self._stopping = True
        try:                                    # wakes a blocked accept()
            socket.create_connection(("127.0.0.1", self.slot), 1).close()
        except OSError:
            pass
        client = self._client
        if client is not None:
            client.close()                      # on Windows shutdown() would not wake recv()
        self._thread.join(5)
        self._listener.close()
        if self._thread.is_alive():
            raise RuntimeError("the mock PINE server did not stop")

    # connection handling

    def _serve(self) -> None:
        while not self._stopping:
            client, _ = self._listener.accept()
            if self._stopping:
                client.close()
                return
            self.clients_served += 1
            self._client = client
            with client:
                try:
                    self._serve_client(client)
                except OSError:
                    pass
            self._client = None

    def _serve_client(self, client: socket.socket) -> None:
        while not self._stopping:
            request = self._receive_request(client)
            if request is None:
                return
            if not request:
                continue                        # bad size: dropped without a reply
            body = request[4:]
            self.requests.append(body)
            reply = self.execute(body)
            if self.raw_replies:
                reply = self.raw_replies.pop(0)
            # Decided before the reply goes out: once the client has its answer, a
            # test may set the next fault, which must not apply to this request.
            hang_up = False
            if self.hang_up_after is not None:
                self.hang_up_after -= 1
                if self.hang_up_after <= 0:
                    self.hang_up_after = None
                    hang_up = True
            if self.silent_replies:
                self.silent_replies -= 1
            else:
                step = self.reply_chunk or len(reply)
                for start in range(0, len(reply), step):
                    client.sendall(reply[start:start + step])
            if hang_up:
                return

    @staticmethod
    def _receive_request(client: socket.socket) -> bytes | None:
        """One request with its size field, b"" for a bad size, None at the end."""
        data = b""
        expected = 4
        while len(data) < expected:
            chunk = client.recv(MAX_REQUEST - len(data))
            if not chunk:
                return None
            data += chunk
            if expected == 4 and len(data) >= 4:
                expected = struct.unpack_from("<I", data)[0]
                if not 4 <= expected <= MAX_REQUEST:
                    return b""
        return data[:expected]                  # the rest is lost, as in PCSX2

    # commands

    def execute(self, body: bytes) -> bytes:
        """Run the commands of one request and build the complete reply."""
        results = bytearray()
        position = 0
        try:
            while position < len(body):
                position = self._command(body, position, results)
        except _Refused:
            return FAIL_REPLY
        return struct.pack("<IB", 5 + len(results), 0) + results

    def _command(self, body: bytes, position: int, results: bytearray) -> int:
        opcode = body[position]
        position += 1

        def take(count: int) -> bytes:
            nonlocal position
            if position + count > len(body):
                raise _Refused
            data = body[position:position + count]
            position += count
            return data

        def give(data: bytes) -> None:
            if 5 + len(results) + len(data) >= REPLY_LIMIT:
                raise _Refused
            results.extend(data)

        def give_text(text: str) -> None:
            data = text.encode() + b"\0"
            give(struct.pack("<I", len(data)) + data)

        if opcode == 0x08:
            give_text(self.emulator_version)
        elif opcode == 0x0F:
            give(struct.pack("<I", self.status))
        elif self.status == SHUTDOWN:
            raise _Refused
        elif opcode <= 0x03:
            size = 1 << opcode
            address = struct.unpack("<I", take(4))[0]
            inside = address + size <= RAM_SIZE
            give(bytes(self.memory[address:address + size]) if inside else bytes(size))
        elif opcode <= 0x07:
            size = 1 << (opcode - 4)
            arguments = take(4 + size)
            address = struct.unpack_from("<I", arguments)[0]
            if address + size <= RAM_SIZE:
                self.memory[address:address + size] = arguments[4:]
        elif opcode in (0x09, 0x0A):
            self.state_requests.append(("save" if opcode == 0x09 else "load", take(1)[0]))
        elif opcode == 0x0B:
            give_text(self.title)
        elif opcode == 0x0C:
            give_text(self.serial)
        elif opcode == 0x0D:
            give_text(f"{self.crc:08x}")
        elif opcode == 0x0E:
            give_text(self.game_version)
        else:
            raise _Refused
        return position
