# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec: standalone windowed desktop build of Palworld Toolbox."""

from pathlib import Path
import sys
import hashlib
import json
import os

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

vendor = ROOT / "palworld_toolbox" / "vendor"
dlls = json.loads((vendor / "cue4parse.sha256.json").read_text(encoding="utf-8"))
libs = Path(os.environ.get("CUE4PARSE_LIB_DIR") or vendor / "cue4parse").resolve()
if not (libs / "CUE4Parse.dll").is_file() and not os.environ.get("CUE4PARSE_LIB_DIR"):
    libs = Path(os.environ["LOCALAPPDATA"]) / "cue4parse" / "libs"
for filename, digest in dlls.items():
    path = libs / filename
    if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise SystemExit(f"提取依赖缺失或版本不符：{path}，请检查 CUE4PARSE_LIB_DIR")

datas = [
    ("palworld_toolbox/ui/web", "palworld_toolbox/ui/web"),
    ("palworld_toolbox/locales", "palworld_toolbox/locales"),
    *((str(vendor / name), "palworld_toolbox/vendor") for name in
      ("Mappings.usmap", "extractor.runtimeconfig.json", "CUE4Parse-LICENSE.txt", "cue4parse.sha256.json")),
    *((str(libs / name), "palworld_toolbox/vendor/cue4parse") for name in dlls),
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
# 即使后续新增资源目录，也禁止把游戏文件、存档、备份和本机缓存打入单文件。
for member, source, _ in [*a.datas, *a.binaries]:
    for entry in (Path(member), Path(source)):
        parts = {part.lower() for part in entry.parts}
        name = entry.name.lower()
        if (parts & {"backup", "save_backups", "cache"}
                or name.startswith(("regulation.bin", "data0.bdt"))
                or any(ext in Path(name).suffixes for ext in (".sl2", ".co2", ".pak", ".utoc", ".ucas"))):
            raise SystemExit(f"禁止分发的文件：{member}")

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
