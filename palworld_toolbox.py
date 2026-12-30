#!/usr/bin/env python3
"""Entry point for Palworld Toolbox."""

from __future__ import annotations

import argparse
import sys

from palworld_toolbox import __version__
from palworld_toolbox.detect import detect_palworld
from palworld_toolbox.i18n import ensure_initialized
from palworld_toolbox.paths import migrate_legacy_exe_data
from palworld_toolbox.service import ToolboxService


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Palworld Toolbox")
    parser.add_argument("--version", action="store_true")
    parser.add_argument("--scan", action="store_true", help="Detect local Palworld install")
    parser.add_argument("--extract", action="store_true", help="Extract catalog from local game files")
    parser.add_argument("--lang", type=str, default=None)
    parser.add_argument("--debug", action="store_true")
    args = parser.parse_args(argv)

    if args.version:
        print(f"PalworldToolbox {__version__}")
        return 0

    migrate_legacy_exe_data()
    ensure_initialized(args.lang)

    if args.scan:
        install = detect_palworld()
        print(f"installed={install.installed}")
        print(f"install_dir={install.install_dir or '-'}")
        print(f"pak={install.pak_path or '-'}")
        print(f"build_id={install.build_id or '-'}")
        print(f"source={install.source}")
        print(f"reason={install.reason or '-'}")
        return 0 if install.installed else 1

    if args.extract:
        service = ToolboxService()
        service.ensure_catalog(force=True)
        import time

        while True:
            status = service.status()
            print(f"{status['state']} {status['percent']}% {status['message']} {status.get('error') or ''}".strip(), flush=True)
            if status["state"] != "extracting":
                break
            time.sleep(1)
        status = service.status()
        print(status)
        return 0 if status.get("hasCatalog") else 1

    from palworld_toolbox.ui import launch_app

    launch_app(debug=args.debug)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
