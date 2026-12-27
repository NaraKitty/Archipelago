from worlds.LauncherComponents import Component, SuffixIdentifier, Type, components
from worlds.LauncherComponents import launch as launch_component

from .world import GtaLcsWorld as GtaLcsWorld


def launch_client(*args: str) -> None:
    from .client import launch  # only now, so that making seeds never loads the client
    launch_component(launch, name="GTA Liberty City Stories PS2 Client", args=args)


components.append(Component("GTA Liberty City Stories PS2 Client", func=launch_client, component_type=Type.CLIENT, game_name=GtaLcsWorld.game,
                            file_identifier=SuffixIdentifier(".apgtalcs"), supports_uri=True,
                            description="Make your Grand Theft Auto: Liberty City Stories ISO and play it in PCSX2."))
