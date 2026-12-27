from worlds.LauncherComponents import Component, SuffixIdentifier, Type, components
from worlds.LauncherComponents import launch as launch_component

from .world import Gta3World as Gta3World


def launch_client(*args: str) -> None:
    from .client import launch  # only now, so that making seeds never loads the client
    launch_component(launch, name="GTA III PS2 Client", args=args)


components.append(Component("GTA III PS2 Client", func=launch_client, component_type=Type.CLIENT, game_name=Gta3World.game,
                            file_identifier=SuffixIdentifier(".apgta3"), supports_uri=True,
                            description="Make your Grand Theft Auto III ISO and play it in PCSX2."))
