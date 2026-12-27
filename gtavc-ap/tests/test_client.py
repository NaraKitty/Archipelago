"""Tests of the client. Needs an Archipelago 0.6.8 source folder that has this world in worlds/ :

    set AP_SOURCE=<that folder>     (and run with the Python that Archipelago uses)
    python tests/test_client.py

Optional: GTAVC_SEED=<number> for another multiworld; GTAVC_ISO=<original image>, GTAVC_TEMP=<folder with 5 GB free>
builds a real image there and deletes it again. No emulator is needed: a fake game stands in for it."""
import asyncio
import atexit
import glob
import json
import os
import queue
import re
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import zipfile
from types import SimpleNamespace
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
AP = os.path.abspath(os.environ.get("AP_SOURCE", "."))
ISO, BIG_TEMP = (os.environ.get(n) for n in ("GTAVC_ISO", "GTAVC_TEMP"))
if not os.path.isfile(os.path.join(AP, "MultiServer.py")):
    raise SystemExit("Set AP_SOURCE to an Archipelago source folder.")

HOME = tempfile.TemporaryDirectory(prefix="gtavc_client_", ignore_cleanup_errors=True)
os.environ.update(SKIP_REQUIREMENTS_UPDATE="1", AP_TEST_WORLDS="gtavc_ps2")  # loads this world only
sys.path[:0] = [HERE, AP]
os.chdir(HOME.name)
atexit.register(os.chdir, HERE)  # Windows cannot delete the current folder

# Every Archipelago process of these tests keeps its files in a folder of its own.
SETUP = """
import os, runpy, sys, unittest
ap, home = sys.argv[1:3]
sys.path.insert(0, ap)
import Utils
Utils.local_path.cached_path, Utils.user_path.cached_path, Utils.cache_path.cached_path = ap, home, home
"""
RUN_CLIENT = SETUP + """
sys.argv = ["client"] + sys.argv[3:]
from worlds.gtavc_ps2.client import launch
launch(*sys.argv[1:])
"""
RUN_SCRIPT = SETUP + """
sys.argv = sys.argv[3:]
runpy.run_path(sys.argv[0], run_name="__main__")
"""

import Utils  # noqa: E402

Utils.local_path.cached_path, Utils.user_path.cached_path = AP, HOME.name
Utils.cache_path.cached_path = HOME.name
import settings  # noqa: E402

settings.skip_autosave = True

import websockets  # noqa: E402
from fake_game import FakeGame  # noqa: E402
from mock_pine_server import SHUTDOWN, MockPineServer  # noqa: E402
from worlds.gtavc_ps2 import catalogue, names, patchfile, story  # noqa: E402
from worlds.gtavc_ps2.client import launch as launch_client  # noqa: E402
from worlds.gtavc_ps2.client import context, mailbox, pine, rules  # noqa: E402
from worlds.gtavc_ps2.patching import build, missions, program  # noqa: E402
from worlds.gtavc_ps2.settings import IsoFile, GtaVcSettings  # noqa: E402

launch = sys.modules["worlds.gtavc_ps2.client.launch"]
MAILBOX_H = os.path.join(HERE, "..", "runtime", "mailbox.h")
IDS, NAMES = names.ITEM_IDS, names.ITEM_NAMES
CODES = re.compile("~[hyw]~|" + "|".join(re.escape(code) for _, code in rules.KIND_COLOURS))
NUMBER = {names.BASE + c.code: i for i, c in enumerate(catalogue.CHECKS)}   # location id -> bit in the game
STORY = {c.number: i for i, c in enumerate(catalogue.CHECKS) if c.category == catalogue.STORY}
KEY = "ab" * 10
FIRST = 8569        # the first of our own script variables
GATE = FIRST + missions.STATE_FIELDS.index("gate_story")
GRANT = FIRST + len(missions.STATE_FIELDS)


def slot(**changes):
    return {"seed_key": KEY, "goal": 0, "mission_gates": 1, "starting_missions": 3, **changes}


def box(**fields):
    empty = mailbox.Mailbox(*[0] * len(mailbox.Mailbox._fields))._replace(seed="")
    return empty._replace(**{"seed_mark": 77, "save_seed": 77, "state": mailbox.STATE_FREE, **fields})


def choices(**changes):
    return build.Settings(**{"seed": KEY, "seed_mark": 77, "gate_mode": 1, "free_slots": 3, "widescreen": True, **changes})


class Header(unittest.TestCase):
    """mailbox.py, names.py and the patcher against runtime/mailbox.h."""

    @classmethod
    def setUpClass(cls):
        with open(MAILBOX_H, encoding="utf8") as f:
            cls.text = f.read()
        plain = re.sub(r"/\*.*?\*/", "", cls.text, flags=re.S)
        cls.constants = {n: int(v.rstrip("u"), 0) for n, v in re.findall(r"#define (\w+) (\w+)", plain) if v[0].isdigit()}
        cls.structs = {}
        for name, body in re.findall(r"struct (\w+) \{(.*?)\};", plain, flags=re.S):
            at, layout = 0, {}
            for kind, fields in re.findall(r"(\w+) ([^;]+);", body):
                for field in fields.split(","):
                    field, sizes = re.fullmatch(r"\s*(\w+)((?:\[\w+\])*)", field).groups()
                    size = align = {"u32": 4, "s32": 4, "u16": 2, "u8": 1, "char": 1}[kind]
                    for n in re.findall(r"\[(\w+)\]", sizes):
                        size *= cls.constants.get(n) or int(n)
                    at += -at % align
                    layout[field] = (at, size)
                    at += size
            cls.structs[name] = layout, at

    def test_constants(self):
        for ours, theirs in {"ADDRESS": "MAILBOX_ADDRESS", "ADDON": "ADDON_ADDRESS", "MAGIC": "MAILBOX_MAGIC",
                             "VERSION": "MAILBOX_VERSION", "CHECK_WORDS": "CHECK_WORDS", "TEXT_SIZE": "TEXT_SIZE",
                             "STATE_MENU": "STATE_MENU", "STATE_BUSY": "STATE_BUSY", "STATE_FREE": "STATE_FREE",
                             "STATE_MISSION": "STATE_MISSION", "ITEM_NOTHING": "ITEM_NOTHING"}.items():
            self.assertEqual(getattr(mailbox, ours), self.constants[theirs], theirs)
        kinds = dict(MONEY="MONEY", ADD="ADD", SET="SET", WEAPON="WEAPON", HEALTH="HEALTH", ARMOUR="ARMOUR", WANTED="WANTED",
                     CLEAN="CLEAN", WEATHER="WEATHER", CAR="CAR", SLOW="SLOW", FAST="FAST", KILL="KILL", SHAKE="SHAKE",
                     FIRE="FIRE", RIOT="RIOT", DRUNK="DRUNK", DRESS="DRESS")
        for ours, theirs in kinds.items():
            self.assertEqual(getattr(names, ours), self.constants[f"ITEM_{theirs}"], theirs)

    def test_every_field(self):
        layout, size = self.structs["mailbox"]
        words = {n: at for n, (at, _) in layout.items() if n not in ("spare", "item_text", "text", "checks")}
        self.assertEqual(mailbox.OFFSETS, words)
        self.assertEqual(mailbox.HEADER.size, layout["spare"][0])
        self.assertEqual(layout["item_text"], (mailbox.ITEM_TEXT, mailbox.TEXT_SIZE))
        self.assertEqual(layout["text"], (mailbox.TEXT, mailbox.TEXT_SIZE))
        self.assertEqual(layout["checks"], (mailbox.CHECKS, 4 * mailbox.CHECK_WORDS))
        self.assertLessEqual(mailbox.ADDRESS + size, self.constants["MAILBOX_END"])
        self.assertLessEqual(len(catalogue.CHECKS), 32 * mailbox.CHECK_WORDS)

    def test_offsets_in_the_comments(self):
        body = re.search(r"struct mailbox \{(.*?)\};", self.text, flags=re.S)[1]
        found = re.findall(r"(\w+)(?:\[\w+\])*;\s*/\* ([0-9a-f]+)\b", body)
        self.assertGreater(len(found), 20)
        for field, offset in found:
            self.assertEqual(self.structs["mailbox"][0][field][0], int(offset, 16), field)

    def test_config(self):
        layout, size = self.structs["seed_config"]
        self.assertEqual(list(layout)[:5], list(mailbox.Config._fields))    # the client reads the start of it
        self.assertEqual(size, program.CONFIG.size)
        data = program.CONFIG.pack(b"GTAVCAP", 1, 5, b"0123", 8569, *[0] * 30)
        self.assertEqual(mailbox.unpack_config(data[:mailbox.CONFIG.size]), (mailbox.CONFIG_MAGIC, 1, 5, "0123", 8569))

    def test_own_variables_come_first(self):
        """struct own in addon.c against the script's list."""
        with open(os.path.join(HERE, "..", "runtime", "addon.c"), encoding="utf8") as f:
            text = f.read()
        fields = []
        for field in re.split(r",\s*", re.search(r"struct own \{\s*s32 ([^;]+);", text)[1]):
            many = re.fullmatch(r"(\w+)\[(\w+)]", field)     # one of several, like held_gun[GUNS]
            count = int(re.search(rf"#define {many[2]} (\d+)", text)[1]) if many else 0
            fields += [f"{many[1]}_{i}" for i in range(count)] if many else [field]
        renamed = {"value": "order_value", "extra": "order_extra", "model": "order_model",
                   "tool": "ride_tool", "pick": "ride_model", "parked": "ride_parked", "shop": "shop_gun"}
        self.assertEqual([renamed.get(n, n) for n in fields], missions.STATE_FIELDS[:len(fields)])


