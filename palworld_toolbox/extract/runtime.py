"""Load CUE4Parse via pythonnet and mount a Palworld pak directory."""

from __future__ import annotations

import os
from pathlib import Path
import sys
from typing import Any, Optional

from ..paths import data_dir, vendor_dir

_PROVIDER: Any = None
_PROVIDER_KEY: Optional[str] = None


class ExtractError(RuntimeError):
    """Raised when local extraction cannot start or finish."""


def cue4parse_lib_candidates() -> list[Path]:
    local = Path(os.environ.get("LOCALAPPDATA", "")) / "cue4parse" / "libs"
    return [
        vendor_dir() / "cue4parse",
        data_dir() / "vendor" / "cue4parse",
        local,
        Path(r"D:\Tools\pal-v11-probe\cli"),
    ]


def mappings_candidates() -> list[Path]:
    return [
        vendor_dir() / "Mappings.usmap",
        data_dir() / "vendor" / "Mappings.usmap",
        Path(os.environ.get("TEMP", ".")) / "palworld-probe" / "Mappings.usmap",
    ]


def find_mappings() -> Path:
    for path in mappings_candidates():
        if path.is_file() and path.stat().st_size > 1000:
            return path
    raise ExtractError("mappings_missing")


def find_cue4parse_libs() -> Path:
    for path in cue4parse_lib_candidates():
        if (path / "CUE4Parse.dll").is_file():
            return path
    raise ExtractError("cue4parse_missing")


def _ensure_pythonnet() -> None:
    try:
        import pythonnet  # noqa: F401
    except ImportError as exc:
        raise ExtractError("pythonnet_missing") from exc


def load_runtime() -> Path:
    _ensure_pythonnet()
    libs = find_cue4parse_libs()
    lib_str = str(libs)
    if lib_str not in sys.path:
        sys.path.append(lib_str)
    import pythonnet

    pythonnet.load("coreclr")
    import clr

    clr.AddReference("CUE4Parse")
    clr.AddReference("CUE4Parse-Conversion")
    clr.AddReference("Newtonsoft.Json")
    return libs


def _init_compression() -> None:
    from CUE4Parse.Compression import OodleHelper, ZlibHelper

    temp = Path(os.environ.get("TEMP", "."))
    oodle_name = str(OodleHelper.OodleFileName)
    zlib_name = str(ZlibHelper.DLL_NAME)
    search = [
        temp / oodle_name,
        data_dir() / "vendor" / oodle_name,
        vendor_dir() / oodle_name,
        Path.cwd() / oodle_name,
    ]
    oodle_path = next((p for p in search if p.is_file()), temp / oodle_name)
    if not oodle_path.is_file():
        OodleHelper.DownloadOodleDll(str(oodle_path))
    OodleHelper.Initialize(str(oodle_path))

    zlib_search = [
        temp / zlib_name,
        data_dir() / "vendor" / zlib_name,
        vendor_dir() / zlib_name,
    ]
    zlib_path = next((p for p in zlib_search if p.is_file()), temp / zlib_name)
    if not zlib_path.is_file():
        ZlibHelper.DownloadDll(str(zlib_path))
    ZlibHelper.Initialize(str(zlib_path))


def mount_pak(pak_dir: Path) -> Any:
    global _PROVIDER, _PROVIDER_KEY
    key = str(pak_dir.resolve())
    if _PROVIDER is not None and _PROVIDER_KEY == key:
        return _PROVIDER

    load_runtime()
    _init_compression()

    from System import StringComparer
    from System.IO import SearchOption
    from CUE4Parse.Encryption.Aes import FAesKey
    from CUE4Parse.FileProvider import DefaultFileProvider
    from CUE4Parse.MappingsProvider.Usmap import FileUsmapTypeMappingsProvider
    from CUE4Parse.UE4.Objects.Core.Misc import FGuid
    from CUE4Parse.UE4.Versions import EGame, VersionContainer

    mappings = find_mappings()
    provider = DefaultFileProvider(
        str(pak_dir),
        SearchOption.TopDirectoryOnly,
        VersionContainer(EGame.GAME_Palworld),
        StringComparer.OrdinalIgnoreCase,
    )
    provider.MappingsContainer = FileUsmapTypeMappingsProvider(str(mappings))
    provider.Initialize()
    provider.SubmitKey(FGuid(0, 0, 0, 0), FAesKey(bytearray(32)))
    provider.PostMount()
    _PROVIDER = provider
    _PROVIDER_KEY = key
    return provider


def reset_provider() -> None:
    global _PROVIDER, _PROVIDER_KEY
    _PROVIDER = None
    _PROVIDER_KEY = None
