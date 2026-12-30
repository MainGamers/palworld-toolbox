"""Parse Palworld 1.1.1 DT_TechnologyRecipeUnlock unversioned rows.

Community mappings still describe the previous 12-property schema. Current
builds insert an extra boss-requirement byte, so this reader walks the
unversioned header with CUE4Parse packing rules.
"""

from __future__ import annotations

import struct
from typing import Any, Dict, List, Tuple

KINDS = {
    0: "name_array",
    1: "name_array",
    2: "name",
    3: "name",
    4: "name",
    5: "enum_byte",
    6: "byte",
    7: "name",
    8: "name",
    9: "bool_byte",
    10: "int",
    11: "int",
    12: "int",
}
FIELDS = {
    0: "UnlockBuildObjects",
    1: "UnlockItemRecipes",
    2: "Name",
    3: "Description",
    4: "IconName",
    5: "RequireDefeatTowerBoss",
    6: "RequireDefeatBoss",
    7: "RequireTechnology",
    8: "RequireResearchId",
    9: "IsBossTechnology",
    10: "LevelCap",
    11: "Tier",
    12: "Cost",
}


def _fname_at(buf: bytes, pos: int, names: List[str]) -> Tuple[str, int]:
    idx, num = struct.unpack_from("<ii", buf, pos)
    if idx < 0 or idx >= len(names):
        raise ValueError(f"bad fname {idx},{num} at {pos}")
    name = names[idx]
    if num:
        name = f"{name}_{num - 1}"
    return name, pos + 8


def _read_header(buf: bytes, pos: int) -> Tuple[List[Tuple[int, bool]], int]:
    fragments = []
    while True:
        packed = struct.unpack_from("<H", buf, pos)[0]
        pos += 2
        fragments.append((packed & 0x7F, bool(packed & 0x80), packed >> 9, bool(packed & 0x100)))
        if packed & 0x100:
            break
    zero_bits: List[bool] = []
    if any(item[1] for item in fragments):
        nbits = sum(item[2] for item in fragments if item[1])
        nbytes = 1 if nbits <= 8 else 2 if nbits <= 16 else 4 * ((nbits + 31) // 32)
        raw = buf[pos : pos + nbytes]
        pos += nbytes
        for i in range(nbits):
            zero_bits.append(bool(raw[i // 8] & (1 << (i % 8))))
    indices: List[Tuple[int, bool]] = []
    schema = 0
    zi = 0
    for skip, has_zeroes, value_num, _is_last in fragments:
        schema += skip
        for _ in range(value_num):
            is_zero = zero_bits[zi] if has_zeroes else False
            if has_zeroes:
                zi += 1
            indices.append((schema, not is_zero))
            schema += 1
    return indices, pos


def parse_technology_uexp(uexp: bytes, names: List[str], boss_by_val: Dict[int, str]) -> List[Dict[str, Any]]:
    num_rows = struct.unpack_from("<i", uexp, 10)[0]
    pos = 14
    rows: List[Dict[str, Any]] = []
    for _ in range(num_rows):
        row_name, pos = _fname_at(uexp, pos, names)
        indices, pos = _read_header(uexp, pos)
        rec: Dict[str, Any] = {
            "RowName": row_name,
            "UnlockBuildObjects": [],
            "UnlockItemRecipes": [],
            "Name": "None",
            "Description": "None",
            "IconName": "None",
            "RequireDefeatTowerBoss": "None",
            "RequireDefeatBoss": 0,
            "RequireTechnology": "None",
            "RequireResearchId": "None",
            "IsBossTechnology": False,
            "LevelCap": 0,
            "Tier": 0,
            "Cost": 0,
        }
        for schema, nonzero in indices:
            if not nonzero:
                continue
            kind = KINDS[schema]
            field = FIELDS[schema]
            if kind == "name":
                rec[field], pos = _fname_at(uexp, pos, names)
            elif kind == "name_array":
                count = struct.unpack_from("<i", uexp, pos)[0]
                pos += 4
                items = []
                for _n in range(count):
                    item, pos = _fname_at(uexp, pos, names)
                    items.append(item)
                rec[field] = items
            elif kind == "int":
                rec[field] = struct.unpack_from("<i", uexp, pos)[0]
                pos += 4
            elif kind == "bool_byte":
                rec[field] = uexp[pos] != 0
                pos += 1
            elif kind == "byte":
                rec[field] = uexp[pos]
                pos += 1
            elif kind == "enum_byte":
                rec[field] = boss_by_val.get(uexp[pos], str(uexp[pos]))
                pos += 1
        rows.append(rec)
    return rows


def extract_technology_rows(provider: Any) -> List[Dict[str, Any]]:
    asset = "Pal/Content/Pal/DataTable/Technology/DT_TechnologyRecipeUnlock_Common"
    files = provider.Files
    uexp_key = asset + ".uexp"
    if uexp_key not in [str(k) for k in files.Keys]:
        # Files dictionary is case-insensitive; try direct lookup.
        pass
    try:
        uexp = bytes(files[uexp_key].Read())
    except Exception:
        uexp = bytes(files[asset + ".uexp"].Read())
    ok, package = provider.TryLoadPackage(asset + ".uasset")
    if not ok:
        raise FileNotFoundError(asset)
    names = [str(e.Name) if hasattr(e, "Name") else str(e) for e in package.NameMap]
    enums = provider.MappingsContainer.MappingsForGame.Enums
    boss = enums["EPalBossType"]
    boss_by_val = {int(k): str(boss[k]).replace("EPalBossType::", "") for k in boss.Keys}
    return parse_technology_uexp(uexp, names, boss_by_val)
