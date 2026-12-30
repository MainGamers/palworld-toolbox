"""Turn extracted Palworld tables into UI-ready catalog datasets."""

from __future__ import annotations

from collections import defaultdict
import json
from pathlib import Path
import re
from typing import Any, Dict, Iterable, List, Mapping, Optional

from ..breeding.formula import (
    build_breeding_pal_index,
    build_unique_combo_index,
    generate_breeding_relations,
    is_breeding_parent_suspended,
)
from ..map.projection import bounds_from_ui_row, project_world_to_map, world_in_bounds

ITEM_TAG = re.compile(
    r"<(itemName|mapObjectName|characterName|uiCommon|img)\s+id=\|([^|]+)\|(?:\s+[^>/]*)?/>",
    re.I,
)
BOUNTY_ID_ALIASES = {
    "boss_believer_fat_gatlinggun": "BOSS_Believer_Fat_GiantClub",
    "believer_fat_gatlinggun": "BOSS_Believer_Fat_GiantClub",
}
PLACEHOLDER_TEXT = {"en Text", "zh_Hans_Text", "zh-Hans Text", "zh-hans text", "ja_Text", "None", "", "-"}
DIGIT_SUFFIX = re.compile(r"^(.*?)(\d+)$")
RESEARCH_ALIASES = {
    "emitflame": "EMITFIRE",
    "generateenergy": "GEN_ENERGY",
}
WORK_UI_FALLBACK = {
    "zh": {
        "COMMON_WORK_SUITABILITY_EmitFlame": "生火",
        "COMMON_WORK_SUITABILITY_Watering": "浇水",
        "COMMON_WORK_SUITABILITY_Seeding": "播种",
        "COMMON_WORK_SUITABILITY_GenerateElectricity": "发电",
        "COMMON_WORK_SUITABILITY_Handcraft": "手工作业",
        "COMMON_WORK_SUITABILITY_Collection": "采集",
        "COMMON_WORK_SUITABILITY_Deforest": "伐木",
        "COMMON_WORK_SUITABILITY_Mining": "采矿",
        "COMMON_WORK_SUITABILITY_ProductMedicine": "制药",
        "COMMON_WORK_SUITABILITY_Cool": "冷却",
        "COMMON_WORK_SUITABILITY_Transport": "搬运",
        "COMMON_WORK_SUITABILITY_MonsterFarm": "牧场",
        "COMMON_WORK_SUITABILITY_OilExtraction": "原油提取",
    },
    "ja": {
        "COMMON_WORK_SUITABILITY_EmitFlame": "火おこし",
        "COMMON_WORK_SUITABILITY_Watering": "水やり",
        "COMMON_WORK_SUITABILITY_Seeding": "種まき",
        "COMMON_WORK_SUITABILITY_GenerateElectricity": "発電",
        "COMMON_WORK_SUITABILITY_Handcraft": "手作業",
        "COMMON_WORK_SUITABILITY_Collection": "採集",
        "COMMON_WORK_SUITABILITY_Deforest": "伐採",
        "COMMON_WORK_SUITABILITY_Mining": "採掘",
        "COMMON_WORK_SUITABILITY_ProductMedicine": "製薬",
        "COMMON_WORK_SUITABILITY_Cool": "冷却",
        "COMMON_WORK_SUITABILITY_Transport": "運搬",
        "COMMON_WORK_SUITABILITY_MonsterFarm": "牧場",
        "COMMON_WORK_SUITABILITY_OilExtraction": "原油抽出",
    },
    "en": {
        "COMMON_WORK_SUITABILITY_EmitFlame": "Kindling",
        "COMMON_WORK_SUITABILITY_Watering": "Watering",
        "COMMON_WORK_SUITABILITY_Seeding": "Planting",
        "COMMON_WORK_SUITABILITY_GenerateElectricity": "Generating Electricity",
        "COMMON_WORK_SUITABILITY_Handcraft": "Handiwork",
        "COMMON_WORK_SUITABILITY_Collection": "Gathering",
        "COMMON_WORK_SUITABILITY_Deforest": "Lumbering",
        "COMMON_WORK_SUITABILITY_Mining": "Mining",
        "COMMON_WORK_SUITABILITY_ProductMedicine": "Medicine Production",
        "COMMON_WORK_SUITABILITY_Cool": "Cooling",
        "COMMON_WORK_SUITABILITY_Transport": "Transporting",
        "COMMON_WORK_SUITABILITY_MonsterFarm": "Farming",
        "COMMON_WORK_SUITABILITY_OilExtraction": "Oil Extraction",
    },
}


