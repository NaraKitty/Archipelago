from worlds.LauncherComponents import Component, SuffixIdentifier, Type, components
from worlds.LauncherComponents import launch as launch_component

from .world import GtaVcsWorld as GtaVcsWorld


def launch_client(*args: str) -> None:
    from .client import launch  # only now, so that making seeds never loads the client
    launch_component(launch, name="GTA Vice City Stories PS2 Client", args=args)


components.append(Component("GTA Vice City Stories PS2 Client", func=launch_client, component_type=Type.CLIENT, game_name=GtaVcsWorld.game,
                            file_identifier=SuffixIdentifier(".apgtavcs"), supports_uri=True,
                            description="Make your Grand Theft Auto: Vice City Stories ISO and play it in PCSX2."))
