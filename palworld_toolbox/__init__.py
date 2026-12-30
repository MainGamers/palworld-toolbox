"""Palworld Toolbox — local Palworld catalog, breeding, technology, and map."""

from __future__ import annotations

__version__ = "0.0.1"
APP_NAME = "PalworldToolbox"


def packaged_exe_stem() -> str:
    return f"{APP_NAME}-{__version__}"


def packaged_exe_filename() -> str:
    return f"{packaged_exe_stem()}.exe"
