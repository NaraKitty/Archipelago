"""Everything that runs on the player's computer during a game. Nothing here is loaded while a seed is made."""
from . import launch as _launch  # noqa: F401  first, or loading that file later would replace the function below


def launch(*args: str) -> None:
    """The GTA Liberty City Stories PS2 Client. Takes an .apgtalcs file or an archipelago:// link, and the usual client arguments."""
    import asyncio
    import logging
    import os

    import colorama
    import settings
    import Utils
    from CommonClient import get_base_parser, handle_url_arg

    from ..patchfile import GtaLcsPatch, read_patch
    from ..world import GtaLcsWorld
    from .context import main

    Utils.init_logging("GtaLcsPs2Client", exception_logger="Client")
    logging.getLogger().setLevel(logging.INFO)
    parser = get_base_parser(description="GTA Liberty City Stories PS2 Client, for the game running in PCSX2.")
    parser.add_argument("--name", default=None, help="Slot name to connect as.")
    parser.add_argument("--pine-slot", type=int, help="PINE slot of PCSX2 for this client, instead of host.yaml's.")
    parser.add_argument("--pcsx2", default="", help="PCSX2 program for this client, instead of host.yaml's.")
    parser.add_argument("url", nargs="?", metavar="file or link",
                        help=f"An {GtaLcsPatch.patch_file_ending} file or an archipelago:// link.")
    parsed = parser.parse_args(args)

    patch = None
    if parsed.url and parsed.url.endswith(GtaLcsPatch.patch_file_ending):
        try:
            patch = read_patch(parsed.url)
        except Exception as error:  # whatever is wrong with the file, the player needs one plain sentence
            Utils.messagebox("Grand Theft Auto: Liberty City Stories", f"{os.path.basename(parsed.url)} cannot be used: {error}", error=True)
        else:
            parsed.connect = parsed.connect or patch.server
        parsed.url = None
    parsed = handle_url_arg(parsed, parser)

    settings.no_gui = not Utils.gui_enabled  # no file windows in a terminal-only client
    colorama.just_fix_windows_console()
    try:
        asyncio.run(main(patch, GtaLcsWorld.settings, parsed.connect, parsed.name, parsed.password,
                         parsed.pine_slot, parsed.pcsx2))
    except KeyboardInterrupt:
        pass
    colorama.deinit()