def _is_placeholder_name(value: Any) -> bool:
    text = str(value or "").strip()
    if not text or text in PLACEHOLDER_TEXT:
        return True
    lowered = text.lower().replace("_", " ").replace("-", " ")
    if lowered.endswith(" text") or lowered.endswith("text") and re.fullmatch(r"[a-z0-9 ]+text", lowered):
        return True
    return False
INTERNAL_PAL_PREFIX = re.compile(r"^(BOSS_|RAID_|GYM_|QUEST_|SUMMON_|PREDATOR_|OTOMO_)", re.I)
INTERNAL_PAL_ID_PREFIX = re.compile(r"^(boss_|gym_|raid_|quest_|otomo_|predator_|summon_)", re.I)
CATALOG_VERSION = 8
RELIC_ITEM_IDS = {f"Relic_{index:02d}" for index in range(1, 13)} | {"Relic"}
WORK_FIELDS = (
    ("WorkSuitability_EmitFlame", "kindling"),
    ("WorkSuitability_Watering", "watering"),
    ("WorkSuitability_Seeding", "planting"),
    ("WorkSuitability_GenerateElectricity", "generating"),
    ("WorkSuitability_Handcraft", "handiwork"),
    ("WorkSuitability_Collection", "gathering"),
    ("WorkSuitability_Deforest", "lumbering"),
    ("WorkSuitability_Mining", "mining"),
    ("WorkSuitability_ProductMedicine", "medicine"),
    ("WorkSuitability_Cool", "cooling"),
    ("WorkSuitability_Transport", "transporting"),
    ("WorkSuitability_MonsterFarm", "farming"),
    ("WorkSuitability_OilExtraction", "oil"),
)


def _read_json(path: Path, default: Any) -> Any:
    if not path.is_file():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")


def _table_get(table: Mapping[str, str], key: str) -> str:
    if key in table:
        return str(table.get(key) or "").strip()
    lowered = {str(k).lower(): v for k, v in table.items()}
    return str(lowered.get(str(key).lower()) or "").strip()


def _name_key_candidates(raw_id: str, prefixes: Iterable[str]) -> List[str]:
    ident = str(raw_id or "").strip()
    keys = [ident]
    for prefix in prefixes:
        keys.append(f"{prefix}{ident}")
    match = DIGIT_SUFFIX.fullmatch(ident)
    if match and match.group(1) and not match.group(1).endswith("_"):
        stemmed = f"{match.group(1)}_{match.group(2)}"
        keys.append(stemmed)
        for prefix in prefixes:
            keys.append(f"{prefix}{stemmed}")
    aliases = {
        "bow_triple": "Bow_Triple",
        "flamethrower": "Flamethrower",
        "skillunlock_sakurasaurus_water": "SkillUnlock_SakuraSaurus_Water",
        "carbonfiber2": "CarbonFiber",
        "glider_tera": "Glider_Legendary",
        "shield_ultra": "Shield_05",
        "grapplinggun": "GrapplingGun_1",
    }
    alias = aliases.get(ident.lower())
    if alias:
        keys.append(alias)
        for prefix in prefixes:
            keys.append(f"{prefix}{alias}")
    seen = set()
    ordered = []
    for key in keys:
        lowered = key.lower()
        if not key or lowered in seen:
            continue
        seen.add(lowered)
        ordered.append(key)
    return ordered


def canonical_bounty_id(raw_id: str, known_ids: Optional[Mapping[str, str]] = None) -> str:
    ident = str(raw_id or "").strip()
    if not ident:
        return ""
    alias = BOUNTY_ID_ALIASES.get(ident.lower())
    if alias:
        ident = alias
    known = known_ids or {}
    if ident.lower() in known:
        return known[ident.lower()]
    prefixed = ident if ident.upper().startswith("BOSS_") else f"BOSS_{ident}"
    if prefixed.lower() in known:
        return known[prefixed.lower()]
    return prefixed if not ident.upper().startswith("BOSS_") else ident


def research_text_keys(research_id: str) -> List[str]:
    raw = str(research_id or "").strip()
    if not raw:
        return []
    keys = [raw, f"NAME_{raw}", f"NAME_{raw.upper()}"]
    match = DIGIT_SUFFIX.fullmatch(raw)
    if match:
        stem = match.group(1)
        number = match.group(2)
        mapped = RESEARCH_ALIASES.get(stem.lower(), re.sub(r"[^A-Za-z0-9]", "", stem).upper())
        keys.extend([f"NAME_{mapped}{number}", f"NAME_{stem.upper()}{number}"])
    return keys


