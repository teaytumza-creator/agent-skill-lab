#!/usr/bin/env python3
"""Validate a single skill package.

Usage:
    python scripts/validate_skill.py <skill_dir>

Exit codes:
    0  the skill package is valid
    1  the skill package has validation errors
    2  usage error (bad arguments, path missing or not a directory)

The module exposes :func:`validate_skill_dir` so that the repository level
validator (scripts/validate_repo.py) applies exactly the same rules.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Any

try:
    import yaml
except ImportError:  # pragma: no cover - PyYAML is a hard requirement
    print("error: PyYAML is required to validate skill packages", file=sys.stderr)
    raise SystemExit(2)

MAX_BODY_LINES = 500
WARN_BODY_LINES = 300
MIN_DESCRIPTION_CHARS = 80

REQUIRED_SECTIONS = ("Purpose", "When to use", "Procedure", "References")

REQUIRED_SKILL_YAML_KEYS = (
    "schema_version",
    "skill_id",
    "version",
    "status",
    "entrypoint",
    "license",
    "modes",
    "defaults",
    "review",
)
REQUIRED_NODES_YAML_KEYS = (
    "schema_version",
    "skill_id",
    "entry_node",
    "terminal_nodes",
    "limits",
    "nodes",
)
REQUIRED_TESTS_YAML_KEYS = (
    "schema_version",
    "skill_id",
    "scenarios",
    "ablation",
)

FORBIDDEN_NAMES = (
    "README.md",
    "CHANGELOG.md",
    "INSTALLATION.md",
    "install.sh",
    ".env",
    ".env.example",
    ".gitignore",
    "requirements.txt",
)

KEBAB_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")

# Positive trigger wording such as "use when ...".
TRIGGER_RE = re.compile(r"\b(use|apply|invoke)\b", re.IGNORECASE)
# Near-miss wording such as "Do NOT use ...".
NEAR_MISS_RE = re.compile(
    r"(do\s*n[o']?t\s+use)"
    r"|(don'?t\s+use)"
    r"|(not\s+use\s+for)"
    r"|(not\s+for\b)"
    r"|(avoid\s+using)"
    r"|(do\s+not\s+apply)"
    r"|(not\s+applicable)"
    r"|(instead\s+of\s+using)",
    re.IGNORECASE,
)

HEADING_RE = re.compile(r"^\s{0,3}(#{1,6})\s+(.+?)\s*$")
MD_LINK_RE = re.compile(r"\]\(\s*<?([^)\s>]+)>?[^)]*\)")
CODE_SPAN_RE = re.compile(r"\x60([^\x60\n]+)\x60")
BARE_REF_RE = re.compile(r"(?<![\w/.-])((?:\.{0,2}/)?references/[A-Za-z0-9._/-]+\.md)")


class Report:
    """Collects ok / warning / error lines for one skill package."""

    def __init__(self) -> None:
        self.oks: list[str] = []
        self.warnings: list[str] = []
        self.errors: list[str] = []

    def ok(self, message: str) -> None:
        self.oks.append(message)

    def warn(self, message: str) -> None:
        self.warnings.append(message)

    def error(self, message: str) -> None:
        self.errors.append(message)


# --------------------------------------------------------------------------- #
# helpers
# --------------------------------------------------------------------------- #
def _type_name(value: Any) -> str:
    return type(value).__name__


def _is_str_list(value: Any) -> bool:
    return isinstance(value, list) and all(isinstance(item, str) for item in value)


def _read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def split_frontmatter(text: str) -> tuple[str | None, str]:
    """Split a markdown document into (frontmatter, body).

    Returns (None, text) when no delimited frontmatter block is present.
    """
    text = text.lstrip("\ufeff")
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None, text
    for index in range(1, len(lines)):
        if lines[index].strip() in ("---", "..."):
            return "\n".join(lines[1:index]), "\n".join(lines[index + 1:])
    return None, text


def _heading_names(body: str) -> list[str]:
    names: list[str] = []
    for line in body.splitlines():
        match = HEADING_RE.match(line)
        if not match:
            continue
        title = match.group(2).strip().strip("*_").strip()
        title = re.sub(r"[.:\s]+$", "", title)
        names.append(title.lower())
    return names


PATH_LIKE_RE = re.compile(r"(/|\.[A-Za-z0-9]{1,6}$)")


def _referenced_paths(body: str) -> set[str]:
    """Collect markdown/code/bare file references mentioned in the body.

    Inline code spans only count when they look like a path. A span such as
    `blocked` is a value, not a file, and treating it as a link would turn
    ordinary prose into a broken-link report.
    """
    found: set[str] = set()
    for pattern in (MD_LINK_RE, CODE_SPAN_RE, BARE_REF_RE):
        for match in pattern.finditer(body):
            target = match.group(1).strip()
            if not target or target.startswith("#"):
                continue
            if pattern is CODE_SPAN_RE and not PATH_LIKE_RE.search(target):
                continue
            found.add(target)
    return found


def _normalise_link(target: str) -> str:
    target = target.split("#", 1)[0].split("?", 1)[0]
    return target.strip().strip("<>").strip()


def find_forbidden_files(skill_dir: Path) -> list[str]:
    """Return the relative paths of forbidden files inside a skill package."""
    hits: list[str] = []
    if not skill_dir.is_dir():
        return hits
    for path in sorted(skill_dir.rglob("*")):
        if path.name in FORBIDDEN_NAMES:
            hits.append(path.relative_to(skill_dir).as_posix())
    return hits


def _check_mapping(
    report: Report, data: Any, where: str, required_keys: tuple[str, ...]
) -> bool:
    if not isinstance(data, dict):
        report.error(f"{where}: expected a mapping, found {_type_name(data)}")
        return False
    missing = [key for key in required_keys if key not in data]
    if missing:
        report.error(f"{where}: missing required key(s): {', '.join(missing)}")
        return False
    report.ok(f"{where}: required keys present ({', '.join(required_keys)})")
    return True


# --------------------------------------------------------------------------- #
# individual checks
# --------------------------------------------------------------------------- #
def _check_skill_md(skill_dir: Path, report: Report) -> None:
    skill_md = skill_dir / "SKILL.md"
    if not skill_md.is_file():
        report.error(f"{skill_dir.name}/SKILL.md: file is missing")
        return
    report.ok(f"{skill_dir.name}/SKILL.md: file exists")

    try:
        text = _read_text(skill_md)
    except OSError as exc:
        report.error(f"{skill_dir.name}/SKILL.md: cannot be read ({exc})")
        return

    frontmatter_text, body = split_frontmatter(text)
    if frontmatter_text is None:
        report.error(
            f"{skill_dir.name}/SKILL.md: missing YAML frontmatter delimited by ---"
        )
        return
    report.ok(f"{skill_dir.name}/SKILL.md: YAML frontmatter block found")

    try:
        meta = yaml.safe_load(frontmatter_text)
    except yaml.YAMLError as exc:
        report.error(f"{skill_dir.name}/SKILL.md: frontmatter is not valid YAML ({exc})")
        return
    if not isinstance(meta, dict):
        report.error(
            f"{skill_dir.name}/SKILL.md: frontmatter must be a mapping, "
            f"found {_type_name(meta)}"
        )
        return
    report.ok(f"{skill_dir.name}/SKILL.md: frontmatter parsed as YAML mapping")

    # name -----------------------------------------------------------------
    name = meta.get("name")
    if not isinstance(name, str) or not name.strip():
        report.error(f"{skill_dir.name}/SKILL.md: frontmatter key 'name' is required")
    else:
        if not KEBAB_RE.match(name):
            report.error(
                f"{skill_dir.name}/SKILL.md: name '{name}' is not kebab-case"
            )
        elif name != skill_dir.name:
            report.error(
                f"{skill_dir.name}/SKILL.md: name '{name}' does not match the "
                f"directory name '{skill_dir.name}'"
            )
        else:
            report.ok(f"{skill_dir.name}/SKILL.md: name '{name}' matches the directory")

    # description ----------------------------------------------------------
    description = meta.get("description")
    if not isinstance(description, str) or not description.strip():
        report.error(f"{skill_dir.name}/SKILL.md: frontmatter key 'description' is required")
    else:
        if len(description.strip()) < MIN_DESCRIPTION_CHARS:
            report.error(
                f"{skill_dir.name}/SKILL.md: description is "
                f"{len(description.strip())} characters, minimum is "
                f"{MIN_DESCRIPTION_CHARS}"
            )
        else:
            report.ok(
                f"{skill_dir.name}/SKILL.md: description is "
                f"{len(description.strip())} characters"
            )
        if not TRIGGER_RE.search(description):
            report.error(
                f"{skill_dir.name}/SKILL.md: description must contain trigger "
                "wording such as 'use'"
            )
        else:
            report.ok(f"{skill_dir.name}/SKILL.md: description contains trigger wording")
        if not NEAR_MISS_RE.search(description):
            report.error(
                f"{skill_dir.name}/SKILL.md: description must contain a near-miss "
                "phrase such as 'Do NOT use'"
            )
        else:
            report.ok(f"{skill_dir.name}/SKILL.md: description contains a near-miss phrase")

    # license --------------------------------------------------------------
    if not isinstance(meta.get("license"), str) or not meta["license"].strip():
        report.error(f"{skill_dir.name}/SKILL.md: frontmatter key 'license' is required")
    else:
        report.ok(f"{skill_dir.name}/SKILL.md: license '{meta['license']}' declared")

    # metadata -------------------------------------------------------------
    metadata = meta.get("metadata")
    if not isinstance(metadata, dict):
        report.error(
            f"{skill_dir.name}/SKILL.md: frontmatter key 'metadata' must be a mapping"
        )
    else:
        for key in ("version", "status"):
            value = metadata.get(key)
            if not isinstance(value, str) or not value.strip():
                report.error(
                    f"{skill_dir.name}/SKILL.md: metadata.{key} is required"
                )
            else:
                report.ok(f"{skill_dir.name}/SKILL.md: metadata.{key} '{value}' declared")

    # body size ------------------------------------------------------------
    body_lines = [line for line in body.splitlines() if line.strip()]
    if len(body_lines) > MAX_BODY_LINES:
        report.error(
            f"{skill_dir.name}/SKILL.md: body is {len(body_lines)} lines, "
            f"maximum is {MAX_BODY_LINES}"
        )
    else:
        report.ok(
            f"{skill_dir.name}/SKILL.md: body is {len(body_lines)} lines "
            f"(limit {MAX_BODY_LINES})"
        )
        if len(body_lines) > WARN_BODY_LINES:
            report.warn(
                f"{skill_dir.name}/SKILL.md: body is {len(body_lines)} lines, "
                f"consider moving detail into references/ (warn above "
                f"{WARN_BODY_LINES})"
            )

    # sections -------------------------------------------------------------
    headings = _heading_names(body)
    for section in REQUIRED_SECTIONS:
        wanted = section.lower()
        if any(h == wanted or h.startswith(wanted) for h in headings):
            report.ok(f"{skill_dir.name}/SKILL.md: section '{section}' present")
        else:
            report.error(
                f"{skill_dir.name}/SKILL.md: required section '{section}' is missing"
            )

    # reference links ------------------------------------------------------
    broken: list[str] = []
    for target in sorted(_referenced_paths(body)):
        clean = _normalise_link(target)
        if not clean or "://" in clean or clean.startswith("mailto:"):
            continue
        candidate = Path(clean)
        if candidate.is_absolute():
            continue
        resolved = (skill_dir / candidate).resolve()
        try:
            resolved.relative_to(skill_dir.resolve())
        except ValueError:
            # points outside the skill package - not our business
            continue
        if not resolved.exists():
            broken.append(clean)
    if broken:
        for target in broken:
            report.error(
                f"{skill_dir.name}/SKILL.md: link '{target}' does not resolve to a file"
            )
    else:
        report.ok(f"{skill_dir.name}/SKILL.md: every references/ link resolves")


def _check_yaml_file(skill_dir: Path, filename: str, report: Report) -> Any:
    path = skill_dir / filename
    if not path.is_file():
        report.error(f"{skill_dir.name}/{filename}: file is missing")
        return None
    report.ok(f"{skill_dir.name}/{filename}: file exists")
    try:
        data = yaml.safe_load(_read_text(path))
    except yaml.YAMLError as exc:
        report.error(f"{skill_dir.name}/{filename}: not valid YAML ({exc})")
        return None
    if data is None:
        report.error(f"{skill_dir.name}/{filename}: file is empty")
        return None
    report.ok(f"{skill_dir.name}/{filename}: parsed as YAML")
    return data


def _check_skill_yaml(skill_dir: Path, data: Any, report: Report) -> None:
    where = f"{skill_dir.name}/skill.yaml"
    if not _check_mapping(report, data, where, REQUIRED_SKILL_YAML_KEYS):
        return

    if not isinstance(data.get("modes"), list) or not data["modes"]:
        report.error(f"{where}: 'modes' must be a non-empty list")
    else:
        report.ok(f"{where}: modes list has {len(data['modes'])} entry/entries")

    defaults = data.get("defaults")
    if not isinstance(defaults, dict):
        report.error(f"{where}: 'defaults' must be a mapping")
    else:
        missing = [key for key in ("max_reframes", "max_tests") if key not in defaults]
        if missing:
            report.error(f"{where}: defaults is missing {', '.join(missing)}")
        else:
            report.ok(f"{where}: defaults defines max_reframes and max_tests")
        for key in ("max_reframes", "max_tests"):
            value = defaults.get(key)
            if key in defaults and not isinstance(value, int):
                report.error(f"{where}: defaults.{key} must be an integer")

    review = data.get("review")
    if not isinstance(review, dict):
        report.error(f"{where}: 'review' must be a mapping")
    else:
        missing = [key for key in ("required_reviewers", "status") if key not in review]
        if missing:
            report.error(f"{where}: review is missing {', '.join(missing)}")
        else:
            report.ok(f"{where}: review defines required_reviewers and status")
        if "required_reviewers" in review and not isinstance(
            review["required_reviewers"], list
        ):
            report.error(f"{where}: review.required_reviewers must be a list")


def _check_nodes_yaml(skill_dir: Path, data: Any, report: Report) -> None:
    where = f"{skill_dir.name}/nodes.yaml"
    if not _check_mapping(report, data, where, REQUIRED_NODES_YAML_KEYS):
        return

    nodes = data.get("nodes")
    if not isinstance(nodes, list) or not nodes:
        report.error(f"{where}: 'nodes' must be a non-empty list")
        return

    ids: list[str] = []
    for index, node in enumerate(nodes):
        label = f"{where}: nodes[{index}]"
        if not isinstance(node, dict):
            report.error(f"{label} must be a mapping, found {_type_name(node)}")
            continue
        node_id = node.get("id")
        if not isinstance(node_id, str) or not node_id.strip():
            report.error(f"{label} is missing a non-empty 'id'")
        else:
            ids.append(node_id)
        for key in ("purpose", "inputs", "outputs"):
            if key not in node:
                report.error(f"{label} is missing required key '{key}'")
            elif key in ("purpose",) and not isinstance(node[key], str):
                report.error(f"{label}: '{key}' must be a string")
            elif key in ("inputs", "outputs") and not isinstance(
                node[key], (list, str)
            ):
                report.error(f"{label}: '{key}' must be a list or a string")
        if "next" in node:
            nxt = node["next"]
            if isinstance(nxt, str):
                report.warn(f"{label}: 'next' should be a list of ids, coerced from a string")
                nxt = [nxt]
            elif not _is_str_list(nxt):
                report.error(f"{label}: 'next' must be a list of ids")

    if len(ids) != len(set(ids)):
        duplicates = sorted({node_id for node_id in ids if ids.count(node_id) > 1})
        report.error(f"{where}: duplicate node id(s): {', '.join(duplicates)}")
    else:
        report.ok(f"{where}: {len(ids)} node(s) with unique ids")

    known = set(ids)
    entry_node = data.get("entry_node")
    if not isinstance(entry_node, str) or not entry_node.strip():
        report.error(f"{where}: 'entry_node' must be a non-empty string")
    elif entry_node not in known:
        report.error(f"{where}: entry_node '{entry_node}' is not a known node id")
    else:
        report.ok(f"{where}: entry_node '{entry_node}' resolves")

    terminal = data.get("terminal_nodes")
    if not isinstance(terminal, list) or not terminal:
        report.error(f"{where}: 'terminal_nodes' must be a non-empty list")
    else:
        missing = [str(item) for item in terminal if item not in known]
        if missing:
            report.error(
                f"{where}: terminal_nodes reference unknown node id(s): "
                f"{', '.join(missing)}"
            )
        else:
            report.ok(f"{where}: terminal_nodes resolve to known nodes")

    for index, node in enumerate(nodes):
        if not isinstance(node, dict):
            continue
        nxt = node.get("next")
        if nxt is None:
            continue
        if isinstance(nxt, str):
            nxt = [nxt]
        if not _is_str_list(nxt):
            continue
        missing = [target for target in nxt if target not in known]
        if missing:
            report.error(
                f"{where}: nodes[{index}] ('{node.get('id')}') next references "
                f"unknown node id(s): {', '.join(missing)}"
            )

    limits = data.get("limits")
    if not isinstance(limits, dict):
        report.error(f"{where}: 'limits' must be a mapping")
    else:
        report.ok(f"{where}: limits mapping present")


def _check_tests_yaml(skill_dir: Path, data: Any, report: Report) -> None:
    where = f"{skill_dir.name}/tests.yaml"
    if not _check_mapping(report, data, where, REQUIRED_TESTS_YAML_KEYS):
        return

    scenarios = data.get("scenarios")
    if not isinstance(scenarios, list) or not scenarios:
        report.error(f"{where}: 'scenarios' must be a non-empty list")
    else:
        ids: list[str] = []
        for index, scenario in enumerate(scenarios):
            label = f"{where}: scenarios[{index}]"
            if not isinstance(scenario, dict):
                report.error(f"{label} must be a mapping, found {_type_name(scenario)}")
                continue
            scenario_id = scenario.get("id")
            if not isinstance(scenario_id, str) or not scenario_id.strip():
                report.error(f"{label} is missing a non-empty 'id'")
            else:
                ids.append(scenario_id)
            if not isinstance(scenario.get("prompt"), str) or not scenario[
                "prompt"
            ].strip():
                report.error(f"{label} is missing a non-empty 'prompt'")
            expects = scenario.get("expects")
            if not isinstance(expects, list) or not expects:
                report.error(f"{label}: 'expects' must be a non-empty list")
            elif not all(isinstance(item, str) for item in expects):
                report.error(f"{label}: 'expects' must only contain strings")
        if len(ids) != len(set(ids)):
            duplicates = sorted({item for item in ids if ids.count(item) > 1})
            report.error(f"{where}: duplicate scenario id(s): {', '.join(duplicates)}")
        else:
            report.ok(f"{where}: {len(ids)} scenario(s) with unique ids")

    ablation = data.get("ablation")
    if not isinstance(ablation, list) or not ablation:
        report.error(f"{where}: 'ablation' must be a non-empty list")
    else:
        for index, entry in enumerate(ablation):
            label = f"{where}: ablation[{index}]"
            if not isinstance(entry, dict):
                report.error(f"{label} must be a mapping, found {_type_name(entry)}")
                continue
            for key in ("variable", "hypothesis", "metric"):
                if not isinstance(entry.get(key), str) or not entry[key].strip():
                    report.error(f"{label} is missing required key '{key}'")
        report.ok(f"{where}: {len(ablation)} ablation entr(y/ies) checked")


def _check_skill_ids(skill_dir: Path, report: Report) -> None:
    """skill_id in every machine readable file must match the directory name."""
    for filename in ("skill.yaml", "nodes.yaml", "tests.yaml"):
        path = skill_dir / filename
        if not path.is_file():
            continue
        try:
            data = yaml.safe_load(_read_text(path))
        except yaml.YAMLError:
            continue
        if not isinstance(data, dict):
            continue
        skill_id = data.get("skill_id")
        if skill_id is None:
            continue
        if skill_id != skill_dir.name:
            report.error(
                f"{skill_dir.name}/{filename}: skill_id '{skill_id}' does not match "
                f"the directory name '{skill_dir.name}'"
            )
        else:
            report.ok(f"{skill_dir.name}/{filename}: skill_id matches the directory")


# --------------------------------------------------------------------------- #
# public API
# --------------------------------------------------------------------------- #
def collect_skill_issues(skill_dir: Path | str) -> Report:
    """Validate one skill package and return a full report."""
    report = Report()
    skill_dir = Path(skill_dir)

    if not skill_dir.exists():
        report.error(f"{skill_dir}: path does not exist")
        return report
    if not skill_dir.is_dir():
        report.error(f"{skill_dir}: not a directory")
        return report

    _check_skill_md(skill_dir, report)

    skill_yaml = _check_yaml_file(skill_dir, "skill.yaml", report)
    if skill_yaml is not None:
        _check_skill_yaml(skill_dir, skill_yaml, report)

    nodes_yaml = _check_yaml_file(skill_dir, "nodes.yaml", report)
    if nodes_yaml is not None:
        _check_nodes_yaml(skill_dir, nodes_yaml, report)

    tests_yaml = _check_yaml_file(skill_dir, "tests.yaml", report)
    if tests_yaml is not None:
        _check_tests_yaml(skill_dir, tests_yaml, report)

    _check_skill_ids(skill_dir, report)

    forbidden = find_forbidden_files(skill_dir)
    if forbidden:
        for name in forbidden:
            report.error(
                f"{skill_dir.name}/{name}: forbidden file inside a skill package"
            )
    else:
        report.ok(f"{skill_dir.name}: no forbidden files")

    return report


def validate_skill_dir(skill_dir: Path | str) -> list[str]:
    """Validate one skill package.

    Returns a list of error strings. An empty list means the package is valid.
    """
    return collect_skill_issues(skill_dir).errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="validate_skill.py",
        description="Validate one skill package.",
    )
    parser.add_argument("skill_dir", help="path of the skill package to validate")
    args = parser.parse_args(argv)

    skill_dir = Path(args.skill_dir)
    if not skill_dir.exists():
        print(f"error: {skill_dir}: path does not exist", file=sys.stderr)
        return 2
    if not skill_dir.is_dir():
        print(f"error: {skill_dir}: not a directory", file=sys.stderr)
        return 2

    report = collect_skill_issues(skill_dir)
    for message in report.oks:
        print(f"ok: {message}")
    for message in report.warnings:
        print(f"warn: {message}")
    for message in report.errors:
        print(f"error: {message}")

    if report.errors:
        print(
            f"error: {skill_dir}: {len(report.errors)} error(s), "
            f"{len(report.warnings)} warning(s)"
        )
        return 1
    print(
        f"ok: {skill_dir}: valid "
        f"({len(report.oks)} checks passed, {len(report.warnings)} warning(s))"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
