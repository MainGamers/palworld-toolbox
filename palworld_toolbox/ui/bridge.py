"""JavaScript <-> Python bridge for Palworld Toolbox."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Optional

from ..storage import StorageSettings
from .. import __version__
from ..breeding.query import BreedingCalculator
from ..i18n import current_locale, current_preference, load_strings, set_locale
from ..paths import app_icon_path
from ..service import ToolboxService
from ..watch import InstallWatcher


class PalworldBridge(StorageSettings):
    def __init__(self, service: Optional[ToolboxService] = None) -> None:
        self._window: Any = None
        self._service = service or ToolboxService()
        self._watcher = InstallWatcher(self._service.on_install_changed)
        self._calculator: Optional[BreedingCalculator] = None
        self._calculator_token = ""

    def attach_window(self, window: Any) -> None:
        self._window = window

    def start_background(self) -> None:
        self._service.ensure_catalog(force=False)
        self._watcher.start()

    def stop_background(self) -> None:
        self._watcher.stop()

    def _file_uri(self, path: Optional[Path]) -> str:
        if path and path.is_file():
            return path.resolve().as_uri()
        return ""

    def _logo_uri(self) -> str:
        ico = app_icon_path()
        candidates = []
        if ico:
            candidates.append(ico.with_name("logo_2048x2048.png"))
            candidates.append(ico)
        for parent in Path(__file__).resolve().parents:
            candidates.append(parent / "logo" / "logo_2048x2048.png")
        for path in candidates:
            uri = self._file_uri(path)
            if uri:
                return uri
        return ""

    def _pal_icon_uri(self, pal: Dict[str, Any]) -> str:
        cache_dir = self._service.catalog_dir()
        if not cache_dir:
            return ""
        pal_dir = Path(cache_dir) / "icons" / "pals"
        for key in (pal.get("id"), pal.get("bpClass"), pal.get("sourceKey"), pal.get("tribe")):
            name = str(key or "").strip().lower()
            if not name:
                continue
            uri = self._file_uri(pal_dir / f"{name}.png")
            if uri:
                return uri
        return ""

    def _map_icon_uri(self, name: str) -> str:
        cache_dir = self._service.catalog_dir()
        if not cache_dir:
            return ""
        return self._file_uri(Path(cache_dir) / "icons" / "map" / f"{name}.png")

    def _npc_icon_uri(self, bounty_id: str) -> str:
        cache_dir = self._service.catalog_dir()
        if not cache_dir:
            return ""
        key = str(bounty_id or "").strip().lower()
        if not key:
            return ""
        return self._file_uri(Path(cache_dir) / "icons" / "npc" / f"{key}.png")

    def _ui_icon_uri(self, name: str) -> str:
        cache_dir = self._service.catalog_dir()
        if not cache_dir:
            return ""
        return self._file_uri(Path(cache_dir) / "icons" / "ui" / f"{name}.png")

    def ui_icons(self) -> Dict[str, Any]:
        elements = ["Normal", "Fire", "Water", "Leaf", "Electricity", "Ice", "Earth", "Dark", "Dragon"]
        works = [
            "kindling",
            "watering",
            "planting",
            "generating",
            "handiwork",
            "gathering",
            "lumbering",
            "mining",
            "medicine",
            "cooling",
            "transporting",
            "farming",
            "oil",
        ]
        return {
            "elements": {key: self._ui_icon_uri(f"element_{key}") for key in elements},
            "work": {key: self._ui_icon_uri(f"work_{key}") for key in works},
        }

    def _map_background_uri(self) -> str:
        cache_dir = self._service.catalog_dir()
        if not cache_dir:
            return ""
        maps_dir = Path(cache_dir) / "maps"
        for name in ("MainMap.display.jpg", "MainMap.png"):
            uri = self._file_uri(maps_dir / name)
            if uri:
                return uri
        return ""

    def get_bootstrap(self) -> Dict[str, Any]:
        return {
            "version": __version__,
            "locale": current_locale(),
            "preference": current_preference(),
            "strings": load_strings(),
            "status": self._service.status(),
            "logo": self._logo_uri(),
            "mapBackground": self._map_background_uri(),
            "uiIcons": self.ui_icons(),
        }

    def set_language(self, choice: str) -> Dict[str, Any]:
        set_locale(choice, persist=True)
        return self.get_bootstrap()

    def get_status(self) -> Dict[str, Any]:
        return self._service.status()

    def refresh_catalog(self) -> Dict[str, Any]:
        self._service.ensure_catalog(force=True)
        return self._service.status()

    def set_install_dir(self, folder: str) -> Dict[str, Any]:
        return self._service.set_custom_dir(folder or None)

    def detect_install(self) -> Dict[str, Any]:
        self._service.install()
        self._service.ensure_catalog(force=False)
        return self._service.status()

    def get_catalog_meta(self) -> Dict[str, Any]:
        catalog = self._service.catalog() or {}
        return {
            "counts": catalog.get("counts") or {},
            "maps": catalog.get("maps") or [],
            "pals": [
                {
                    "id": pal.get("id"),
                    "bpClass": pal.get("bpClass"),
                    "sourceKey": pal.get("sourceKey"),
                    "paldeck": pal.get("paldeck"),
                    "names": pal.get("names"),
                    "sourceOnly": pal.get("sourceOnly"),
                    "suspended": pal.get("suspended"),
                    "rank": pal.get("rank"),
                    "icon": self._pal_icon_uri(pal),
                    "elements": pal.get("elements") or [],
                    "hp": pal.get("hp"),
                    "melee": pal.get("melee"),
                    "shot": pal.get("shot"),
                    "defense": pal.get("defense"),
                    "support": pal.get("support"),
                    "craftSpeed": pal.get("craftSpeed"),
                    "stamina": pal.get("stamina"),
                    "rarity": pal.get("rarity"),
                    "size": pal.get("size"),
                    "food": pal.get("food"),
                    "price": pal.get("price"),
                    "nocturnal": pal.get("nocturnal"),
                    "maleProbability": pal.get("maleProbability"),
                    "runSpeed": pal.get("runSpeed"),
                    "rideSprintSpeed": pal.get("rideSprintSpeed"),
                    "work": pal.get("work") or {},
                    "bestWork": pal.get("bestWork"),
                    "genus": pal.get("genus"),
                    "descriptions": pal.get("descriptions") or {},
                }
                for pal in catalog.get("pals") or []
            ],
        }

    def _tech_icon_uri(self, tech: Dict[str, Any]) -> str:
        cache_dir = self._service.catalog_dir()
        if not cache_dir:
            return ""
        tech_id = str(tech.get("id") or "").strip().lower()
        if not tech_id:
            return ""
        return self._file_uri(Path(cache_dir) / "icons" / "tech" / f"{tech_id}.png")

    def get_technologies(self) -> Dict[str, Any]:
        catalog = self._service.catalog() or {}
        items = []
        for tech in catalog.get("technologies") or []:
            items.append({**tech, "icon": self._tech_icon_uri(tech)})
        return {"items": items}

    def _item_icon_uri(self, item_id: str) -> str:
        cache_dir = self._service.catalog_dir()
        if not cache_dir:
            return ""
        key = str(item_id or "").strip().lower()
        if not key:
            return ""
        root = Path(cache_dir) / "icons"
        for folder in ("items", "tech"):
            uri = self._file_uri(root / folder / f"{key}.png")
            if uri:
                return uri
        catalog = self._service.catalog() or {}
        item = next((row for row in catalog.get("items") or [] if str(row.get("id") or "").lower() == key), None)
        icon_name = str((item or {}).get("iconName") or "").strip().lower()
        if icon_name and icon_name != key:
            for folder in ("items", "tech"):
                uri = self._file_uri(root / folder / f"{icon_name}.png")
                if uri:
                    return uri
        return ""

    def get_items(self) -> Dict[str, Any]:
        catalog = self._service.catalog() or {}
        items = []
        for item in catalog.get("items") or []:
            items.append({**item, "icon": self._item_icon_uri(item.get("id") or "")})
        return {"items": items}

    def get_map_payload(self, map_id: str = "palpagos") -> Dict[str, Any]:
        catalog = self._service.catalog() or {}
        maps = catalog.get("maps") or []
        meta = next((item for item in maps if item.get("id") == map_id), maps[0] if maps else {})
        cache_dir = self._service.catalog_dir()
        image_uri = ""
        if cache_dir and meta.get("image"):
            image_path = Path(cache_dir) / str(meta["image"])
            display_path = image_path.with_name(image_path.stem + ".display.jpg")
            if display_path.is_file():
                image_uri = display_path.resolve().as_uri()
            elif image_path.is_file():
                image_uri = image_path.resolve().as_uri()
        markers = catalog.get("markers") or {}

        def for_map(rows):
            return [row for row in rows or [] if row.get("mapId") == meta.get("id")]

        spawn_index: Dict[str, Dict[str, int]] = {}
        for spawn in for_map(markers.get("spawns")):
            for pal in spawn.get("pals") or []:
                pal_id = pal.get("palId")
                if not pal_id:
                    continue
                bucket = spawn_index.setdefault(pal_id, {"day": 0, "night": 0})
                if pal.get("time") == "night":
                    bucket["night"] += 1
                else:
                    bucket["day"] += 1
        return {
            "map": meta,
            "image": image_uri,
            "bosses": for_map(markers.get("bosses")),
            "fastTravel": for_map(markers.get("fastTravel")),
            "towers": for_map(markers.get("towers")),
            "minigameTowers": for_map(markers.get("minigameTowers")),
            "relics": for_map(markers.get("relics")),
            "bounties": [
                {**row, "icon": self._npc_icon_uri(row.get("bountyId") or "")}
                for row in for_map(markers.get("bounties"))
            ],
            "spawnIndex": [
                {"id": pal_id, "day": counts["day"], "night": counts["night"]}
                for pal_id, counts in sorted(spawn_index.items())
            ],
            "icons": {
                "fastTravel": self._map_icon_uri("fast_travel"),
                "tower": self._map_icon_uri("tower"),
                "bossFrame": self._map_icon_uri("boss_frame"),
            },
        }

    def get_pal_spawns(self, payload: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        payload = payload or {}
        map_id = str(payload.get("mapId") or "palpagos")
        pal_id = str(payload.get("palId") or "")
        time = str(payload.get("time") or "day")
        catalog = self._service.catalog() or {}
        maps = catalog.get("maps") or []
        meta = next((item for item in maps if item.get("id") == map_id), maps[0] if maps else {})
        points = []
        for spawn in (catalog.get("markers") or {}).get("spawns") or []:
            if spawn.get("mapId") != meta.get("id") or spawn.get("px") is None:
                continue
            hit = False
            for pal in spawn.get("pals") or []:
                if pal.get("palId") != pal_id:
                    continue
                pal_time = pal.get("time")
                if time == "night":
                    hit = pal_time in {"night", "day"}
                else:
                    hit = pal_time != "night"
                if hit:
                    break
            if hit:
                points.append({"px": spawn.get("px"), "py": spawn.get("py"), "location": spawn.get("location")})
        return {"points": points}

    def get_relic_points(self, payload: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        payload = payload or {}
        map_id = str(payload.get("mapId") or "palpagos")
        relic_id = str(payload.get("relicId") or "")
        catalog = self._service.catalog() or {}
        maps = catalog.get("maps") or []
        meta = next((item for item in maps if item.get("id") == map_id), maps[0] if maps else {})
        points = []
        for relic in (catalog.get("markers") or {}).get("relics") or []:
            if relic.get("mapId") != meta.get("id") or relic.get("px") is None:
                continue
            if relic_id and relic.get("relicId") != relic_id:
                continue
            points.append(
                {
                    "px": relic.get("px"),
                    "py": relic.get("py"),
                    "location": relic.get("location"),
                    "relicId": relic.get("relicId"),
                    "palId": relic.get("palId"),
                    "names": relic.get("names") or {},
                }
            )
        return {"points": points}

    def _dialog_path(self, result: Any) -> str:
        if not result:
            return ""
        if isinstance(result, (list, tuple)):
            return str(result[0]) if result else ""
        return str(result)

    def export_catalog_data(self) -> Dict[str, Any]:
        if not self._window:
            return {"ok": False, "error": "dialog_unavailable"}
        try:
            import webview

            dialog_type = getattr(getattr(webview, "FileDialog", None), "SAVE", getattr(webview, "SAVE_DIALOG", 30))
            folder = self._storage_folders()["backup"]
            folder.mkdir(parents=True, exist_ok=True)
            chosen = self._dialog_path(
                self._window.create_file_dialog(
                    dialog_type,
                    directory=str(folder),
                    save_filename="PalworldToolbox-data.zip",
                    file_types=("ZIP (*.zip)",),
                )
            )
        except Exception as exc:  # noqa: BLE001
            return {"ok": False, "error": str(exc) or "export_failed"}
        if not chosen:
            return {"ok": False, "cancelled": True}
        dest = Path(chosen)
        if dest.suffix.lower() != ".zip":
            dest = dest.with_suffix(".zip")
        try:
            payload = self._service.export_bundle(dest)
        except Exception as exc:  # noqa: BLE001
            return {"ok": False, "error": str(exc) or "export_failed"}
        return {"ok": True, "path": payload.get("path") or str(dest)}

    def import_catalog_data(self) -> Dict[str, Any]:
        if not self._window:
            return {"ok": False, "error": "dialog_unavailable"}
        try:
            import webview

            dialog_type = getattr(getattr(webview, "FileDialog", None), "OPEN", getattr(webview, "OPEN_DIALOG", 10))
            chosen = self._dialog_path(
                self._window.create_file_dialog(
                    dialog_type,
                    allow_multiple=False,
                    file_types=("ZIP (*.zip)",),
                )
            )
        except Exception as exc:  # noqa: BLE001
            return {"ok": False, "error": str(exc) or "import_failed"}
        if not chosen:
            return {"ok": False, "cancelled": True}
        try:
            payload = self._service.import_bundle(Path(chosen))
        except Exception as exc:  # noqa: BLE001
            return {"ok": False, "error": str(exc) or "import_failed"}
        return {"ok": True, "status": payload.get("status") or self._service.status()}

    def query_breeding(self, payload: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        payload = payload or {}
        catalog = self._service.catalog() or {}
        token = str((self._service.status() or {}).get("extractedAt") or "")
        if self._calculator is None or token != self._calculator_token:
            self._calculator = BreedingCalculator(catalog.get("pals") or [], catalog.get("relations") or [])
            self._calculator_token = token
        return self._calculator.query(
            generation=int(payload.get("generation") or 1),
            parent_a=payload.get("parentA"),
            parent_b=payload.get("parentB"),
            target=payload.get("target"),
            include_special=bool(payload.get("includeSpecial")),
            page=int(payload.get("page") or 1),
            page_size=int(payload.get("pageSize") or 24),
        )
