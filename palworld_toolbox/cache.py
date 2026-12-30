"""BuildID / pak fingerprint cache helpers."""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any, Dict, Optional

from .detect import DetectedInstall, pak_fingerprint
from .paths import cache_dir


def cache_key(install: DetectedInstall) -> str:
    if install.build_id:
        return str(install.build_id)
    if install.pak_path:
        fp = pak_fingerprint(install.pak_path)
        return f"pak-{fp['size']}-{fp['mtime_ns']}"
    return "unknown"


def cache_path_for(install: DetectedInstall) -> Path:
    return cache_dir() / cache_key(install)


def meta_path(cache_path: Path) -> Path:
    return cache_path / "meta.json"


def read_meta(cache_path: Path) -> Dict[str, Any]:
    path = meta_path(cache_path)
    if not path.is_file():
        return {}
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        return raw if isinstance(raw, dict) else {}
    except Exception:
        return {}


def write_meta(cache_path: Path, payload: Dict[str, Any]) -> None:
    cache_path.mkdir(parents=True, exist_ok=True)
    meta_path(cache_path).write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def current_fingerprint(install: DetectedInstall) -> Dict[str, Any]:
    data: Dict[str, Any] = {"build_id": install.build_id, "cache_key": cache_key(install)}
    if install.pak_path and install.pak_path.is_file():
        data.update(pak_fingerprint(install.pak_path))
    return data


def cache_is_fresh(install: DetectedInstall) -> bool:
    if not install.pak_path:
        return False
    path = cache_path_for(install)
    catalog = path / "catalog.json"
    if not catalog.is_file():
        return False
    meta = read_meta(path)
    current = current_fingerprint(install)
    return (
        str(meta.get("build_id") or "") == str(current.get("build_id") or "")
        and int(meta.get("size") or 0) == int(current.get("size") or 0)
        and int(meta.get("mtime_ns") or 0) == int(current.get("mtime_ns") or 0)
        and (path / "maps" / "MainMap.png").is_file()
    )


def latest_successful_cache() -> Optional[Path]:
    root = cache_dir()
    if not root.is_dir():
        return None
    candidates = [p for p in root.iterdir() if p.is_dir() and (p / "catalog.json").is_file()]
    if not candidates:
        return None
    candidates.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    return candidates[0]


def mark_success(install: DetectedInstall, extra: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    path = cache_path_for(install)
    payload = current_fingerprint(install)
    payload["extracted_at"] = datetime.now(timezone.utc).isoformat()
    payload["install_dir"] = str(install.install_dir) if install.install_dir else ""
    if extra:
        payload.update(extra)
    write_meta(path, payload)
    return payload
