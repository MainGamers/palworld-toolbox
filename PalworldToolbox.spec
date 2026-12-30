# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec: standalone windowed desktop build of Palworld Toolbox."""

from pathlib import Path
import sys

from PyInstaller.utils.hooks import collect_all

ROOT = Path(SPECPATH).resolve()
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from palworld_toolbox import packaged_exe_stem

WORKSPACE_ICON = next(
    (p for p in (ROOT / "logo" / "app.ico", ROOT.parents[1] / "logo" / "app.ico") if p.is_file()),
    ROOT / "logo" / "app.ico",
)
if not WORKSPACE_ICON.is_file():
    raise SystemExit(f"未找到应用图标：{WORKSPACE_ICON}")

datas = [
    ("palworld_toolbox/ui/web", "palworld_toolbox/ui/web"),
    ("palworld_toolbox/locales", "palworld_toolbox/locales"),
    ("palworld_toolbox/vendor", "palworld_toolbox/vendor"),
    (str(WORKSPACE_ICON), "."),
]
binaries = []
hiddenimports = [
    "winreg",
    "clr",
    "clr_loader",
    "pythonnet",
    "webview",
    "webview.platforms.edgechromium",
    "webview.platforms.winforms",
    "PIL",
    "PIL.Image",
]

for pkg in ("webview", "clr_loader", "pythonnet"):
    pkg_datas, pkg_binaries, pkg_hidden = collect_all(pkg)
    datas += pkg_datas
    binaries += pkg_binaries
    hiddenimports += pkg_hidden

a = Analysis(
    ["palworld_toolbox.py"],
    pathex=["."],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name=packaged_exe_stem(),
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=str(WORKSPACE_ICON),
)
