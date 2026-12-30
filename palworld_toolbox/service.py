"""High-level detect / extract / catalog orchestration."""

from __future__ import annotations

import threading
from pathlib import Path
from typing import Any, Dict, Optional

from .cache import (
    cache_is_fresh,
    cache_path_for,
    latest_successful_cache,
    mark_success,
    read_meta,
)
from .cache_bundle import export_cache_bundle, import_cache_bundle
from .paths import cache_dir
from .catalog import CATALOG_VERSION, build_catalog, load_catalog
from .detect import DetectedInstall, detect_palworld, save_custom_install_dir
from .extract.icons import extract_ui_icons, item_icons_ready, ui_icons_ready
from .extract.pipeline import extract_game_data
from .extract.runtime import ExtractError
from .extract.textures import ensure_display_maps


class ToolboxService:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._status: Dict[str, Any] = {
            "state": "idle",
            "message": "",
            "percent": 0,
            "error": "",
            "stale": False,
        }
        self._catalog: Optional[Dict[str, Any]] = None
        self._catalog_dir = None
        self._install = detect_palworld()
        self._load_existing_catalog()

    def _catalog_needs_extract(self, path: Optional[Path]) -> bool:
        if not path:
            return False
        raw = path / "raw"
        if not (raw / "items.json").is_file():
            return True
        if not ui_icons_ready(path) or not item_icons_ready(path):
            return True
        catalog = self._catalog if self._catalog_dir == path else load_catalog(path)
        if not catalog:
            return True
        if int(catalog.get("catalogVersion") or 0) != CATALOG_VERSION:
            return True
        if "relics" not in (catalog.get("counts") or {}):
            return True
        if "bounties" not in (catalog.get("counts") or {}):
            return True
        if not (raw / "build_desc_zh.json").is_file() or not (raw / "human_zh.json").is_file():
            return True
        if not (raw / "lab_zh.json").is_file() or not (raw / "ui_zh.json").is_file():
            return True
        return False

    def _prepare_catalog_dir(self, path: Path) -> Optional[Dict[str, Any]]:
        catalog = load_catalog(path)
        raw = path / "raw"
        if catalog and int(catalog.get("catalogVersion") or 0) != CATALOG_VERSION and raw.is_dir() and (raw / "items.json").is_file():
            catalog = build_catalog(path)
        if catalog:
            ensure_display_maps(path)
        return catalog

    def _load_existing_catalog(self) -> None:
        install = self._install
        path = cache_path_for(install) if install.installed else latest_successful_cache()
        if not path or not (path / "catalog.json").is_file():
            path = latest_successful_cache()
        if path and (path / "catalog.json").is_file():
            self._catalog = self._prepare_catalog_dir(path)
            self._catalog_dir = path
            stale = bool(install.installed and (not cache_is_fresh(install) or self._catalog_needs_extract(path)))
            self._status.update({"stale": stale, "state": "ready", "percent": 100, "message": "ready", "error": ""})
            return
        if not install.installed:
            self._status.update({"state": "error", "error": "not_installed", "message": "not_installed"})
        elif not install.pak_path:
            self._status.update({"state": "error", "error": "pak_missing", "message": "pak_missing"})
        else:
            self._status.update({"state": "needs_extract", "message": "needs_extract", "percent": 0, "error": ""})

    def install(self) -> DetectedInstall:
        self._install = detect_palworld()
        return self._install

    def status(self) -> Dict[str, Any]:
        install = self.install()
        meta = read_meta(cache_path_for(install)) if install.installed else {}
        if not meta and self._catalog_dir:
            meta = read_meta(self._catalog_dir)
        stale = bool(
            self._catalog is not None
            and install.installed
            and (not cache_is_fresh(install) or self._catalog_needs_extract(self._catalog_dir))
        )
        state = self._status.get("state") or "idle"
        if self._catalog is not None and state not in {"extracting", "error"}:
            state = "ready"
        elif self._catalog is None and state not in {"extracting", "error"}:
            if not install.installed:
                state = "error"
            elif not install.pak_path:
                state = "error"
            else:
                state = "needs_extract"
        return {
            **self._status,
            "state": state,
            "stale": stale if self._status.get("state") != "extracting" else bool(self._status.get("stale")),
            "installed": install.installed,
            "installDir": str(install.install_dir) if install.install_dir else "",
            "pakPath": str(install.pak_path) if install.pak_path else "",
            "buildId": install.build_id,
            "source": install.source,
            "reason": install.reason,
            "extractedAt": meta.get("extracted_at") or "",
            "cacheKey": meta.get("cache_key") or "",
            "hasCatalog": self._catalog is not None,
            "needsExtract": self._catalog is None and install.installed and bool(install.pak_path),
            "counts": (self._catalog or {}).get("counts") or {},
        }

    def catalog(self) -> Optional[Dict[str, Any]]:
        return self._catalog

    def catalog_dir(self):
        return self._catalog_dir

    def export_bundle(self, dest_zip: Path) -> Dict[str, Any]:
        path = self._catalog_dir
        if not path or not (Path(path) / "catalog.json").is_file():
            raise FileNotFoundError("catalog_missing")
        return export_cache_bundle(Path(path), Path(dest_zip))

    def import_bundle(self, src_zip: Path) -> Dict[str, Any]:
        with self._lock:
            if self._status.get("state") == "extracting":
                raise RuntimeError("extracting")
            install = self.install()
            dest = cache_path_for(install) if install.installed else (self._catalog_dir or (cache_dir() / "imported"))
            dest = Path(dest)
        result = import_cache_bundle(Path(src_zip), dest)
        catalog = self._prepare_catalog_dir(dest) or result.get("catalog")
        self._catalog = catalog
        self._catalog_dir = dest
        self._status.update({"state": "ready", "percent": 100, "message": "ready", "error": "", "stale": False})
        return {"status": self.status(), "manifest": result.get("manifest") or {}}

    def set_custom_dir(self, folder: Optional[str]) -> Dict[str, Any]:
        save_custom_install_dir(folder)
        self._install = detect_palworld()
        self._catalog = None
        self._catalog_dir = None
        self._load_existing_catalog()
        return self.status()

    def ensure_catalog(self, force: bool = False) -> None:
        with self._lock:
            if self._status["state"] == "extracting":
                return
            install = self.install()
            if not force:
                if self._catalog is None:
                    self._load_existing_catalog()
                elif install.installed:
                    self._status.update(
                        {
                            "state": "ready",
                            "percent": 100,
                            "error": "",
                            "stale": not cache_is_fresh(install),
                            "message": "ready",
                        }
                    )
                return
            if not install.installed:
                self._status.update({"state": "error", "error": "not_installed", "message": "not_installed"})
                return
            if not install.pak_path:
                self._status.update({"state": "error", "error": "pak_missing", "message": "pak_missing"})
                return
            self._status.update({"state": "extracting", "percent": 1, "error": "", "message": "start"})

        def worker() -> None:
            try:
                dest = cache_path_for(install)

                def progress(message: str, percent: int) -> None:
                    self._status.update({"message": message, "percent": percent, "state": "extracting"})

                extract_game_data(install.pak_path, dest, progress=progress)
                catalog = build_catalog(dest)
                if install.pak_path:
                    from .extract.runtime import mount_pak

                    provider = mount_pak(install.pak_path.parent)
                    extract_ui_icons(
                        provider,
                        dest,
                        pals=catalog.get("pals"),
                        technologies=catalog.get("technologies"),
                        items=catalog.get("items"),
                        progress=progress,
                    )
                ensure_display_maps(dest)
                mark_success(install, {"counts": catalog.get("counts")})
                self._catalog = catalog
                self._catalog_dir = dest
                self._status.update({"state": "ready", "percent": 100, "message": "ready", "error": "", "stale": False})
            except ExtractError as exc:
                self._fallback_error(str(exc))
            except Exception as exc:  # noqa: BLE001
                self._fallback_error(str(exc) or "extract_failed")

        threading.Thread(target=worker, daemon=True).start()

    def _fallback_error(self, error: str) -> None:
        if self._catalog is None:
            path = latest_successful_cache()
            if path:
                self._catalog = self._prepare_catalog_dir(path)
                self._catalog_dir = path
        self._status.update(
            {
                "state": "error" if self._catalog is None else "ready",
                "error": error,
                "message": error,
                "stale": self._catalog is not None,
            }
        )

    def on_install_changed(self, install: DetectedInstall) -> None:
        self._install = install
        if self._status.get("state") == "extracting":
            return
        if self._catalog is None:
            self._load_existing_catalog()
            return
        stale = bool(install.installed and install.pak_path and not cache_is_fresh(install))
        self._status.update({"stale": stale, "state": "ready", "message": "ready"})
