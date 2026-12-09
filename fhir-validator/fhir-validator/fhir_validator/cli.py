"""Command line interface.

Usage:
    python -m fhir_validator.cli PATH [--json out.json] [--html out.html] [--watch]
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

from .report import to_console, to_json, to_html
from .validator import FHIRValidator


def run_once(path: Path, args) -> int:
    v = FHIRValidator()
    results = v.validate_directory(path) if path.is_dir() else v.validate_file(path)
    print(to_console(results))
    if args.json:
        Path(args.json).write_text(to_json(results), encoding="utf-8")
        print(f"JSON report written to {args.json}")
    if args.html:
        Path(args.html).write_text(to_html(results), encoding="utf-8")
        print(f"HTML report written to {args.html}")
    return 0 if all(r.valid for r in results) else 1


def _snapshot(path: Path):
    files = path.rglob("*.json") if path.is_dir() else [path]
    return {str(f): f.stat().st_mtime for f in files if f.exists()}


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Automated FHIR data validation")
    p.add_argument("path", help="FHIR JSON file or directory")
    p.add_argument("--json", help="write JSON report to this file")
    p.add_argument("--html", help="write HTML report to this file")
    p.add_argument("--watch", action="store_true", help="re-validate automatically when files change")
    p.add_argument("--interval", type=float, default=2.0, help="watch polling interval (seconds)")
    args = p.parse_args(argv)

    path = Path(args.path)
    if not path.exists():
        print(f"Path not found: {path}", file=sys.stderr)
        return 2

    code = run_once(path, args)
    if not args.watch:
        return code

    print(f"\nWatching {path} (Ctrl+C to stop)...")
    last = _snapshot(path)
    try:
        while True:
            time.sleep(args.interval)
            cur = _snapshot(path)
            if cur != last:
                last = cur
                print("\nChange detected, re-validating...\n")
                run_once(path, args)
    except KeyboardInterrupt:
        print("\nStopped.")
    return code


if __name__ == "__main__":
    sys.exit(main())
