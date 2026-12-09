"""Tests for the node scripts shipped inside the cognitive-mesh skill.

Each node is loaded by path, the same way the skill calls it, and only the
public contract `run(payload: dict) -> dict` is exercised. The nodes are the
executable part of the skill, so a silent change in them has to fail here.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

NODE_DIR = (
    Path(__file__).resolve().parents[1]
    / "skills"
    / "cognitive-mesh"
    / "nodes"
)


def _load(name: str):
    path = NODE_DIR / f"{name}.py"
    if not path.is_file():
        pytest.skip(f"{name}.py is not in the skill package yet")
    spec = importlib.util.spec_from_file_location(f"mesh_{name}", path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize("name", ["prune", "mapping", "equilibrium", "compose"])
def test_every_node_exposes_the_same_contract(name: str):
    module = _load(name)
    assert callable(module.run)
    assert callable(module.main)
    assert set(module.__all__) == {"run", "main"}


def test_prune_drops_only_for_a_stated_reason():
    module = _load("prune")
    result = module.run(
        {
            "branches": [
                {"id": "a", "probability": 0.8, "value": 1.0, "has_successors": True},
                {"id": "b", "probability": 0.8, "value": 1.0, "has_successors": True},
                {"id": "c", "probability": 0.9, "value": 1.0, "hard_violations": ["no data access"]},
                {"id": "d", "probability": 0.9, "value": 1.0, "has_successors": False},
            ]
        }
    )
    assert {b["id"] for b in result["kept"]} == {"a", "b"}
    assert {d["id"]: d["reason"] for d in result["dropped"]} == {
        "c": "hard_violation",
        "d": "exhausted",
    }
    assert result["stats"]["kept"] == 2


def test_prune_keeps_a_rare_branch():
    module = _load("prune")
    result = module.run(
        {"branches": [{"id": "rare", "probability": 0.01, "value": 1.0, "has_successors": True}]}
    )
    assert [b["id"] for b in result["kept"]] == ["rare"]
    assert result["exploration_candidates"] == ["rare"]


def test_prune_is_deterministic():
    module = _load("prune")
    payload = {
        "branches": [
            {"id": "a", "probability": 0.5, "value": 1.0},
            {"id": "b", "probability": 0.5, "value": 2.0},
        ]
    }
    assert module.run(payload) == module.run(payload)


def test_mapping_reports_the_unsupported_target():
    module = _load("mapping")
    result = module.run(
        {
            "source": {"nodes": [{"id": "s1", "text": "collect the logs", "relations": ["logging"]}]},
            "target": {
                "nodes": [
                    {"id": "t1", "text": "collect the logs"},
                    {"id": "t2", "text": "summarise the quarterly revenue for the board"},
                ]
            },
            "threshold": 0.3,
        }
    )
    assert set(result["axes"]) == {"latent", "intent", "structure"}
    for axis in result["axes"].values():
        assert axis["total_targets"] == 2
        assert "t2" in [m["target"] for m in axis["mismatches"]]
    # the two matching axes find the identical source node
    for name in ("latent", "intent"):
        axis = result["axes"][name]
        assert axis["supported_targets"] == 1
        assert axis["pairs"][0]["source"] == "s1"
    # the structure axis sees only the relation label of the source node
    assert result["axes"]["structure"]["supported_targets"] == 0
    assert result["weakest_axis"] == "structure"


def test_equilibrium_splits_the_budget_and_keeps_a_reserve():
    module = _load("equilibrium")
    result = module.run(
        {
            "branches": [
                {"id": "b1", "probability": 0.5, "value_of_information": 1.0, "irreversibility": 0.5},
                {"id": "b2", "probability": 0.1, "value_of_information": 1.0, "irreversibility": 1.0},
            ],
            "budget": 20,
            "reserve_ratio": 0.15,
        }
    )
    assert result["status"] == "allocated"
    steps = {row["id"]: row["steps"] for row in result["allocation"]}
    assert sum(steps.values()) + result["reserve"] == 20
    assert result["reserve"] > 0
    # the uncertain and hard to undo branch gets at least as much effort
    assert steps["b2"] >= steps["b1"]


def test_equilibrium_without_budget_does_nothing():
    module = _load("equilibrium")
    result = module.run({"branches": [{"id": "b1"}], "budget": 0})
    assert result["status"] == "nothing to explore"
    assert result["allocation"] == []


def test_compose_orders_by_dependency():
    module = _load("compose")
    result = module.run(
        {
            "goal": "ship the mesh",
            "steps": [
                {"id": "s3", "produces": "ledger", "requires": ["s2"], "node": "record"},
                {"id": "s1", "produces": "goal", "requires": [], "node": "frame", "standalone": True},
                {"id": "s2", "produces": "plan", "requires": ["s1"], "node": "compose"},
            ],
        }
    )
    order = [row["id"] for row in result["order"]]
    assert order.index("s1") < order.index("s2") < order.index("s3")
    assert result["status"] == "ok"
    assert result["errors"] == []
    assert result["standalone_ok"] is True


def test_compose_reports_a_dependency_cycle():
    module = _load("compose")
    result = module.run(
        {
            "goal": "x",
            "steps": [
                {"id": "a", "produces": "p", "requires": ["b"]},
                {"id": "b", "produces": "p", "requires": ["a"]},
            ],
        }
    )
    assert result["status"] == "needs_attention"
    assert any("cycle" in error for error in result["errors"])


def test_compose_reports_a_step_that_claims_to_be_standalone():
    module = _load("compose")
    result = module.run(
        {
            "goal": "x",
            "steps": [
                {"id": "a", "produces": "p", "requires": ["b"], "standalone": True},
                {"id": "b", "produces": "p", "requires": []},
            ],
        }
    )
    assert result["standalone_ok"] is False
    assert any("standalone" in error for error in result["errors"])

def test_compose_reports_a_missing_dependency():
    module = _load("compose")
    result = module.run(
        {
            "goal": "x",
            "steps": [{"id": "a", "produces": "p", "requires": ["ghost"]}],
        }
    )
    assert result["status"] == "needs_attention"
    assert any("ghost" in error for error in result["errors"])
