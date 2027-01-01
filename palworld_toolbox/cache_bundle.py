"""Export and import extracted Palworld toolbox cache bundles."""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import tempfile
from typing import Any, Dict, Iterable
import zipfile

from .cache import replace_cache, write_meta
from .catalog import CATALOG_VERSION
from .extract.textures import ensure_display_maps

BUNDLE_FORMAT = "palworld-toolbox-cache-v1"
BUNDLE_ROOT_FILES = ("catalog.json", "meta.json")
BUNDLE_ROOT_DIRS = ("raw", "maps", "icons")


def _safe_members(archive: zipfile.ZipFile) -> Iterable[zipfile.ZipInfo]:
    total = 0
    seen = set()
    for info in archive.infolist():
        name = info.filename.replace("\\", "/")
        parts = name.split("/")
        total += info.file_size
        if (len(seen) >= 30000 or total > 1024**3 or info.file_size > 128 * 1024**2
                or name.lower() in seen or ":" in name or any(
                    not part or part.rstrip(" .") != part for part in parts
                )):
            raise ValueError("invalid_bundle")
        seen.add(name.lower())
        if name not in (*BUNDLE_ROOT_FILES, "manifest.json"):
            if parts[0] not in BUNDLE_ROOT_DIRS or Path(name).suffix.lower() not in {
                ".json", ".jpg", ".png", ".txt", ".webp",
            }:
                raise ValueError("invalid_bundle")
        yield info


def export_cache_bundle(cache_dir: Path, dest_zip: Path) -> Dict[str, Any]:
    cache_dir = Path(cache_dir)
    dest_zip = Path(dest_zip)
    catalog_path = cache_dir / "catalog.json"
    if not catalog_path.is_file():
        raise FileNotFoundError("catalog_missing")
    dest_zip.parent.mkdir(parents=True, exist_ok=True)
    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    manifest = {
        "format": BUNDLE_FORMAT,
        "exportedAt": datetime.now(timezone.utc).isoformat(),
        "catalogVersion": catalog.get("catalogVersion"),
    }
    meta = {}
    meta_path = cache_dir / "meta.json"
    if meta_path.is_file():
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            if isinstance(meta, dict):
                manifest["buildId"] = meta.get("build_id") or ""
                manifest["extractedAt"] = meta.get("extracted_at") or ""
        except (ValueError, OSError):
            meta = {}
    with zipfile.ZipFile(dest_zip, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2))
        archive.write(catalog_path, "catalog.json")
        if isinstance(meta, dict) and meta:
            # 导出的 ZIP 不携带本机的安装路径。
            public = {k: meta[k] for k in ("build_id", "cache_key", "size", "mtime_ns", "extracted_at") if k in meta}
            public["counts"] = catalog.get("counts") or {}
            archive.writestr("meta.json", json.dumps(public))
        for folder in BUNDLE_ROOT_DIRS:
            root = cache_dir / folder
            if not root.is_dir():
                continue
            for path in root.rglob("*"):
                if path.is_file() and not path.is_symlink() and path.suffix.lower() in {".json", ".jpg", ".png", ".txt", ".webp"}:
                    archive.write(path, path.relative_to(cache_dir).as_posix())
    return {"path": str(dest_zip), "manifest": manifest}


def import_cache_bundle(src_zip: Path, dest_dir: Path) -> Dict[str, Any]:
    src_zip = Path(src_zip)
    dest_dir = Path(dest_dir)
    if not src_zip.is_file():
        raise FileNotFoundError("bundle_missing")
    with zipfile.ZipFile(src_zip, "r") as archive:
        names = {info.filename.replace("\\", "/") for info in _safe_members(archive)}
        if "catalog.json" not in names:
            raise ValueError("invalid_bundle")
        if "manifest.json" in names:
            manifest = json.loads(archive.read("manifest.json").decode("utf-8"))
            if not isinstance(manifest, dict) or manifest.get("format") not in {None, BUNDLE_FORMAT}:
                raise ValueError("invalid_bundle")
        else:
            manifest = {"format": BUNDLE_FORMAT}
        dest_dir.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=dest_dir.parent) as tmp:
            tmp_dir = Path(tmp) / "catalog"
            archive.extractall(tmp_dir)
            catalog_path = tmp_dir / "catalog.json"
            catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
            if (not isinstance(catalog, dict) or catalog.get("catalogVersion") != CATALOG_VERSION
                    or not isinstance(catalog.get("counts"), dict)
                    or not all(isinstance(catalog.get(k), list) and catalog[k] and all(isinstance(r, dict) for r in catalog[k])
                               for k in ("technologies", "pals"))):
                raise ValueError("invalid_bundle")
            meta_path = tmp_dir / "meta.json"
            meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
            if not isinstance(meta, dict):
                raise ValueError("invalid_bundle")
            for field in ("size", "mtime_ns"):
                if field in meta:
                    meta[field] = int(meta[field])
            write_meta(tmp_dir, {**meta, "counts": catalog["counts"]})
            ensure_display_maps(tmp_dir)
            (tmp_dir / "manifest.json").unlink(missing_ok=True)
            replace_cache(tmp_dir, dest_dir)
    return {"catalog": catalog, "manifest": manifest, "path": str(dest_dir)}
