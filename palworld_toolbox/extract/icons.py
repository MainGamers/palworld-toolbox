"""Extract Palworld pal portraits and map marker icons into local cache."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, Optional

from .tables import export_datatable
from .textures import export_texture_png

ProgressFn = Callable[[str, int], None]

PAL_ICON_RE = re.compile(r"T_(.+)_icon_normal$", re.I)
ITEM_ICON_RE = re.compile(r"T_(?:itemicon|icon_item)_(.+)$", re.I)
BUILD_ICON_RE = re.compile(r"T_icon_buildObject_(.+)$", re.I)
ICON_ALIAS_SUFFIX = re.compile(r"(_default|_tier_\d+)$", re.I)
ICON_FILLER = ("weapon", "itemicon", "iconitem", "buildobject", "tier00", "tier01", "tier02", "tier03", "tier04", "tier05", "default")

MAP_ICON_ASSETS = {
    "fast_travel": "Pal/Content/Pal/Blueprint/UI/WorldMap/IconWidgets/T_worldmap_icon_fasttravel",
    "tower": "Pal/Content/Pal/Texture/UI/InGame/T_icon_compass_tower",
    "boss_frame": "Pal/Content/Pal/Texture/UI/Map/T_prt_map_BossIconFrame",
}


def pal_icon_key_from_asset(asset_path: str) -> str:
    stem = Path(str(asset_path).replace("\\", "/")).stem
    match = PAL_ICON_RE.search(stem)
    return match.group(1).lower() if match else ""


def list_pal_icon_assets(provider: Any) -> Dict[str, str]:
    found: Dict[str, str] = {}
    for raw in provider.Files.Keys:
        path = str(raw).replace("\\", "/")
        lowered = path.lower()
        if "/palicon/" not in lowered or not lowered.endswith(".uasset"):
            continue
        if "icon_normal" not in lowered:
            continue
        key = pal_icon_key_from_asset(path)
        if key and key not in found:
            found[key] = path[:-7] if path.lower().endswith(".uasset") else path
    return found


def resolve_pal_icon_asset(assets: Dict[str, str], pal: Dict[str, Any]) -> Optional[str]:
    candidates = [
        pal.get("bpClass"),
        pal.get("sourceKey"),
        pal.get("id"),
        pal.get("tribe"),
    ]
    for raw in candidates:
        key = str(raw or "").strip().lower()
        if key and key in assets:
            return assets[key]
        compact = key.replace("_", "")
        if compact:
            for asset_key, asset_path in assets.items():
                if asset_key.replace("_", "") == compact:
                    return asset_path
    return None


def _compact_icon_key(value: str) -> str:
    return re.sub(r"[^a-z0-9]", "", str(value or "").lower())


def list_named_icon_assets(provider: Any, folder_token: str, pattern: re.Pattern[str]) -> Dict[str, str]:
    found: Dict[str, str] = {}
    for raw in provider.Files.Keys:
        path = str(raw).replace("\\", "/")
        lowered = path.lower()
        if folder_token not in lowered or not lowered.endswith(".uasset"):
            continue
        match = pattern.search(Path(path).stem)
        if not match:
            continue
        key = match.group(1).lower()
        asset = path[:-7]
        found.setdefault(key, asset)
        compact = _compact_icon_key(key)
        if compact:
            found.setdefault(compact, asset)
        core = _icon_core(key)
        if core:
            found.setdefault(core, asset)
    return found


def _icon_core(value: str) -> str:
    compact = _compact_icon_key(ICON_ALIAS_SUFFIX.sub("", value))
    for filler in ICON_FILLER:
        compact = compact.replace(filler, "")
    return compact


def resolve_named_icon_asset(assets: Dict[str, str], *candidates: Any) -> Optional[str]:
    scored: list[tuple[int, int, str]] = []
    keys = list(dict.fromkeys(assets.values()))
    key_by_asset = {}
    for key, asset in assets.items():
        key_by_asset.setdefault(asset, key)
    for raw in candidates:
        text = str(raw or "").strip()
        if not text or text == "None":
            continue
        variants = {text, ICON_ALIAS_SUFFIX.sub("", text)}
        for variant in variants:
            lowered = variant.lower()
            compact = _compact_icon_key(variant)
            core = _icon_core(variant)
            if lowered in assets:
                return assets[lowered]
            if compact and compact in assets:
                return assets[compact]
            if core and core in assets:
                return assets[core]
            for asset in keys:
                key = key_by_asset.get(asset) or ""
                compact_key = _compact_icon_key(key)
                core_key = _icon_core(key)
                if compact and len(compact) >= 3 and (compact_key.endswith(compact) or compact_key.startswith(compact)):
                    scored.append((0, len(compact_key) - len(compact), asset))
                elif core and len(core) >= 3 and core_key == core:
                    scored.append((1, abs(len(compact_key) - len(compact)), asset))
                elif core and len(core) >= 4 and core in core_key:
                    scored.append((2, abs(len(core_key) - len(core)), asset))
        if scored:
            scored.sort(key=lambda item: (item[0], item[1]))
            return scored[0][2]
    return None


def icons_ready(cache_dir: Path) -> bool:
    pal_dir = cache_dir / "icons" / "pals"
    map_dir = cache_dir / "icons" / "map"
    return pal_dir.is_dir() and any(pal_dir.glob("*.png")) and (map_dir / "fast_travel.png").is_file()


TECH_ICON_STAMP = "tables-v1"
UI_ICON_STAMP = "ui-v1"
ITEM_ICON_STAMP = "items-v1"
ELEMENT_ICONS = {
    "Normal": "Pal/Content/Pal/Texture/UI/InGame/T_Icon_element_s_00",
    "Fire": "Pal/Content/Pal/Texture/UI/InGame/T_Icon_element_s_01",
    "Water": "Pal/Content/Pal/Texture/UI/InGame/T_Icon_element_s_02",
    "Electricity": "Pal/Content/Pal/Texture/UI/InGame/T_Icon_element_s_03",
    "Leaf": "Pal/Content/Pal/Texture/UI/InGame/T_Icon_element_s_04",
    "Dark": "Pal/Content/Pal/Texture/UI/InGame/T_Icon_element_s_05",
    "Dragon": "Pal/Content/Pal/Texture/UI/InGame/T_Icon_element_s_06",
    "Earth": "Pal/Content/Pal/Texture/UI/InGame/T_Icon_element_s_07",
    "Ice": "Pal/Content/Pal/Texture/UI/InGame/T_Icon_element_s_08",
}
WORK_ICONS = {
    "kindling": "Pal/Content/Pal/Texture/UI/InGame/T_icon_palwork_00",
    "watering": "Pal/Content/Pal/Texture/UI/InGame/T_icon_palwork_01",
    "planting": "Pal/Content/Pal/Texture/UI/InGame/T_icon_palwork_02",
    "generating": "Pal/Content/Pal/Texture/UI/InGame/T_icon_palwork_03",
    "handiwork": "Pal/Content/Pal/Texture/UI/InGame/T_icon_palwork_04",
    "gathering": "Pal/Content/Pal/Texture/UI/InGame/T_icon_palwork_05",
    "lumbering": "Pal/Content/Pal/Texture/UI/InGame/T_icon_palwork_06",
    "mining": "Pal/Content/Pal/Texture/UI/InGame/T_icon_palwork_07",
    "medicine": "Pal/Content/Pal/Texture/UI/InGame/T_icon_palwork_08",
    "cooling": "Pal/Content/Pal/Texture/UI/InGame/T_icon_palwork_10",
    "transporting": "Pal/Content/Pal/Texture/UI/InGame/T_icon_palwork_11",
    "farming": "Pal/Content/Pal/Texture/UI/InGame/T_icon_palwork_12",
    "oil": "Pal/Content/Pal/Texture/UI/InGame/T_icon_palwork_13",
}


def tech_icons_ready(cache_dir: Path) -> bool:
    stamp = cache_dir / "icons" / "tech" / "source.txt"
    return stamp.is_file() and stamp.read_text(encoding="utf-8").strip() == TECH_ICON_STAMP


def ui_icons_ready(cache_dir: Path) -> bool:
    stamp = cache_dir / "icons" / "ui" / "source.txt"
    return stamp.is_file() and stamp.read_text(encoding="utf-8").strip() == UI_ICON_STAMP


def item_icons_ready(cache_dir: Path) -> bool:
    stamp = cache_dir / "icons" / "items" / "source.txt"
    return stamp.is_file() and stamp.read_text(encoding="utf-8").strip() == ITEM_ICON_STAMP


def soft_icon_asset(row: Any) -> str:
    if not isinstance(row, dict):
        return ""
    icon = row.get("Icon") or row.get("SoftIcon") or row
    if not isinstance(icon, dict):
        return ""
    path = str(icon.get("AssetPathName") or "")
    if not path or path == "None":
        return ""
    path = path.split(".", 1)[0]
    if path.startswith("/Game/"):
        path = "Pal/Content/" + path[len("/Game/") :]
    return path


def load_icon_tables(provider: Any) -> Dict[str, Dict[str, Any]]:
    tables: Dict[str, Dict[str, Any]] = {"item": {}, "build": {}}
    for key, paths in (
        (
            "item",
            (
                "Pal/Content/Pal/DataTable/Item/DT_ItemIconDataTable_Common",
                "Pal/Content/Pal/DataTable/Item/DT_ItemIconDataTable",
            ),
        ),
        (
            "build",
            (
                "Pal/Content/Pal/DataTable/MapObject/Building/DT_BuildObjectIconDataTable_Common",
                "Pal/Content/Pal/DataTable/MapObject/Building/DT_BuildObjectIconDataTable",
            ),
        ),
    ):
        for path in paths:
            try:
                rows = export_datatable(provider, path)
            except Exception:
                continue
            if rows:
                tables[key] = rows
                break
    return tables


def resolve_tech_icon_asset(
    tables: Dict[str, Dict[str, Any]],
    item_assets: Dict[str, str],
    build_assets: Dict[str, str],
    tech: Dict[str, Any],
) -> Optional[str]:
    keys: list[Any] = [tech.get("iconName"), tech.get("id")]
    keys.extend(item.get("id") for item in (tech.get("unlocks") or []) if isinstance(item, dict))
    for raw in keys:
        key = str(raw or "").strip()
        if not key or key == "None":
            continue
        for table_name in ("item", "build"):
            asset = soft_icon_asset((tables.get(table_name) or {}).get(key))
            if asset:
                return asset
        if key.startswith("SkillUnlock_"):
            asset = soft_icon_asset((tables.get("item") or {}).get(key[len("SkillUnlock_") :]))
            if asset:
                return asset
    return resolve_named_icon_asset(item_assets, *keys) or resolve_named_icon_asset(build_assets, *keys)


def _export_named_icons(provider: Any, dest_dir: Path, assets: Dict[str, str], force: bool = False) -> int:
    exported = 0
    dest_dir.mkdir(parents=True, exist_ok=True)
    for name, asset in assets.items():
        dest = dest_dir / f"{name}.png"
        if dest.is_file() and dest.stat().st_size > 0 and not force:
            exported += 1
            continue
        try:
            export_texture_png(provider, asset, dest, max_size=64)
            exported += 1
        except Exception:
            continue
    return exported


def extract_ui_icons(
    provider: Any,
    dest_dir: Path,
    pals: Optional[Iterable[Dict[str, Any]]] = None,
    technologies: Optional[Iterable[Dict[str, Any]]] = None,
    items: Optional[Iterable[Dict[str, Any]]] = None,
    progress: Optional[ProgressFn] = None,
) -> Dict[str, int]:
    pal_dir = dest_dir / "icons" / "pals"
    map_dir = dest_dir / "icons" / "map"
    pal_dir.mkdir(parents=True, exist_ok=True)
    map_dir.mkdir(parents=True, exist_ok=True)

    assets = list_pal_icon_assets(provider)
    exported = 0
    pal_rows = list(pals or [])
    if pal_rows:
        total = max(len(pal_rows), 1)
        for index, pal in enumerate(pal_rows):
            pal_id = str(pal.get("id") or "").lower()
            if not pal_id:
                continue
            dest = pal_dir / f"{pal_id}.png"
            if dest.is_file() and dest.stat().st_size > 0:
                exported += 1
                continue
            asset = resolve_pal_icon_asset(assets, pal)
            if not asset:
                continue
            try:
                export_texture_png(provider, asset, dest, max_size=96)
                exported += 1
            except Exception:
                continue
            if progress and index % 20 == 0:
                progress("icons", 84 + int(index / total * 12))
    else:
        total = max(len(assets), 1)
        for index, (key, asset) in enumerate(assets.items()):
            dest = pal_dir / f"{key}.png"
            if dest.is_file() and dest.stat().st_size > 0:
                exported += 1
                continue
            try:
                export_texture_png(provider, asset, dest, max_size=96)
                exported += 1
            except Exception:
                continue
            if progress and index % 20 == 0:
                progress("icons", 84 + int(index / total * 12))

    map_exported = 0
    for name, asset in MAP_ICON_ASSETS.items():
        dest = map_dir / f"{name}.png"
        if dest.is_file() and dest.stat().st_size > 0:
            map_exported += 1
            continue
        try:
            export_texture_png(provider, asset, dest, max_size=96)
            map_exported += 1
        except Exception:
            continue

    tech_exported = 0
    tech_rows = list(technologies or [])
    if tech_rows:
        tech_dir = dest_dir / "icons" / "tech"
        tech_dir.mkdir(parents=True, exist_ok=True)
        item_assets = list_named_icon_assets(provider, "/inventoryitemicon/texture/", ITEM_ICON_RE)
        build_assets = list_named_icon_assets(provider, "/buildobject/icon/", BUILD_ICON_RE)
        build_assets.update(list_named_icon_assets(provider, "/buildobject/png/", BUILD_ICON_RE))
        icon_tables = load_icon_tables(provider)
        force_tech = not tech_icons_ready(dest_dir)
        total = max(len(tech_rows), 1)
        for index, tech in enumerate(tech_rows):
            tech_id = str(tech.get("id") or "").strip()
            if not tech_id:
                continue
            dest = tech_dir / f"{tech_id.lower()}.png"
            if dest.is_file() and dest.stat().st_size > 0 and not force_tech:
                tech_exported += 1
                continue
            asset = resolve_tech_icon_asset(icon_tables, item_assets, build_assets, tech)
            if not asset:
                continue
            try:
                export_texture_png(provider, asset, dest, max_size=96)
                tech_exported += 1
            except Exception:
                continue
            if progress and index % 25 == 0:
                progress("icons", 90 + int(index / total * 8))
        (tech_dir / "source.txt").write_text(TECH_ICON_STAMP, encoding="utf-8")

    ui_dir = dest_dir / "icons" / "ui"
    ui_exported = _export_named_icons(
        provider,
        ui_dir,
        {**{f"element_{key}": asset for key, asset in ELEMENT_ICONS.items()}, **{f"work_{key}": asset for key, asset in WORK_ICONS.items()}},
        force=not ui_icons_ready(dest_dir),
    )
    (ui_dir / "source.txt").write_text(UI_ICON_STAMP, encoding="utf-8")

    item_exported = 0
    item_rows = list(items or [])
    if item_rows:
        item_dir = dest_dir / "icons" / "items"
        item_dir.mkdir(parents=True, exist_ok=True)
        if not tech_rows:
            icon_tables = load_icon_tables(provider)
            item_assets = list_named_icon_assets(provider, "/inventoryitemicon/texture/", ITEM_ICON_RE)
        force_items = not item_icons_ready(dest_dir)
        total = max(len(item_rows), 1)
        for index, item in enumerate(item_rows):
            item_id = str(item.get("id") or "").strip()
            if not item_id:
                continue
            dest = item_dir / f"{item_id.lower()}.png"
            if dest.is_file() and dest.stat().st_size > 0 and not force_items:
                item_exported += 1
                continue
            asset = ""
            for key in (item.get("iconName"), item_id):
                asset = soft_icon_asset((icon_tables.get("item") or {}).get(str(key or "")))
                if asset:
                    break
            if not asset:
                asset = resolve_named_icon_asset(item_assets, item.get("iconName"), item_id) or ""
            if not asset:
                continue
            try:
                export_texture_png(provider, asset, dest, max_size=96)
                item_exported += 1
            except Exception:
                continue
            if progress and index % 40 == 0:
                progress("icons", 94 + int(index / total * 4))
        (item_dir / "source.txt").write_text(ITEM_ICON_STAMP, encoding="utf-8")

    npc_exported = 0
    bounty_table = {}
    raw_icons = dest_dir / "raw" / "bounty_icons.json"
    if raw_icons.is_file():
        try:
            loaded = json.loads(raw_icons.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                bounty_table = loaded
        except Exception:
            bounty_table = {}
    if bounty_table:
        npc_dir = dest_dir / "icons" / "npc"
        npc_dir.mkdir(parents=True, exist_ok=True)
        for bounty_id, row in bounty_table.items():
            dest = npc_dir / f"{str(bounty_id).lower()}.png"
            if dest.is_file() and dest.stat().st_size > 0:
                npc_exported += 1
                continue
            asset = soft_icon_asset(row)
            if not asset:
                continue
            try:
                export_texture_png(provider, asset, dest, max_size=96)
                npc_exported += 1
            except Exception:
                continue

    if progress:
        progress("icons", 96)
    return {
        "pals": exported,
        "map": map_exported,
        "tech": tech_exported,
        "ui": ui_exported,
        "items": item_exported,
        "npc": npc_exported,
    }
