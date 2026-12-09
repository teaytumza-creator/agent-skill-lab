"""Tests for the skill and repository validators."""

from __future__ import annotations

import subprocess
import sys

import validate_skill


def _errors(skill_dir):
    return validate_skill.validate_skill_dir(skill_dir)


def test_minimal_skill_passes(minimal_skill):
    assert _errors(minimal_skill) == []


def test_missing_skill_md_is_reported(tmp_path):
    empty = tmp_path / "no-skill"
    empty.mkdir()
    errors = _errors(empty)
    assert errors
    assert any("SKILL.md" in error for error in errors)


def test_name_must_match_directory(minimal_skill):
    text = (minimal_skill / "SKILL.md").read_text(encoding="utf-8")
    (minimal_skill / "SKILL.md").write_text(
        text.replace("name: sample-skill", "name: other-name"), encoding="utf-8"
    )
    errors = _errors(minimal_skill)
    assert any("name" in error.lower() for error in errors)


def test_short_description_is_rejected(minimal_skill):
    text = (minimal_skill / "SKILL.md").read_text(encoding="utf-8")
    (minimal_skill / "SKILL.md").write_text(
        text.replace("  A sample skill used by the validator tests. Use it when the tests need\n"
                     "  a valid package to break on purpose. Do NOT use it for real work.\n",
                     "  Too short.\n"),
        encoding="utf-8",
    )
    errors = _errors(minimal_skill)
    assert errors


def test_dangling_reference_link_is_rejected(minimal_skill):
    text = (minimal_skill / "SKILL.md").read_text(encoding="utf-8")
    (minimal_skill / "SKILL.md").write_text(
        text.replace("references/notes.md", "references/missing.md"), encoding="utf-8"
    )
    errors = _errors(minimal_skill)
    assert any("missing.md" in error for error in errors)


def test_forbidden_file_is_rejected(minimal_skill):
    (minimal_skill / "README.md").write_text("should not be here\n", encoding="utf-8")
    errors = _errors(minimal_skill)
    assert any("README.md" in error for error in errors)


def test_broken_nodes_graph_is_rejected(minimal_skill):
    text = (minimal_skill / "nodes.yaml").read_text(encoding="utf-8")
    (minimal_skill / "nodes.yaml").write_text(
        text.replace("next: [end]", "next: [nowhere]"), encoding="utf-8"
    )
    errors = _errors(minimal_skill)
    assert any("nowhere" in error for error in errors)


def test_broken_tests_yaml_is_rejected(minimal_skill):
    text = (minimal_skill / "tests.yaml").read_text(encoding="utf-8")
    (minimal_skill / "tests.yaml").write_text(
        text.replace("expects: [greet]", "expects: []"), encoding="utf-8"
    )
    errors = _errors(minimal_skill)
    assert errors


def test_repo_validator_runs_on_the_real_repo(repo_root):
    result = subprocess.run(
        [sys.executable, "scripts/validate_repo.py", "--repo-root", str(repo_root)],
        capture_output=True,
        text=True,
    )
    assert result.returncode in (0, 1), result.stderr
    assert "validating" in result.stdout