class Package(unittest.TestCase):
    """The world is played as a zip file. That is stricter than a folder: every folder needs an __init__.py, and files in
    it have no path that open() could use."""

    CODE = """
import sys, types
package = types.ModuleType("gtavc_ps2")
package.__path__ = [sys.argv[1] + "/gtavc_ps2"]
sys.modules["gtavc_ps2"] = package
from gtavc_ps2.patching import build, scm, world, shuffle, iso_patcher
assert ".zip" in build.__file__
assert len(build._file("addon.bin")) > 1000 and b"symbols" in build._file("addon.json") and len(scm.OPS) > 500
print("fine")
"""

    def test_works_as_a_zip(self):
        world = os.path.join(HERE, "..", "..", "worlds", "gtavc_ps2")
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "world.zip")
            with zipfile.ZipFile(path, "w") as z:
                for root, folders, files in os.walk(world):
                    folders[:] = [f for f in folders if f != "__pycache__"]
                    self.assertTrue("__init__.py" in files or os.path.basename(root) == "docs", root)
                    for name in files:
                        full = os.path.join(root, name)
                        z.write(full, "gtavc_ps2/" + os.path.relpath(full, world).replace(os.sep, "/"))
            done = subprocess.run([sys.executable, "-B", "-c", self.CODE, path], capture_output=True, text=True, cwd=folder)
            self.assertEqual(done.stdout.strip(), "fine", done.stderr[-1500:])


class Rules(unittest.TestCase):
    def test_locations(self):
        self.assertEqual(rules.location_ids(0), set())
        self.assertEqual(rules.location_ids((1 << 768) - 1), set(names.LOCATION_IDS.values()))
        for location, n in NUMBER.items():
            self.assertEqual(rules.location_ids(1 << n), {location})

    def test_goals(self):
        story_done = sum(1 << n for n in STORY.values())
        last = 1 << STORY[names.FINALE]
        self.assertEqual([rules.goal_reached(slot(), d) for d in (0, story_done & ~last, last)], [False, False, True])
        self.assertEqual([rules.goal_reached(slot(goal=1), d) for d in (last, story_done & ~last, story_done)],
                         [False, False, True])

    def test_item_orders(self):
        order = lambda name, **more: tuple(rules.item_order(IDS[name], FIRST, **more))
        self.assertEqual(order(names.PROGRESSIVE), (names.ADD, GATE, 0))
        for contact, name in names.CONTACT_ITEMS.items():
            self.assertEqual(order(name), (names.ADD, FIRST + missions.STATE_FIELDS.index(f"gate_{contact}"), 0))
        for i, name in enumerate(names.HIDEOUT_ITEMS):
            self.assertEqual(order(name), (names.SET, GRANT + i, 0))
        self.assertEqual(order("$25,000"), (names.MONEY, 25000, 0))
        self.assertEqual(order("Uzi", repeated=True), (names.WEAPON, 23, 240))
        self.assertEqual(order("Wanted Level Trap"), (names.WANTED, 3, 0))
        for name, data in names.ITEMS.items():
            if data.group in (names.TRAPS, names.VEHICLES):
                self.assertEqual(order(name, repeated=True), (0, 0, 0), name)
        self.assertEqual(tuple(rules.item_order(5, FIRST)), (0, 0, 0))

    def test_variables_are_those_of_the_script(self):
        script = SimpleNamespace(variable_bytes=FIRST * 4)
        state = missions.State(script)
        self.assertEqual((state.base, state.index["gate_story"], state.grants), (FIRST, GATE, GRANT))

    def test_open_markers(self):
        gate = IDS[names.PROGRESSIVE]
        ready, locked = rules.open_markers(slot(), [], 0)
        self.assertEqual((ready, locked), ([2], {}))
        done = 1 << STORY[2]
        ready, locked = rules.open_markers(slot(starting_missions=1), [], done)
        self.assertEqual((ready, locked), ([], {3: (names.PROGRESSIVE, 1)}))
        self.assertEqual(rules.open_markers(slot(starting_missions=1), [gate], done), ([3], {}))
        self.assertEqual(rules.open_markers(slot(starting_missions=2, mission_gates=0), [], done), ([3], {}))
        ready, locked = rules.open_markers(slot(mission_gates=2), [], done)
        self.assertEqual((ready, locked), ([], {3: (names.CONTACT_ITEMS["lawyer"], 1)}))
        for gates in (0, 1, 2):     # with everything in hand the whole story can be played to its end
            owned = [gate] * 57 + [IDS[n] for n in names.CONTACT_ITEMS.values()] * 8
            done = 0
            for _ in range(57):
                ready, locked = rules.open_markers(slot(mission_gates=gates), owned, done)
                self.assertTrue(ready and not locked)
                done |= 1 << STORY[ready[-1]]
            self.assertTrue(rules.goal_reached(slot(goal=1), done))

    def test_what_else_a_marker_waits_for(self):
        first = names.contact_order("malibu")[0]
        self.assertEqual(rules.still_to_do(first, 0), "buy Malibu Club first")
        self.assertEqual(rules.still_to_do(first, 1 << rules.BOUGHT_BITS[41]), "")
        self.assertEqual(rules.still_to_do(3, 0), "")
        self.assertIn("seven businesses", rules.still_to_do(story.COLLECTOR, (1 << 768) - 1))
        cars = [i for i, c in enumerate(catalogue.CHECKS) if c.number in (24, 30, 74) and c.category == catalogue.STORY]
        others = (1 << 768) - 1 - (1 << STORY[51]) - sum(1 << i for i in cars)
        self.assertNotIn(51, rules.open_markers(slot(mission_gates=0), [], others)[0])
        for i in cars:
            self.assertIn(51, rules.open_markers(slot(mission_gates=0), [], others | 1 << i)[0])

    def test_only_steady_looks_count(self):
        a, b = box(refreshed=5), box(refreshed=6)
        self.assertEqual(rules.steady(a, 0b011, b, 0b111, 6), 0b011)
        self.assertEqual(rules.steady(None, 0b011, b, 0b111, 6), 0)
        self.assertEqual(rules.steady(a, 0b011, b, 0b111, 5), 0)    # the second look began during the same refresh
        for other in (box(refreshed=6, state=mailbox.STATE_MENU), box(refreshed=6, save_seed=5), box(refreshed=6, save_seed=0)):
            self.assertEqual(rules.steady(a, 0b011, other, 0b111, 6), 0)
            self.assertEqual(rules.steady(other._replace(refreshed=5), 0b011, b, 0b111, 6), 0)


