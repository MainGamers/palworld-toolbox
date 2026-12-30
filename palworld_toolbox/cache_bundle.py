"""Export and import extracted Palworld toolbox cache bundles."""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import shutil
import tempfile
from typing import Any, Dict, Iterable
import zipfile

BUNDLE_FORMAT = "palworld-toolbox-cache-v1"
BUNDLE_ROOT_FILES = ("catalog.json", "meta.json")
BUNDLE_ROOT_DIRS = ("raw", "maps", "icons")


def _safe_members(archive: zipfile.ZipFile) -> Iterable[zipfile.ZipInfo]:
    for info in archive.infolist():
        name = info.filename.replace("\\", "/")
        if name.startswith("/") or ".." in Path(name).parts:
            raise ValueError("invalid_bundle")
        yield info


def export_cache_bundle(cache_dir: Path, dest_zip: Path) -> Dict[str, Any]:
    cache_dir = Path(cache_dir)
    dest_zip = Path(dest_zip)
    catalog_path = cache_dir / "catalog.json"
    if not catalog_path.is_file():
        raise FileNotFoundError("catalog_missing")
    dest_zip.parent.mkdir(parents=True, exist_ok=True)
    manifest = {
        "format": BUNDLE_FORMAT,
        "exportedAt": datetime.now(timezone.utc).isoformat(),
        "catalogVersion": json.loads(catalog_path.read_text(encoding="utf-8")).get("catalogVersion"),
    }
    meta_path = cache_dir / "meta.json"
    if meta_path.is_file():
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            if isinstance(meta, dict):
                manifest["buildId"] = meta.get("build_id") or ""
                manifest["extractedAt"] = meta.get("extracted_at") or ""
        except Exception:
            pass
    with zipfile.ZipFile(dest_zip, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2))
        for name in BUNDLE_ROOT_FILES:
            path = cache_dir / name
            if path.is_file():
                archive.write(path, name)
        for folder in BUNDLE_ROOT_DIRS:
            root = cache_dir / folder
            if not root.is_dir():
                continue
            for path in root.rglob("*"):
                if path.is_file():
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
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            archive.extractall(tmp_dir)
            catalog_path = tmp_dir / "catalog.json"
            catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
            if not isinstance(catalog, dict) or "technologies" not in catalog or "pals" not in catalog:
                raise ValueError("invalid_bundle")
            dest_dir.mkdir(parents=True, exist_ok=True)
            for name in BUNDLE_ROOT_FILES:
                source = tmp_dir / name
                target = dest_dir / name
                if source.is_file():
                    shutil.copy2(source, target)
            for folder in BUNDLE_ROOT_DIRS:
                source = tmp_dir / folder
                target = dest_dir / folder
                if target.exists():
                    shutil.rmtree(target)
                if source.is_dir():
                    shutil.copytree(source, target)
    return {"catalog": catalog, "manifest": manifest, "path": str(dest_dir)}
