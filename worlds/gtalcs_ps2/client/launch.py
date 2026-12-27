"""From an .apgtalcs file to a running game: make the ISO and start PCSX2 with it."""
import asyncio
import dataclasses
import functools
import hashlib
import json
import logging
import operator
import os
import pkgutil
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import time
from typing import TYPE_CHECKING, Any, Callable, Dict, NamedTuple, Optional

from ..patchfile import GtaLcsPatch, seed_mark
from ..patching import build, program
from ..patching.iso_patcher import GTALCS_USA, Disc, IsoError, patch_iso, read_file
from .mailbox import CONFIG_MAGIC

if TYPE_CHECKING:
    from .context import GtaLcsContext

logger = logging.getLogger("Client")
Say = Callable[[str], None]
SERIAL = "SLUS-21423"
SPARE_ROOM = 64 << 20
LOCK_TIME = 600.0  # seconds; an older lock was left behind by a client that did not end well
# What game_settings() writes. A file that looks different has been changed by the player.
OUR_SETTINGS = re.compile(r"\[EmuCore\]\nEnablePINE = true\nPINESlot = \d+\n(\n\[EmuCore/GS\]\nAspectRatio = 16:9\n)?")


class Problem(Exception):
    """Something the player can solve. The text says what to do."""


class Stopped(Exception):
    """The client was closed while the image was being made."""


class Image(NamedTuple):
    path: str
    crc: int  # what PCSX2 calls the game's CRC


def game_crc(code: bytes) -> int:
    """PCSX2 tells versions of a game apart by this number: all 32-bit words of the program, xor-ed."""
    count = len(code) // 4
    return functools.reduce(operator.xor, struct.unpack_from(f"<{count}I", code), 0)


# ---- the ISO ----

def writable(folder: str) -> bool:
    try:
        with tempfile.TemporaryFile(dir=folder):
            return True
    except OSError:
        return False


def image_path(patch_path: str, output_folder: str) -> str:
    """Beside the .apgtalcs file, or in Archipelago's output folder if nothing can be written there."""
    folder, name = os.path.split(os.path.abspath(patch_path))
    if not writable(folder):
        folder = output_folder
        os.makedirs(folder, exist_ok=True)
    return os.path.join(folder, os.path.splitext(name)[0] + ".iso")


def note_path(image: str) -> str:
    return image + ".json"


def finished_image(image: str, stamp: Dict[str, Any], any_version: bool = False) -> Optional[Image]:
    """The image made earlier, if it is complete and was made from the same choices and world version."""
    try:
        with open(note_path(image), encoding="utf8") as f:
            note = json.load(f)
        facts = os.stat(image)
        made_from = note["made_from"]
        # another version may have other choices; the seed's key already stands for one seed, one player and what lies where
        same = made_from["choices"]["seed"] == stamp["choices"]["seed"] if any_version else made_from == stamp
        if same and [facts.st_size, facts.st_mtime_ns] == note["file"]:
            return Image(image, note["crc"])
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return None


def check_target(image: str) -> None:
    if not os.path.exists(image):
        return
    try:
        ours = os.path.exists(note_path(image)) or CONFIG_MAGIC in read_file(image, program.PROGRAM)
    except (IsoError, OSError, KeyError):
        ours = False
    if not ours:
        raise Problem(f"There is already a file called {image} that this client did not make. "
                      f"Move or rename it, then type /patch.")
    try:
        os.rename(image, image)  # fails on Windows while another program has the file open
    except OSError as error:
        raise Problem("The old ISO is still in use. Close the game in PCSX2, then type /patch.") from error


def check_room(folder: str, size: int) -> None:
    free = shutil.disk_usage(folder).free
    if free < size + SPARE_ROOM:
        raise Problem(f"There is not enough free space for the ISO: it needs {size / 1e9:.1f} GB and the drive "
                      f"of {folder} has {free / 1e9:.1f} GB left. Make some room, then type /patch.")


def lock(path: str) -> Callable[[], None]:
    """Keeps a second client, opened with the same file, from writing the same image."""
    try:
        if time.time() - os.path.getmtime(path) > LOCK_TIME:
            os.remove(path)
    except OSError:
        pass
    try:
        open(path, "x").close()
    except FileExistsError as error:
        raise Problem("Another Liberty City Stories client is already making this ISO. Wait for it, then type /patch.") from error
    except OSError as error:
        raise Problem(f"The ISO could not be written: {error}. Type /patch to try again.") from error

    def unlock() -> None:
        try:
            os.remove(path)
        except OSError:
            pass
    return unlock


