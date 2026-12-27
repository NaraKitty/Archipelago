"""The add-on's side of the mailbox (see runtime/addon.c), without a console. For tests of the client.

    with FakeGame("seed key", mark) as game:    # game.pine.slot is where the client connects
        game.boot()

A thread plays 60 frames a second in the memory of a mock PINE server. What a real save keeps, survives in game.save."""
import copy
import struct
import threading
import time
from typing import Any, Dict, List, Optional

from mock_pine_server import RAM_SIZE, SHUTDOWN, MockPineServer

CONFIG, BOX = 0x673200, 0x67EF00
MAGIC, VERSION, VARIABLES = 0x31534C47, 1, 8569
MENU, BUSY, FREE, MISSION = range(4)
FIELDS = dict(magic=0x00, version=0x04, frames=0x08, state=0x0C, save_seed=0x28, items=0x2C, refreshed=0x30, goal=0x34,
              item_put=0x38, item_kind=0x3C, item_value=0x40, item_extra=0x44, text_put=0x48, text_got=0x4C, deaths=0x50,
              kill_put=0x54, kill_got=0x58, mission=0x68, seed_mark=0x6C)
ITEM_TEXT, TEXT, TEXT_SIZE, CHECKS = 0x80, 0x120, 160, 0x1C0
NEW: Dict[str, Any] = dict(items=0, checks=0, variables={}, got=[])


class FakeGame:
    def __init__(self, seed: str, mark: int, slot: int = 0) -> None:
        self.seed, self.mark, self.slot = seed, mark, slot
        self.save = copy.deepcopy(NEW)
        self.state = FREE
        self.messages: List[str] = []
        self.killed = 0
        self.mistakes: List[str] = []   # what the client must never do
        self.pine: Optional[MockPineServer] = None
        self._running = False
        self._lock = threading.Lock()

    def __enter__(self) -> "FakeGame":
        return self

    def __exit__(self, *_: object) -> None:
        self.switch_off()

    def __getitem__(self, field: str) -> int:
        return struct.unpack_from("<I", self.pine.memory, BOX + FIELDS[field])[0]

    def __setitem__(self, field: str, value: int) -> None:
        struct.pack_into("<I", self.pine.memory, BOX + FIELDS[field], value % (1 << 32))

    # ---- what a test does ----

    def boot(self) -> None:
        """Open the emulator and start the disc. Memory starts empty."""
        self.pine = MockPineServer(self.slot, title="Grand Theft Auto: Liberty City Stories")
        self.slot = self.pine.slot
        self.pine.__enter__()
        self.load_disc()
        self._running = True
        self._thread = threading.Thread(target=self._play, daemon=True)
        self._thread.start()

    def load_disc(self) -> None:
        struct.pack_into("<8sII24sI", self.pine.memory, CONFIG, b"GTALCSA", 2, self.mark, self.seed.encode(), VARIABLES)

    def switch_off(self) -> None:
        if self._running:
            self._running = False
            self._thread.join()
            self.pine.__exit__()

    def restart(self) -> None:
        """The same emulator loads the disc again."""
        with self._lock:
            self.pine.memory[:] = bytes(RAM_SIZE)
            self.load_disc()

    def close_disc(self) -> None:
        self.pine.status = SHUTDOWN

    def keep(self) -> Dict[str, Any]:
        with self._lock:
            return copy.deepcopy(self.save)

    def load(self, save: Optional[Dict[str, Any]] = None) -> None:
        """Another save, or a new game."""
        with self._lock:
            self.save = copy.deepcopy(save or NEW)

    def die(self) -> None:
        with self._lock:
            self["deaths"] += 1

    def do(self, *checks: int) -> None:
        """Checks by their number in catalogue.CHECKS."""
        with self._lock:
            for n in checks:
                self.save["checks"] |= 1 << n

    @property
    def writes(self) -> int:
        """Requests that wrote something."""
        return sum(bool(r) and 0x04 <= r[0] <= 0x07 for r in self.pine.requests)

    # ---- what the add-on does ----

    def _play(self) -> None:
        while self._running:
            with self._lock:
                self._frame()
            time.sleep(1 / 60)

    def _text(self, at: int) -> None:
        text = bytes(self.pine.memory[BOX + at:BOX + at + TEXT_SIZE])
        if b"\0" not in text or any(c > 126 for c in text):
            self.mistakes.append(f"bad message {text!r}")
        shown = text.split(b"\0")[0].decode("latin-1")
        if shown:
            self.messages.append(shown)

    def _frame(self) -> None:
        if self["magic"] != MAGIC:
            struct.pack_into("24s", self.pine.memory, BOX + 0x10, self.seed.encode())
            self["seed_mark"], self["version"], self["magic"] = self.mark, VERSION, MAGIC
        self["frames"] += 1
        save, now = self.save, self.state
        if now >= FREE:
            if self["kill_put"] != self["kill_got"]:
                self.killed += 1
                self["kill_got"] = self["kill_put"]
            self._item()
        if now != MENU:
            struct.pack_into("<96s", self.pine.memory, BOX + CHECKS, save["checks"].to_bytes(96, "little"))
        if self["text_put"] != self["text_got"]:
            self._text(TEXT)
            self["text_got"] = self["text_put"]
        self["state"] = now
        self["save_seed"] = 0 if now == MENU else self.mark
        self["items"] = 0 if now == MENU else save["items"]
        self["refreshed"] += 1

    def _item(self) -> None:
        save, kind, value = self.save, self["item_kind"], self["item_value"]
        if self["item_put"] != save["items"] + 1:
            return
        if kind in (2, 3):
            if not VARIABLES <= value < VARIABLES + 400:
                self.mistakes.append(f"variable {value}")
            save["variables"][value] = save["variables"].get(value, 0) + 1 if kind == 2 else 1
        elif kind:
            save["got"].append((kind, value, self["item_extra"]))
        self._text(ITEM_TEXT)
        save["items"] += 1
