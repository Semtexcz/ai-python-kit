"""Public entry point for the read-only Python Kit policy adapter."""

from __future__ import annotations

import sys
from collections.abc import Sequence


def main(argv: Sequence[str] | None = None) -> int:
    """Run the adapter without creating bytecode in the managed kit."""
    original_setting = sys.dont_write_bytecode
    try:
        sys.dont_write_bytecode = True
        from ai_python_adapter.cli import main as run
    finally:
        sys.dont_write_bytecode = original_setting
    return run(argv)


if __name__ == "__main__":
    raise SystemExit(main())