def _pick_name(tables: Mapping[str, Mapping[str, str]], prefix: str, keys: Iterable[str]) -> Dict[str, str]:
    result = {"zh-CN": "", "ja": "", "en": ""}
    locale_map = {"zh-CN": f"{prefix}_zh", "ja": f"{prefix}_ja", "en": f"{prefix}_en"}
    for locale, table_name in locale_map.items():
        table = tables.get(table_name) or {}
        for key in keys:
            value = _table_get(table, key)
            if value and not _is_placeholder_name(value):
                result[locale] = value
                break
    if not result["en"]:
        result["en"] = result["zh-CN"] or result["ja"]
    if not result["zh-CN"]:
        result["zh-CN"] = result["en"]
    if not result["ja"]:
        result["ja"] = result["en"]
    return result


def _resolve_markup(
    text: str,
    item_names: Mapping[str, str],
    build_names: Mapping[str, str],
    pal_names: Mapping[str, str],
    ui_names: Optional[Mapping[str, str]] = None,
) -> str:
    if not text:
        return ""

    def repl(match: re.Match[str]) -> str:
        tag = match.group(1)
        ident = match.group(2)
        tables = (item_names, build_names, pal_names, ui_names or {})
        for table in tables:
            for key in _name_key_candidates(ident, ("ITEM_NAME_", "MAPOBJECT_NAME_", "PAL_NAME_")):
                value = _table_get(table, key)
                if value and not _is_placeholder_name(value):
                    return value
        return "" if tag.lower() == "img" else ident

    cleaned = ITEM_TAG.sub(repl, text)
    cleaned = re.sub(r"<[^>]+>", "", cleaned)
    return cleaned.strip()


def _lookup_localized_text(
    tables: Mapping[str, Mapping[str, str]],
    prefixes: Iterable[str],
    keys: Iterable[str],
) -> Dict[str, str]:
    result = {"zh-CN": "", "ja": "", "en": ""}
    locale_suffix = {"zh-CN": "zh", "ja": "ja", "en": "en"}
    for locale, suffix in locale_suffix.items():
        for prefix in prefixes:
            table = tables.get(f"{prefix}_{suffix}") or {}
            for key in keys:
                value = _table_get(table, key)
                if value and not _is_placeholder_name(value):
                    result[locale] = value
                    break
            if result[locale]:
                break
    if not result["en"]:
        result["en"] = result["zh-CN"] or result["ja"]
    if not result["zh-CN"]:
        result["zh-CN"] = result["en"]
    if not result["ja"]:
        result["ja"] = result["en"]
    return result


def _normalize_pal_id(raw: str) -> str:
    text = str(raw or "")
    text = re.sub(r"^(BOSS_|RAID_|GYM_|QUEST_[A-Za-z0-9]+_|PREDATOR_|OTOMO_)", "", text, flags=re.I)
    return text.lower()


def paldeck_label(pal: Mapping[str, Any]) -> str:
    if int(pal.get("zukanIndex") or -1) < 0:
        return ""
    return f"{int(pal['zukanIndex']):03d}{pal.get('zukanSuffix') or ''}"


def is_source_only_pal(pal: Mapping[str, Any]) -> bool:
    paldeck = pal.get("paldeck") or paldeck_label(pal)
    source = str(pal.get("sourceKey") or "")
    pal_id = str(pal.get("id") or "")
    if not paldeck:
        return True
    if INTERNAL_PAL_PREFIX.search(source) or INTERNAL_PAL_ID_PREFIX.search(pal_id):
        return True
    if re.search(r"_Oilrig$", source, re.I) or pal_id.endswith("_oilrig"):
        return True
    return False


def _enum_tail(value: Any) -> str:
    if value is None:
        return ""
    return str(value).split("::")[-1]


