"""Runtime paths for source execution and frozen PyInstaller desktop builds."""

from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import sys
from typing import List, Optional, Set, Tuple


APP_NAMESPACE = "GameMods"
APP_FOLDER_NAME = "PalworldToolbox"
DATA_DIR_ENV_VAR = "PALWORLD_TOOLBOX_DATA_DIR"

_FOLDERID_LOCAL_APPDATA = "F1B32785-6FBA-4FCF-9D55-7B8E7F157091"
_MIGRATED_PAIRS: Set[Tuple[str, str]] = set()


def is_frozen() -> bool:
    return bool(getattr(sys, "frozen", False))


def exe_dir() -> Path:
    """Directory containing the executable (frozen) or project root (source)."""
    if is_frozen():
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def user_local_data_dir() -> Path:
    """Return the per-user local application data base directory."""
    if os.name == "nt":
        env_local = (os.environ.get("LOCALAPPDATA") or "").strip()
        if env_local:
            return Path(env_local)
        known = _windows_known_folder(_FOLDERID_LOCAL_APPDATA)
        if known is not None:
            return known
        return Path.home() / "AppData" / "Local"
    xdg_data = (os.environ.get("XDG_DATA_HOME") or "").strip()
    if xdg_data:
        return Path(xdg_data).expanduser()
    return Path.home() / ".local" / "share"


def _portable_data_dir() -> Optional[Path]:
    """Optional opt-in portable mode when a `.portable` marker sits beside the exe."""
    if not is_frozen():
        return None
    base = exe_dir()
    exe_stem = Path(sys.executable).stem
    markers = (base / ".portable", base / f"{exe_stem}.portable")
    if any(marker.exists() for marker in markers):
        return base / f"{APP_FOLDER_NAME}_Data"
    return None


def app_root() -> Path:
    """Writable directory for Palworld Toolbox cache, vendor tools, and config.

    - Environment override (`PALWORLD_TOOLBOX_DATA_DIR`) takes top priority.
    - Frozen onefile exe defaults to `%LOCALAPPDATA%\\GameMods\\PalworldToolbox`
      so running the exe from arbitrary or shared folders never litters or
      conflicts with other executables.
    - Opt-in portable mode (`.portable` file beside the exe) stores data in a
      dedicated `PalworldToolbox_Data` subfolder beside the exe.
    - Source runs stay inside the repository project directory.
    """
    env_override = (os.environ.get(DATA_DIR_ENV_VAR) or "").strip()
    if env_override:
        return Path(env_override).expanduser().resolve()
    if is_frozen():
        portable = _portable_data_dir()
        if portable is not None:
            return portable
        return user_local_data_dir() / APP_NAMESPACE / APP_FOLDER_NAME
    return Path(__file__).resolve().parent.parent


def resource_root() -> Path:
    if is_frozen() and hasattr(sys, "_MEIPASS"):
        return Path(getattr(sys, "_MEIPASS"))
    return Path(__file__).resolve().parent.parent


def app_icon_path() -> Optional[Path]:
    candidates = [resource_root() / "app.ico"]
    here = Path(__file__).resolve()
    for parent in here.parents:
        candidates.append(parent / "logo" / "app.ico")
    for path in candidates:
        if path.is_file():
            return path
    return None


def data_dir() -> Path:
    return app_root() / "data"


def cache_dir() -> Path:
    return data_dir() / "cache"


def vendor_dir() -> Path:
    bundled = resource_root() / "palworld_toolbox" / "vendor"
    if bundled.is_dir():
        return bundled
    return Path(__file__).resolve().parent / "vendor"


def config_path() -> Path:
    return data_dir() / "config.json"


def webview_data_dir() -> Path:
    """Isolated WebView2 user-data directory for Palworld Toolbox."""
    return app_root() / "webview"


def web_ui_dir() -> Path:
    return resource_root() / "palworld_toolbox" / "ui" / "web"


def locales_dir() -> Path:
    return resource_root() / "palworld_toolbox" / "locales"


def _same_path(left: Path, right: Path) -> bool:
    try:
        return left.resolve() == right.resolve()
    except OSError:
        return str(left) == str(right)


def _dir_non_empty(path: Path) -> bool:
    if not path.is_dir():
        return False
    try:
        return any(path.iterdir())
    except OSError:
        return False


def _is_palworld_config(path: Path) -> bool:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return False
    if not isinstance(raw, dict):
        return False
    if "custom_game_paths" in raw and "custom_install_dir" not in raw:
        return False
    return True


def _migrate_legacy_exe_data_from(legacy_root: Path, target_root: Path) -> List[str]:
    """Non-destructively copy legacy exe-adjacent Palworld data into `target_root`."""
    if _same_path(legacy_root, target_root) or not legacy_root.is_dir():
        return []

    legacy_data = legacy_root / "data"
    if not legacy_data.is_dir():
        return []

    target_data = target_root / "data"
    copied: List[str] = []

    for sub_name in ("cache", "vendor"):
        src_sub = legacy_data / sub_name
        dst_sub = target_data / sub_name
        if _dir_non_empty(src_sub) and not _dir_non_empty(dst_sub):
            try:
                shutil.copytree(src_sub, dst_sub, dirs_exist_ok=True)
                copied.append(f"data/{sub_name}")
            except OSError:
                pass

    legacy_cfg = legacy_data / "config.json"
    target_cfg = target_data / "config.json"
    if legacy_cfg.is_file() and not target_cfg.exists() and _is_palworld_config(legacy_cfg):
        try:
            target_cfg.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(legacy_cfg, target_cfg)
            copied.append("data/config.json")
        except OSError:
            pass

    return copied


def migrate_legacy_exe_data(*, force: bool = False) -> List[str]:
    """Migrate legacy exe-adjacent Palworld data into the isolated app data dir."""
    if not is_frozen():
        return []
    legacy_root = exe_dir()
    target_root = app_root()
    key = (str(legacy_root), str(target_root))
    if not force and key in _MIGRATED_PAIRS:
        return []
    _MIGRATED_PAIRS.add(key)
    return _migrate_legacy_exe_data_from(legacy_root, target_root)


def _windows_known_folder(folder_guid: str) -> Optional[Path]:
    try:
        import ctypes
        from ctypes import wintypes
        import uuid

        class GUID(ctypes.Structure):
            _fields_ = [
                ("Data1", wintypes.DWORD),
                ("Data2", wintypes.WORD),
                ("Data3", wintypes.WORD),
                ("Data4", wintypes.BYTE * 8),
            ]

        folder_uuid = uuid.UUID(folder_guid)
        folder_id = GUID(
            folder_uuid.time_low,
            folder_uuid.time_mid,
            folder_uuid.time_hi_version,
            (wintypes.BYTE * 8).from_buffer_copy(folder_uuid.bytes[8:]),
        )
        path_ptr = ctypes.c_wchar_p()
        get_folder = ctypes.windll.shell32.SHGetKnownFolderPath
        get_folder.argtypes = [
            ctypes.POINTER(GUID),
            wintypes.DWORD,
            wintypes.HANDLE,
            ctypes.POINTER(ctypes.c_wchar_p),
        ]
        get_folder.restype = ctypes.HRESULT
        hr = get_folder(ctypes.byref(folder_id), 0, None, ctypes.byref(path_ptr))
        if hr != 0 or not path_ptr.value:
            return None
        try:
            return Path(path_ptr.value)
        finally:
            ctypes.windll.ole32.CoTaskMemFree(path_ptr)
    except Exception:
        return None
