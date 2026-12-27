"""The Liberty City Stories client: carries checks, items, messages and DeathLink between the server and the game in PCSX2."""
import asyncio
import logging
import os
import re
import sys
import time
from typing import Any, Dict, List, Optional, Set, Tuple

import Utils
import websockets
from CommonClient import ClientCommandProcessor, CommonContext, server_loop
from NetUtils import ClientStatus, NetworkItem

from .. import catalogue, names
from ..patchfile import GtaLcsPatch
from . import mailbox, rules
from .launch import SERIAL, Image, game_settings, make_and_start
from .mailbox import Config, Mailbox
from .pine import Pine, PineError, PineRefused

logger = logging.getLogger("Client")

LOOK_PAUSE = 0.25   # seconds between two looks at a running game
QUICK_PAUSE = 0.05  # while more items wait
RETRY_PAUSE = 3.0
HINT_AFTER = 30.0   # without an answer from PCSX2
BOOT_TIME = 20.0    # how long the disc may take to load the add-on
TEXT_PAUSE = 4.0    # between two messages about sent items; the game shows one after the other
BACKLOG = 5         # when more items than this wait, they share one message
TEXTS_KEPT = 30     # messages about sent items that wait while no game is running
EXIT_TIME = 3.0
JUMP = 3600         # frames; a game that is this far ahead of the last look was loaded from a save state
WIDE_FILE = "_wide"  # behind the seed key: 1 = widescreen was on in this seed's game
STARTING_ITEM = -2  # the server's "location" of items the player starts with
NO_LINK = (OSError, asyncio.TimeoutError, websockets.WebSocketException)


class GtaLcsCommands(ClientCommandProcessor):
    ctx: "GtaLcsContext"

    def _cmd_missions(self) -> bool:
        """Show which story missions you can start now, and which item the others wait for."""
        ctx = self.ctx
        if not ctx.slot_data:
            self.output("Connect to the server first.")
            return False
        done = ctx.progress.get(ctx.slot_data.get("seed_key", ""), 0)
        ready, locked = rules.open_markers(ctx.slot_data, [i.item for i in ctx.received or []], done)
        self.output(f"Story missions passed: {len(rules.passed(done))} of {len(rules.STORY_BITS)}")
        for number in ready:
            self.output(f"Open: {catalogue.story_check(number)}")
        for number, (item, missing) in locked.items():
            self.output(f"Locked: {catalogue.story_check(number)} (needs {missing} more {item})")
        return True

    def _cmd_pine(self, slot: str = "") -> bool:
        """Show whether the client can reach PCSX2 and which game it sees. A number changes the PINE slot."""
        ctx = self.ctx
        if slot:
            if not slot.isdecimal() or not 1024 <= int(slot) <= 65535:
                self.output("A PINE slot is a number from 1024 to 65535.")
                return False
            ctx.pine.close()
            ctx.pine = Pine(int(slot))
            ctx.leave_game(f"PINE slot {slot} from now on, until this client is closed.")
            if ctx.image and game_settings(ctx.pcsx2, ctx.image.crc, int(slot), ctx.wide):
                self.output("Start the ISO again in PCSX2, so it uses this slot too.")
            return True
        self.output(f"PINE slot {ctx.pine.slot}: {ctx.status or 'not checked yet'}")
        if not ctx.pine.connected:
            self.output(ctx.pine_help())
        if ctx.last:
            done = ctx.progress.get(ctx.last.seed, 0)
            self.output(f"Checks done in this game: {len(rules.location_ids(done))}, items received by it: {ctx.last.items} "
                        f"of {len(ctx.received or [])}")
        return True

    def _cmd_patch(self) -> bool:
        """Make the ISO for your seed again"""
        if not self.ctx.patch:
            self.output("Open your .apgtalcs file with this client first.")
            return False
        Utils.async_start(make_and_start(self.ctx, force=True), name="patching")
        return True

    def _cmd_pcsx2(self) -> bool:
        """Choose your PCSX2 program, so the client can open the game by itself"""
        Utils.async_start(self.ctx.choose_pcsx2(), name="choosing PCSX2")
        return True


