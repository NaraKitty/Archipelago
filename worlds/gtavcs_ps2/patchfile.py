"""The .apgtavcs file: one player's choices for one seed. It holds nothing from the game itself."""
import hashlib
import json
import os
import zipfile
from typing import TYPE_CHECKING, Dict, Optional

from worlds.Files import APPatch

from . import names
from .options import PATCH_CHOICES, PATCH_TOGGLES, PATCH_VALUES
from .patching.build import Settings

if TYPE_CHECKING:
    from .world import GtaVcsWorld

CHOICES = "choices-1.json"
KEY_DIGITS = 20     # the game keeps 23 characters
MAX_SIZE = 1 << 20  # real files have a few thousand bytes


def make_seed_key(world: "GtaVcsWorld") -> str:
    """Tells games apart, in the ISO, in the saves and in the slot data. It depends on where every item is, so a
    seed number used twice with other options gives another key."""
    placed = sorted((spot.player, spot.address, spot.item.player, spot.item.code)
                    for spot in world.multiworld.get_filled_locations()
                    if spot.address is not None and spot.item.code is not None)
    facts = [world.multiworld.seed_name, world.player, sorted(world.mission_order.items()), placed]
    return hashlib.sha256(json.dumps(facts).encode("utf8")).hexdigest()[:KEY_DIGITS]


def seed_mark(seed_key: str) -> int:
    """The same as a number for the game's own variables, never 0."""
    return int(hashlib.sha256(seed_key.encode("ascii")).hexdigest()[:8], 16) % 0x7FFFFFFE + 1


def make_choices(world: "GtaVcsWorld") -> Settings:
    options = world.options
    toggles = {theirs: bool(getattr(options, ours).value) for ours, theirs in PATCH_TOGGLES.items()}
    choices = {theirs: PATCH_VALUES.get(getattr(options, ours).current_key, getattr(options, ours).current_key)
               for ours, theirs in PATCH_CHOICES.items()}
    return Settings(
        seed=world.seed_key, seed_mark=seed_mark(world.seed_key),
        random_seed=int(hashlib.sha256(f"{world.multiworld.seed_name} {world.player} looks".encode("utf8")).hexdigest()[:12], 16),
        order=dict(world.mission_order), gate_mode=options.mission_gates.value, free_slots=world.free_slots,
        after_mission={"at_marker": "marker"}.get(options.after_mission.current_key, options.after_mission.current_key),
        hunter_item=bool(options.side_mission_checks), paid_categories=world.paid_categories, shop_checks=world.shop_checks, logos=world.pickup_checks,
        collectible_items=[c.category for c in world.collectibles], rainbow_speed=options.rainbow_speed.value, **toggles, **choices)


class GtaVcsPatch(APPatch):
    """Choices for the disc patcher, plus the player and server data every Archipelago file has."""
    game = names.GAME
    patch_file_ending = ".apgtavcs"
    choices: Settings

    def __init__(self, path: Optional[str] = None, player: Optional[int] = None, player_name: str = "",
                 server: str = "", choices: Optional[Settings] = None) -> None:
        super().__init__(path, player, player_name, server)
        self.choices = choices or Settings()

    def write_contents(self, opened_zipfile: zipfile.ZipFile) -> None:
        super().write_contents(opened_zipfile)
        opened_zipfile.writestr(CHOICES, self.choices.to_json())

    def read_contents(self, opened_zipfile: zipfile.ZipFile) -> Dict[str, object]:
        manifest = super().read_contents(opened_zipfile)
        if manifest.get("game") != self.game:
            raise ValueError(f"This file is for {manifest.get('game')}, not for {self.game}")
        if opened_zipfile.getinfo(CHOICES).file_size > MAX_SIZE:
            raise ValueError(f"{CHOICES} is too large")
        self.choices = Settings.from_json(opened_zipfile.read(CHOICES).decode("utf8"))
        return manifest


def write_patch(world: "GtaVcsWorld", output_directory: str) -> str:
    """Write the player's file into the folder of the seed's output and return its path."""
    name = world.multiworld.get_out_file_name_base(world.player) + GtaVcsPatch.patch_file_ending
    path = os.path.join(output_directory, name)
    GtaVcsPatch(path, world.player, world.multiworld.player_name[world.player], choices=make_choices(world)).write()
    return path


def read_patch(path: str) -> GtaVcsPatch:
    patch = GtaVcsPatch(path)
    patch.read()
    return patch


