"""Project Palworld world coordinates onto official map textures."""

from __future__ import annotations

from typing import Dict, Mapping, Tuple


def world_in_bounds(x: float, y: float, bounds: Mapping[str, float], pad: float = 0.0) -> bool:
    return (
        bounds["min_x"] - pad <= x <= bounds["max_x"] + pad
        and bounds["min_y"] - pad <= y <= bounds["max_y"] + pad
    )


def project_world_to_map(
    x: float,
    y: float,
    bounds: Mapping[str, float],
    width: float = 8192.0,
    height: float = 8192.0,
) -> Tuple[float, float]:
    """Map world XY onto the official texture.

    Palworld's world-map texture uses landscape Y as the horizontal axis and
    landscape X as the vertical axis. Larger X is toward the top of the image.
    """
    span_x = float(bounds["max_x"]) - float(bounds["min_x"])
    span_y = float(bounds["max_y"]) - float(bounds["min_y"])
    if span_x == 0 or span_y == 0:
        raise ValueError("invalid map bounds")
    u = (float(y) - float(bounds["min_y"])) / span_y
    v = (float(x) - float(bounds["min_x"])) / span_x
    px = u * float(width)
    py = (1.0 - v) * float(height)
    return px, py


def bounds_from_ui_row(row: Mapping[str, object]) -> Dict[str, float]:
    min_pos = row.get("landScapeRealPositionMin") or {}
    max_pos = row.get("landScapeRealPositionMax") or {}
    size = row.get("minMapTextureBlockSize") or {}
    if not isinstance(min_pos, dict) or not isinstance(max_pos, dict):
        raise ValueError("missing map bounds")
    width = float(size.get("X", 8192) if isinstance(size, dict) else 8192)
    height = float(size.get("Y", 8192) if isinstance(size, dict) else 8192)
    return {
        "min_x": float(min_pos.get("X", 0)),
        "min_y": float(min_pos.get("Y", 0)),
        "max_x": float(max_pos.get("X", 0)),
        "max_y": float(max_pos.get("Y", 0)),
        "width": width,
        "height": height,
    }
