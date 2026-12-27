"""The world's section in host.yaml. Only the client reads it; making a seed never needs the disc."""
import os
from typing import Union

import settings


class IsoFile(settings.UserFilePath):
    """Your own ISO of the USA version of Grand Theft Auto: Vice City for PlayStation 2 (SLUS-20552, version 1.40), as an
    .iso file. It is only read, never changed."""
    description = "your Grand Theft Auto: Vice City (USA) PlayStation 2 ISO"

    def exists(self) -> bool:
        return os.path.isfile(self.resolve())

    @classmethod
    def validate(cls, path: str) -> None:
        """A quick look only: this runs on every access. The patcher checks the whole content."""
        from .patching.iso_patcher import GTAVC_USA, Disc, IsoError, quick_check
        size = os.path.getsize(path)
        if size != GTAVC_USA["size"]:
            raise ValueError(f"{os.path.basename(path)} is not a plain .iso of the USA disc: it has {size:,} bytes "
                             f"instead of {GTAVC_USA['size']:,}. Compressed images (.chd, .cso) have to be "
                             f"turned back into an .iso first.")
        with open(path, "rb") as f:
            try:
                quick_check(Disc(f, size), GTAVC_USA)
            except (IsoError, KeyError) as error:
                raise ValueError(f"{os.path.basename(path)} is not an unchanged image of the USA version of Grand "
                                 f"Theft Auto: Vice City (SLUS-20552): {error}.") from error


class Pcsx2Path(settings.OptionalUserFilePath):
    """Your PCSX2 program (pcsx2-qt.exe on Windows). The client then opens the finished game by itself.
    The command /pcsx2 in the client asks for it. If you write it here, use forward slashes: C:/PCSX2/pcsx2-qt.exe
    Leave it empty to open the game in PCSX2 yourself."""
    description = "PCSX2"
    is_exe = True

    def resolve(self) -> str:
        return super().resolve() if self else ""

    def exists(self) -> bool:
        return os.path.isfile(self.resolve())


class PineSlot(int):
    """The Slot under PINE Settings in PCSX2 (Settings > Advanced). 28011 is what PCSX2 uses by default."""


class StartPcsx2(settings.Bool):
    """Start PCSX2 once the game is ready. This needs pcsx2_path."""


class GtaVcSettings(settings.Group):
    iso_file: IsoFile = IsoFile("Grand Theft Auto - Vice City (USA) (v1.40).iso")
    pcsx2_path: Pcsx2Path = Pcsx2Path("")
    pine_slot: PineSlot = PineSlot(28011)
    start_pcsx2: Union[StartPcsx2, bool] = True
