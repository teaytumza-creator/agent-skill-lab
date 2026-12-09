#!/usr/bin/env python3
"""Validate the whole repository.

Usage:
    python scripts/validate_repo.py [--repo-root .]

Exit codes:
    0  every check passed
    1  at least one check failed
    2  usage error

The repository validator reuses the skill validator so both levels apply
exactly the same rules to a skill package. It never judges whether an answer
is correct; it checks that the repository is internally consistent and that a
reviewer can run the checks again.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

try:
    import yaml
except ImportError:  # pragma: no cover
    print("error: PyYAML is required", file=sys.stderr)
    raise SystemExit(2)

sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    from validate_skill import validate_skill_dir
except ImportError:  # pragma: no cover
    print("error: scripts/validate_skill.py is missing", file=sys.stderr)
    raise SystemExit(2)

FORBIDDEN_SKILL_FILES = (
    "README.md",
    "CHANGELOG.md",
    "INSTALLATION.md",
    "install.sh",
    ".env",
    ".env.example",
    ".gitignore",
    "requirements.txt",
)


def _load_yaml(path: Path) -> tuple[Any | None, str | None]:
    try:
        with path.open("r", encoding="utf-8") as handle:
            return yaml.safe_load(handle), None
    except FileNotFoundError:
        return None, f"missing file: {path}"
    except yaml.YAMLError as exc:
        return None, f"invalid YAML in {path}: {exc}"


def check_skills(repo: Path) -> list[str]:
    errors: list[str] = []
    skills_dir = repo / "skills"
    if not skills_dir.is_dir():
        return ["skills/ directory is missing"]

    skill_dirs = sorted(p for p in skills_dir.iterdir() if p.is_dir())
    if not skill_dirs:
        return ["no skill package found under skills/"]

    for skill_dir in skill_dirs:
        if not (skill_dir / "SKILL.md").is_file():
            errors.append(f"{skill_dir.name}: SKILL.md is missing")
            continue
        for problem in validate_skill_dir(skill_dir):
            errors.append(f"{skill_dir.name}: {problem}")

        for forbidden in FORBIDDEN_SKILL_FILES:
            for hit in skill_dir.rglob(forbidden):
                errors.append(
                    f"{skill_dir.name}: forbidden file inside the skill package: "
                    f"{hit.relative_to(skill_dir)}"
                )
    return errors


def check_registry(repo: Path) -> list[str]:
    errors: list[str] = []
    registry_path = repo / "registry" / "skills.yaml"
    payload, problem = _load_yaml(registry_path)
    if problem:
        return [problem]
    if not isinstance(payload, dict):
        return [f"{registry_path} must contain a mapping"]

    entries = payload.get("skills")
    if not isinstance(entries, list) or not entries:
        return ["registry/skills.yaml has no 'skills' entries"]

    seen: set[str] = set()
    for entry in entries:
        if not isinstance(entry, dict):
            errors.append("registry entry is not a mapping")
            continue
        skill_id = str(entry.get("skill_id", "<missing>"))
        path_value = entry.get("path")
        if skill_id in seen:
            errors.append(f"duplicate registry entry: {skill_id}")
        seen.add(skill_id)
        if not path_value:
            errors.append(f"{skill_id}: registry entry has no path")
            continue
        if not (repo / str(path_value)).is_dir():
            errors.append(f"{skill_id}: registry path does not exist: {path_value}")

    for skill_dir in sorted(p for p in (repo / "skills").iterdir() if p.is_dir()):
        if skill_id_of(skill_dir) not in seen:
            errors.append(f"{skill_dir.name}: no registry entry")
    return errors


def skill_id_of(skill_dir: Path) -> str:
    manifest = skill_dir / "skill.yaml"
    if manifest.is_file():
        payload, _ = _load_yaml(manifest)
        if isinstance(payload, dict) and payload.get("skill_id"):
            return str(payload["skill_id"])
    return skill_dir.name


def check_fixtures(repo: Path) -> list[str]:
    errors: list[str] = []
    path = repo / "tests" / "fixtures" / "cases.jsonl"
    if not path.is_file():
        return [f"missing file: {path}"]
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            case = json.loads(line)
        except json.JSONDecodeError as exc:
            errors.append(f"cases.jsonl line {number}: invalid JSON ({exc})")
            continue
        for key in ("id", "prompt", "expects"):
            if key not in case:
                errors.append(f"cases.jsonl line {number}: missing key '{key}'")
        if not isinstance(case.get("expects"), list):
            errors.append(f"cases.jsonl line {number}: 'expects' must be a list")
    return errors


def check_repo_files(repo: Path) -> list[str]:
    errors: list[str] = []
    required = [
        "README.md",
        "LICENSE",
        "CHANGELOG.md",
        "CONTRIBUTING.md",
        "CODE_OF_CONDUCT.md",
        "SECURITY.md",
        "requirements-dev.txt",
        "docs/scope.md",
        "api/openapi.yaml",
        ".github/workflows/validate.yml",
    ]
    for relative in required:
        if not (repo / relative).is_file():
            errors.append(f"missing file: {relative}")

    adr_dir = repo / "docs" / "adr"
    if not adr_dir.is_dir() or not any(adr_dir.glob("*.md")):
        errors.append("docs/adr contains no ADR")

    payload, problem = _load_yaml(repo / "api" / "openapi.yaml")
    if problem:
        errors.append(problem)
    elif not isinstance(payload, dict):
        errors.append("api/openapi.yaml must contain a mapping")
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate the repository.")
    parser.add_argument("--repo-root", default=".", help="repository root (default: current dir)")
    args = parser.parse_args(argv)

    repo = Path(args.repo_root).resolve()
    if not repo.is_dir():
        print(f"error: not a directory: {repo}", file=sys.stderr)
        return 2

    checks = {
        "skill packages": check_skills(repo),
        "registry": check_registry(repo),
        "eval fixtures": check_fixtures(repo),
        "repository files": check_repo_files(repo),
    }

    failed = 0
    print(f"validating {repo}")
    for name, errors in checks.items():
        if errors:
            failed += 1
            print(f"  FAIL {name}")
            for error in errors:
                print(f"       - {error}")
        else:
            print(f"  ok   {name}")

    print()
    if failed:
        print(f"{failed} check group(s) failed")
        return 1
    print("all checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