class HandedOver:
    """How many items each seed has already got in a game, kept between runs of the client. A save that is behind gets
    its weapons and money again, but no second trap. One small file for each seed, so two clients never write to the
    same one."""

    def __init__(self) -> None:
        self.folder = Utils.user_path("gtalcs_ps2_client")

    def path(self, seed_key: str) -> str:
        if not re.fullmatch(r"\w{1,40}", seed_key, re.ASCII):
            raise OSError("the server sent an odd seed key")
        return os.path.join(self.folder, f"{seed_key}.txt")

    def get(self, seed_key: str) -> int:
        try:
            with open(self.path(seed_key), encoding="utf8") as f:
                return max(0, int(f.read()))
        except (OSError, ValueError):
            return 0

    def set(self, seed_key: str, count: int) -> None:
        try:
            path = self.path(seed_key)
            os.makedirs(self.folder, exist_ok=True)
            with open(path + ".tmp", "w", encoding="utf8") as f:
                f.write(str(count))
            os.replace(path + ".tmp", path)
        except OSError as error:
            logger.warning(f"Could not remember which items were handed over: {error}")


class GtaLcsContext(CommonContext):
    game = names.GAME
    items_handling = 0b111
    command_processor = GtaLcsCommands

    def __init__(self, server_address: Optional[str], password: Optional[str], patch: Optional[GtaLcsPatch],
                 options: Any, pine_slot: Optional[int] = None, pcsx2: str = "") -> None:
        super().__init__(server_address, password)
        self.patch = patch
        self.options = options
        self.pcsx2 = pcsx2 or str(options.pcsx2_path)
        self.building = False
        self.image: Optional[Image] = None
        self.pine = Pine(pine_slot or options.pine_slot)
        self.pcsx2_open = False
        self.status = ""  # what the player was told last about the emulator
        self.first_look = asyncio.Event()
        self.hint_at: Optional[float] = time.monotonic() + HINT_AFTER
        self.unready_since: Optional[float] = None

        # the slot; kept while the server is away
        self.online = False
        self.slot_data: Dict[str, Any] = {}
        self.me = 0
        self.received: Optional[List[NetworkItem]] = None
        self.handed_file = HandedOver()
        self.handed = 0  # the most items any save of this seed has got
        self.batch_end = 0  # received items before this one share a message
        self.batch: List[int] = []  # the ones among them that have not been shown yet
        self.sent: List[Tuple[int, str, str, int]] = []  # where, item, receiver ("" = the player), kind; not shown yet
        self.own_finds: Set[int] = set()  # locations whose own item is shown this way, so not once more with the item
        self.last_style = mailbox.TEXT_HELP
        self.words: List[Tuple[int, str]] = []  # other messages for the game, and where it shows them
        self.counted = -1  # the last collectible that has its message
        self.next_text = 0.0

        # the game
        self.playing = False
        self.wide = False  # the shape PCSX2 was told to show the picture in
        self.last: Optional[Mailbox] = None
        self.last_bits = 0
        self.progress: Dict[str, int] = {}  # checks as bits, by seed key
        self.window: Optional[int] = None  # number of the item this client put into the game's window
        self.deaths: Optional[int] = None
        self.kill_due = False

    # ---- server ----

    def make_gui(self) -> Any:
        ui = super().make_gui()
        ui.base_title = "Archipelago GTA Liberty City Stories PS2 Client"
        return ui

    async def get_username(self) -> None:
        if not self.auth and not self.username and self.patch:
            self.username = self.patch.player_name
        await super().get_username()

    async def server_auth(self, password_requested: bool = False) -> None:
        if password_requested and not self.password:
            await super().server_auth(password_requested)
        await self.get_username()
        await self.send_connect()

    def reset_server_state(self) -> None:
        self.online = False
        super().reset_server_state()

    def handle_connection_loss(self, msg: str) -> None:
        error = sys.exc_info()[1]
        if isinstance(error, NO_LINK) or type(error) is Exception:  # the last one is a refused login
            logger.error(f"{msg} ({error})" if str(error) else msg)
            self._messagebox_connection_loss = self.gui_error(msg, error or "")
        else:
            super().handle_connection_loss(msg)

    def on_package(self, cmd: str, args: Dict[str, Any]) -> None:
        if cmd == "Connected":
            self.enter_slot(args.get("slot_data") or {})
        elif cmd == "ReceivedItems":
            self.received = list(self.items_received)
            if args["index"] == 0 and self.handed > len(self.received):
                self.handed = len(self.received)  # the host went back to an older save
            self.window = None  # what waits there may be from another list
        elif cmd == "PrintJSON" and args.get("type") == "ItemSend" and self.playing:
            self.note_sent(args["item"], args["receiving"])

    def note_sent(self, item: NetworkItem, receiver: int) -> None:
        """Something was found. The game shows what, and who gets it: under the mission that was passed, or under the number of
        the package. An item of the player's own comes with a message anyway, so only those two places show it."""
        if item.player != self.slot or len(self.sent) >= TEXTS_KEPT:
            return
        name, own = self.item_names.lookup_in_slot(item.item, receiver), self.slot_concerns_self(receiver)
        if own and name in names.COLLECTIBLE:
            return  # comes with the number of them, see count_text
        if not own:
            self.sent.append((item.location, name, self.player_name(receiver), item.flags))
        elif rules.text_style(item.location) != mailbox.TEXT_HELP:
            self.sent.append((item.location, name, "", item.flags))
            self.own_finds.add(item.location)

    def enter_slot(self, slot_data: Dict[str, Any]) -> None:
        from ..world import GtaLcsWorld
        if slot_data.get("seed_key") != self.slot_data.get("seed_key"):
            self.received, self.sent, self.words, self.kill_due = None, [], [], False
            self.own_finds.clear()
            self.counted = -1
            self.batch, self.batch_end, self.window = [], 0, None
            self.handed = self.handed_file.get(slot_data.get("seed_key", ""))
        self.slot_data, self.me, self.online = slot_data, self.slot, True
        made_with, installed = slot_data.get("world_version"), GtaLcsWorld.world_version.as_simple_string()
        if made_with != installed:
            logger.warning(f"This seed was made with version {made_with} of the GTA Liberty City Stories PS2 world, but {installed} "
                           f"is installed here. If something does not work, install the same version.")
        Utils.async_start(self.update_death_link(bool(slot_data.get("death_link"))), name="DeathLink")

    def on_deathlink(self, data: Dict[str, Any]) -> None:
        super().on_deathlink(data)
        if self.playing:  # a death that arrives while nobody plays is dropped
            self.kill_due = True
            self.words.append((mailbox.TEXT_HELP, rules.death(data.get("cause", ""), data.get("source", ""))))

    async def report(self) -> None:
        """Send what the save has done and the server does not know yet, also after a time offline."""
        done = self.progress.get(self.slot_data.get("seed_key", ""))
        if not self.online or not done:
            return
        try:
            new = (rules.location_ids(done) & self.server_locations) - self.locations_checked
            if new:
                self.locations_checked |= new  # sent again by CommonClient after a lost connection
                await self.check_locations(new)
            if not self.finished_game and rules.goal_reached(self.slot_data, done):
                self.finished_game = True
                await self.send_msgs([{"cmd": "StatusUpdate", "status": ClientStatus.CLIENT_GOAL}])
        except NO_LINK:
            pass  # the server loop notices by itself

    # ---- game ----

    async def watch_game(self) -> None:
        while not self.exit_event.is_set():
            try:
                pause = await self.look()
            except PineError:
                self.no_answer()
                pause = RETRY_PAUSE
            except PineRefused:
                self.leave_game("PCSX2 is open, but no game is running in it.")
                pause = RETRY_PAUSE
            except Exception:
                logger.exception("Something unexpected went wrong; trying again.")
                self.leave_game("Trying again after an error.")
                pause = RETRY_PAUSE
            self.first_look.set()
            try:
                await self.report()
            except Exception:
                logger.exception("The checks could not be sent; trying again.")
                pause = RETRY_PAUSE
            try:  # new items end the wait early
                await asyncio.wait_for(self.watcher_event.wait(), pause)
            except asyncio.TimeoutError:
                pass
            self.watcher_event.clear()

    def tell(self, text: str) -> None:
        if text != self.status:
            self.status = text
            logger.info(text)

    def forget_look(self) -> None:
        self.last, self.last_bits = None, 0
        self.deaths = self.window = None

    def leave_game(self, why: str) -> None:
        self.playing, self.kill_due = False, False
        self.forget_look()
        self.tell(why)

    def no_answer(self) -> None:
        self.pcsx2_open = False
        self.leave_game(f"Waiting for PCSX2 on PINE slot {self.pine.slot}.")
        if self.hint_at is not None and time.monotonic() > self.hint_at:
            self.hint_at = None
            logger.info(self.pine_help())

    def pine_help(self) -> str:
        return (f"PCSX2 does not answer. Start the ISO made for your seed in it. If the game is already "
                f"running: turn on Tools > Show Advanced Settings, open Settings > Advanced, and under PINE Settings "
                f"turn on Enable and set Slot to {self.pine.slot}. Only one program at a time can use PINE. "
                f"This client keeps trying.")

    async def choose_pcsx2(self) -> None:
        from settings import get_settings
        try:
            chosen = await asyncio.to_thread(self.options.pcsx2_path.browse)
            if chosen:
                self.options.pcsx2_path = chosen
                self.pcsx2 = str(self.options.pcsx2_path)
                get_settings().save()
        except (OSError, ValueError) as error:
            logger.error(f"PCSX2 could not be chosen: {error}")
            return
        logger.info(f"PCSX2: {self.pcsx2 or 'not chosen yet'}")
        if chosen and self.patch:
            await make_and_start(self)

    async def look(self) -> float:
        """One look at the game and everything that follows from it. Returns how long to wait."""
        await self.pine.connect()
        self.hint_at, self.pcsx2_open = None, True  # PCSX2 answers, so its setting is right
        counter, config_data, header, check_data = await self.pine.read(
            (mailbox.address_of("refreshed"), 4), mailbox.CONFIG_RANGE, mailbox.HEADER_RANGE, mailbox.CHECKS_RANGE)
        config, box = mailbox.unpack_config(config_data), mailbox.unpack_mailbox(header)
        problem = await self.game_problem(config, box)
        if problem:
            self.leave_game(problem)
            return RETRY_PAUSE / 2
        if self.last and not 0 <= box.frames - self.last.frames < JUMP:  # started again, or a save state was loaded
            self.forget_look()
        bits = int.from_bytes(check_data, "little")
        done = rules.steady(self.last, self.last_bits, box, bits, int.from_bytes(counter, "little"))
        if done:
            self.progress[config.seed] = self.progress.get(config.seed, 0) | done
        if self.last is None or box.refreshed != self.last.refreshed:
            self.last, self.last_bits = box, bits
        problem = self.slot_problem(config)
        self.playing = not problem
        self.tell(problem or "Connected to Grand Theft Auto: Liberty City Stories.")
        if self.playing:
            await self.follow_deaths(box)
            self.follow_widescreen(config, box)
            await self.write_text(box)
            return QUICK_PAUSE if await self.write_item(config, box) else LOOK_PAUSE
        self.deaths = None
        mine = {self.patch.choices.seed if self.patch else None, self.slot_data.get("seed_key")} - {None}
        if mine and config.seed not in mine:
            self.pine.close()  # PCSX2 serves one program at a time, and this game may belong to another client
            return RETRY_PAUSE
        return LOOK_PAUSE

    async def game_problem(self, config: Config, box: Mailbox) -> str:
        """Why this is not a game the client can talk to, or an empty text."""
        if config.ours and config.format == mailbox.CONFIG_FORMAT and box.ready:
            self.unready_since = None
            return ""
        running = await self.pine.game()
        if not running or not running[1]:
            self.unready_since = None
            return "PCSX2 is open, but no game is running in it."
        title, serial = running
        if serial != SERIAL:
            self.unready_since = None
            return f"PCSX2 is running {title} ({serial}), not Grand Theft Auto: Liberty City Stories."
        if config.ours and (config.format != mailbox.CONFIG_FORMAT
                            or box.magic == mailbox.MAGIC and box.version != mailbox.VERSION):
            return ("This ISO was made by another version of the Grand Theft Auto: Liberty City Stories world. "
                    "Install that version again to go on with it, or type /patch to start over with this one.")
        self.unready_since = self.unready_since or time.monotonic()
        if config.ours or time.monotonic() - self.unready_since < BOOT_TIME:
            return "Grand Theft Auto: Liberty City Stories is starting."
        return ("PCSX2 is running Grand Theft Auto: Liberty City Stories, but not an ISO made for Archipelago. "
                "Open the one made for your seed.")

    def slot_problem(self, config: Config) -> str:
        """Why this game must not be touched, or an empty text."""
        mine = self.patch.choices.seed if self.patch else None
        slot = self.slot_data.get("seed_key")
        if mine and config.seed != mine:
            return ("PCSX2 is running an ISO of another seed or player. "
                    "Open the one made from your own .apgtalcs file.")
        if not self.slot_data:
            return "Grand Theft Auto: Liberty City Stories is running. Connect to the Archipelago server to play."
        if not slot:
            return "This slot has no Grand Theft Auto: Liberty City Stories seed that this client understands."
        if config.seed != slot:
            return ("The ISO in PCSX2 belongs to another seed or player than the slot you are connected to. "
                    "Open the right image or connect to the right slot.")
        return ""

    async def follow_deaths(self, box: Mailbox) -> None:
        linked = "DeathLink" in self.tags
        died = self.deaths is not None and box.deaths > self.deaths
        self.deaths = box.deaths
        if died and linked and self.online:
            try:
                await self.send_death(f"{self.player_name(self.me)} was wasted in Liberty City.")
            except NO_LINK:
                pass
        if self.kill_due:
            self.kill_due = False
            if linked and box.in_game and box.kill_put == box.kill_got:  # otherwise one is on its way already
                await self.pine.write32(mailbox.address_of("kill_put"), (box.kill_put + 1) % mailbox.WRAP)

    def follow_widescreen(self, config: Config, box: Mailbox) -> None:
        """PCSX2 shows the picture in the shape that was chosen in the game's own menu. It reads that when a disc starts."""
        wide = bool(box.wide)
        if not box.in_game or wide == self.wide:
            return
        self.wide = wide
        self.handed_file.set(config.seed + WIDE_FILE, int(wide))
        if self.image and game_settings(self.pcsx2, self.image.crc, self.pine.slot, wide):
            logger.info(f"The game's widescreen setting is {'on' if wide else 'off'}. PCSX2 will show this disc in "
                        f"{'16:9' if wide else '4:3'} from its next start on. Until then, F6 in PCSX2 changes the shape of the picture.")
        else:
            logger.info(f"The game's widescreen setting is {'on' if wide else 'off'}. Set Aspect Ratio to {'16:9' if wide else '4:3'} "
                        f"in PCSX2 (Settings > Graphics > Display), or press F6 there until the picture has the right shape.")

    # ---- items ----

    async def write_item(self, config: Config, box: Mailbox) -> bool:
        """Put the next item into the game's window. The save itself counts what it has got, so a new game, an older
        save and a restart all get exactly what they lack. Returns whether more items wait."""
        items = self.received
        if items is None or not box.in_game:
            return False
        if box.items > self.handed:
            self.handed = box.items
            self.handed_file.set(config.seed, box.items)
        position = box.items
        if position >= len(items):
            return False
        if not box.takes_items:
            return False
        if self.window == position + 1:
            return True  # still waits for the game
        await self.pine.write32(mailbox.address_of("item_put"), 0)
        order = rules.item_order(items[position].item, config.variables, repeated=position < self.handed)
        await self.pine.write(mailbox.ADDRESS + mailbox.ITEM_TEXT, rules.message(self.item_text(items, position)))
        await self.pine.write(mailbox.address_of("item_kind"), mailbox.ITEM.pack(*order))
        if items is not self.received:
            return True  # the list changed while this went out
        await self.pine.write32(mailbox.address_of("item_put"), position + 1)
        self.window = position + 1
        self.count_text(items, position)
        return True

    def count_text(self, items: List[NetworkItem], position: int) -> None:
        """A collectible is shown like the game shows them, "Hidden Package 3 of 100"."""
        item = items[position]
        if (names.ITEM_NAMES.get(item.item) not in names.COLLECTIBLE or position < max(self.handed, self.batch_end)
                or item.location == STARTING_ITEM or position == self.counted or len(self.words) >= TEXTS_KEPT):
            return
        self.counted, own = position, item.player == self.me
        style = rules.text_style(item.location) if own else mailbox.TEXT_HELP
        self.words.append((rules.COUNTER if style == mailbox.TEXT_HELP else style, rules.collected(
            [i.item for i in items], position, "" if own else self.player_name(item.player), item.flags)))

    def item_text(self, items: List[NetworkItem], position: int) -> str:
        """What the game shows with this item. A lot of them that come together share the message of the last one."""
        item = items[position]
        if len(items) - position > BACKLOG and position >= self.batch_end:
            self.batch, self.batch_end = [], len(items)
        shown = position >= self.handed and item.location != STARTING_ITEM
        if position >= self.batch_end:
            if not shown or item.player == self.me and item.location in self.own_finds:
                return ""
            name = self.item_names.lookup_in_game(item.item, self.game)
            if name in names.COLLECTIBLE:
                return ""  # count_text
            return rules.received(name, "" if item.player == self.me else self.player_name(item.player), item.flags)
        if shown and position not in self.batch:
            self.batch.append(position)
        if position + 1 < self.batch_end or not self.batch or position < self.handed:
            return ""  # not the last one yet, or an older save gets it again
        important = [(self.item_names.lookup_in_game(items[i].item, self.game), items[i].flags) for i in self.batch
                     if items[i].flags & rules.IMPORTANT]
        return rules.received_many(len(self.batch), important)

    async def write_text(self, box: Mailbox) -> None:
        """Messages that do not come with an item."""
        if not box.in_game or box.text_put != box.text_got:
            return
        many = len(self.sent) > BACKLOG
        style = mailbox.TEXT_HELP if many or not self.sent else rules.text_style(self.sent[0][0])
        if self.words:
            style = self.words[0][0]
        if time.monotonic() < self.next_text and style == self.last_style:
            return  # a text at another place does not have to wait
        if self.words:
            _, text = self.words.pop(0)
        elif many:
            others = sum(1 for _, _, receiver, _ in self.sent if receiver)
            text, self.sent = rules.sent_many(others, len(self.sent) - others), []
        elif self.sent:
            _, item, receiver, flags = self.sent.pop(0)
            text = rules.sent(item, receiver, style, flags)
        else:
            return
        self.next_text, self.last_style = time.monotonic() + TEXT_PAUSE, style
        await self.pine.write(mailbox.ADDRESS + mailbox.TEXT, rules.message(text))
        await self.pine.write32(mailbox.address_of("text_style"), style)
        await self.pine.write32(mailbox.address_of("text_put"), (box.text_put + 1) % mailbox.WRAP)

    def player_name(self, slot: int) -> str:
        return self.player_names.get(slot, f"Player {slot}")


async def main(patch: Optional[GtaLcsPatch], options: Any, address: Optional[str], name: Optional[str],
               password: Optional[str], pine_slot: Optional[int] = None, pcsx2: str = "") -> None:
    ctx = GtaLcsContext(address, password, patch, options, pine_slot, pcsx2)
    # CommonClient only tries a server that is not up yet again when it already knows the name.
    ctx.username = name or (patch.player_name if patch else None)
    ctx.server_task = asyncio.create_task(server_loop(ctx), name="server loop")
    if Utils.gui_enabled:
        ctx.run_gui()
    ctx.run_cli()
    watcher = asyncio.create_task(ctx.watch_game(), name="game watcher")
    if patch:
        Utils.async_start(make_and_start(ctx), name="patching")
    await ctx.exit_event.wait()
    watcher.cancel()
    await asyncio.gather(watcher, return_exceptions=True)
    ctx.pine.close()
    try:  # shutdown() alone waits for ever for a connection that is just being made
        await asyncio.wait_for(ctx.shutdown(), EXIT_TIME)
    except asyncio.TimeoutError:
        pass
