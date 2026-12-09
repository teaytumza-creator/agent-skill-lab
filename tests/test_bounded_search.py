"""Tests for the bounded search script shipped inside the skill.

The script is part of the skill package, not of the repository tooling, so it
is loaded by path. If the package is not present yet the tests skip instead of
failing the suite.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

SCRIPT = (
    Path(__file__).resolve().parents[1]
    / "skills"
    / "epistemic-reasoning"
    / "scripts"
    / "bounded_search.py"
)

NODES = [
    {"id": 1, "successors": [2, 3], "hard": False, "score": 1.0},
    {"id": 2, "successors": [4], "hard": False, "score": 1.0},
    {"id": 3, "successors": [5], "hard": True, "score": 9.0},
    {"id": 4, "successors": [], "hard": False, "score": 1.0},
    {"id": 5, "successors": [], "hard": False, "score": 9.0},
]


def _module():
    if not SCRIPT.is_file():
        pytest.skip("bounded_search.py is not in the skill package yet")
    spec = importlib.util.spec_from_file_location("bounded_search", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_result_shape():
    module = _module()
    result = module.bounded_search(NODES, 1, 4, 20)
    assert set(result) == {"path", "score", "expanded", "status"}


def test_goal_is_reached():
    module = _module()
    result = module.bounded_search(NODES, 1, 4, 20)
    assert result["status"] == "goal"
    assert result["path"][0] == 1
    assert result["path"][-1] == 4


def test_hard_node_is_never_expanded():
    module = _module()
    result = module.bounded_search(NODES, 1, 5, 20)
    assert 3 not in result["path"]
    assert 5 not in result["path"]


def test_forbidden_node_is_skipped():
    module = _module()
    result = module.bounded_search(NODES, 1, 4, 20, forbidden=[2])
    assert 2 not in result["path"]


def test_budget_is_respected():
    module = _module()
    result = module.bounded_search(NODES, 1, 4, 1)
    assert result["expanded"] <= 1
    assert result["status"] == "budget"


def test_result_is_deterministic():
    module = _module()
    first = module.bounded_search(NODES, 1, 4, 20, seed=3)
    second = module.bounded_search(NODES, 1, 4, 20, seed=3)
    assert first == second
