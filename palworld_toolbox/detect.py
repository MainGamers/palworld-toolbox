"""Detect a local Steam Palworld install without hard-coded user paths."""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
import re
import string
import sys
from typing import Dict, List, Optional, Sequence

from .paths import config_path

STEAM_APP_ID = "1623730"
PAK_RELATIVE = Path("Pal") / "Content" / "Paks" / "Pal-Windows.pak"
EXE_CANDIDATES = (
    Path("Palworld.exe"),
    Path("Pal") / "Binaries" / "Win64" / "Palworld-Win64-Shipping.exe",
)
INSTALL_DIR_NAMES = ("Palworld",)


@dataclass(frozen=True)
class DetectedInstall:
    installed: bool
    install_dir: Optional[Path]
    pak_path: Optional[Path]
    manifest_path: Optional[Path]
    build_id: str
    source: str
    reason: str = ""


def _load_config() -> Dict[str, object]:
    path = config_path()
    if not path.is_file():
        return {}
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        return raw if isinstance(raw, dict) else {}
    except Exception:
        return {}


def save_custom_install_dir(folder: Optional[str]) -> None:
    path = config_path()
    data = _load_config()
    if folder:
        data["custom_install_dir"] = str(Path(folder).resolve())
    else:
        data.pop("custom_install_dir", None)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def get_steam_library_roots() -> List[Path]:
    roots: List[Path] = []
    if sys.platform == "win32":
        try:
            import winreg

            for hive, subkey, val in (
                (winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam", "SteamPath"),
                (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Valve\Steam", "InstallPath"),
                (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Valve\Steam", "InstallPath"),
            ):
                try:
                    with winreg.OpenKey(hive, subkey) as key:
                        steam_dir, _ = winreg.QueryValueEx(key, val)
                        if steam_dir:
                            p = Path(steam_dir)
                            if p.is_dir() and p not in roots:
                                roots.append(p)
                except OSError:
                    continue
        except Exception:
            pass

    extra: List[Path] = []
    for root in list(roots):
        vdf = root / "steamapps" / "libraryfolders.vdf"
        if not vdf.is_file():
            continue
        try:
            text = vdf.read_text(encoding="utf-8", errors="ignore")
            for match in re.finditer(r'"path"\s+"([^"]+)"', text):
                lib = Path(match.group(1).replace("\\\\", "\\"))
                if lib.is_dir() and lib not in roots and lib not in extra:
                    extra.append(lib)
        except OSError:
            continue
    return roots + extra


def parse_acf_field(acf_path: Path, field: str) -> str:
    if not acf_path.is_file():
        return ""
    try:
        text = acf_path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return ""
    match = re.search(rf'"{re.escape(field)}"\s+"([^"]+)"', text)
    return match.group(1).strip() if match else ""


def _has_game_files(folder: Path) -> bool:
    if not folder.is_dir():
        return False
    if (folder / PAK_RELATIVE).is_file():
        return True
    return any((folder / rel).is_file() for rel in EXE_CANDIDATES)


def _result_for(folder: Path, source: str, manifest: Optional[Path] = None) -> DetectedInstall:
    pak = folder / PAK_RELATIVE
    build_id = parse_acf_field(manifest, "buildid") if manifest else ""
    if not pak.is_file():
        return DetectedInstall(
            installed=True,
            install_dir=folder,
            pak_path=None,
            manifest_path=manifest,
            build_id=build_id,
            source=source,
            reason="pak_missing",
        )
    return DetectedInstall(
        installed=True,
        install_dir=folder,
        pak_path=pak,
        manifest_path=manifest,
        build_id=build_id,
        source=source,
    )


def detect_palworld(
    steam_roots: Optional[Sequence[Path]] = None,
    custom_dir: Optional[str] = None,
) -> DetectedInstall:
    config = _load_config()
    override = custom_dir if custom_dir is not None else str(config.get("custom_install_dir") or "")
    if override:
        custom = Path(override)
        if _has_game_files(custom):
            return _result_for(custom, "custom")

    roots = list(steam_roots) if steam_roots is not None else get_steam_library_roots()
    for lib_root in roots:
        steamapps = lib_root / "steamapps"
        acf = steamapps / f"appmanifest_{STEAM_APP_ID}.acf"
        install_name = parse_acf_field(acf, "installdir")
        if install_name:
            candidate = steamapps / "common" / install_name
            if _has_game_files(candidate):
                return _result_for(candidate, "steam_manifest", acf)

    for lib_root in roots:
        common = lib_root / "steamapps" / "common"
        for dir_name in INSTALL_DIR_NAMES:
            candidate = common / dir_name
            if _has_game_files(candidate):
                acf = lib_root / "steamapps" / f"appmanifest_{STEAM_APP_ID}.acf"
                return _result_for(candidate, "steam_common", acf if acf.is_file() else None)

    if sys.platform == "win32":
        common_bases = (
            Path("Program Files (x86)") / "Steam" / "steamapps" / "common",
            Path("Program Files") / "Steam" / "steamapps" / "common",
            Path("Steam") / "steamapps" / "common",
            Path("SteamLibrary") / "steamapps" / "common",
            Path("Games") / "SteamLibrary" / "steamapps" / "common",
        )
        for drive in string.ascii_uppercase:
            drive_root = Path(f"{drive}:\\")
            if not drive_root.exists():
                continue
            for base in common_bases:
                candidate = drive_root / base / "Palworld"
                if _has_game_files(candidate):
                    return _result_for(candidate, "drive_scan")

    return DetectedInstall(
        installed=False,
        install_dir=None,
        pak_path=None,
        manifest_path=None,
        build_id="",
        source="none",
        reason="not_installed",
    )


def pak_fingerprint(pak_path: Path) -> Dict[str, object]:
    stat = pak_path.stat()
    return {
        "path": str(pak_path),
        "size": int(stat.st_size),
        "mtime_ns": int(getattr(stat, "st_mtime_ns", int(stat.st_mtime * 1_000_000_000))),
    }
