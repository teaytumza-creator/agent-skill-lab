#!/usr/bin/env python3
"""equilibrium — allocate a search budget that follows risk and uncertainty.

Part of the `cognitive-mesh` skill. Every node obeys the same contract:

    run(payload: dict) -> dict

The payload is JSON. The result is JSON. A node is usable on its own, and
also usable as a step of a larger mesh.

CLI:
    python nodes/equilibrium.py --input payload.json [--json]
    python nodes/equilibrium.py --input -        # read from stdin

Standard library only. Deterministic for the same input.
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any

__all__ = ["run", "main"]


def run(payload: dict[str, Any]) -> dict[str, Any]:
    """Allocate a bounded search budget across branches.

    Input:
        branches: list of
            {"id": str,
             "probability": float,        # current belief this branch is right
             "value_of_information": float,  # how much a test would teach us
             "irreversibility": float}   # how hard it is to undo a wrong move
        budget: int,                 # total exploration steps
        floor_ratio: float,          # every kept branch gets at least this share
        ceiling_ratio: float,        # no branch gets more than this share
        reserve_ratio: float         # share kept unallocated for surprise

    The allocation follows value of information, uncertainty and
    irreversibility, not a fixed threshold: effort goes where the answer is
    uncertain and the consequences are hard to walk back. The reserve is the
    part of the budget that stays free for the branch nobody predicted.
    """
    branches = payload.get("branches") or []
    budget = int(payload.get("budget", 0))
    floor = float(payload.get("floor_ratio", 0.05))
    ceiling = float(payload.get("ceiling_ratio", 0.5))
    reserve = float(payload.get("reserve_ratio", 0.15))

    if budget <= 0 or not branches:
        return {"allocation": [], "reserve": 0, "status": "nothing to explore",
                "explanation": "no budget or no branches"}

    usable = max(0.0, 1.0 - reserve)
    scores: list[tuple[str, float, float]] = []
    for branch in branches:
        probability = min(1.0, max(0.0, float(branch.get("probability", 0.0))))
        voi = max(0.0, float(branch.get("value_of_information", 0.0)))
        irreversibility = min(1.0, max(0.0, float(branch.get("irreversibility", 0.0))))
        uncertainty = 1.0 - probability
        score = voi * (uncertainty + 0.5 * irreversibility)
        scores.append((str(branch.get("id", "<missing>")), score, probability))

    total_score = sum(score for _, score, _ in scores) or 1.0
    raw = {name: (score / total_score) * usable * budget for name, score, _ in scores}

    # floor: every branch keeps a minimum share
    floor_steps = floor * budget
    for name in list(raw):
        raw[name] = max(raw[name], floor_steps)
    # ceiling: no branch may eat the whole budget
    ceiling_steps = ceiling * budget
    for name in list(raw):
        raw[name] = min(raw[name], ceiling_steps)

    # normalise back to the usable budget
    scale = (usable * budget) / sum(raw.values()) if sum(raw.values()) else 1.0
    allocation = {name: value * scale for name, value in raw.items()}

    # round to whole steps, largest remainder first, never below the floor
    steps = {name: int(value) for name, value in allocation.items()}
    remainder = int(usable * budget) - sum(steps.values())
    order = sorted(allocation, key=lambda name: (-(allocation[name] - steps[name]), name))
    for name in order[: max(0, remainder)]:
        steps[name] += 1

    reserve_steps = budget - sum(steps.values())
    result_rows = []
    for name, score, probability in sorted(scores, key=lambda row: (-steps.get(row[0], 0), row[0])):
        result_rows.append({
            "id": name,
            "steps": steps.get(name, 0),
            "score": round(score, 4),
            "probability": probability,
            "reason": (
                "high uncertainty and a hard to undo decision"
                if probability < 0.5 and score > 0
                else "known enough to spend less effort here"
            ),
        })

    return {
        "allocation": result_rows,
        "reserve": reserve_steps,
        "budget": budget,
        "status": "allocated",
        "explanation": (
            "Budget follows value of information and irreversibility. "
            f"{reserve_steps} step(s) stay unallocated as a reserve for the branch nobody predicted."
        ),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Allocate a search budget across branches.")
    parser.add_argument("--input", required=True)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    try:
        if args.input == "-":
            payload = json.load(sys.stdin)
        else:
            with open(args.input, "r", encoding="utf-8") as handle:
                payload = json.load(handle)
    except (OSError, json.JSONDecodeError) as exc:
        print(f"error: cannot read input: {exc}", file=sys.stderr)
        return 2

    result = run(payload)
    if args.json:
        print(json.dumps(result, ensure_ascii=False))
    else:
        for row in result["allocation"]:
            print(f"  {row['id']}: {row['steps']} step(s) - {row['reason']}")
        print(f"  reserve: {result['reserve']} step(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