def original_disc(options: Any) -> str:
    """The player's own ISO. Asks for it with a file window the first time."""
    from settings import get_settings
    try:
        path = str(options.iso_file)
    except FileNotFoundError as error:
        raise Problem("Your own ISO of Grand Theft Auto: Liberty City Stories (USA, SLUS-21423) is needed. Type /patch to choose the .iso "
                      "file, or write its path next to iso_file in Archipelago's host.yaml.") from error
    except (ValueError, OSError) as error:
        options.iso_file = type(options).iso_file  # ask again next time
        raise Problem(f"{error} Type /patch to choose another file.") from error
    if options.changed:
        try:
            get_settings().save()
        except OSError as error:
            logger.warning(f"The place of the ISO could not be saved: {error}")
    return path


def make_image(patch: GtaLcsPatch, options: Any, output_folder: str, world_version: str, say: Say,
               force: bool = False, stop: Callable[[], bool] = lambda: False) -> Image:
    """Blocks for half a minute or more, so run it in a thread."""
    assert patch.path
    image = image_path(patch.path, output_folder)
    addon = hashlib.sha1(pkgutil.get_data(build.__name__, "addon.bin") or b"").hexdigest()
    stamp = {"world_version": world_version, "addon": addon, "choices": json.loads(patch.choices.to_json())}
    ready = None if force else finished_image(image, stamp)
    if ready:
        return ready
    ready = None if force else finished_image(image, stamp, any_version=True)
    if ready:
        say("Your ISO was made by another version of this world. It stays as it is, because your save only fits the "
            "version it was started with. To go on with it, install that version again. To start over with the installed "
            "version, close the game and type /patch.")
        return ready
    source = original_disc(options)
    size = os.path.getsize(source)
    check_target(image)
    check_room(os.path.dirname(image), size)
    unlock = lock(image + ".lock")
    say(f"Making your ISO from {os.path.basename(source)}. The original is only read.")
    told = 0

    def progress(done: int, total: int) -> None:
        nonlocal told
        if stop():
            raise Stopped
        if done * 5 // total > told:
            told = done * 5 // total
            say(f"Making your ISO: {told * 20}%")

    try:
        with open(source, "rb") as f:
            disc = Disc(f, size)
            # another version of the world has saves of its own: a save only fits the game it was made with
            mark = seed_mark(f"{patch.choices.seed} {world_version}")
            files = build.build(disc.read, dataclasses.replace(patch.choices, seed_mark=mark))
            crc = game_crc(files.get(program.PROGRAM) or disc.read(program.PROGRAM))
        if os.path.exists(note_path(image)):
            os.remove(note_path(image))
        patch_iso(source, image, files, identity=GTALCS_USA, overwrite=True, progress=progress)
        facts = os.stat(image)
        with open(note_path(image), "w", encoding="utf8") as f:
            json.dump({"made_from": stamp, "file": [facts.st_size, facts.st_mtime_ns], "crc": crc}, f, indent=1)
    except OSError as error:
        raise Problem(f"The ISO could not be written: {error}. Type /patch to try again.") from error
    except IsoError as error:
        options.iso_file = type(options).iso_file  # ask again next time
        raise Problem(f"The ISO could not be made: {error}. Type /patch to choose another file.") from error
    except (ValueError, KeyError) as error:
        raise Problem(f"The ISO could not be made: {error}") from error
    finally:
        unlock()
    return Image(image, crc)


# ---- PCSX2 ----

def documents_folder() -> str:
    if sys.platform != "win32":
        return os.path.join(os.path.expanduser("~"), "Documents")
    import ctypes
    buffer = ctypes.create_unicode_buffer(260)
    ctypes.windll.shell32.SHGetFolderPathW(None, 5, None, 0, buffer)  # follows a moved Documents folder
    return buffer.value