def _pal_stats(row: Mapping[str, Any]) -> Dict[str, Any]:
    if not isinstance(row, Mapping):
        return {}
    work = {}
    for field, key in WORK_FIELDS:
        level = int(row.get(field) or 0)
        if level > 0:
            work[key] = level
    elements = [
        item
        for item in (_enum_tail(row.get("ElementType1")), _enum_tail(row.get("ElementType2")))
        if item and item != "None"
    ]
    return {
        "elements": elements,
        "hp": row.get("Hp"),
        "melee": row.get("MeleeAttack"),
        "shot": row.get("ShotAttack"),
        "defense": row.get("Defense"),
        "support": row.get("Support"),
        "craftSpeed": row.get("CraftSpeed"),
        "stamina": row.get("Stamina"),
        "rarity": row.get("Rarity"),
        "size": _enum_tail(row.get("Size")),
        "food": row.get("FoodAmount"),
        "price": row.get("Price"),
        "nocturnal": row.get("Nocturnal") is True,
        "maleProbability": row.get("MaleProbability"),
        "runSpeed": row.get("RunSpeed"),
        "rideSprintSpeed": row.get("RideSprintSpeed"),
        "work": work,
        "bestWork": _enum_tail(row.get("BestWorkSuitability")),
        "genus": _enum_tail(row.get("GenusCategory")),
    }


def _item_id_from_name_key(key: str) -> str:
    text = str(key or "")
    if text.upper().startswith("ITEM_NAME_"):
        return text[10:]
    return text


def _item_row(item_rows: Mapping[str, Any], item_id: str) -> Mapping[str, Any]:
    row = item_rows.get(item_id) or item_rows.get(item_id.lower()) or {}
    if isinstance(row, Mapping):
        return row
    lowered = {str(key).lower(): value for key, value in item_rows.items()}
    found = lowered.get(item_id.lower())
    return found if isinstance(found, Mapping) else {}


def _keep_catalog_item(item_id: str, row: Mapping[str, Any]) -> bool:
    if not row:
        return False
    if item_id in RELIC_ITEM_IDS:
        return True
    return bool(row.get("bLegalInGame"))


def _build_items(texts: Mapping[str, Mapping[str, str]], item_rows: Mapping[str, Any]) -> List[Dict[str, Any]]:
    if not item_rows:
        return []
    items: List[Dict[str, Any]] = []
    for raw_id, raw_row in item_rows.items():
        item_id = str(raw_id or "").strip()
        if not item_id:
            continue
        row = raw_row if isinstance(raw_row, Mapping) else _item_row(item_rows, item_id)
        if not _keep_catalog_item(item_id, row):
            continue
        names = {
            "zh-CN": _table_get(texts.get("item_zh") or {}, f"ITEM_NAME_{item_id}"),
            "ja": _table_get(texts.get("item_ja") or {}, f"ITEM_NAME_{item_id}"),
            "en": _table_get(texts.get("item_en") or {}, f"ITEM_NAME_{item_id}"),
        }
        for locale, suffix in (("zh-CN", "zh"), ("ja", "ja"), ("en", "en")):
            names[locale] = re.sub(
                r"<[^>]+>",
                "",
                _resolve_markup(
                    names[locale],
                    texts.get(f"item_{suffix}") or {},
                    texts.get(f"build_{suffix}") or {},
                    texts.get(f"pal_{suffix}") or {},
                ),
            ).strip()
        if all(_is_placeholder_name(value) for value in names.values()):
            continue
        if _is_placeholder_name(names["en"]):
            names["en"] = next((value for value in (names["zh-CN"], names["ja"]) if not _is_placeholder_name(value)), item_id)
        if _is_placeholder_name(names["zh-CN"]):
            names["zh-CN"] = names["en"]
        if _is_placeholder_name(names["ja"]):
            names["ja"] = names["en"]
        descriptions = {
            "zh-CN": _table_get(texts.get("item_desc_zh") or {}, f"ITEM_DESC_{item_id}"),
            "en": _table_get(texts.get("item_desc_en") or {}, f"ITEM_DESC_{item_id}"),
            "ja": _table_get(texts.get("item_desc_ja") or {}, f"ITEM_DESC_{item_id}"),
        }
        for locale in descriptions:
            if _is_placeholder_name(descriptions[locale]):
                descriptions[locale] = ""
        icon_name = str(row.get("IconName") or "").strip()
        items.append(
            {
                "id": item_id,
                "names": names,
                "descriptions": descriptions,
                "iconName": "" if icon_name in {"", "None"} else icon_name,
                "typeA": _enum_tail(row.get("TypeA")),
                "typeB": _enum_tail(row.get("TypeB")),
                "rarity": row.get("Rarity"),
                "rank": row.get("Rank"),
                "weight": row.get("Weight"),
                "price": row.get("Price"),
                "maxStack": row.get("MaxStackCount"),
                "sortId": row.get("SortId"),
            }
        )
    items.sort(key=lambda item: (int(item.get("sortId") or 99999), (item["names"].get("zh-CN") or item["names"].get("en") or item["id"]).lower()))
    return items


