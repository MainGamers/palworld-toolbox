"""Palworld breeding formula v17."""

from __future__ import annotations

import re
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

DECORATIVE_RANK_B_IDS = {"kelpie_fire", "mushroomdragon_dark", "yeti_grass"}
SUSPENDED_PARENT_IDS = {"kingwhale", "worldtreedragon"}
INTERNAL_SOURCE_PREFIX = re.compile(r"^(BOSS_|RAID_|GYM_|QUEST_|SUMMON_|PREDATOR_|OTOMO_)", re.I)


def parse_enum(value: Any) -> Optional[str]:
    if value is None or value == "None":
        return None
    return str(value).split("::")[-1] or None


def is_breeding_parent_suspended(pal_or_id: Any) -> bool:
    pal_id = pal_or_id if isinstance(pal_or_id, str) else (pal_or_id or {}).get("id")
    return str(pal_id or "").lower() in SUSPENDED_PARENT_IDS


def breeding_power_average(rank_a: Any, rank_b: Any) -> int:
    return (int(rank_a) + int(rank_b) + 1) // 2


def _is_canonical_source_key(source_key: str, bp_class: str) -> bool:
    return source_key.replace("_", "").lower() == bp_class.replace("_", "").lower()


def _source_key_priority(source_key: str, bp_class: str) -> int:
    if _is_canonical_source_key(source_key, bp_class):
        return 0
    if INTERNAL_SOURCE_PREFIX.search(source_key):
        return 2
    if re.search(r"_Tower$", source_key, re.I) or re.search(r"_Oilrig$", source_key, re.I):
        return 2
    return 1


def pick_canonical_pal(candidates: Sequence[Mapping[str, Any]]) -> Optional[Dict[str, Any]]:
    if not candidates:
        return None
    if len(candidates) == 1:
        return dict(candidates[0])
    ordered = sorted(
        candidates,
        key=lambda pal: (
            _source_key_priority(str(pal.get("sourceKey") or ""), str(pal.get("bpClass") or pal.get("id") or "")),
            int(pal.get("fileIndex") or 0),
        ),
    )
    return dict(ordered[0])


def is_breeding_child_candidate(pal: Mapping[str, Any]) -> bool:
    if pal.get("ignored") or pal.get("rank") is None or int(pal["rank"]) >= 9000:
        return False
    if pal.get("isBoss") or pal.get("isTowerBoss") or pal.get("isRaidBoss"):
        return False
    source = str(pal.get("sourceKey") or "")
    if INTERNAL_SOURCE_PREFIX.search(source) or re.search(r"_Oilrig$", source, re.I):
        return False
    return int(pal.get("zukanIndex") or -1) >= 0


def is_breeding_parent_candidate(pal: Mapping[str, Any]) -> bool:
    if pal.get("rank") is None or int(pal["rank"]) >= 9000:
        return False
    if pal.get("isTowerBoss") or pal.get("isRaidBoss"):
        return False
    source = str(pal.get("sourceKey") or "")
    if INTERNAL_SOURCE_PREFIX.search(source) or re.search(r"_Oilrig$", source, re.I):
        return False
    return int(pal.get("zukanIndex") or -1) >= 0


def build_breeding_pal_index(monster_rows: Mapping[str, Mapping[str, Any]]) -> Dict[str, Any]:
    candidates_by_id: Dict[str, List[Dict[str, Any]]] = {}
    for file_index, (source_key, row) in enumerate(monster_rows.items()):
        if not isinstance(row, Mapping) or row.get("IsPal") is not True or not row.get("BPClass"):
            continue
        pal_id = str(row.get("BPClass")).lower()
        pal = {
            "id": pal_id,
            "bpClass": str(row.get("BPClass")),
            "sourceKey": source_key,
            "tribe": parse_enum(row.get("Tribe")),
            "gender": parse_enum(row.get("Gender")) or "None",
            "rank": row.get("CombiRank"),
            "duplicatePriority": row.get("CombiDuplicatePriority"),
            "ignored": row.get("IgnoreCombi") is True,
            "isBoss": row.get("IsBoss") is True,
            "isTowerBoss": row.get("IsTowerBoss") is True,
            "isRaidBoss": row.get("IsRaidBoss") is True,
            "zukanIndex": row.get("ZukanIndex", -1),
            "zukanSuffix": str(row.get("ZukanIndexSuffix") or ""),
            "fileIndex": file_index,
        }
        candidates_by_id.setdefault(pal_id, []).append(pal)

    by_id: Dict[str, Dict[str, Any]] = {}
    for pal_id, candidates in candidates_by_id.items():
        canonical = pick_canonical_pal(candidates)
        if canonical:
            by_id[pal_id] = canonical
    unique_pals = list(by_id.values())
    breedable = [
        pal
        for pal in unique_pals
        if is_breeding_parent_candidate(pal) and not is_breeding_parent_suspended(pal)
    ]
    child_candidates = [pal for pal in unique_pals if is_breeding_child_candidate(pal)]
    return {"byId": by_id, "breedable": breedable, "childCandidates": child_candidates}


