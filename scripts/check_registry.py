#!/usr/bin/env python3
"""Guard the skill registry against unnoticed edits.

Usage:
    python scripts/check_registry.py [--update] [--registry registry/skills.yaml]

The checksum is computed over every tracked file of a skill package: for each
file (sorted by relative path) the relative path bytes, a NUL byte and the
file bytes are fed into the hash. The result is recorded as
`checksum_sha256` in registry/skills.yaml.

Without `--update` a mismatch is an error and the exit code is 1. With
`--update` the checksums are rewritten and the run reports what changed.

The checksum proves the files did not change after registration. It says
nothing about whether their content is correct.
"""

from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path
from typing import Any

try:
    import yaml
except ImportError:  # pragma: no cover
    print("error: PyYAML is required", file=sys.stderr)
    raise SystemExit(2)

IGNORED_NAMES = {"__pycache__"}
IGNORED_SUFFIXES = {".pyc", ".pyo"}


def tracked_files(skill_dir: Path) -> list[Path]:
    files: list[Path] = []
    for path in skill_dir.rglob("*"):
        if not path.is_file():
            continue
        if path.name in IGNORED_NAMES or path.suffix in IGNORED_SUFFIXES:
            continue
        if any(part.startswith(".") for part in path.relative_to(skill_dir).parts):
            continue
        files.append(path)
    return sorted(files, key=lambda p: str(p.relative_to(skill_dir)))


def compute_checksum(skill_dir: Path) -> str:
    digest = hashlib.sha256()
    for path in tracked_files(skill_dir):
        relative = str(path.relative_to(skill_dir)).encode("utf-8")
        digest.update(relative)
        digest.update(b"\x00")
        digest.update(path.read_bytes())
    return digest.hexdigest()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Verify registry checksums.")
    parser.add_argument("--update", action="store_true", help="rewrite the recorded checksums")
    parser.add_argument("--registry", default="registry/skills.yaml")
    args = parser.parse_args(argv)

    repo = Path.cwd()
    registry_path = Path(args.registry)
    if not registry_path.is_absolute():
        registry_path = repo / registry_path

    if not registry_path.is_file():
        print(f"error: registry not found: {registry_path}", file=sys.stderr)
        return 2

    payload: Any = yaml.safe_load(registry_path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict) or not isinstance(payload.get("skills"), list):
        print("error: registry must be a mapping with a 'skills' list", file=sys.stderr)
        return 2

    mismatches: list[str] = []
    changed: list[str] = []

    for entry in payload["skills"]:
        skill_id = str(entry.get("skill_id", "<missing>"))
        skill_dir = repo / str(entry.get("path", ""))
        if not skill_dir.is_dir():
            mismatches.append(f"{skill_id}: skill directory is missing: {entry.get('path')}")
            continue
        actual = compute_checksum(skill_dir)
        recorded = str(entry.get("checksum_sha256", ""))
        if recorded == actual:
            continue
        if args.update:
            entry["checksum_sha256"] = actual
            changed.append(f"{skill_id}: {recorded[:12] or '<none>'} -> {actual[:12]}")
        else:
            mismatches.append(
                f"{skill_id}: checksum mismatch (recorded {recorded[:12] or '<none>'}, "
                f"actual {actual[:12]})"
            )

    if args.update:
        payload["updated_at"] = payload.get("updated_at")
        registry_path.write_text(
            yaml.safe_dump(payload, allow_unicode=True, sort_keys=False), encoding="utf-8"
        )
        if changed:
            print("updated checksums:")
            for line in changed:
                print(f"  - {line}")
        else:
            print("checksums already up to date")
        return 0

    if mismatches:
        print("registry checksum check failed:")
        for line in mismatches:
            print(f"  - {line}")
        print()
        print("If the change was intentional, run:")
        print("  python scripts/check_registry.py --update")
        return 1

    print("registry checksums match")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
