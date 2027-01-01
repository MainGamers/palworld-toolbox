"""隔离 WebView 的 .NET Framework 和提取器的 CoreCLR。"""

from multiprocessing import get_context
from multiprocessing.connection import Connection
from pathlib import Path
from typing import Callable

from ..catalog import build_catalog
from .icons import extract_ui_icons
from .pipeline import extract_game_data
from .runtime import ExtractError, mount_pak
from .textures import ensure_display_maps


def _extract(channel: Connection, pak: Path | None, dest: Path) -> None:
    def progress(message: str, percent: int) -> None:
        channel.send((message, min(percent, 99)))

    with channel:
        try:
            if pak is None:
                # 自检只挂载空目录，验证映射、压缩库和贴图组件。
                mount_pak(dest)
                from CUE4Parse_Conversion.Textures import TextureDecoder  # noqa: F401
            else:
                extract_game_data(pak, dest, progress=progress)
                catalog = build_catalog(dest)
                if not catalog.get("pals") or not catalog.get("technologies"):
                    raise ExtractError("extract_failed")
                extract_ui_icons(
                    mount_pak(pak.parent), dest, pals=catalog["pals"],
                    technologies=catalog["technologies"], items=catalog.get("items"), progress=progress,
                )
                ensure_display_maps(dest)
        except ExtractError as exc:
            channel.send((str(exc), -1))
        except Exception:
            channel.send(("extract_failed", -1))
        else:
            channel.send(("done", 100))


def run_extractor(pak: Path | None, dest: Path, progress: Callable[[str, int], None]) -> None:
    ctx = get_context("spawn")
    reader, writer = ctx.Pipe(duplex=False)
    process = ctx.Process(target=_extract, args=(writer, pak, dest), daemon=True)
    with reader, writer:
        process.start()
        writer.close()
        try:
            while True:
                message, percent = reader.recv()
                if percent < 0:
                    raise ExtractError(message)
                if percent == 100:
                    break
                progress(message, percent)
        except EOFError as exc:
            raise ExtractError("extract_failed") from exc
        finally:
            process.join()
        if process.exitcode != 0:
            raise ExtractError("extract_failed")