def normalize_unique_combo(row: Mapping[str, Any]) -> Dict[str, Any]:
    return {
        "parentTribeA": parse_enum(row.get("ParentTribeA")),
        "parentGenderA": parse_enum(row.get("ParentGenderA")) or "None",
        "parentTribeB": parse_enum(row.get("ParentTribeB")),
        "parentGenderB": parse_enum(row.get("ParentGenderB")) or "None",
        "childCharacterId": str(row.get("ChildCharacterID") or "").strip(),
    }


def _tribe_pair_key(tribe_a: str, tribe_b: str) -> str:
    return "|".join(sorted([tribe_a, tribe_b]))


def build_unique_combo_index(unique_rows: Iterable[Mapping[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
    by_pair: Dict[str, List[Dict[str, Any]]] = {}
    for row in unique_rows:
        combo = normalize_unique_combo(row)
        if not combo["parentTribeA"] or not combo["parentTribeB"] or not combo["childCharacterId"]:
            continue
        key = _tribe_pair_key(combo["parentTribeA"], combo["parentTribeB"])
        by_pair.setdefault(key, []).append(combo)
    return by_pair


def _gender_matches(required: str, actual: str) -> bool:
    if not required or required == "None":
        return True
    if not actual or actual == "None":
        return True
    return required == actual


def resolve_unique_child(
    combo_index: Mapping[str, Sequence[Mapping[str, Any]]],
    parent_a: Mapping[str, Any],
    parent_b: Mapping[str, Any],
) -> Optional[str]:
    key = _tribe_pair_key(str(parent_a.get("tribe") or ""), str(parent_b.get("tribe") or ""))
    rules = combo_index.get(key) or []
    for rule in rules:
        forward = (
            rule.get("parentTribeA") == parent_a.get("tribe")
            and rule.get("parentTribeB") == parent_b.get("tribe")
            and _gender_matches(str(rule.get("parentGenderA") or "None"), str(parent_a.get("gender") or "None"))
            and _gender_matches(str(rule.get("parentGenderB") or "None"), str(parent_b.get("gender") or "None"))
        )
        reverse = (
            rule.get("parentTribeA") == parent_b.get("tribe")
            and rule.get("parentTribeB") == parent_a.get("tribe")
            and _gender_matches(str(rule.get("parentGenderA") or "None"), str(parent_b.get("gender") or "None"))
            and _gender_matches(str(rule.get("parentGenderB") or "None"), str(parent_a.get("gender") or "None"))
        )
        if forward or reverse:
            return str(rule.get("childCharacterId") or "")
    return None


def build_combo_exclusive_child_ids(combo_index: Mapping[str, Sequence[Mapping[str, Any]]]) -> set[str]:
    ids: set[str] = set()
    for rules in combo_index.values():
        for rule in rules:
            child = str(rule.get("childCharacterId") or "").lower()
            if child:
                ids.add(child)
    return ids


def build_rank_formula_pool(
    child_candidates: Sequence[Mapping[str, Any]],
    combo_exclusive_child_ids: set[str],
) -> List[Mapping[str, Any]]:
    pool = []
    for pal in child_candidates:
        pal_id = str(pal.get("id") or "")
        if pal_id in combo_exclusive_child_ids:
            continue
        if pal.get("zukanSuffix") and pal_id not in DECORATIVE_RANK_B_IDS:
            continue
        pool.append(pal)
    return pool


def pick_nearest_by_combi_rank(candidates: Sequence[Mapping[str, Any]], target_rank: int) -> Optional[Mapping[str, Any]]:
    best = None
    best_dist = float("inf")
    for pal in candidates:
        if pal.get("rank") is None:
            continue
        dist = abs(int(pal["rank"]) - int(target_rank))
        if dist > best_dist:
            continue
        if dist < best_dist:
            best_dist = dist
            best = pal
            continue
        pri = int(pal.get("duplicatePriority") or 0)
        best_pri = int((best or {}).get("duplicatePriority") or 0)
        if pri > best_pri or (pri == best_pri and int(pal["rank"]) > int((best or {}).get("rank") or 0)):
            best = pal
    return best


def paldeck_key(pal: Mapping[str, Any]) -> str:
    zukan = int(pal.get("zukanIndex") or -1)
    if zukan < 0:
        return f"id:{pal.get('id')}"
    suffix = str(pal.get("zukanSuffix") or "")
    return f"{zukan:03d}{suffix}"


def breeding_canonical_score(pal: Mapping[str, Any]) -> float:
    bp_class = str(pal.get("bpClass") or pal.get("id") or "")
    score = 0.0
    source = str(pal.get("sourceKey") or "")
    if _is_canonical_source_key(source, bp_class):
        score += 200
    score += (2 - _source_key_priority(source, bp_class)) * 25
    score -= len(str(pal.get("id") or "")) * 0.5
    score -= int(pal.get("fileIndex") or 0) * 0.01
    return score


def pick_canonical_breeding_pal(candidates: Sequence[Mapping[str, Any]]) -> Optional[Mapping[str, Any]]:
    if not candidates:
        return None
    if len(candidates) == 1:
        return candidates[0]
    return sorted(candidates, key=breeding_canonical_score, reverse=True)[0]


def build_paldeck_canonical_lookup(pals: Sequence[Mapping[str, Any]]) -> Dict[str, Any]:
    groups: Dict[str, List[Mapping[str, Any]]] = {}
    for pal in pals:
        groups.setdefault(paldeck_key(pal), []).append(pal)
    canonical_by_paldeck = {}
    canonical_id_by_pal_id = {}
    for key, group in groups.items():
        canonical = pick_canonical_breeding_pal(group)
        canonical_by_paldeck[key] = canonical
        if canonical:
            for pal in group:
                canonical_id_by_pal_id[str(pal.get("id"))] = str(canonical.get("id"))
    return {"canonicalByPaldeck": canonical_by_paldeck, "canonicalIdByPalId": canonical_id_by_pal_id}


def dedupe_breeding_pals_by_paldeck(pals: Sequence[Mapping[str, Any]]) -> List[Mapping[str, Any]]:
    lookup = build_paldeck_canonical_lookup(pals)
    seen = set()
    result = []
    for pal in pals:
        key = paldeck_key(pal)
        if key in seen:
            continue
        seen.add(key)
        result.append(lookup["canonicalByPaldeck"].get(key) or pal)
    return result


def calculate_breeding_child(
    parent_a: Mapping[str, Any],
    parent_b: Mapping[str, Any],
    combo_index: Mapping[str, Sequence[Mapping[str, Any]]],
    child_candidates: Sequence[Mapping[str, Any]],
) -> Dict[str, Any]:
    unique_child_id = resolve_unique_child(combo_index, parent_a, parent_b)
    if unique_child_id:
        return {"childId": unique_child_id.lower(), "method": "unique"}
    if parent_a.get("id") == parent_b.get("id") and is_breeding_child_candidate(parent_a):
        return {"childId": parent_a.get("id"), "method": "self"}
    target_rank = breeding_power_average(parent_a.get("rank"), parent_b.get("rank"))
    pool = build_rank_formula_pool(child_candidates, build_combo_exclusive_child_ids(combo_index))
    child = pick_nearest_by_combi_rank(pool, target_rank)
    if not child:
        return {"childId": None, "method": "none"}
    return {"childId": child.get("id"), "method": "formula", "targetRank": target_rank}


def generate_breeding_relations(
    breedable: Sequence[Mapping[str, Any]],
    combo_index: Mapping[str, Sequence[Mapping[str, Any]]],
    child_candidates: Sequence[Mapping[str, Any]],
) -> List[Dict[str, str]]:
    all_pals = list({pal["id"]: pal for pal in [*breedable, *child_candidates]}.values())
    lookup = build_paldeck_canonical_lookup(all_pals)
    deduped = dedupe_breeding_pals_by_paldeck(breedable)
    relation_keys = set()
    relations: List[Dict[str, str]] = []

    def resolve_canonical_id(pal_or_id: Any) -> str:
        pal_id = pal_or_id if isinstance(pal_or_id, str) else str(pal_or_id.get("id"))
        return lookup["canonicalIdByPalId"].get(pal_id, pal_id)

    def append(parent_a: Mapping[str, Any], parent_b: Mapping[str, Any], child_id: str) -> None:
        canonical_child = resolve_canonical_id(child_id)
        canonical_a = resolve_canonical_id(parent_a)
        canonical_b = resolve_canonical_id(parent_b)
        parent_a_id, parent_b_id = sorted([canonical_a, canonical_b])
        key = f"{parent_a_id}|{parent_b_id}|{canonical_child}"
        if key in relation_keys:
            return
        relation_keys.add(key)
        relations.append({"parentA": parent_a_id, "parentB": parent_b_id, "child": canonical_child})

    for i, parent_a in enumerate(deduped):
        for parent_b in deduped[i:]:
            result = calculate_breeding_child(parent_a, parent_b, combo_index, child_candidates)
            child_id = result.get("childId")
            if child_id:
                append(parent_a, parent_b, str(child_id))
    relations.sort(key=lambda item: f"{item['child']}|{item['parentA']}|{item['parentB']}")
    return relations
