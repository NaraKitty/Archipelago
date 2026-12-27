from worlds.LauncherComponents import Component, SuffixIdentifier, Type, components
from worlds.LauncherComponents import launch as launch_component

from .world import GtaSaWorld as GtaSaWorld


def launch_client(*args: str) -> None:
    from .client import launch  # only now, so that making seeds never loads the client
    launch_component(launch, name="GTA San Andreas PS2 Client", args=args)


components.append(Component("GTA San Andreas PS2 Client", func=launch_client, component_type=Type.CLIENT, game_name=GtaSaWorld.game,
                            file_identifier=SuffixIdentifier(".apgtasa"), supports_uri=True,
                            description="Make your Grand Theft Auto: San Andreas ISO and play it in PCSX2."))
