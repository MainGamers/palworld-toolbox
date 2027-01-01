"""Load CUE4Parse via pythonnet and mount a Palworld pak directory."""

from __future__ import annotations

import gzip
import hashlib
import io
import os
import tempfile
from urllib.request import urlopen
import zipfile
from pathlib import Path
import sys
from typing import Any, Optional

from ..paths import data_dir, is_frozen, vendor_dir

_PROVIDER: Any = None
_PROVIDER_KEY: Optional[str] = None


class ExtractError(RuntimeError):
    """Raised when local extraction cannot start or finish."""


def cue4parse_lib_candidates() -> list[Path]:
    paths = [vendor_dir() / "cue4parse"]
    if not is_frozen():
        if os.getenv("CUE4PARSE_LIB_DIR"):
            paths.insert(0, Path(os.environ["CUE4PARSE_LIB_DIR"]))
        if os.getenv("LOCALAPPDATA"):
            paths.append(Path(os.environ["LOCALAPPDATA"]) / "cue4parse" / "libs")
    return paths


def mappings_candidates() -> list[Path]:
    return [vendor_dir() / "Mappings.usmap"]


def find_mappings() -> Path:
    for path in mappings_candidates():
        if path.is_file() and path.stat().st_size > 1000:
            return path
    raise ExtractError("mappings_missing")


def find_cue4parse_libs() -> Path:
    for path in cue4parse_lib_candidates():
        if all((path / name).is_file() for name in (
            "CUE4Parse.dll", "CUE4Parse-Conversion.dll", "CUE4Parse-Natives.dll", "Newtonsoft.Json.dll"
        )):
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

    try:
        pythonnet.load("coreclr", runtime_config=str(vendor_dir() / "extractor.runtimeconfig.json"))
    except Exception as exc:
        raise ExtractError("dotnet_missing") from exc
    try:
        import clr
        for name in ("CUE4Parse", "CUE4Parse-Conversion", "Newtonsoft.Json"):
            clr.AddReference(str(libs / (name + ".dll")))
    except Exception as exc:
        raise ExtractError("cue4parse_missing") from exc
    return libs


# 对应 CUE4Parse 的 Windows x64 上游发布物。校验解压后的 DLL，拒绝载入未校验的临时文件。
_CODECS = {
    "oodle-data-shared.dll": (
        "https://github.com/WorkingRobot/OodleUE/releases/download/2026-06-04-1357/clang-cl-x64-release.zip",
        "cba19529d0a3b5ec9c630e95652af01e123ae29a34a8a5f7507f5bcf23d9e82b",
    ),
    "zlib-ng2.dll": (
        "https://github.com/NotOfficer/Zlib-ng.NET/releases/download/1.0.0/zlib-ng2.dll.gz",
        "454be2f3d10f804ace577198401431db5e95d0286b59589bc28a40085388e7c2",
    ),
}


def _codec(name: str) -> Path:
    url, digest = _CODECS[name]
    target = data_dir() / "vendor" / digest / name
    if target.is_file() and hashlib.sha256(target.read_bytes()).hexdigest() == digest:
        return target
    with urlopen(url, timeout=45) as response:
        raw = io.BytesIO(response.read(8 * 1024 * 1024))
    if url.endswith(".zip"):
        with zipfile.ZipFile(raw) as archive, archive.open("bin/" + name) as stream:
            payload = stream.read(2 * 1024 * 1024)
    else:
        with gzip.GzipFile(fileobj=raw) as stream:
            payload = stream.read(2 * 1024 * 1024)
    if hashlib.sha256(payload).hexdigest() != digest:
        raise ExtractError("codec_failed")
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        stage = Path(tmp) / name
        stage.write_bytes(payload)
        stage.replace(target)
    return target


def _init_compression() -> None:
    try:
        from CUE4Parse.Compression import OodleHelper, ZlibHelper
        OodleHelper.Initialize(str(_codec("oodle-data-shared.dll")))
        ZlibHelper.Initialize(str(_codec("zlib-ng2.dll")))
        if OodleHelper.Instance is None or ZlibHelper.Instance is None:
            raise ExtractError("codec_failed")
    except Exception as exc:
        raise ExtractError("codec_failed") from exc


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