class Messages(unittest.TestCase):
    def test_texts(self):
        self.assertEqual(rules.received("Uzi", "EVE", 0b010), "~w~You received ~^~Uzi ~w~from EVE")
        self.assertEqual(rules.received("$5,000"), "~w~You found your ~_~$5,000")
        self.assertEqual(rules.sent("Hook/Shot", "Link", flags=0b011), "~w~Sent ~]~Hook-Shot ~w~to Link")
        self.assertEqual(rules.sent("Uzi", flags=0b100), "~w~You found your ~`~Uzi")
        self.assertEqual(rules.sent("Hook/Shot", "Link", rules.COUNTER, 1), "~w~Sent ~]~Hook-Shot ~w~to Link")
        self.assertEqual(rules.sent("Hook/Shot", "Link", mailbox.TEXT_SUBTITLE), "~w~Sent ~_~Hook-Shot ~w~to Link")
        self.assertEqual(rules.sent("Uzi", "", rules.COUNTER, 6), "~w~You found your ~^~Uzi")
        self.assertEqual(rules.sent_many(7), "~w~Sent 7 items to other players")
        self.assertEqual(rules.sent_many(7, 2), "~w~Sent 7 items to other players and found 2 of your own")
        self.assertEqual(rules.sent_many(0, 6), "~w~You found 6 items of your own")
        self.assertEqual(rules.received_many(12, [("Progressive Mission", 1)] * 2 + [("Uzi", 2)]),
                         "~w~You received 12 items: ~]~Progressive Mission x2, ~^~Uzi")
        self.assertEqual(rules.death("", "EVE"), "Death link: EVE died")

    def test_places_of_texts(self):
        styles = {c.category: rules.text_style(names.BASE + c.code) for c in catalogue.CHECKS}
        self.assertEqual((styles[catalogue.STORY], styles[catalogue.PACKAGE], styles[catalogue.STREET_WEAPON], rules.text_style(5)),
                         (mailbox.TEXT_SUBTITLE, rules.COUNTER, rules.COUNTER, mailbox.TEXT_HELP))
        self.assertLessEqual(set(rules.TEXT_STYLES), set(styles))
        # the game's own copy of a large text has room for 128 letters, and its own first line is part of it
        self.assertLessEqual(max(len(rules.sent("x" * 99, who, rules.COUNTER)) for who in ("", "y" * 99)), 90)

    def test_cleaning(self):
        self.assertEqual(rules.clean('a~b"c^d/e;f*g_h<i>\x07\n\u200be\u0301', 99), "a-b'cd-e,fg h(i)e")
        self.assertEqual(rules.clean("Link\u2019s \u0141\u00f3d\u017a \u65e5\uff57", 99), "Link's Lodz ?w")
        self.assertEqual(rules.clean("^^", 99), "?")
        self.assertEqual(rules.clean("x" * 99, 7), "x" * 7)

    def test_length_and_codes(self):
        for letter in "x\u00e9~^%@#\u65e5\U0001f600\"/":
            name = letter * 500
            for text in (rules.received(name, name), rules.received(name), rules.sent(name, name), rules.sent_many(99999, 99999),
                         rules.sent(name, name, rules.COUNTER), rules.sent(name),
                         rules.sent(name, name, mailbox.TEXT_SUBTITLE), rules.sent(name, "", mailbox.TEXT_SUBTITLE),
                         rules.received_many(99999, [(name + str(i), i) for i in range(9)]), rules.death(name, name)):
                data = rules.message(text)
                self.assertEqual(len(data), mailbox.TEXT_SIZE)
                self.assertLess(len(text), mailbox.TEXT_SIZE)
                self.assertEqual(text.encode("ascii"), data.rstrip(b"\0"))
                self.assertEqual(CODES.sub("", text).count("~"), 0)
                self.assertNotRegex(text, "~[^~]~~", "the game does not look at the letter behind a code")
                self.assertLessEqual(set(CODES.sub("", text)), rules.DRAWABLE)


