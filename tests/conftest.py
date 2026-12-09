"""Shared pytest fixtures.

The repo root and the scripts directory are put on sys.path so the tests can
import the validators and the skill scripts directly.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = REPO_ROOT / "scripts"

for entry in (str(REPO_ROOT), str(SCRIPTS_DIR)):
    if entry not in sys.path:
        sys.path.insert(0, entry)


@pytest.fixture(scope="session")
def repo_root() -> Path:
    return REPO_ROOT


@pytest.fixture
def minimal_skill(tmp_path):
    """A skill package that passes every check, for negative tests to break."""
    skill_dir = tmp_path / "sample-skill"
    (skill_dir / "references").mkdir(parents=True)
    (skill_dir / "references" / "notes.md").write_text("# Notes\n", encoding="utf-8")
    (skill_dir / "SKILL.md").write_text(
        "---\n"
        "name: sample-skill\n"
        "description: >-\n"
        "  A sample skill used by the validator tests. Use it when the tests need\n"
        "  a valid package to break on purpose. Do NOT use it for real work.\n"
        "license: Apache-2.0\n"
        "metadata:\n"
        "  version: \"0.1.0\"\n"
        "  status: draft\n"
        "---\n\n"
        "# Sample Skill\n\n"
        "## Purpose\n\nTest fixture.\n\n"
        "## When to use\n\nOnly in tests.\n\n"
        "## Procedure\n\n1. Do the thing.\n\n"
        "## References\n\n- [notes](references/notes.md)\n",
        encoding="utf-8",
    )
    (skill_dir / "skill.yaml").write_text(
        "schema_version: \"1.0\"\n"
        "skill_id: sample-skill\n"
        "version: \"0.1.0\"\n"
        "status: draft\n"
        "entrypoint: SKILL.md\n"
        "license: Apache-2.0\n"
        "modes:\n"
        "  - id: manual\n"
        "    description: Test fixture mode.\n"
        "defaults:\n"
        "  max_reframes: 1\n"
        "  max_tests: 3\n"
        "review:\n"
        "  required_reviewers: [1]\n"
        "  status: pending\n",
        encoding="utf-8",
    )
    (skill_dir / "nodes.yaml").write_text(
        "schema_version: \"1.0\"\n"
        "skill_id: sample-skill\n"
        "entry_node: start\n"
        "terminal_nodes: [end]\n"
        "limits:\n"
        "  maximum_reframes: 1\n"
        "  retries_after_failed_test: 1\n"
        "nodes:\n"
        "  - id: start\n"
        "    purpose: Begin.\n"
        "    inputs: [request]\n"
        "    outputs: [state]\n"
        "    next: [end]\n"
        "  - id: end\n"
        "    purpose: Finish.\n"
        "    inputs: [state]\n"
        "    outputs: [result]\n",
        encoding="utf-8",
    )
    (skill_dir / "tests.yaml").write_text(
        "schema_version: \"1.0\"\n"
        "skill_id: sample-skill\n"
        "scenarios:\n"
        "  - id: trivial\n"
        "    prompt: hello\n"
        "    expects: [greet]\n"
        "    tags: [smoke]\n"
        "ablation:\n"
        "  - variable: none\n"
        "    hypothesis: nothing\n"
        "    metric: none\n",
        encoding="utf-8",
    )
    return skill_dir
