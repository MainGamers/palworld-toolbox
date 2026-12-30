"""Extract fast-travel, respawn, tower, minigame-tower, relic, and bounty actors."""

from __future__ import annotations

import json
import re
from typing import Any, Dict, Iterable, List, Optional

ACTOR_TYPES = {
    "BP_LevelObject_TowerFastTravelPoint_C": "fast_travel",
    "BP_LevelObject_StaticRespawnPoint_C": "fast_travel",
    "BP_LevelObject_TowerLockBarrier_C": "minigame",
}
RELIC_ACTORS = {
    "BP_LevelObject_Relic_C": {"relicId": "Relic", "palId": "carbunclo"},
    "BP_LevelObject_Relic_SheepBall_C": {"relicId": "Relic_01", "palId": "sheepball"},
    "BP_LevelObject_Relic_Penguin_C": {"relicId": "Relic_02", "palId": "penguin"},
    "BP_LevelObject_Relic_IceCrocodile_C": {"relicId": "Relic_03", "palId": "icecrocodile"},
    "BP_LevelObject_Relic_FlameBambi_C": {"relicId": "Relic_04", "palId": "flamebambi"},
    "BP_LevelObject_Relic_LeafMomonga_C": {"relicId": "Relic_05", "palId": "leafmomonga"},
    "BP_LevelObject_Relic_Monkey_C": {"relicId": "Relic_06", "palId": "monkey"},
    "BP_LevelObject_Relic_NegativeKoala_C": {"relicId": "Relic_07", "palId": "negativekoala"},
    "BP_LevelObject_Relic_PinkCat_C": {"relicId": "Relic_08", "palId": "pinkcat"},
    "BP_LevelObject_Relic_Mutant_C": {"relicId": "Relic_09", "palId": "mutant"},
    "BP_LevelObject_Relic_LazyDragon_C": {"relicId": "Relic_10", "palId": "lazydragon"},
    "BP_LevelObject_Relic_GuardianDog_C": {"relicId": "Relic_11", "palId": "guardiandog"},
}
PERSISTENT_MAP = "Pal/Content/Pal/Maps/MainWorld_5/PL_MainWorld5.umap"
LOCAL_COORD_LIMIT = 8000.0
BOUNTY_TYPE_RE = re.compile(r"NPCSpawnerBossBase_(.+)_C$", re.I)


def _serialize(obj: Any) -> Dict[str, Any]:
    from Newtonsoft.Json import JsonConvert

    payload = json.loads(str(JsonConvert.SerializeObject(obj)))
    return payload if isinstance(payload, dict) else {}


def _location(props: Dict[str, Any]) -> Dict[str, float] | None:
    loc = props.get("RelativeLocation")
    if not isinstance(loc, dict):
        return None
    try:
        return {"X": float(loc.get("X", 0)), "Y": float(loc.get("Y", 0)), "Z": float(loc.get("Z", 0))}
    except (TypeError, ValueError):
        return None


def instance_name(value: Any) -> str:
    if isinstance(value, dict):
        text = str(value.get("ObjectName") or value.get("Name") or "")
    else:
        text = str(value or "")
    marker = "PersistentLevel."
    if marker in text:
        text = text.split(marker, 1)[1]
    return text.strip().strip("'\"")


def component_world_locations(dumped: Iterable[Dict[str, Any]]) -> Dict[str, Dict[str, float]]:
    nodes: Dict[str, Dict[str, Any]] = {}
    for payload in dumped:
        props = payload.get("Properties") or {}
        loc = _location(props)
        if not loc:
            continue
        actor = instance_name(payload.get("Outer"))
        name = str(payload.get("Name") or "")
        if not actor or not name:
            continue
        attach = props.get("AttachParent")
        nodes[f"{actor}.{name}"] = {
            "loc": loc,
            "parent": instance_name(attach) if attach else "",
        }

    cache: Dict[str, Dict[str, float]] = {}

    def resolve(key: str, seen: set[str]) -> Optional[Dict[str, float]]:
        if key in cache:
            return cache[key]
        node = nodes.get(key)
        if not node:
            return None
        if key in seen:
            return node["loc"]
        seen.add(key)
        parent = str(node.get("parent") or "")
        base = resolve(parent, seen) if parent else None
        if base:
            loc = {
                "X": base["X"] + node["loc"]["X"],
                "Y": base["Y"] + node["loc"]["Y"],
                "Z": base["Z"] + node["loc"]["Z"],
            }
        else:
            loc = node["loc"]
        cache[key] = loc
        return loc

    return {key: loc for key in nodes if (loc := resolve(key, set()))}


def _is_world_location(loc: Optional[Dict[str, float]]) -> bool:
    if not loc:
        return False
    return max(abs(float(loc.get("X", 0))), abs(float(loc.get("Y", 0)))) >= LOCAL_COORD_LIMIT


def _actor_location(actor_name: str, locations: Dict[str, Dict[str, float]]) -> Optional[Dict[str, float]]:
    for suffix in ("Root", "DefaultSceneRoot"):
        loc = locations.get(f"{actor_name}.{suffix}")
        if loc:
            return loc
    return None


def _dump_package(package: Any) -> List[Dict[str, Any]]:
    dumped: List[Dict[str, Any]] = []
    for export in package.GetExports():
        try:
            dumped.append(_serialize(export))
        except Exception:
            continue
    return dumped


