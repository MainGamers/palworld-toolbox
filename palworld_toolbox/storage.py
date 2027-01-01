"""设置页的本地数据管理。只处理本工具登记的文件，不接受前端传入路径。"""
from __future__ import annotations

import ctypes
import json
import os
from pathlib import Path
import re
import stat
import threading
import zipfile

from . import paths
from .i18n import load_strings, t

_lock = threading.Lock()


def _message(key, *, ask=False, detail=""):
    # 使用独立于网页的系统确认框，默认选中“否”。
    flags = 0x134 if ask else 0x30
    return ctypes.windll.user32.MessageBoxW(
        None, t("storage." + key) + detail, t("app.title"), flags | 0x10000
    ) == 6


def _check(path, checked=None):
    """拒绝沿符号链接、挂载点或 Windows 目录联接执行清理。"""
    for part in (path, *path.parents):
        if checked is not None and part in checked:
            break
        try:
            info = part.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
            raise ValueError("link")
        if checked is not None:
            checked.add(part)


def _files(folder):
    _check(folder)
    if not folder.is_dir():
        return
    for path in folder.iterdir():
        try:
            info = path.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
            raise ValueError("link")
        if stat.S_ISDIR(info.st_mode):
            yield from _files(path)
        elif stat.S_ISREG(info.st_mode):
            yield path


def _stamp(path):
    info = path.lstat()
    return info.st_size, info.st_mtime_ns, info.st_ino


class StorageSettings:
    _pending_cleanup = None

    def _storage_folders(self):
        return {"data": paths.app_root(), "backup": paths.data_dir() / "backups"}

    def _managed_files(self):
        data = paths.data_dir()
        yield "data", paths.config_path()
        for path in _files(data / "vendor"):
            if path.name in ("oodle-data-shared.dll", "zlib-ng2.dll"):
                yield "cache", path
        # 图鉴可能来自离线导入，清缓存必须保留。
        for path in _files(paths.cache_dir()):
            parts = path.relative_to(paths.cache_dir()).parts
            if len(parts) < 2 or not re.fullmatch(r"\d+|pak-\d+-\d+|unknown|imported", parts[0]):
                continue
            if parts[1:] in (("meta.json",), ("catalog.json",)) or (
                parts[1] in ("icons", "maps", "raw") and
                path.suffix.lower() in (".txt", ".json", ".png", ".jpg", ".webp")
            ):
                yield "data", path
        for path in _files(data / "backups"):
            if path.suffix.lower() != ".zip" or path.parent != data / "backups":
                continue
            try:
                with zipfile.ZipFile(path) as archive:
                    if archive.getinfo("manifest.json").file_size > 65536:
                        continue
                    header = json.loads(archive.read("manifest.json"))
                    if isinstance(header, dict) and header.get("format") == "palworld-toolbox-cache-v1":
                        yield "backup", path
            except (KeyError, ValueError, zipfile.BadZipFile):
                continue

    def _busy(self, mode):
        return self._service.status().get("state") == "extracting"

    def _backups_safe(self):
        return True

    def _inventory(self):
        groups = {"cache": {}, "data": {}, "backup": {}}
        checked = set()
        for group, path in self._managed_files():
            if path.is_file():
                _check(path, checked)
                groups[group][path] = _stamp(path)
        # WebView2 退出时通常会自行清除会话文件，仍需统计和处理遗留缓存。
        web = paths.webview_data_dir()
        for path in _files(web):
            relative = path.relative_to(web)
            if relative.parts[0] not in ("EBWebView", "Default", "Crashpad"):
                continue
            try:
                groups["cache"][path] = _stamp(path)
            except FileNotFoundError:
                continue
        return groups

    def storage_info(self):
        labels = {k[8:]: v for k, v in load_strings().items() if k.startswith("storage.")}
        result = {"labels": labels, "pending": bool(self._pending_cleanup)}
        try:
            groups = self._inventory()
            result["folders"] = {k: str(v) for k, v in self._storage_folders().items()}
            result["sizes"] = {k: sum(stamp[0] for stamp in items.values()) for k, items in groups.items()}
            result["counts"] = {k: len(items) for k, items in groups.items()}
        except (ValueError, OSError, RuntimeError):
            result["error"] = "failed"
        return result

    def storage_open(self, key):
        try:
            folder = self._storage_folders()[key]
            _check(folder)
            folder.mkdir(parents=True, exist_ok=True)
            os.startfile(str(folder))
            return True
        except (KeyError, TypeError, OSError, ValueError):
            return False

    def storage_schedule(self, mode, include_backup=False):
        if not _lock.acquire(blocking=False):
            return "busy"
        try:
            if mode == "cancel":
                self._pending_cleanup = None
                return "cancelled"
            if self._pending_cleanup or mode not in ("cache", "all") or type(include_backup) is not bool:
                return "busy"
            if self._busy(mode):
                return "busy"
            groups = self._inventory()
            selected = ["cache"]
            if mode == "all":
                selected.append("data")
                if include_backup and groups["backup"]:
                    if not self._backups_safe():
                        return "protected"
                    selected.append("backup")
            plan = {k: groups[k] for k in selected}
            if not any(plan.values()):
                return "empty"
            if not _message("ask_" + mode, ask=True, detail="\n\n" + str(paths.app_root())):
                return "cancelled"
            if "backup" in plan:
                folders = self._storage_folders()
                detail = "\n\n" + "\n".join(str(p) for k, p in folders.items() if k != "data")
                if not _message("ask_backup", ask=True, detail=detail):
                    return "cancelled"
            self._pending_cleanup = (mode, plan)
            return "scheduled"
        except (OSError, ValueError, RuntimeError):
            return "failed"
        finally:
            _lock.release()

    def _finish_cleanup(self):
        # WebView 退出后再清理，避免正在使用的配置和缓存被回写。
        with _lock:
            if not self._pending_cleanup:
                return
            mode, plan = self._pending_cleanup
            self._pending_cleanup = None
            try:
                if self._busy(mode) or ("backup" in plan and not self._backups_safe()):
                    _message("protected")
                    return
                current = self._inventory()
                for group, files in plan.items():
                    if group != "cache" and current[group] != files:
                        _message("changed")
                        return
                parents = set()
                for group, files in plan.items():
                    for path, stamp in files.items():
                        if group == "cache" and path not in current[group]:
                            continue
                        _check(path)
                        if _stamp(path) != stamp:
                            if group == "cache":
                                continue
                            raise ValueError("changed")
                        path.unlink()
                        parents.add(path.parent)
                # 仅尝试移除已清空的工具子目录，保留用户选定的目录本身。
                roots = set(self._storage_folders().values())
                for folder in sorted(parents, key=lambda p: len(p.parts), reverse=True):
                    if folder not in roots:
                        try:
                            folder.rmdir()
                        except OSError:
                            pass
            except (OSError, ValueError, RuntimeError):
                _message("failed")
