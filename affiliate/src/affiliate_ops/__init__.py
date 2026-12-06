"""sns-affiliate-ops コアエンジンパッケージ（Python 3.11 標準ライブラリ完結）."""

from __future__ import annotations

import sys

__version__ = "0.1.0"


def configure_stdio() -> None:
    """Windows PowerShell 5.1 等の CP932 環境で UTF-8 出力を安全に有効化する."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            try:
                reconfigure(encoding="utf-8", errors="replace")
            except (OSError, ValueError):
                pass
