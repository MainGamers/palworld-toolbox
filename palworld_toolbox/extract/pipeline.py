"""Extract required Palworld tables, world points, and map textures into cache."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Callable, Dict, Optional

from .runtime import ExtractError, mount_pak, reset_provider
from .tables import export_datatable, export_first_available, text_table_map
from .technology import extract_technology_rows
from .icons import extract_ui_icons
from .textures import ensure_display_maps, export_texture_png
from .world import extract_world_points

ProgressFn = Callable[[str, int], None]

TABLES = {
    "monster": [
        "Pal/Content/Pal/DataTable/Character/DT_PalMonsterParameter_Common",
        "Pal/Content/Pal/DataTable/Character/DT_PalMonsterParameter",
    ],
    "unique": ["Pal/Content/Pal/DataTable/Character/DT_PalCombiUnique"],
    "map_ui": ["Pal/Content/Pal/DataTable/WorldMapUIData/DT_WorldMapUIData"],
    "map_area": ["Pal/Content/Pal/DataTable/WorldMapAreaData/DT_WorldMapAreaData"],
    "spawner_place": ["Pal/Content/Pal/DataTable/Spawner/DT_PalSpawnerPlacement"],
    "wild_spawner": ["Pal/Content/Pal/DataTable/Spawner/DT_PalWildSpawner"],
    "boss": ["Pal/Content/Pal/DataTable/UI/DT_BossSpawnerLoactionData"],
    "quest_location": ["Pal/Content/Pal/DataTable/Quest/DT_PalQuestLocationData"],
    "human": [
        "Pal/Content/Pal/DataTable/Character/DT_PalHumanParameter_Common",
        "Pal/Content/Pal/DataTable/Character/DT_PalHumanParameter",
    ],
    "bounty_icons": [
        "Pal/Content/Pal/DataTable/Character/DT_PalBossNPCIcon_Common",
        "Pal/Content/Pal/DataTable/Character/DT_PalBossNPCIcon",
    ],
}

ITEM_TABLES = [
    "Pal/Content/Pal/DataTable/Item/DT_ItemDataTable_Common",
    "Pal/Content/Pal/DataTable/Item/DT_ItemDataTable",
]

TEXT_TABLES = {
    "pal_zh": [
        "Pal/Content/L10N/zh-Hans/Pal/DataTable/Text/DT_PalNameText_Common",
        "Pal/Content/L10N/zh-Hans/Pal/DataTable/Text/DT_PalNameText",
    ],
    "pal_en": [
        "Pal/Content/L10N/en/Pal/DataTable/Text/DT_PalNameText_Common",
        "Pal/Content/L10N/en/Pal/DataTable/Text/DT_PalNameText",
    ],
    "pal_ja": [
        "Pal/Content/Pal/DataTable/Text/DT_PalNameText_Common",
        "Pal/Content/Pal/DataTable/Text/DT_PalNameText",
    ],
    "tech_zh": [
        "Pal/Content/L10N/zh-Hans/Pal/DataTable/Text/DT_TechnologyNameText_Common",
        "Pal/Content/L10N/zh-Hans/Pal/DataTable/Text/DT_TechnologyNameText",
    ],
    "tech_en": [
        "Pal/Content/L10N/en/Pal/DataTable/Text/DT_TechnologyNameText_Common",
        "Pal/Content/L10N/en/Pal/DataTable/Text/DT_TechnologyNameText",
    ],
    "tech_ja": [
        "Pal/Content/Pal/DataTable/Text/DT_TechnologyNameText_Common",
        "Pal/Content/Pal/DataTable/Text/DT_TechnologyNameText",
    ],
    "tech_desc_zh": [
        "Pal/Content/L10N/zh-Hans/Pal/DataTable/Text/DT_TechnologyDescText_Common",
        "Pal/Content/L10N/zh-Hans/Pal/DataTable/Text/DT_TechnologyDescText",
    ],
    "tech_desc_en": [
        "Pal/Content/L10N/en/Pal/DataTable/Text/DT_TechnologyDescText_Common",
        "Pal/Content/L10N/en/Pal/DataTable/Text/DT_TechnologyDescText",
    ],
    "tech_desc_ja": [
        "Pal/Content/Pal/DataTable/Text/DT_TechnologyDescText_Common",
        "Pal/Content/Pal/DataTable/Text/DT_TechnologyDescText",
    ],
    "item_zh": [
        "Pal/Content/L10N/zh-Hans/Pal/DataTable/Text/DT_ItemNameText_Common",
        "Pal/Content/L10N/zh-Hans/Pal/DataTable/Text/DT_ItemNameText",
    ],
    "item_en": [
        "Pal/Content/L10N/en/Pal/DataTable/Text/DT_ItemNameText_Common",
        "Pal/Content/L10N/en/Pal/DataTable/Text/DT_ItemNameText",
    ],
    "item_ja": [
        "Pal/Content/Pal/DataTable/Text/DT_ItemNameText_Common",
        "Pal/Content/Pal/DataTable/Text/DT_ItemNameText",
    ],
    "build_zh": [
        "Pal/Content/L10N/zh-Hans/Pal/DataTable/Text/DT_MapObjectNameText_Common",
        "Pal/Content/L10N/zh-Hans/Pal/DataTable/Text/DT_BuildObjectNameText_Common",
    ],
    "build_en": [
        "Pal/Content/L10N/en/Pal/DataTable/Text/DT_MapObjectNameText_Common",
        "Pal/Content/L10N/en/Pal/DataTable/Text/DT_BuildObjectNameText_Common",
    ],
    "build_ja": [
        "Pal/Content/Pal/DataTable/Text/DT_MapObjectNameText_Common",
        "Pal/Content/Pal/DataTable/Text/DT_BuildObjectNameText_Common",
    ],
    "map_zh": [
        "Pal/Content/L10N/zh-Hans/Pal/DataTable/Text/DT_MapRespawnPointInfoText",
        "Pal/Content/L10N/zh-Hans/Pal/DataTable/Text/DT_MapRespawnPointInfoText_Common",
    ],
    "map_en": [
        "Pal/Content/L10N/en/Pal/DataTable/Text/DT_MapRespawnPointInfoText",
        "Pal/Content/L10N/en/Pal/DataTable/Text/DT_MapRespawnPointInfoText_Common",
    ],
    "map_ja": [
        "Pal/Content/Pal/DataTable/Text/DT_MapRespawnPointInfoText",
        "Pal/Content/Pal/DataTable/Text/DT_MapRespawnPointInfoText_Common",
    ],
    "region_zh": [
        "Pal/Content/L10N/zh-Hans/Pal/DataTable/Text/DT_WorldMap_Common_Text_Common",
        "Pal/Content/L10N/zh-Hans/Pal/DataTable/Text/DT_WorldMap_Common_Text",
    ],
    "region_en": [
        "Pal/Content/L10N/en/Pal/DataTable/Text/DT_WorldMap_Common_Text_Common",
        "Pal/Content/L10N/en/Pal/DataTable/Text/DT_WorldMap_Common_Text",
    ],
    "region_ja": [
        "Pal/Content/Pal/DataTable/Text/DT_WorldMap_Common_Text_Common",
        "Pal/Content/Pal/DataTable/Text/DT_WorldMap_Common_Text",
    ],
    "pal_desc_zh": [
        "Pal/Content/L10N/zh-Hans/Pal/DataTable/Text/DT_PalLongDescriptionText_Common",
        "Pal/Content/L10N/zh-Hans/Pal/DataTable/Text/DT_PalLongDescriptionText",
    ],
    "pal_desc_en": [
        "Pal/Content/L10N/en/Pal/DataTable/Text/DT_PalLongDescriptionText_Common",
        "Pal/Content/L10N/en/Pal/DataTable/Text/DT_PalLongDescriptionText",
    ],
    "pal_desc_ja": [
        "Pal/Content/Pal/DataTable/Text/DT_PalLongDescriptionText_Common",
        "Pal/Content/Pal/DataTable/Text/DT_PalLongDescriptionText",
    ],
    "item_desc_zh": [
        "Pal/Content/L10N/zh-Hans/Pal/DataTable/Text/DT_ItemDescriptionText_Common",
        "Pal/Content/L10N/zh-Hans/Pal/DataTable/Text/DT_ItemDescriptionText",
    ],
    "item_desc_en": [
        "Pal/Content/L10N/en/Pal/DataTable/Text/DT_ItemDescriptionText_Common",
        "Pal/Content/L10N/en/Pal/DataTable/Text/DT_ItemDescriptionText",
    ],
    "item_desc_ja": [
        "Pal/Content/Pal/DataTable/Text/DT_ItemDescriptionText_Common",
        "Pal/Content/Pal/DataTable/Text/DT_ItemDescriptionText",
    ],
    "build_desc_zh": [
        "Pal/Content/L10N/zh-Hans/Pal/DataTable/Text/DT_BuildObjectDescText_Common",
        "Pal/Content/L10N/zh-Hans/Pal/DataTable/Text/DT_BuildObjectDescText",
    ],
    "build_desc_en": [
        "Pal/Content/L10N/en/Pal/DataTable/Text/DT_BuildObjectDescText_Common",
        "Pal/Content/L10N/en/Pal/DataTable/Text/DT_BuildObjectDescText",
    ],
    "build_desc_ja": [
        "Pal/Content/Pal/DataTable/Text/DT_BuildObjectDescText_Common",
        "Pal/Content/Pal/DataTable/Text/DT_BuildObjectDescText",
    ],
    "ui_zh": [
        "Pal/Content/L10N/zh-Hans/Pal/DataTable/Text/DT_UI_Common_Text_Common",
        "Pal/Content/L10N/zh-Hans/Pal/DataTable/Text/DT_UI_Common_Text",
    ],
    "ui_en": [
        "Pal/Content/L10N/en/Pal/DataTable/Text/DT_UI_Common_Text_Common",
        "Pal/Content/L10N/en/Pal/DataTable/Text/DT_UI_Common_Text",
    ],
    "ui_ja": [
        "Pal/Content/Pal/DataTable/Text/DT_UI_Common_Text_Common",
        "Pal/Content/Pal/DataTable/Text/DT_UI_Common_Text",
    ],
    "lab_zh": [
        "Pal/Content/L10N/zh-Hans/Pal/DataTable/Text/DT_LabResearchText",
    ],
    "lab_en": [
        "Pal/Content/L10N/en/Pal/DataTable/Text/DT_LabResearchText",
    ],
    "lab_ja": [
        "Pal/Content/Pal/DataTable/Text/DT_LabResearchText",
    ],
    "human_zh": [
        "Pal/Content/L10N/zh-Hans/Pal/DataTable/Text/DT_HumanNameText_Common",
        "Pal/Content/L10N/zh-Hans/Pal/DataTable/Text/DT_HumanNameText",
    ],
    "human_en": [
        "Pal/Content/L10N/en/Pal/DataTable/Text/DT_HumanNameText_Common",
        "Pal/Content/L10N/en/Pal/DataTable/Text/DT_HumanNameText",
    ],
    "human_ja": [
        "Pal/Content/Pal/DataTable/Text/DT_HumanNameText_Common",
        "Pal/Content/Pal/DataTable/Text/DT_HumanNameText",
    ],
}


def _progress(cb: Optional[ProgressFn], message: str, percent: int) -> None:
    if cb:
        cb(message, percent)


def _dump_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")


def extract_game_data(
    pak_path: Path,
    dest_dir: Path,
    progress: Optional[ProgressFn] = None,
) -> Dict[str, Any]:
    dest_dir.mkdir(parents=True, exist_ok=True)
    raw_dir = dest_dir / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    _progress(progress, "mount", 5)
    reset_provider()
    provider = mount_pak(pak_path.parent)

    extracted: Dict[str, Any] = {}
    steps = list(TABLES.items())
    for index, (name, paths) in enumerate(steps):
        _progress(progress, name, 8 + int(index / max(len(steps), 1) * 30))
        rows = export_first_available(provider, paths)
        extracted[name] = rows
        _dump_json(raw_dir / f"{name}.json", rows)

    _progress(progress, "items", 40)
    try:
        item_rows = export_first_available(provider, ITEM_TABLES)
    except Exception:
        item_rows = {}
    extracted["items"] = item_rows
    _dump_json(raw_dir / "items.json", item_rows)

    _progress(progress, "technology", 42)
    tech_rows = extract_technology_rows(provider)
    extracted["technology"] = tech_rows
    _dump_json(raw_dir / "technology.json", tech_rows)

    texts: Dict[str, Dict[str, str]] = {}
    text_items = list(TEXT_TABLES.items())
    for index, (name, paths) in enumerate(text_items):
        _progress(progress, name, 45 + int(index / max(len(text_items), 1) * 20))
        try:
            rows = export_first_available(provider, paths)
            texts[name] = text_table_map(rows)
        except Exception:
            texts[name] = {}
        _dump_json(raw_dir / f"{name}.json", texts[name])
    extracted["texts"] = texts

    _progress(progress, "world", 70)
    points = extract_world_points(provider)
    extracted["world_points"] = points
    _dump_json(raw_dir / "world_points.json", points)

    _progress(progress, "textures", 82)
    maps_dir = dest_dir / "maps"
    export_texture_png(provider, "Pal/Content/Pal/Texture/UI/Map/T_WorldMap", maps_dir / "MainMap.png")
    export_texture_png(provider, "Pal/Content/Pal/Texture/UI/Map/T_TreeMap", maps_dir / "Tree.png")
    ensure_display_maps(dest_dir)

    _progress(progress, "icons", 88)
    extract_ui_icons(
        provider,
        dest_dir,
        technologies=[
            {
                "id": row.get("RowName"),
                "iconName": row.get("IconName"),
                "unlocks": [
                    *({"id": item_id} for item_id in (row.get("UnlockItemRecipes") or [])),
                    *({"id": build_id} for build_id in (row.get("UnlockBuildObjects") or [])),
                ],
            }
            for row in tech_rows
        ],
        progress=progress,
    )

    _progress(progress, "done", 100)
    return extracted
