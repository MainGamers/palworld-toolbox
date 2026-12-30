"""Export Unreal DataTables from a mounted Palworld provider."""

from __future__ import annotations

import json
from typing import Any, Dict, Iterable, Optional


def _serialize(obj: Any) -> Any:
    from Newtonsoft.Json import JsonConvert

    return json.loads(str(JsonConvert.SerializeObject(obj)))


def load_package(provider: Any, asset_path: str) -> Any:
    path = asset_path
    if not path.lower().endswith((".uasset", ".umap")):
        path = path + ".uasset"
    ok, package = provider.TryLoadPackage(path)
    if not ok or package is None:
        raise FileNotFoundError(asset_path)
    return package


def export_datatable(provider: Any, asset_path: str) -> Dict[str, Any]:
    package = load_package(provider, asset_path)
    exports = list(package.GetExports())
    if not exports:
        return {}
    payload = _serialize(exports[0])
    rows = payload.get("Rows") if isinstance(payload, dict) else None
    return rows if isinstance(rows, dict) else {}


def export_first_available(provider: Any, candidates: Iterable[str]) -> Dict[str, Any]:
    last_error: Optional[Exception] = None
    for path in candidates:
        try:
            rows = export_datatable(provider, path)
            if rows:
                return rows
        except Exception as exc:  # noqa: BLE001
            last_error = exc
            continue
    if last_error:
        raise last_error
    return {}


def localized_text(row: Any) -> str:
    if not isinstance(row, dict):
        return ""
    data = row.get("TextData") if isinstance(row.get("TextData"), dict) else row
    if not isinstance(data, dict):
        return ""
    for key in ("LocalizedString", "SourceString", "CultureInvariantString"):
        value = data.get(key)
        if isinstance(value, str) and value.strip() and value.strip() not in {"en Text", "zh_Hans_Text", "ja_Text"}:
            return value.strip()
    return ""


def text_table_map(rows: Dict[str, Any]) -> Dict[str, str]:
    result: Dict[str, str] = {}
    for key, row in rows.items():
        text = localized_text(row)
        if text:
            result[str(key)] = text
    return result
