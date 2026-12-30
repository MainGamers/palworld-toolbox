"""Decode Palworld map textures into local PNG cache files."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from PIL import Image


def _to_pil(decoded: Any) -> Image.Image:
    width = int(decoded.Width)
    height = int(decoded.Height)
    data = bytes(decoded.Data)
    pixel = str(getattr(decoded, "PixelFormat", "") or "")
    expected = width * height
    if len(data) >= expected * 4:
        raw = data[: expected * 4]
        fmt = "BGRA" if "Bgra" in pixel or "BGRA" in pixel or not pixel else "RGBA"
        try:
            return Image.frombytes("RGBA", (width, height), raw, "raw", fmt)
        except Exception:
            return Image.frombytes("RGBA", (width, height), raw, "raw", "BGRA")
    if len(data) >= expected * 3:
        return Image.frombytes("RGB", (width, height), data[: expected * 3]).convert("RGBA")
    raise RuntimeError(f"unsupported texture payload {pixel} {len(data)}")


DISPLAY_MAP_SIZE = 2048
DISPLAY_MAP_STAMP = "display-v1"


def ensure_display_maps(cache_dir: Path, max_size: int = DISPLAY_MAP_SIZE) -> None:
    maps_dir = cache_dir / "maps"
    if not maps_dir.is_dir():
        return
    stamp = maps_dir / "display.txt"
    ready = stamp.is_file() and stamp.read_text(encoding="utf-8").strip() == DISPLAY_MAP_STAMP
    for name in ("MainMap", "Tree"):
        src = maps_dir / f"{name}.png"
        dest = maps_dir / f"{name}.display.jpg"
        if not src.is_file():
            continue
        if ready and dest.is_file() and dest.stat().st_mtime >= src.stat().st_mtime:
            continue
        image = Image.open(src).convert("RGBA")
        background = Image.new("RGB", image.size, (0, 0, 0))
        background.paste(image, mask=image.split()[-1])
        if max(background.size) > max_size:
            background.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)
        dest.parent.mkdir(parents=True, exist_ok=True)
        background.save(dest, format="JPEG", quality=82, optimize=True)
    stamp.write_text(DISPLAY_MAP_STAMP, encoding="utf-8")


def export_texture_png(provider: Any, asset_path: str, dest: Path, max_size: int | None = None) -> Path:
    from System.Threading import CancellationToken
    from CUE4Parse.UE4.Assets.Exports.Texture import UTexture2D
    from CUE4Parse_Conversion.Options import ExportOptions
    from CUE4Parse_Conversion.Textures import TextureDecoder

    path = asset_path if asset_path.lower().endswith(".uasset") else asset_path + ".uasset"
    ok, package = provider.TryLoadPackage(path)
    if not ok:
        raise FileNotFoundError(asset_path)
    tex = next(
        (
            export
            for export in package.GetExports()
            if isinstance(export, UTexture2D) or str(getattr(export, "ExportType", "")) == "Texture2D"
        ),
        None,
    )
    if tex is None:
        raise FileNotFoundError(asset_path)
    token = getattr(CancellationToken, "None", None)
    decoded = TextureDecoder.Decode(tex, ExportOptions(), token if token is not None else CancellationToken())
    image = _to_pil(decoded)
    if max_size and max(image.size) > max_size:
        image.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)
    dest.parent.mkdir(parents=True, exist_ok=True)
    image.save(dest, format="PNG")
    return dest