def _points_from_dump(dumped: List[Dict[str, Any]], categories: Optional[set[str]] = None) -> List[Dict[str, Any]]:
    locations = component_world_locations(dumped)
    points: List[Dict[str, Any]] = []
    for payload in dumped:
        etype = str(payload.get("Type") or "")
        category = ACTOR_TYPES.get(etype)
        if not category and ("BossTower" in etype or etype.endswith("PalBossTower_C")):
            category = "tower"
        if not category:
            continue
        if categories and category not in categories:
            continue
        props = payload.get("Properties") or {}
        actor_name = str(payload.get("Name") or "")
        point_id = (
            props.get("FastTravelPointID")
            or props.get("RespawnPointID")
            or props.get("BossTowerID")
            or props.get("LevelObjectInstanceId")
            or actor_name
        )
        loc = _actor_location(actor_name, locations)
        if loc is None:
            continue
        if category == "minigame" and not _is_world_location(loc):
            continue
        puzzle = ""
        interact = props.get("InteractTextId")
        if isinstance(interact, dict):
            puzzle = str(interact.get("RowName") or "")
        points.append(
            {
                "id": str(point_id),
                "type": etype,
                "category": category,
                "location": loc,
                **({"puzzle": puzzle} if puzzle else {}),
            }
        )
    return points


def _candidate_maps_with_token(provider: Any, token: bytes) -> List[str]:
    paths: List[str] = []
    for raw in provider.Files.Keys:
        path = str(raw).replace("\\", "/")
        lowered = path.lower()
        if not lowered.endswith(".umap"):
            continue
        if "/mainworld_5/" not in lowered:
            continue
        try:
            data = bytes(provider.Files[raw].Read())
        except Exception:
            continue
        if token in data:
            paths.append(path)
    return paths


def _candidate_minigame_maps(provider: Any) -> List[str]:
    return _candidate_maps_with_token(provider, b"TowerLockBarrier")


def _relic_points_from_dump(dumped: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    locations = component_world_locations(dumped)
    points: List[Dict[str, Any]] = []
    for payload in dumped:
        etype = str(payload.get("Type") or "")
        meta = RELIC_ACTORS.get(etype)
        if not meta:
            continue
        props = payload.get("Properties") or {}
        actor_name = str(payload.get("Name") or "")
        loc = _actor_location(actor_name, locations)
        if loc is None or not _is_world_location(loc):
            continue
        point_id = props.get("LevelObjectInstanceId") or actor_name
        points.append(
            {
                "id": str(point_id),
                "type": etype,
                "category": "relic",
                "relicId": meta["relicId"],
                "palId": meta["palId"],
                "location": loc,
            }
        )
    return points


def bounty_id_from_type(etype: str) -> str:
    match = BOUNTY_TYPE_RE.search(str(etype or ""))
    return match.group(1) if match else ""


def _bounty_points_from_dump(dumped: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    locations = component_world_locations(dumped)
    points: List[Dict[str, Any]] = []
    for payload in dumped:
        etype = str(payload.get("Type") or "")
        bounty_id = bounty_id_from_type(etype)
        if not bounty_id:
            continue
        actor_name = str(payload.get("Name") or "")
        loc = _actor_location(actor_name, locations)
        if loc is None or not _is_world_location(loc):
            continue
        props = payload.get("Properties") or {}
        points.append(
            {
                "id": actor_name or bounty_id,
                "type": etype,
                "category": "bounty",
                "bountyId": bounty_id,
                "level": props.get("Level"),
                "location": loc,
            }
        )
    return points


def extract_bounty_points(provider: Any) -> List[Dict[str, Any]]:
    points: List[Dict[str, Any]] = []
    seen: set[str] = set()
    paths = [PERSISTENT_MAP, *_candidate_maps_with_token(provider, b"NPCSpawnerBossBase")]
    for path in paths:
        ok, package = provider.TryLoadPackage(path)
        if not ok:
            continue
        for point in _bounty_points_from_dump(_dump_package(package)):
            point_id = str(point.get("id") or "")
            if not point_id or point_id in seen:
                continue
            seen.add(point_id)
            points.append(point)
    return points


def extract_relic_points(provider: Any) -> List[Dict[str, Any]]:
    points: List[Dict[str, Any]] = []
    seen: set[str] = set()
    for path in _candidate_maps_with_token(provider, b"BP_LevelObject_Relic"):
        ok, package = provider.TryLoadPackage(path)
        if not ok:
            continue
        for point in _relic_points_from_dump(_dump_package(package)):
            point_id = str(point.get("id") or "")
            if not point_id or point_id in seen:
                continue
            seen.add(point_id)
            points.append(point)
    return points


def extract_world_points(provider: Any) -> List[Dict[str, Any]]:
    ok, package = provider.TryLoadPackage(PERSISTENT_MAP)
    if not ok:
        raise FileNotFoundError("PL_MainWorld5.umap")
    points = _points_from_dump(_dump_package(package))
    seen = {str(item.get("id")) for item in points}
    for path in _candidate_minigame_maps(provider):
        if path.replace("\\", "/").lower() == PERSISTENT_MAP.lower():
            continue
        ok, cell = provider.TryLoadPackage(path)
        if not ok:
            continue
        for point in _points_from_dump(_dump_package(cell), {"minigame"}):
            point_id = str(point.get("id") or "")
            if point_id in seen:
                continue
            seen.add(point_id)
            points.append(point)
    for point in extract_relic_points(provider):
        point_id = str(point.get("id") or "")
        if point_id in seen:
            continue
        seen.add(point_id)
        points.append(point)
    for point in extract_bounty_points(provider):
        point_id = str(point.get("id") or "")
        if point_id in seen:
            continue
        seen.add(point_id)
        points.append(point)
    return points
