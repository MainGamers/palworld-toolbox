"""所有清理测试只写临时目录，系统确认由测试替身接管。"""
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from palworld_toolbox import paths, storage


class StorageTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.api = storage.StorageSettings()
        root = patch.object(paths, "app_root", return_value=self.root)
        root.start()
        self.addCleanup(root.stop)
        ask = patch.object(storage, "_message", return_value=True)
        self.ask = ask.start()
        self.addCleanup(ask.stop)
        self.extra = self.file("player/keep.txt")
        self.cache = self.file("webview/EBWebView/Default/Cache/entry")
        import zipfile
        self.api._service = SimpleNamespace(status=lambda: {"state": "ready"})
        self.data = self.file("data/cache/imported/catalog.json")
        self.backup = self.file("data/backups/catalog.zip")
        with zipfile.ZipFile(self.backup, "w") as archive:
            archive.writestr("manifest.json", json.dumps({"format": "palworld-toolbox-cache-v1"}))
        self.extra = self.file("data/backups/my.zip")

    def file(self, name, content=b"1234"):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
        return path

    def test_separate_cache(self):
        info = self.api.storage_info()
        self.assertIn("ask_backup", info["labels"])
        self.assertGreater(info["sizes"]["backup"], 0)
        self.assertEqual(info["sizes"]["cache"], 4)
        self.assertEqual(self.api.storage_schedule("cache", True), "scheduled")
        self.assertTrue(self.cache.exists())
        self.api._finish_cleanup()
        self.assertFalse(self.cache.exists())
        self.assertTrue(self.data.exists() and self.backup.exists() and self.extra.exists())

    def test_cancel_and_keep_backup(self):
        self.assertEqual(self.api.storage_schedule("all"), "scheduled")
        self.assertEqual(self.api.storage_schedule("cancel"), "cancelled")
        self.api._finish_cleanup()
        self.assertTrue(self.data.exists())
        self.assertEqual(self.api.storage_schedule("all"), "scheduled")
        self.api._finish_cleanup()
        self.assertFalse(self.data.exists())
        self.assertTrue(self.backup.exists() and self.extra.exists())

    def test_confirm_twice(self):
        self.ask.side_effect = [True, False, True, True]
        self.assertEqual(self.api.storage_schedule("all", True), "cancelled")
        self.api._finish_cleanup()
        self.assertTrue(self.backup.exists())
        self.assertEqual(self.api.storage_schedule("all", True), "scheduled")
        self.api._finish_cleanup()
        self.assertFalse(self.backup.exists())
        self.assertTrue(self.extra.exists())

    def test_recheck_on_exit(self):
        self.assertFalse(self.api.storage_open(".."))
        self.assertEqual(self.api.storage_schedule("all", True), "scheduled")
        self.data.write_bytes(b"changed")
        self.api._finish_cleanup()
        self.assertTrue(self.backup.exists() and self.data.exists())
        self.ask.assert_called_with("changed")

    def test_unsafe_link(self):
        with patch.object(storage.stat, "S_ISLNK", return_value=True):
            self.assertEqual(self.api.storage_schedule("cache"), "failed")
        self.assertTrue(self.cache.exists())

    def test_block_extraction(self):
        self.api._service.status = lambda: {"state": "extracting"}
        self.assertEqual(self.api.storage_schedule("all", True), "busy")
