#!/usr/bin/env python3
"""Deep-merge two JSON documents. Values from the second document win."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


class InputError(Exception):
    pass


def load_json(path: str) -> object:
    try:
        text = Path(path).read_text(encoding="utf-8")
    except OSError as exc:
        raise InputError(str(exc)) from exc
    except UnicodeDecodeError as exc:
        raise InputError(f"{path}: not valid UTF-8") from exc
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        raise InputError(f"{path}: {exc.msg} at line {exc.lineno} column {exc.colno}") from exc


def merge(base: object, overlay: object, arrays: str) -> object:
    if isinstance(base, dict) and isinstance(overlay, dict):
        result = dict(base)
        for key, value in overlay.items():
            if key in result:
                result[key] = merge(result[key], value, arrays)
            else:
                result[key] = value
        return result
    if arrays == "concat" and isinstance(base, list) and isinstance(overlay, list):
        return list(base) + list(overlay)
    return overlay


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="json-merge",
        description="Deep-merge two JSON documents. Values from the second document win.",
    )
    parser.add_argument("base", help="JSON file used as the starting document")
    parser.add_argument("overlay", help="JSON file merged on top of the base")
    parser.add_argument(
        "--arrays",
        choices=("replace", "concat"),
        default="replace",
        help="replace arrays from the overlay (default), or concatenate them",
    )
    parser.add_argument("--indent", type=int, default=2, help="output indent (default: 2)")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.indent < 0:
        print("error: --indent must be 0 or more", file=sys.stderr)
        return 2
    try:
        base = load_json(args.base)
        overlay = load_json(args.overlay)
    except InputError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    merged = merge(base, overlay, args.arrays)
    indent = None if args.indent == 0 else args.indent
    print(json.dumps(merged, indent=indent, ensure_ascii=False, sort_keys=True))
    summary = {
        "arrays": args.arrays,
        "base_type": type(base).__name__,
        "overlay_type": type(overlay).__name__,
        "result_type": type(merged).__name__,
        "status": "ok",
    }
    print(json.dumps(summary, sort_keys=True), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