def _loc(row: Mapping[str, Any]) -> Optional[Dict[str, float]]:
    loc = row.get("Location") or row.get("location") or row.get("Position") or row.get("position")
    if not isinstance(loc, Mapping):
        return None
    try:
        return {"x": float(loc.get("X", loc.get("x", 0))), "y": float(loc.get("Y", loc.get("y", 0))), "z": float(loc.get("Z", loc.get("z", 0)))}
    except (TypeError, ValueError):
        return None


def build_catalog(cache_dir: Path) -> Dict[str, Any]:
    raw = cache_dir / "raw"
    texts = {
        name: _read_json(raw / f"{name}.json", {})
        for name in (
            "pal_zh",
            "pal_en",
            "pal_ja",
            "tech_zh",
            "tech_en",
            "tech_ja",
            "tech_desc_zh",
            "tech_desc_en",
            "tech_desc_ja",
            "item_zh",
            "item_en",
            "item_ja",
            "build_zh",
            "build_en",
            "build_ja",
            "map_zh",
            "map_en",
            "map_ja",
            "region_zh",
            "region_en",
            "region_ja",
            "pal_desc_zh",
            "pal_desc_en",
            "pal_desc_ja",
            "item_desc_zh",
            "item_desc_en",
            "item_desc_ja",
            "build_desc_zh",
            "build_desc_en",
            "build_desc_ja",
            "ui_zh",
            "ui_en",
            "ui_ja",
            "lab_zh",
            "lab_en",
            "lab_ja",
            "human_zh",
            "human_en",
            "human_ja",
        )
    }
    monster = _read_json(raw / "monster.json", {})
    unique_rows = list((_read_json(raw / "unique.json", {}) or {}).values())
    pal_index = build_breeding_pal_index(monster)
    combo_index = build_unique_combo_index(unique_rows)
    relations = generate_breeding_relations(pal_index["breedable"], combo_index, pal_index["childCandidates"])

    pals = []
    for pal in pal_index["byId"].values():
        pal_id = pal["id"]
        names = _pick_name(texts, "pal", [f"PAL_NAME_{pal['bpClass']}", f"PAL_NAME_{pal['sourceKey']}", pal_id])
        paldeck = paldeck_label(pal)
        payload = {
            **pal,
            "names": names,
            "paldeck": paldeck,
            "suspended": is_breeding_parent_suspended(pal_id),
            **_pal_stats(monster.get(pal.get("sourceKey")) or {}),
            "descriptions": _pick_name(
                {
                    "pal_desc_zh": texts.get("pal_desc_zh") or {},
                    "pal_desc_en": texts.get("pal_desc_en") or {},
                    "pal_desc_ja": texts.get("pal_desc_ja") or {},
                },
                "pal_desc",
                [
                    f"PAL_LONG_DESC_{pal['bpClass']}",
                    f"PAL_LONG_DESC_{pal['sourceKey']}",
                    pal_id,
                ],
            ),
        }
        payload["sourceOnly"] = is_source_only_pal(payload)
        pals.append(payload)
    pals.sort(key=lambda item: (item.get("paldeck") or "9999", 1 if item.get("sourceOnly") else 0, item["id"]))

    item_rows = _read_json(raw / "items.json", {})
    tech_rows = _read_json(raw / "technology.json", [])
    technologies = []
    for row in tech_rows:
        name_key = str(row.get("Name") or "")
        desc_key = str(row.get("Description") or "")
        names = _pick_name(texts, "tech", [name_key, row.get("RowName")])
        unlock_item_ids = [str(item_id) for item_id in (row.get("UnlockItemRecipes") or [])]
        unlock_build_ids = [str(build_id) for build_id in (row.get("UnlockBuildObjects") or [])]
        desc_keys = [desc_key]
        for item_id in unlock_item_ids:
            desc_keys.extend(_name_key_candidates(item_id, ("ITEM_DESC_",)))
            icon_name = str((_item_row(item_rows, item_id) or {}).get("IconName") or "")
            if icon_name:
                desc_keys.extend(_name_key_candidates(icon_name, ("ITEM_DESC_",)))
        for build_id in unlock_build_ids:
            desc_keys.extend(_name_key_candidates(build_id, ("BUILDOBJECT_DESC_",)))
        descs = _lookup_localized_text(texts, ("tech_desc", "item_desc", "build_desc"), desc_keys)
        resolved_names = {}
        resolved_descs = {}
        for locale, suffix in (("zh-CN", "zh"), ("ja", "ja"), ("en", "en")):
            ui_names = {**(WORK_UI_FALLBACK.get(suffix) or {}), **(texts.get(f"ui_{suffix}") or {})}
            resolved_names[locale] = _resolve_markup(
                names[locale],
                texts.get(f"item_{suffix}") or {},
                texts.get(f"build_{suffix}") or {},
                texts.get(f"pal_{suffix}") or {},
                ui_names,
            ) or names[locale] or str(row.get("RowName"))
            resolved_descs[locale] = _resolve_markup(
                descs[locale],
                texts.get(f"item_{suffix}") or {},
                texts.get(f"build_{suffix}") or {},
                texts.get(f"pal_{suffix}") or {},
                ui_names,
            )
        unlocks = []
        for build_id in unlock_build_ids:
            unlocks.append(
                {
                    "kind": "build",
                    "id": build_id,
                    "names": _pick_name(
                        texts,
                        "build",
                        [
                            *_name_key_candidates(build_id, ("MAPOBJECT_NAME_",)),
                            f"MAPOBJECT_NAME_{build_id.replace('Workbench', 'WorkBench')}",
                        ],
                    ),
                }
            )
        for item_id in unlock_item_ids:
            icon_name = str((_item_row(item_rows, item_id) or {}).get("IconName") or "")
            name_keys = [*_name_key_candidates(item_id, ("ITEM_NAME_",))]
            if icon_name:
                name_keys.extend(_name_key_candidates(icon_name, ("ITEM_NAME_",)))
            unlocks.append(
                {
                    "kind": "recipe",
                    "id": item_id,
                    "names": _pick_name(texts, "item", name_keys),
                }
            )
        icon_name = str(row.get("IconName") or "")
        require_research = row.get("RequireResearchId") if row.get("RequireResearchId") not in {None, "None"} else ""
        require_boss = row.get("RequireDefeatTowerBoss") if row.get("RequireDefeatTowerBoss") not in {None, "None"} else ""
        research_names = _lookup_localized_text(texts, ("lab",), research_text_keys(str(require_research))) if require_research else {"zh-CN": "", "ja": "", "en": ""}
        boss_names = (
            _lookup_localized_text(texts, ("ui",), [f"BOSS_BATTLE_NAME_{require_boss}", str(require_boss)])
            if require_boss
            else {"zh-CN": "", "ja": "", "en": ""}
        )
        technologies.append(
            {
                "id": row.get("RowName"),
                "iconName": "" if icon_name in {"", "None"} else icon_name,
                "level": int(row.get("LevelCap") or 0),
                "tier": int(row.get("Tier") or 0),
                "cost": int(row.get("Cost") or 0),
                "requireTechnology": row.get("RequireTechnology") if row.get("RequireTechnology") not in {None, "None"} else "",
                "requireResearchId": require_research,
                "requireResearchNames": research_names,
                "requireBoss": require_boss,
                "requireBossNames": boss_names,
                "requireBossExtra": int(row.get("RequireDefeatBoss") or 0),
                "isBoss": bool(row.get("IsBossTechnology")),
                "names": resolved_names,
                "descriptions": resolved_descs,
                "unlocks": unlocks,
            }
        )
    technologies.sort(key=lambda item: (item["level"], item["tier"], item["id"] or ""))

    map_ui = _read_json(raw / "map_ui.json", {})
    maps = []
    map_defs = (("MainMap", "palpagos", "maps/MainMap.png"), ("Tree", "world-tree", "maps/Tree.png"))
    for row_name, map_id, image in map_defs:
        row = map_ui.get(row_name) or {}
        if not row:
            continue
        bounds = bounds_from_ui_row(row)
        maps.append({"id": map_id, "row": row_name, "image": image, "bounds": bounds})

    def assign_map(x: float, y: float) -> Optional[str]:
        for item in maps:
            if world_in_bounds(x, y, item["bounds"], pad=20000):
                return item["id"]
        return maps[0]["id"] if maps else None

    def with_proj(point: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        loc = point.get("location") or {}
        map_id = assign_map(float(loc.get("x", 0)), float(loc.get("y", 0)))
        if not map_id:
            return None
        meta = next(item for item in maps if item["id"] == map_id)
        px, py = project_world_to_map(float(loc["x"]), float(loc["y"]), meta["bounds"], meta["bounds"]["width"], meta["bounds"]["height"])
        point["mapId"] = map_id
        point["px"] = px
        point["py"] = py
        return point

    wild = _read_json(raw / "wild_spawner.json", {})
    placement = _read_json(raw / "spawner_place.json", {})
    pals_by_spawner: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for row in wild.values():
        if not isinstance(row, Mapping):
            continue
        spawner = str(row.get("SpawnerName") or "")
        time = _enum_tail(row.get("OnlyTime")) or "Any"
        for idx in range(1, 4):
            pal_raw = str(row.get(f"Pal_{idx}") or "")
            if not pal_raw or pal_raw == "None":
                continue
            pals_by_spawner[spawner].append(
                {
                    "palId": _normalize_pal_id(pal_raw),
                    "rawId": pal_raw,
                    "time": "night" if time == "Night" else "day",
                    "lvMin": row.get(f"LvMin_{idx}"),
                    "lvMax": row.get(f"LvMax_{idx}"),
                    "spawnerType": _enum_tail(row.get("SpawnerType")),
                }
            )

    spawns = []
    for row in placement.values():
        if not isinstance(row, Mapping):
            continue
        loc = _loc(row)
        if not loc:
            continue
        spawner = str(row.get("SpawnerName") or "")
        entries = pals_by_spawner.get(spawner) or []
        if not entries:
            continue
        point = with_proj(
            {
                "id": str(row.get("InstanceName") or spawner),
                "category": "pal_spawn",
                "spawner": spawner,
                "location": loc,
                "radius": row.get("StaticRadius"),
                "pals": entries,
            }
        )
        if point:
            spawns.append(point)

    bosses = []
    for key, row in (_read_json(raw / "boss.json", {}) or {}).items():
        if not isinstance(row, Mapping):
            continue
        character = str(row.get("CharacterID") or "")
        if not character or character == "None":
            continue
        loc = _loc(row)
        if not loc:
            continue
        pal_id = _normalize_pal_id(character)
        point = with_proj(
            {
                "id": str(row.get("SpawnerID") or key),
                "category": "alpha_pal",
                "palId": pal_id,
                "level": row.get("Level"),
                "location": loc,
                "names": _pick_name(texts, "pal", [f"PAL_NAME_{character.replace('BOSS_', '').replace('Boss_', '')}", f"PAL_NAME_{pal_id}"]),
            }
        )
        if point:
            bosses.append(point)

    world_points = _read_json(raw / "world_points.json", [])
    fast_travel = []
    towers = []
    minigame_towers = []
    for row in world_points:
        loc_raw = row.get("location") or {}
        loc = {"x": float(loc_raw.get("X", 0)), "y": float(loc_raw.get("Y", 0)), "z": float(loc_raw.get("Z", 0))}
        point_id = str(row.get("id") or "")
        names = _pick_name(
            texts,
            "map",
            [f"{point_id}_Title", point_id, f"FTPoint_{point_id}", f"FTPoint{point_id}"],
        )
        if not any(names.values()):
            names = {"zh-CN": point_id, "ja": point_id, "en": point_id}
        payload = with_proj(
            {
                "id": point_id,
                "category": row.get("category") or "fast_travel",
                "location": loc,
                "names": names,
            }
        )
        if not payload:
            continue
        if payload["category"] == "tower":
            towers.append(payload)
        elif payload["category"] == "minigame":
            payload["puzzle"] = row.get("puzzle") or ""
            minigame_towers.append(payload)
        else:
            fast_travel.append(payload)

    relics = []
    for row in world_points:
        if str(row.get("category") or "") != "relic":
            continue
        loc_raw = row.get("location") or {}
        loc = {"x": float(loc_raw.get("X", loc_raw.get("x", 0))), "y": float(loc_raw.get("Y", loc_raw.get("y", 0))), "z": float(loc_raw.get("Z", loc_raw.get("z", 0)))}
        relic_id = str(row.get("relicId") or "")
        pal_id = str(row.get("palId") or "")
        names = _pick_name(texts, "item", [f"ITEM_NAME_{relic_id}", relic_id])
        if not any(names.values()):
            names = _pick_name(texts, "pal", [f"PAL_NAME_{pal_id}", pal_id])
        payload = with_proj(
            {
                "id": str(row.get("id") or relic_id),
                "category": "relic",
                "relicId": relic_id,
                "palId": pal_id,
                "location": loc,
                "names": names,
            }
        )
        if payload:
            relics.append(payload)

    human_rows = _read_json(raw / "human.json", {})
    bounty_icons = _read_json(raw / "bounty_icons.json", {})
    bounty_ids = {str(key) for key in (bounty_icons or {})}
    bounty_ids_lower = {key.lower(): key for key in bounty_ids}
    bounties = []
    for row in world_points:
        if str(row.get("category") or "") != "bounty":
            continue
        raw_id = str(row.get("bountyId") or "")
        bounty_id = canonical_bounty_id(raw_id, bounty_ids_lower)
        loc_raw = row.get("location") or {}
        loc = {
            "x": float(loc_raw.get("X", loc_raw.get("x", 0))),
            "y": float(loc_raw.get("Y", loc_raw.get("y", 0))),
            "z": float(loc_raw.get("Z", loc_raw.get("z", 0))),
        }
        human = {}
        if isinstance(human_rows, Mapping):
            human = human_rows.get(bounty_id) or human_rows.get(raw_id) or {}
            if not human:
                lowered = {str(key).lower(): value for key, value in human_rows.items()}
                found = lowered.get(bounty_id.lower()) or lowered.get(raw_id.lower())
                human = found if isinstance(found, Mapping) else {}
        override = str((human or {}).get("OverrideNameTextID") or "")
        names = _pick_name(
            texts,
            "human",
            [override, f"NAME_{bounty_id}", f"NAME_{raw_id}", bounty_id, raw_id],
        )
        payload = with_proj(
            {
                "id": str(row.get("id") or bounty_id),
                "category": "bounty",
                "bountyId": bounty_id,
                "level": row.get("level"),
                "location": loc,
                "names": names,
            }
        )
        if payload:
            bounties.append(payload)

    area_rows = _read_json(raw / "map_area.json", {})
    quest_rows = _read_json(raw / "quest_location.json", {})
    tower_quests = {
        "Tower_Grass": "Main_DefeatGrassBoss",
        "Tower_Forest": "Main_DefeatForestBoss",
        "Tower_Desert": "Main_DefeatDesertBoss",
        "Tower_Volcano": "Main_DefeatVolcanoBoss",
        "Tower_Snowy": "Main_DefeatSnowyMountainBoss",
        "Tower_Sakurajima": "Main_DefeatSakurajimaBoss",
        "Tower_SkyIsland": "Main_TalkSkyBoss",
    }
    for key, row in (area_rows or {}).items():
        msg = str((row or {}).get("MsgID") or key)
        names = _pick_name(texts, "region", [msg, key, f"REGION_{key}"])
        if not any(names.values()):
            names = {"zh-CN": msg, "ja": msg, "en": msg}
        loc = None
        quest_key = tower_quests.get(str(key))
        qrow = (quest_rows or {}).get(quest_key) if quest_key else None
        if not isinstance(qrow, Mapping):
            qrow = (quest_rows or {}).get(str(key)) or (quest_rows or {}).get(msg)
        if isinstance(qrow, Mapping):
            loc = _loc(qrow)
        payload = {
            "id": str(key),
            "msgId": msg,
            "category": "tower",
            "names": names,
        }
        if not str(key).startswith("Tower_"):
            continue
        if loc:
            projected = with_proj({**payload, "location": loc})
            if projected:
                towers.append(projected)

    paldeck_count = len({pal["paldeck"] for pal in pals if pal.get("paldeck") and not pal.get("sourceOnly")})
    items = _build_items(texts, _read_json(raw / "items.json", {}))
    catalog = {
        "catalogVersion": CATALOG_VERSION,
        "pals": pals,
        "relations": relations,
        "technologies": technologies,
        "items": items,
        "maps": maps,
        "markers": {
            "spawns": spawns,
            "bosses": bosses,
            "fastTravel": fast_travel,
            "towers": towers,
            "minigameTowers": minigame_towers,
            "relics": relics,
            "bounties": bounties,
        },
        "counts": {
            "pals": paldeck_count or len(pals),
            "relations": len(relations),
            "technologies": len(technologies),
            "spawns": len(spawns),
            "bosses": len(bosses),
            "fastTravel": len(fast_travel),
            "towers": len(towers),
            "minigameTowers": len(minigame_towers),
            "relics": len(relics),
            "bounties": len(bounties),
            "items": len(items),
        },
    }
    _write_json(cache_dir / "catalog.json", catalog)
    return catalog


def load_catalog(cache_dir: Path) -> Optional[Dict[str, Any]]:
    path = cache_dir / "catalog.json"
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))