class PineClient(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.server = MockPineServer()
        self.server.__enter__()
        self.addCleanup(self.server.__exit__)
        self.link = pine.Pine(self.server.slot, timeout=1)
        self.addCleanup(self.link.close)

    async def test_reads_share_one_request(self):
        self.server.memory[0x1000:0x1010] = bytes(range(16))
        await self.link.connect()
        self.server.requests.clear()
        self.assertEqual(await self.link.read((0x1003, 9), (0x1000, 2)), [bytes(range(3, 12)), b"\0\1"])
        self.assertEqual(len(self.server.requests), 1)

    async def test_writes_change_nothing_else(self):
        await self.link.connect()
        self.server.memory[0x2000:0x2020] = b"\xff" * 32
        await self.link.write(0x2003, b"hello, vicecty")
        await self.link.write32(0x2014, 0x01020304)
        self.assertEqual(self.server.memory[0x2000:0x2020],
                         b"\xff" * 3 + b"hello, vicecty" + b"\xff" * 3 + b"\4\3\2\1" + b"\xff" * 8)
        with self.assertRaises(ValueError):
            await self.link.write(pine.RAM_SIZE - 1, b"ab")

    async def test_wire_format(self):
        self.assertEqual(pine.read_request([(0x347D34, 1)]), bytes.fromhex("00347d3400"))
        self.assertEqual(pine.write_request(0x400000, bytes.fromhex("78563412")), bytes.fromhex("060000400078563412"))

    async def test_game_and_no_game(self):
        await self.link.connect()
        self.assertEqual(await self.link.game(), ("Mock Game", "SLUS-20552"))
        self.server.status = SHUTDOWN
        self.assertIsNone(await self.link.game())
        with self.assertRaises(pine.PineRefused):
            await self.link.read((0, 4))
        self.assertTrue(self.link.connected)

    async def test_lost_link_can_be_opened_again(self):
        await self.link.connect()
        for fault in ({"hang_up_after": 1, "silent_replies": 1}, {"silent_replies": 1}, {"raw_replies": [b"\0" * 9]},
                      {"raw_replies": [b"\x06\0\0\0\0\0"]}):
            for name, value in fault.items():
                setattr(self.server, name, value)
            with self.assertRaises(pine.PineError, msg=fault):
                await self.link.read((0x1000, 4))
            self.assertFalse(self.link.connected)
            await self.link.connect()
            self.assertEqual(await self.link.read((0x1000, 4)), [bytes(4)])

    async def test_nobody_there_or_busy(self):
        with self.assertRaises(pine.PineError):
            await pine.Pine(free_port(), timeout=1).connect()
        await self.link.connect()
        second = pine.Pine(self.server.slot, timeout=0.3)
        with self.assertRaises(pine.PineError):
            await second.connect()
        self.assertFalse(second.connected)


class Files(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = folder.name
        self.patch = patchfile.GtaVcPatch(os.path.join(self.folder, "AP_1_P1_Tommy.apgtavc"), 1, "Tommy",
                                          "localhost:1", choices())
        self.patch.write()
        self.image = os.path.join(self.folder, "AP_1_P1_Tommy.iso")

    def test_patch_file(self):
        again = patchfile.read_patch(self.patch.path)
        self.assertEqual((again.choices, again.player, again.player_name, again.server), (choices(), 1, "Tommy", "localhost:1"))
        with zipfile.ZipFile(self.patch.path) as z:
            self.assertEqual(json.loads(z.read("archipelago.json"))["patch_file_ending"], ".apgtavc")
            self.assertEqual(build.Settings.from_json(z.read("choices-1.json").decode()), choices())

    def test_seed_key(self):
        def key(seed="123", player=1, order=(1, 2), item=7):
            spot = SimpleNamespace(player=1, address=5, item=SimpleNamespace(player=2, code=item))
            event = SimpleNamespace(player=1, address=None, item=SimpleNamespace(player=1, code=None))
            multiworld = SimpleNamespace(seed_name=seed, get_filled_locations=lambda: [event, spot])
            return patchfile.make_seed_key(SimpleNamespace(multiworld=multiworld, player=player,
                                                           mission_order=dict(enumerate(order))))

        self.assertRegex(key(), r"^[0-9a-f]{20}$")
        self.assertEqual(key(), key())
        self.assertEqual(len({key(), key(seed="124"), key(player=2), key(order=(2, 1)), key(item=8)}), 5)
        self.assertTrue(all(0 < patchfile.seed_mark(f"{n}") < 1 << 31 for n in range(1000)))

    def test_choices_are_checked(self):
        good = json.loads(choices().to_json())
        for wrong in ({"seed": "a b"}, {"seed": "../x"}, {"seed_mark": 0}, {"seed_mark": 1 << 31}, {"order": {"15": 15}},
                      {"gate_mode": 5}, {"free_slots": 0}, {"hud_colours": "green"}, {"traffic": 1}, {"unknown": 1},
                      {"paid_categories": ["x"]}, {"rainbow_speed": 0}):
            with self.assertRaises(ValueError, msg=wrong):
                build.Settings.from_json(json.dumps({**good, **wrong}))
        old = {k: v for k, v in good.items() if k != "collectible_items"}       # version 0.3.0
        self.assertEqual(build.Settings.from_json(json.dumps({**old, "packages_anywhere": True})).collectible_items, [])
        with zipfile.ZipFile(self.patch.path, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("archipelago.json", json.dumps(self.patch.get_manifest()))
            z.writestr("choices-1.json", " " * (patchfile.MAX_SIZE + 1))
        with self.assertRaisesRegex(Exception, "too large"):
            patchfile.read_patch(self.patch.path)

    def test_launcher_entry(self):
        from worlds.LauncherComponents import identify
        self.assertEqual(identify("x.apgtavc")[1].display_name, "GTA Vice City PS2 Client")
        self.assertTrue(callable(launch_client))
        self.assertNotIn("kivy", sys.modules)

    def test_iso_check(self):
        small = os.path.join(self.folder, "x.iso")
        with open(small, "wb") as f:
            f.write(b"abc")
        with self.assertRaisesRegex(ValueError, "not a plain .iso"):
            IsoFile.validate(small)
        options = GtaVcSettings()
        options.iso_file = IsoFile(small)
        with self.assertRaisesRegex(launch.Problem, "/patch"):
            launch.original_disc(options)
        with mock.patch.object(settings, "no_gui", True), self.assertRaisesRegex(launch.Problem, "iso_file"):
            launch.original_disc(options)

    @unittest.skipUnless(ISO, "GTAVC_ISO not set")
    def test_real_iso_check_is_quick(self):
        start = time.perf_counter()
        IsoFile.validate(ISO)
        self.assertLess(time.perf_counter() - start, 2)

    def make(self, **more):
        """make_image with stand-ins for the disc and the patcher."""
        source = os.path.join(self.folder, "original.iso")
        with open(source, "wb") as f:
            f.write(bytes(4096))
        self.copies = getattr(self, "copies", 0)

        def copy(src, dst, files, identity, overwrite, progress):
            self.copies += 1
            for i in range(1, 11):
                progress(i, 10)
            with open(dst, "wb") as f:
                f.write(files["SLUS_205.52"])

        def build_files(_, choices, *more):
            self.marks = getattr(self, "marks", []) + [choices.seed_mark]
            return {"SLUS_205.52": b"\1\0\0\0\2\0\0\x80x"}

        self.said = []
        with mock.patch.object(launch, "patch_iso", copy), mock.patch.object(launch, "Disc"), \
                mock.patch.object(launch.build, "build", build_files), \
                mock.patch.object(launch, "original_disc", lambda _: source):
            return launch.make_image(self.patch, None, self.folder, more.pop("version", "1"), self.said.append, **more)

    def test_image_is_made_once(self):
        self.assertEqual(self.make(), (self.image, 0x80000003))
        self.assertTrue(any("100%" in s for s in self.said))
        self.assertEqual(self.make(), (self.image, 0x80000003))
        self.assertEqual(self.copies, 1)
        self.make(force=True)
        self.assertEqual(self.copies, 2)
        self.patch.choices.seed = "another"
        self.make()
        self.assertEqual(self.copies, 3)
        with open(self.image, "ab") as f:
            f.write(b"!")
        self.make()
        self.assertEqual(self.copies, 4)

    def test_a_started_game_keeps_its_image(self):
        self.make()
        self.assertEqual(self.make(version="2"), (self.image, 0x80000003))
        self.assertEqual(self.copies, 1)
        self.assertIn("/patch", self.said[0])
        self.make(version="2", force=True)
        self.assertEqual(self.copies, 2)
        self.make(version="2")
        self.assertEqual((self.copies, self.said), (2, []))
        self.assertEqual(len(set(self.marks)), 2)       # and saves of its own

    def test_two_clients_make_one_image(self):
        lock = self.image + ".lock"
        open(lock, "w").close()
        with self.assertRaisesRegex(launch.Problem, "already making"):
            self.make()
        os.utime(lock, (1, 1))  # left behind long ago
        self.make()
        self.assertFalse(os.path.exists(lock))

    def test_a_bad_disc_is_asked_for_again(self):
        options = GtaVcSettings()
        options.iso_file = IsoFile("bad.iso")
        source = os.path.join(self.folder, "bad.iso")
        open(source, "w").close()
        with mock.patch.object(launch, "original_disc", lambda _: source), \
                mock.patch.object(launch, "Disc", side_effect=launch.IsoError("a bad dump")), \
                self.assertRaisesRegex(launch.Problem, "a bad dump.*choose another"):
            launch.make_image(self.patch, options, self.folder, "1", print)
        self.assertEqual(vars(options).get("iso_file"), GtaVcSettings.iso_file)

    def test_reasons_not_to_make_it(self):
        with open(self.image, "wb") as f:
            f.write(b"the player's own file")
        with self.assertRaisesRegex(launch.Problem, "did not make"):
            self.make()
        os.remove(self.image)
        with mock.patch.object(launch.shutil, "disk_usage", return_value=mock.Mock(free=1 << 20)), \
                self.assertRaisesRegex(launch.Problem, "not enough free space"):
            self.make()
        with self.assertRaises(launch.Stopped):
            self.make(stop=lambda: True)

    @unittest.skipUnless(sys.platform == "win32", "Windows only")
    def test_image_in_use(self):
        self.make()
        with open(self.image, "rb"), self.assertRaisesRegex(launch.Problem, "in use"):
            self.make(force=True)

    def test_output_folder_when_the_first_is_read_only(self):
        other = os.path.join(self.folder, "output")
        with mock.patch.object(launch, "writable", return_value=False):
            self.assertEqual(launch.image_path(self.patch.path, other), os.path.join(other, "AP_1_P1_Tommy.iso"))
        self.assertTrue(os.path.isdir(other))

    def test_game_settings(self):
        portable, documents = os.path.join(self.folder, "portable"), os.path.join(self.folder, "documents")
        for folder in (portable, os.path.join(documents, "PCSX2", "inis")):
            os.makedirs(folder)
        exe = os.path.join(portable, "pcsx2-qt.exe")
        name = os.path.join("gamesettings", "SLUS-20552_00ABCDEF.ini")
        with mock.patch.object(launch, "documents_folder", return_value=documents), \
                mock.patch.dict(os.environ, {"XDG_CONFIG_HOME": documents}):
            self.assertEqual(launch.game_settings(exe, 0xABCDEF, 28011, True), os.path.join(documents, "PCSX2", name))
            open(os.path.join(portable, "portable.ini"), "w").close()
            self.assertEqual(launch.game_settings(exe, 0xABCDEF, 28011, True), os.path.join(portable, name))
            self.assertEqual(launch.game_settings(exe, 0xABCDEF, 28011, False), os.path.join(portable, name))
            with open(os.path.join(portable, name)) as f:
                self.assertEqual(f.read(), "[EmuCore]\nEnablePINE = true\nPINESlot = 28011\n")
            self.assertEqual(launch.game_settings(exe, 0xABCDEF, 28012, True), os.path.join(portable, name))
            with open(os.path.join(portable, name), "r+") as f:
                self.assertEqual(f.read(), "[EmuCore]\nEnablePINE = true\nPINESlot = 28012\n\n"
                                           "[EmuCore/GS]\nAspectRatio = 16:9\n")
                f.write("mine")
            self.assertIsNone(launch.game_settings(exe, 0xABCDEF, 28011, True))
            with open(os.path.join(portable, name)) as f:
                self.assertTrue(f.read().endswith("mine"))
        with mock.patch.object(launch, "documents_folder", return_value=self.folder), \
                mock.patch.dict(os.environ, {"XDG_CONFIG_HOME": self.folder}):
            self.assertIsNone(launch.game_settings("", 1, 28011, True))

    def test_start_is_plain(self):
        with mock.patch.object(launch.subprocess, "Popen") as popen:
            launch.start_pcsx2(os.path.join(self.folder, "pcsx2-qt.exe"), self.image)
        self.assertEqual(popen.call_args.args[0], [os.path.join(self.folder, "pcsx2-qt.exe"), self.image])
        self.assertNotIn("shell", popen.call_args.kwargs)
        with self.assertRaisesRegex(launch.Problem, "yourself"):
            launch.start_pcsx2(os.path.join(self.folder, "missing.exe"), self.image)

    @unittest.skipUnless(ISO and BIG_TEMP, "GTAVC_ISO and GTAVC_TEMP not set")
    def test_real_image(self):
        from worlds.gtavc_ps2.patching.iso_patcher import read_file
        self.patch.path = os.path.join(BIG_TEMP, "client_test.apgtavc")
        options, said = GtaVcSettings(), []
        options.iso_file = IsoFile(ISO)
        options._changed = False
        image = os.path.join(BIG_TEMP, "client_test.iso")
        try:
            made = launch.make_image(self.patch, options, BIG_TEMP, "1", said.append)
            code = read_file(image, program.PROGRAM)
            self.assertEqual((made.path, made.crc), (os.path.abspath(image), launch.game_crc(code)))
            self.assertEqual(mailbox.unpack_config(code[code.index(mailbox.CONFIG_MAGIC):][:mailbox.CONFIG.size]),
                             (mailbox.CONFIG_MAGIC, mailbox.CONFIG_FORMAT, patchfile.seed_mark(KEY + " 1"), KEY, FIRST))
            start = time.perf_counter()
            self.assertEqual(launch.make_image(self.patch, options, BIG_TEMP, "1", said.append), made)
            self.assertLess(time.perf_counter() - start, 1)
        finally:
            for path in (image, image + ".json"):
                if os.path.exists(path):
                    os.remove(path)


class Context(unittest.IsolatedAsyncioTestCase):
    """The client without a server: what it says and what it refuses to do."""

    async def asyncSetUp(self):
        self.patch = patchfile.GtaVcPatch("x.apgtavc", 1, "Tommy", "", choices())
        self.options = SimpleNamespace(pine_slot=free_port(), pcsx2_path="", start_pcsx2=True)
        self.ctx = context.GtaVcContext(None, None, self.patch, self.options)
        self.ctx.pine.timeout = 0.2
        self.addCleanup(self.ctx.pine.close)
        self.addCleanup(self.ctx.keep_alive_task.cancel)

    def game(self, **attributes):
        server = MockPineServer(self.options.pine_slot)
        for name, value in attributes.items():
            setattr(server, name, value)
        server.__enter__()
        self.addCleanup(server.__exit__)
        return server

    async def test_pine_hint_comes_once(self):
        with self.assertLogs("Client") as log:
            for _ in range(2):
                with self.assertRaises(pine.PineError):
                    await self.ctx.look()
                self.ctx.no_answer()
            self.ctx.hint_at = 0
            self.ctx.no_answer()
            self.ctx.no_answer()
        self.assertEqual(len(log.output), 2)
        self.assertIn("Waiting for PCSX2", log.output[0])
        for word in ("Settings > Advanced", "PINE Settings", str(self.options.pine_slot)):
            self.assertIn(word, log.output[1])

    def put(self, server, seed, form=mailbox.CONFIG_FORMAT, version=mailbox.VERSION, magic=mailbox.MAGIC, **values):
        """A game that is ready, as the mailbox shows it."""
        config = mailbox.CONFIG.pack(mailbox.CONFIG_MAGIC, form, 77, seed.encode(), FIRST)
        words = list(box(magic=magic, version=version, **values))
        words[mailbox.SEED] = seed.encode()
        server.memory[mailbox.ADDON:mailbox.ADDON + len(config)] = config
        server.memory[mailbox.ADDRESS:mailbox.ADDRESS + mailbox.HEADER.size] = mailbox.HEADER.pack(*words)

    def now(self, server):
        return mailbox.unpack_mailbox(bytes(server.memory[mailbox.ADDRESS:mailbox.ADDRESS + mailbox.HEADER.size]))

    def item_text(self, server):
        start = mailbox.ADDRESS + mailbox.ITEM_TEXT
        return bytes(server.memory[start:start + mailbox.TEXT_SIZE]).split(b"\0")[0].decode()

    async def test_which_game_is_running(self):
        server = self.game(serial="SLUS-21736", title="Another Game")

        async def said():
            await self.ctx.look()
            self.assertEqual(sum(0x04 <= r[0] <= 0x07 for r in server.requests if r), 0)
            return self.ctx.status

        self.assertIn("Another Game (SLUS-21736)", await said())
        server.serial = "SLUS-20552"
        self.assertEqual(await said(), "Grand Theft Auto: Vice City is starting.")
        self.ctx.unready_since -= context.BOOT_TIME
        self.assertIn("not an ISO made for Archipelago", await said())
        self.put(server, KEY, magic=0)      # the add-on has not run yet, which can take a while
        self.assertEqual(await said(), "Grand Theft Auto: Vice City is starting.")
        self.put(server, KEY, version=mailbox.VERSION + 1)
        self.assertIn("another version", await said())
        self.put(server, KEY, form=mailbox.CONFIG_FORMAT + 1)
        self.assertIn("another version", await said())
        self.put(server, KEY)
        self.assertIn("Connect to the Archipelago server", await said())
        self.assertFalse(self.ctx.playing)
        self.ctx.slot_data = slot(seed_key="other")
        self.assertIn("another seed or player than the slot", await said())
        self.ctx.slot_data = slot()
        self.assertEqual(await said(), "Connected to Grand Theft Auto: Vice City.")  # still no write: no items yet
        self.ctx.patch.choices.seed = "third"
        self.assertIn("another seed or player", await said())
        server.status = SHUTDOWN
        with self.assertRaises(pine.PineRefused):
            await self.ctx.look()

    async def test_link_is_free_for_the_right_client(self):
        server = self.game()
        self.put(server, "another")
        self.assertEqual(await self.ctx.look(), context.RETRY_PAUSE)
        self.assertIn("another seed or player", self.ctx.status)
        self.assertFalse(self.ctx.pine.connected)
        self.assertTrue(self.ctx.pcsx2_open)
        other = pine.Pine(self.options.pine_slot, timeout=1)
        self.addCleanup(other.close)
        await other.connect()
        self.assertEqual((await other.read((mailbox.ADDRESS, 4)))[0], mailbox.MAGIC.to_bytes(4, "little"))
        other.close()
        self.put(server, KEY)
        await self.ctx.look()
        self.assertTrue(self.ctx.pine.connected)

    def enter(self, *items):
        from NetUtils import NetworkItem, NetworkSlot, SlotType
        ctx = self.ctx
        ctx.slot_data, ctx.me, ctx.online = slot(seed_key=self.key), 1, True
        ctx.player_names = {0: "Archipelago", 1: "Tommy", 2: "EVE"}
        ctx.slot_info = {1: NetworkSlot("Tommy", names.GAME, SlotType.player), 2: NetworkSlot("EVE", names.GAME, SlotType.player)}
        ctx.patch.choices.seed = self.key
        ctx.received = [NetworkItem(IDS[name], place, player, flags) for name, place, player, flags in items]

    key = KEY

    async def test_items_go_one_after_the_other(self):
        self.key = "items"
        server = self.game()
        self.enter((names.PROGRESSIVE, context.STARTING_ITEM, 0, 1), ("Uzi", 9, 2, 0), ("Wanted Level Trap", 8, 1, 4))
        for state in (mailbox.STATE_MENU, mailbox.STATE_BUSY):
            self.put(server, self.key, state=state)
            self.assertEqual(await self.ctx.look(), context.LOOK_PAUSE)
            self.assertEqual(self.now(server).item_put, 0)
        for number, order, text in ((1, (names.ADD, GATE, 0), ""), (2, (names.WEAPON, 23, 240), "~w~You received ~_~Uzi ~w~from EVE"),
                                    (3, (names.WANTED, 3, 0), "~w~You found your ~`~Wanted Level Trap")):
            self.put(server, self.key, items=number - 1, item_put=number - 1, state=mailbox.STATE_MISSION)
            self.assertEqual(await self.ctx.look(), context.QUICK_PAUSE)
            now = self.now(server)
            self.assertEqual((now.item_put, (now.item_kind, now.item_value, now.item_extra)), (number, order))
            self.assertEqual(self.item_text(server), text)
            writes = len(server.requests)
            await self.ctx.look()       # not written again while the game has not taken it
            self.assertEqual(sum(0x04 <= r[0] <= 0x07 for r in server.requests[writes:]), 0)
        self.put(server, self.key, items=3, item_put=3)
        self.assertEqual(await self.ctx.look(), context.LOOK_PAUSE)
        self.assertEqual(context.HandedOver().get(self.key), 3)
        # An older save, or a new game: what counts comes again, without a word. No second trap.
        for number, order in ((1, (names.ADD, GATE, 0)), (2, (names.WEAPON, 23, 240)), (3, (0, 0, 0))):
            self.put(server, self.key, items=number - 1, item_put=0)
            await self.ctx.look()
            now = self.now(server)
            self.assertEqual((now.item_put, (now.item_kind, now.item_value, now.item_extra)), (number, order))
            self.assertEqual(self.item_text(server), "")

    async def test_what_an_older_client_left_is_not_taken(self):
        """The window may still hold item 1 of another list, for example after the host began again."""
        self.key = "leftover"
        server = self.game()
        self.enter(("Uzi", 9, 2, 0))
        self.put(server, self.key, item_put=1, item_kind=names.WANTED, item_value=3, state=mailbox.STATE_BUSY)
        await self.ctx.look()
        self.put(server, self.key, item_put=1, item_kind=names.WANTED, item_value=3)
        await self.ctx.look()
        self.assertEqual((self.now(server).item_kind, self.now(server).item_put), (names.WEAPON, 1))

    async def test_many_items_share_a_message(self):
        self.key = "many"
        server = self.game()
        self.enter((names.PROGRESSIVE, context.STARTING_ITEM, 0, 1), *[("$500", 9, 2, 0)] * 4, (names.PROGRESSIVE, 9, 2, 1),
                   (names.PROGRESSIVE, 9, 1, 1), ("Uzi", 9, 2, 0))
        texts = []
        for done in range(8):
            self.put(server, self.key, items=done)
            await self.ctx.look()
            texts.append(self.item_text(server))
        self.assertEqual(texts, [""] * 7 + ["~w~You received 7 items: ~]~Progressive Mission x2"])
        self.put(server, self.key, items=8)
        await self.ctx.look()
        for done in range(3, 8):  # an older save gets them again, without a word
            self.put(server, self.key, items=done)
            await self.ctx.look()
            self.assertEqual(self.item_text(server), "", done)
        self.enter(*[("$500", 9, 2, 0)] * 9)
        self.put(server, self.key, items=8)
        await self.ctx.look()
        self.assertEqual(self.item_text(server), "~w~You received ~_~$500 ~w~from EVE")

    async def test_other_messages(self):
        self.key = "words"
        server = self.game()
        self.enter()
        self.ctx.sent = [(5, "Uzi", "EVE", 0b010)] * 2
        self.ctx.words = [(mailbox.TEXT_HELP, "first")]
        seen = []
        for put in range(4):
            self.put(server, self.key, text_put=put, text_got=put)
            self.ctx.next_text = 0
            await self.ctx.look()
            if self.now(server).text_put != put:
                start = mailbox.ADDRESS + mailbox.TEXT
                seen.append(bytes(server.memory[start:start + mailbox.TEXT_SIZE]).split(b"\0")[0].decode())
        self.assertEqual(seen, ["first"] + ["~w~Sent ~^~Uzi ~w~to EVE"] * 2)
        self.ctx.sent = [(5, "Uzi", "EVE", 0b010)] * 9
        self.put(server, self.key, text_put=4, text_got=3)      # the game has not taken the last one yet
        await self.ctx.look()
        self.assertEqual(len(self.ctx.sent), 9)
        self.put(server, self.key, text_put=4, text_got=4)
        await self.ctx.look()
        self.assertEqual((len(self.ctx.sent), self.now(server).text_put), (0, 5))

    async def test_sent_items_under_what_the_game_says(self):
        self.key = "styles"
        server = self.game()
        self.enter()
        await self.ctx.look()
        place = {c.category: names.BASE + c.code for c in catalogue.CHECKS}
        story, package, street = place[catalogue.STORY], place[catalogue.PACKAGE], place[catalogue.PACKAGE_REWARD]
        from NetUtils import NetworkItem
        self.ctx.slot, self.ctx.playing = 1, True
        item = IDS["$500"]
        for location, receiver, finder in ((story, 2, 1), (package, 1, 1), (street, 1, 1), (street, 2, 1), (package, 1, 2)):
            self.ctx.on_package("PrintJSON", {"type": "ItemSend", "receiving": receiver, "item": NetworkItem(item, location, finder, 0)})
        self.assertEqual(self.ctx.own_finds, {package})
        seen = []
        for put in range(4):
            self.put(server, self.key, text_put=put, text_got=put)
            await self.ctx.look()       # a text at another place does not wait for the last one
            start = mailbox.ADDRESS + mailbox.TEXT
            seen.append((self.now(server).text_put, self.now(server).text_style,
                         bytes(server.memory[start:start + mailbox.TEXT_SIZE]).split(b"\0")[0].decode()))
        self.assertEqual(seen[:3], [(1, mailbox.TEXT_SUBTITLE, "~w~Sent ~_~$500 ~w~to EVE"), (2, rules.COUNTER, "~w~You found your ~_~$500"),
                                    (3, mailbox.TEXT_HELP, "~w~Sent ~_~$500 ~w~to EVE")])
        self.enter(("$500", package, 1, 0), ("$500", street, 1, 0))
        self.ctx.own_finds = {package}
        for done, expected in ((0, ""), (1, "~w~You found your ~_~$500")):
            self.put(server, self.key, items=done)
            await self.ctx.look()
            self.assertEqual(self.item_text(server), expected)

    async def test_collectibles_are_counted(self):
        """The game's own words for a collectible, with the number of received ones, whoever found it and wherever."""
        self.key = "collectibles"
        server = self.game()
        place = {c.category: names.BASE + c.code for c in catalogue.CHECKS}
        story, street = place[catalogue.STORY], place[catalogue.STREET_ITEM]
        for collectible in catalogue.COLLECTIBLES:
            thing, code = collectible.item, IDS[collectible.item]
            self.enter((thing, street, 2, 1), ("$500", street, 2, 0), (thing, story, 1, 1), (thing, street, 1, 0))
            self.ctx.counted, self.ctx.window, self.ctx.words, self.ctx.handed = -1, None, [], 0
            self.ctx.slot, self.ctx.playing = 1, True
            from NetUtils import NetworkItem
            self.ctx.on_package("PrintJSON", {"type": "ItemSend", "receiving": 1, "item": NetworkItem(code, story, 1, 1)})
            self.assertEqual((self.ctx.sent, self.ctx.own_finds), ([], set()))      # the item brings its own message
            seen = []
            for done in range(4):
                self.put(server, self.key, items=done, text_put=1, text_got=0)
                await self.ctx.look()
                await self.ctx.look()       # the same item once more: no second message
                self.assertEqual(bool(self.item_text(server)), done == 1)
                seen += self.ctx.words
                self.ctx.words = []
            many = collectible.count
            self.assertEqual(seen, [
                (rules.COUNTER, f"~]~{thing} ~w~1 of {many} from EVE"), (mailbox.TEXT_SUBTITLE, f"~w~You found your ~]~{thing}~w~: 2 of {many}"),
                (rules.COUNTER, f"~w~You found your ~_~{thing}~w~: 3 of {many}")])
            self.assertEqual(rules.collected([code] * (many + 5), many + 4, "EVE"), f"~_~{thing} ~w~{many} of {many} from EVE")
            self.assertEqual(rules.item_order(code, 0), rules.Order(names.COLLECT, catalogue.COLLECTIBLES.index(collectible), many))
            self.assertEqual(rules.item_order(code, 0, repeated=True), rules.item_order(code, 0))       # an older save gets them again

    async def test_a_lot_of_collectibles_share_a_message(self):
        self.key = "many collectibles"
        server = self.game()
        thing = catalogue.COLLECTIBLES[0].item
        self.enter(*[(thing, 5, 2, 1)] * 30)
        texts = []
        for done in range(30):
            self.put(server, self.key, items=done)
            await self.ctx.look()
            texts.append(self.item_text(server))
        self.assertEqual(texts, [""] * 29 + [f"~w~You received 30 items: ~]~{thing} x30"])
        self.assertEqual(self.ctx.words, [])

    async def test_widescreen_follows_the_game(self):
        self.key = "wide"
        server = self.game()
        self.enter()
        self.ctx.image = launch.Image("the.iso", 5)
        with mock.patch.object(context, "game_settings", return_value="a file") as told:
            for wide in (0, 1, 1, 0):
                self.put(server, self.key, wide=wide)
                await self.ctx.look()
        self.assertEqual([call.args[1:] for call in told.call_args_list], [(5, self.ctx.pine.slot, True), (5, self.ctx.pine.slot, False)])
        self.assertEqual(self.ctx.handed_file.get(self.key + context.WIDE_FILE), 0)
        self.put(server, self.key, wide=1)
        with self.assertLogs("Client") as log:
            await self.ctx.look()       # PCSX2's own settings cannot be found: the player is told what to do
        self.assertIn("16:9", str(log.output))
        self.assertEqual(self.ctx.handed_file.get(self.key + context.WIDE_FILE), 1)

    async def test_loaded_state_is_no_death(self):
        server, died = self.game(), []
        self.enter()
        self.ctx.tags = {"DeathLink"}

        async def send(text):
            died.append(text)

        self.ctx.send_death = send
        for frames, deaths, expected in ((100, 1, 0), (160, 2, 1), (90000, 5, 1), (90060, 6, 2), (500, 9, 2), (560, 9, 2)):
            self.put(server, KEY, frames=frames, deaths=deaths, refreshed=frames)
            await self.ctx.look()
            self.assertEqual(len(died), expected, (frames, deaths))
        self.assertEqual(died[0], "Tommy was wasted in Vice City.")

    async def test_received_deaths(self):
        server = self.game()
        self.enter()
        self.ctx.tags = {"DeathLink"}
        self.ctx.on_deathlink({"time": 1, "source": "EVE"})     # nobody plays yet
        self.put(server, KEY)
        await self.ctx.look()
        self.assertEqual(self.now(server).kill_put, 0)
        for state, before, expected in ((mailbox.STATE_FREE, 3, 4), (mailbox.STATE_BUSY, 3, 4), (mailbox.STATE_MENU, 3, 3)):
            self.ctx.on_deathlink({"time": 1, "source": "EVE", "cause": "EVE fell"})
            self.put(server, KEY, kill_put=before, kill_got=before, state=state)
            await self.ctx.look()
            self.assertEqual(self.now(server).kill_put, expected)
        self.ctx.on_deathlink({"time": 1, "source": "EVE"})
        self.put(server, KEY, kill_put=5, kill_got=4)           # one is on its way already
        await self.ctx.look()
        self.assertEqual(self.now(server).kill_put, 5)

    async def test_a_failed_report_does_not_end_the_watch(self):
        async def broken():
            raise KeyError("goal")

        self.ctx.report = broken
        with self.assertLogs("Client") as log:
            watcher = asyncio.create_task(self.ctx.watch_game())
            await asyncio.wait_for(self.ctx.first_look.wait(), 5)
            await asyncio.sleep(0.05)
            self.assertFalse(watcher.done())
            watcher.cancel()
        self.assertIn("could not be sent", str(log.output))

    async def test_commands(self):
        command, said = context.GtaVcCommands(self.ctx), []
        command.output = said.append
        self.assertFalse(command._cmd_missions())
        self.assertFalse(command._cmd_pine("abc"))
        self.assertFalse(command._cmd_pine("80"))
        with self.assertLogs("Client"):
            self.assertTrue(command._cmd_pine("28055"))
        self.assertEqual(self.ctx.pine.slot, 28055)
        self.enter()
        self.ctx.progress[KEY] = 1 << STORY[2] | 1 << STORY[3] | 1 << STORY[4]
        said.clear()
        self.assertTrue(command._cmd_missions())
        self.assertEqual(said[0], "Story missions passed: 3 of 57")
        self.assertIn(f"Locked: {catalogue.story_check(5)} (needs 1 more Progressive Mission)", said)

    async def test_counts_are_kept_apart(self):
        kept = context.HandedOver()
        kept.set("one", 3)
        kept.set("two", 5)
        self.assertEqual([context.HandedOver().get(k) for k in ("one", "two", "three")], [3, 5, 0])
        with self.assertLogs("Client"):
            kept.set("../four", 1)
        self.assertEqual(kept.get("../four"), 0)

    async def run_launch(self, **changes):
        self.options.__dict__.update(changes)
        self.ctx.pcsx2 = self.options.pcsx2_path
        self.ctx.first_look.set()
        with self.assertLogs("Client") as log, \
                mock.patch.object(launch, "make_image", **self.made) as make, \
                mock.patch.object(launch, "game_settings", return_value=None) as wide, \
                mock.patch.object(launch, "start_pcsx2") as start:
            await launch.make_and_start(self.ctx)
        self.assertFalse(self.ctx.building)
        self.assertNotIn("Traceback", str(log.output))
        self.assertEqual(make.call_count, 1)
        return start.call_args_list, wide.call_args_list, " ".join(log.output)

    async def test_starting_pcsx2(self):
        self.made = {"return_value": launch.Image("the.iso", 5)}
        started, wide, said = await self.run_launch()
        self.assertEqual((started, wide), ([], [mock.call("", 5, self.options.pine_slot, False)]))
        self.assertIn("Open the ISO in PCSX2", said)
        exe = os.path.abspath(sys.executable)  # any file that exists; it is never run
        started, _, said = await self.run_launch(pcsx2_path=exe)
        self.assertEqual(started, [mock.call(exe, "the.iso")])
        self.assertEqual((await self.run_launch(start_pcsx2=False))[0], [])
        self.game()
        await self.ctx.look()
        started, _, said = await self.run_launch(start_pcsx2=True)
        self.assertEqual(started, [])
        self.assertIn("already open", said)
        self.made = {"side_effect": launch.Problem("Make some room")}
        self.assertIn("Make some room", (await self.run_launch())[2])


# ---- the real client, a real server and a fake game ----

def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def wait_for(what, check, seconds=15):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        result = check()
        if result:
            return result
        time.sleep(0.05)
    raise AssertionError(f"waited {seconds} seconds in vain for: {what}")


class Program:
    """A process of Archipelago whose output is kept."""

    def __init__(self, code, *args):
        self.process = subprocess.Popen(
            [sys.executable, "-B", "-X", "utf8", "-u", "-c", code, AP, HOME.name, *map(str, args)], cwd=HOME.name,
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf8")
        self.lines = []
        self.reader = threading.Thread(target=self._listen, daemon=True)
        self.reader.start()

    def _listen(self):
        for line in self.process.stdout:
            self.lines.append(line.rstrip())

    @property
    def output(self):
        return "\n".join(self.lines)

    def say(self, text):
        self.process.stdin.write(text + "\n")
        self.process.stdin.flush()

    def wait(self, seconds=20):
        return self.process.wait(seconds)

    def stop(self):
        if self.process.poll() is None:
            self.process.kill()
        self.process.wait()
        self.process.stdin.close()
        self.reader.join(5)
        self.process.stdout.close()


class Person(threading.Thread):
    """A bare connection to the server, for the other player and for looking at our own slot."""

    def __init__(self, port, name, tags):
        super().__init__(daemon=True)
        self.address, self.name_, self.tags = f"ws://127.0.0.1:{port}", name, tags
        self.packets, self.outbox, self.ready = [], queue.Queue(), threading.Event()
        self.checked, self.closing = set(), False
        self.start()
        if not self.ready.wait(20):
            raise AssertionError(f"{name} could not connect")

    def run(self):
        asyncio.run(self.talk())

    async def talk(self):
        while True:
            try:
                ws = await websockets.connect(self.address, max_size=None, ping_interval=None)
                break
            except OSError:
                await asyncio.sleep(0.2)
        await ws.send(json.dumps([dict(
            cmd="Connect", password=None, game=names.GAME, name=self.name_, uuid=self.name_ + str(self.tags),
            tags=self.tags, items_handling=0, slot_data=True,
            version={"major": 0, "minor": 6, "build": 8, "class": "Version"})]))
        while not self.closing:
            while not self.outbox.empty():
                await ws.send(json.dumps([self.outbox.get()]))
            try:
                packets = json.loads(await asyncio.wait_for(ws.recv(), 0.05))
            except asyncio.TimeoutError:
                continue
            except websockets.ConnectionClosed:
                return
            for p in packets:
                self.packets.append(p)
                if p["cmd"] == "Connected":
                    self.slot, self.slot_data = p["slot"], p["slot_data"]
                    self.checked.update(p["checked_locations"])
                    self.all = p["checked_locations"] + p["missing_locations"]
                    self.ready.set()
                elif p["cmd"] == "RoomUpdate":
                    self.checked.update(p.get("checked_locations", ()))
        await ws.close()

    def send(self, **packet):
        self.outbox.put(packet)

    def scout(self):
        """Every location of this slot: {location: (item, player)}"""
        self.send(cmd="LocationScouts", locations=self.all, create_as_hint=0)
        reply = wait_for("scouts", lambda: [p for p in self.packets if p["cmd"] == "LocationInfo"])[0]
        self.flags = {i["location"]: i["flags"] for i in reply["locations"]}
        return {i["location"]: (i["item"], i["player"]) for i in reply["locations"]}

    def got(self, cmd, **fields):
        return [p for p in self.packets if p["cmd"] == cmd and all(p.get(k) == v for k, v in fields.items())]

    def close(self):
        self.closing = True
        self.join(5)


class Session(unittest.TestCase):
    """One long evening, with every kind of trouble."""

    def start(self, kind, *args):
        program = Program(kind, *args)
        self.addCleanup(program.stop)
        return program

    def start_server(self):
        return self.start(RUN_SCRIPT, os.path.join(AP, "MultiServer.py"), self.seed, "--host", "127.0.0.1",
                          "--port", self.port)

    def start_client(self):
        return self.start(RUN_CLIENT, self.patch, "--nogui", "--connect", f"127.0.0.1:{self.port}")

    def person(self, name, *tags):
        person = Person(self.port, name, list(tags))
        self.addCleanup(person.close)
        return person

    def generate(self):
        players, output = os.path.join(HOME.name, "players"), os.path.join(HOME.name, "output")
        os.makedirs(players)
        common = {"death_link": True, "mission_gates": "in_order", "starting_missions": 5, "trap_chance": 0}
        for number, name in enumerate(("Tommy", "Éva~1")):
            with open(os.path.join(players, f"{number}.yaml"), "w", encoding="utf8") as f:
                json.dump({"name": name, "game": names.GAME, names.GAME: common}, f)
        run = self.start(RUN_SCRIPT, os.path.join(AP, "Generate.py"), "--player_files_path", players,
                         "--outputpath", output, "--seed", os.environ.get("GTAVC_SEED", "4"))
        run.process.stdin.close()
        self.assertEqual(run.wait(60), 0, run.output)
        self.seed = glob.glob(os.path.join(output, "AP_*.zip"))[0]
        with zipfile.ZipFile(self.seed) as z:
            mine = [n for n in z.namelist() if n.endswith(".apgtavc") and "Tommy" in n]
            self.assertEqual(len(mine), 1, z.namelist())
            self.patch = z.extract(mine[0], HOME.name)

    def test_late_server_and_early_exit(self):
        self.port = free_port()
        with open(os.path.join(HOME.name, "host.yaml"), "w") as f:
            json.dump({"gtavc_ps2_options": {"iso_file": "none.iso", "pcsx2_path": "", "pine_slot": free_port()}}, f)
        self.patch = os.path.join(HOME.name, "late.apgtavc")
        patchfile.GtaVcPatch(self.patch, 1, "Tommy", "", choices()).write()
        client = self.start_client()
        wait_for("a plan to try again", lambda: "automatically reconnecting" in client.output)
        called = threading.Event()

        async def pause(*_):
            called.set()
            await asyncio.sleep(1)

        async def slow_server():
            async with websockets.serve(lambda ws, *_: ws.wait_closed(), "127.0.0.1", self.port, process_request=pause):
                while client.process.poll() is None:
                    await asyncio.sleep(0.1)

        threading.Thread(target=asyncio.run, args=(slow_server(),), daemon=True).start()
        self.assertTrue(called.wait(15))
        client.say("/exit")  # while the connection is being made
        self.assertEqual(client.wait(10), 0, client.output)
        self.assertNotIn("Traceback", client.output)

    def test_whole_session(self):
        self.port, pine_port = free_port(), free_port()
        with open(os.path.join(HOME.name, "host.yaml"), "w") as f:
            json.dump({"gtavc_ps2_options": {"iso_file": "none.iso", "pcsx2_path": "", "pine_slot": pine_port}}, f)
        self.generate()
        made = patchfile.read_patch(self.patch).choices
        server, client = self.start_server(), self.start_client()
        eva = self.person("Éva~1", "DeathLink")
        tracker = self.person("Tommy", "Tracker")
        self.assertEqual(tracker.slot_data["seed_key"], made.seed)
        self.assertEqual({int(k): v for k, v in tracker.slot_data["mission_order"].items()}, made.order)
        mine, theirs = tracker.scout(), eva.scout()
        to_eva = [l for l, (i, p) in mine.items() if p == eva.slot]
        from_eva = {}
        for location, (item, player) in theirs.items():
            if player == tracker.slot:
                from_eva.setdefault(names.ITEMS[NAMES[item]].group, []).append((location, NAMES[item]))

        # The disc of another seed is left alone.
        wait_for("a plain word about the missing ISO", lambda: "host.yaml" in client.output)
        with FakeGame("someone_else", 5, pine_port) as other:
            other.do(*range(400))
            other.boot()
            wait_for("a word about the wrong disc", lambda: "another seed or player" in client.output)
            time.sleep(1)
            self.assertEqual(other.writes, 0)
        self.assertEqual(tracker.checked, set())

        game = FakeGame(made.seed, made.seed_mark, pine_port)
        self.addCleanup(game.switch_off)
        self.addCleanup(lambda: self.assertEqual(game.mistakes, []))
        game.state = 0      # still in the menu
        game.do(NUMBER[to_eva[0]])
        game.boot()
        wait_for("the link", lambda: "Connected to Grand Theft Auto: Vice City" in client.output)
        time.sleep(1)
        self.assertEqual((game.writes, tracker.checked), (0, set()))

        # A check whose item belongs to somebody else.
        game.state = 2
        wait_for("the check", lambda: to_eva[0] in tracker.checked)
        self.assertEqual(tracker.checked, {to_eva[0]})
        item = NAMES[mine[to_eva[0]][0]]
        wait_for("its message", lambda: game.messages == [rules.sent(item, "Eva-1", rules.text_style(to_eva[0]), tracker.flags[to_eva[0]])])

        # Items from somebody else, one of each kind.
        saves = []
        for group, check in ((names.GATES, lambda n: game.save["variables"] == {GATE: 1}),
                             (names.REWARDS, lambda n: game.save["variables"][GRANT + names.ITEMS[n].value] == 1),
                             (names.CASH, lambda n: game.save["got"][-1] == (names.MONEY, names.ITEMS[n].value, 0)),
                             (names.WEAPONS, lambda n: game.save["got"][-1][:2] == (names.WEAPON, names.ITEMS[n].value))):
            location, name = from_eva[group].pop()
            saves.append(game.keep())
            eva.send(cmd="LocationChecks", locations=[location])
            wait_for(name, lambda: CODES.sub("", game.messages[-1]) == f"You received {name} from Eva-1")
            self.assertTrue(check(name), (name, game.save))
        self.assertEqual(game.save["items"], 4)

        # An older save gets what it lacks, without a word; a new game gets everything.
        time.sleep(1)       # the client looks four times a second
        seen, full = list(game.messages), game.keep()
        for save in (saves[2], None):
            game.load(save)
            wait_for("the missing items", lambda: game.save["items"] == 4)
            time.sleep(1)
            self.assertEqual((game.save["variables"], game.save["got"]), (full["variables"], full["got"]))
        self.assertEqual(game.messages, seen)
        game.load(full)

        # DeathLink, both ways, without an echo.
        game.die()
        death = wait_for("our death at the other player", lambda: eva.got("Bounced"))
        self.assertEqual([d["data"]["source"] for d in death], ["Tommy"])
        time.sleep(0.5)
        self.assertEqual(game.killed, 0)
        eva.send(cmd="Bounce", tags=["DeathLink"], data={"time": time.time(), "source": "Éva~1", "cause": "oops"})
        wait_for("their death here", lambda: game.killed == 1)
        wait_for("a word about it", lambda: game.messages[-1] == "Death link: oops")
        time.sleep(1)
        self.assertEqual((game.killed, len(eva.got("Bounced"))), (1, 2))  # the second one is Eva's own

        # The emulator is closed and opened again: memory is empty, the save is not.
        seen = list(game.messages)
        game.switch_off()
        wait_for("a word about it", lambda: client.lines[-1].startswith("Waiting for PCSX2"))
        game.boot()
        wait_for("the link", lambda: client.lines[-1].startswith("Connected to Grand"))
        game.restart()  # and once more without the link breaking
        time.sleep(2)
        self.assertEqual((game.messages, game.save["items"], game.save["got"], len(eva.got("Bounced"))),
                         (seen, 4, full["got"], 2))

        # The server is away while the player goes on.
        server.say("/exit")
        server.wait()
        wait_for("a word about it", lambda: "Lost connection" in client.output or "Disconnected" in client.output)
        game.do(NUMBER[to_eva[1]], NUMBER[to_eva[2]])
        time.sleep(1)
        eva.close(), tracker.close()
        server = self.start_server()
        eva = self.person("Éva~1", "DeathLink")
        tracker = self.person("Tommy", "Tracker")
        wait_for("the checks made meanwhile", lambda: tracker.checked == set(to_eva[:3]), 30)
        client.say("/pine")
        wait_for("an answer", lambda: "Checks done in this game: 3, items received by it: 4 of 4" in client.lines)
        client.say("/missions")
        wait_for("an answer", lambda: "Story missions passed:" in client.output)
        client.say("/exit")
        self.assertEqual(client.wait(), 0, client.output)
        self.assertNotIn("Traceback", client.output)
        time.sleep(0.5)
        seen = list(game.messages)

        # A lot arrives while no client runs: one message. Nothing old is shown again.
        eva.send(cmd="LocationChecks", locations=[l for l, (_, p) in theirs.items() if p == tracker.slot])
        client = self.start_client()
        total = 4 + sum(len(rest) for rest in from_eva.values())
        wait_for("all items", lambda: game.save["items"] == total, 60)
        self.assertEqual(len(game.messages), len(seen) + 1)
        self.assertRegex(game.messages[-1], rf"^~w~You received {total - 4} items: ")
        gates = sum(i == IDS[names.PROGRESSIVE] for i, p in theirs.values() if p == tracker.slot)
        self.assertEqual(game.save["variables"][GATE], gates)

        # The goal.
        self.assertFalse(tracker.got("PrintJSON", type="Goal"))
        game.do(STORY[names.FINALE])
        wait_for("the goal", lambda: tracker.got("PrintJSON", type="Goal"))
        self.assertNotIn("Traceback", client.output)


if __name__ == "__main__":
    unittest.main()
