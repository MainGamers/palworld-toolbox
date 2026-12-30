"""Watch Palworld pak and Steam BuildID for catalog refresh."""

from __future__ import annotations

import threading
import time
from typing import Callable, Optional

from .cache import cache_is_fresh
from .detect import DetectedInstall, detect_palworld

WatchCallback = Callable[[DetectedInstall], None]


class InstallWatcher:
    def __init__(self, on_change: WatchCallback, interval: float = 8.0) -> None:
        self._on_change = on_change
        self._interval = interval
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._last_sig = ""

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()

    def snapshot_signature(self, install: Optional[DetectedInstall] = None) -> str:
        current = install or detect_palworld()
        pak = current.pak_path
        if not current.installed or not pak or not pak.is_file():
            return f"missing|{current.reason}|{current.build_id}"
        stat = pak.stat()
        mtime_ns = int(getattr(stat, "st_mtime_ns", int(stat.st_mtime * 1_000_000_000)))
        return f"{current.build_id}|{stat.st_size}|{mtime_ns}|{pak}"

    def _loop(self) -> None:
        self._last_sig = self.snapshot_signature()
        while not self._stop.wait(self._interval):
            install = detect_palworld()
            sig = self.snapshot_signature(install)
            stale = install.installed and install.pak_path is not None and not cache_is_fresh(install)
            if sig != self._last_sig or stale:
                self._last_sig = sig
                try:
                    self._on_change(install)
                except Exception:
                    pass