def pcsx2_folder(exe: str) -> Optional[str]:
    """Where PCSX2 keeps its settings, if that can be told."""
    beside = os.path.dirname(exe)
    if exe and any(os.path.isfile(os.path.join(beside, name)) for name in ("portable.ini", "portable.txt")):
        return beside
    folders = [os.path.join(documents_folder(), "PCSX2")]
    if sys.platform.startswith("linux"):
        config = os.environ.get("XDG_CONFIG_HOME") or os.path.join(os.path.expanduser("~"), ".config")
        folders.insert(0, os.path.join(config, "PCSX2"))
    return next((f for f in folders if os.path.isdir(os.path.join(f, "inis"))), None)


def game_settings(exe: str, crc: int, slot: int, widescreen: bool) -> Optional[str]:
    """Settings for this one image only: they turn PINE on while it runs, and show it in 16:9 once widescreen was turned
    on in the game. A file the player has changed stays as it is. Returns the file if it now says what the client needs."""
    folder = pcsx2_folder(exe)
    if not folder:
        return None
    path = os.path.join(folder, "gamesettings", f"{SERIAL}_{crc:08X}.ini")
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        if os.path.exists(path):
            with open(path, encoding="utf8") as f:
                if not OUR_SETTINGS.fullmatch(f.read()):
                    return None
        with open(path, "w", encoding="utf8") as f:
            f.write(f"[EmuCore]\nEnablePINE = true\nPINESlot = {slot}\n"
                    + "\n[EmuCore/GS]\nAspectRatio = 16:9\n" * widescreen)
    except (OSError, ValueError):  # a read-only folder, or a file that is not text
        return None
    return path


def start_pcsx2(exe: str, image: str) -> None:
    flags: Dict[str, Any] = {"start_new_session": True}
    if sys.platform == "win32":
        import ctypes
        if ctypes.windll.shell32.IsUserAnAdmin():
            raise Problem(f"Archipelago runs as administrator, and PCSX2 should not. Open PCSX2 yourself "
                          f"and start this image in it: {image}")
        flags = {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP}
    import Utils
    try:
        subprocess.Popen([exe, image], cwd=os.path.dirname(exe), env=Utils.env_cleared_lib_path(),
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **flags)
    except OSError as error:
        raise Problem(f"PCSX2 could not be started ({error}). Open this image in it yourself: {image}") from error


# ---- both, for the client ----

async def make_and_start(ctx: "GtaLcsContext", force: bool = False) -> None:
    from settings import get_settings

    from ..world import GtaLcsWorld
    from .context import HINT_AFTER, WIDE_FILE
    if ctx.building:
        logger.info("The ISO is already being made.")
        return
    ctx.building = True
    loop = asyncio.get_running_loop()
    options, output = ctx.options, str(get_settings().general_options.output_path)
    try:
        image = await asyncio.to_thread(
            make_image, ctx.patch, options, output, GtaLcsWorld.world_version.as_simple_string(),
            lambda text: loop.call_soon_threadsafe(logger.info, text), force, ctx.exit_event.is_set)
        logger.info(f"Your ISO is ready: {image.path}")
        ctx.image, exe = image, ctx.pcsx2
        ctx.wide = bool(ctx.handed_file.get(ctx.patch.choices.seed + WIDE_FILE))    # as the last save had it
        game_settings(exe, image.crc, ctx.pine.slot, ctx.wide)
        await ctx.first_look.wait()
        if ctx.pcsx2_open:
            if not ctx.last or force:
                logger.info("PCSX2 is already open: start the ISO there.")
        elif options.start_pcsx2 and os.path.isfile(exe):
            start_pcsx2(exe, image.path)
            ctx.hint_at = time.monotonic() + HINT_AFTER
            logger.info("Starting PCSX2.")
        elif exe and not os.path.isfile(exe):
            logger.warning(f"PCSX2 is not at {exe} any more. Type /pcsx2 to choose it, or open the ISO yourself.")
        else:
            logger.info("Open the ISO in PCSX2 to play. The client can do that for you: type /pcsx2 and choose "
                        "your PCSX2 program.")
    except Problem as problem:
        logger.error(str(problem))
        ctx.gui_error("Grand Theft Auto: Liberty City Stories", str(problem))
    except Stopped:
        pass
    except Exception:
        logger.exception("The ISO could not be made because of an unexpected error.")
    finally:
        ctx.building = False
