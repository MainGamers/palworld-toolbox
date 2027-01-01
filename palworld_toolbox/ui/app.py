"""WebView2 desktop shell for Palworld Toolbox."""

from __future__ import annotations

import ctypes
from ctypes import wintypes
from pathlib import Path
import sys
import threading
import time
from typing import Optional

from .. import __version__
from ..i18n import ensure_initialized, t
from ..paths import app_icon_path, web_ui_dir, webview_data_dir
from .bridge import PalworldBridge

IS_WINDOWS = sys.platform == "win32"
WM_SETICON = 0x0080
ICON_SMALL = 0
ICON_BIG = 1
IMAGE_ICON = 1
LR_LOADFROMFILE = 0x0010


def _enable_dpi_awareness() -> None:
    if not IS_WINDOWS:
        return
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def _set_win32_icon(hwnd: int, ico_path: Optional[Path]) -> None:
    if not IS_WINDOWS or not hwnd or not ico_path or not ico_path.is_file():
        return
    try:
        user32 = ctypes.windll.user32
        user32.LoadImageW.argtypes = [
            wintypes.HINSTANCE,
            wintypes.LPCWSTR,
            wintypes.UINT,
            ctypes.c_int,
            ctypes.c_int,
            wintypes.UINT,
        ]
        user32.LoadImageW.restype = wintypes.HANDLE
        h_big = user32.LoadImageW(None, str(ico_path), IMAGE_ICON, 48, 48, LR_LOADFROMFILE)
        h_small = user32.LoadImageW(None, str(ico_path), IMAGE_ICON, 16, 16, LR_LOADFROMFILE)
        if h_big:
            user32.SendMessageW(wintypes.HWND(hwnd), WM_SETICON, ICON_BIG, h_big)
        if h_small:
            user32.SendMessageW(wintypes.HWND(hwnd), WM_SETICON, ICON_SMALL, h_small)
    except Exception:
        pass


def _get_webview_hwnd(window: object, fallback_title: str) -> int:
    if not IS_WINDOWS:
        return 0
    try:
        native = getattr(window, "native", None)
        if native is not None and hasattr(native, "Handle"):
            handle = native.Handle
            return int(handle.ToInt64()) if hasattr(handle, "ToInt64") else int(handle)
    except Exception:
        pass
    try:
        return int(ctypes.windll.user32.FindWindowW(None, fallback_title) or 0)
    except Exception:
        return 0


def launch_app(*, debug: bool = False) -> None:
    _enable_dpi_awareness()
    ensure_initialized()

    import webview

    index_html = web_ui_dir() / "index.html"
    if not index_html.is_file():
        raise FileNotFoundError(f"Missing web UI entry: {index_html}")

    bridge = PalworldBridge()
    title = f"{t('app.title')} v{__version__}"
    window = webview.create_window(
        title=title,
        url=index_html.as_uri(),
        js_api=bridge,
        width=1440,
        height=920,
        min_size=(1120, 740),
        background_color="#0b0f19",
    )
    bridge.attach_window(window)
    ico_path = app_icon_path()

    def _on_shown() -> None:
        def _apply_icon() -> None:
            for _ in range(15):
                hwnd = _get_webview_hwnd(window, title)
                if hwnd:
                    _set_win32_icon(hwnd, ico_path)
                    break
                time.sleep(0.1)

        threading.Thread(target=_apply_icon, daemon=True).start()
        bridge.start_background()

    window.events.shown += _on_shown
    wv_dir = webview_data_dir()
    wv_dir.mkdir(parents=True, exist_ok=True)
    webview.start(
        gui="edgechromium" if IS_WINDOWS else None,
        private_mode=True,
        storage_path=str(wv_dir),
        debug=debug,
    )
    bridge.stop_background()
    bridge._finish_cleanup()
