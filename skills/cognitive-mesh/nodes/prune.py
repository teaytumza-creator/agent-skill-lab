#!/usr/bin/env python3
"""prune — remove branches that cannot work, keep the ones that still might.

Part of the `cognitive-mesh` skill. Every node obeys the same contract:

    run(payload: dict) -> dict

The payload is JSON. The result is JSON. A node is usable on its own, and
also usable as a step of a larger mesh.

CLI:
    python nodes/prune.py --input payload.json [--json]
    python nodes/prune.py --input -        # read from stdin

Standard library only. Deterministic for the same input.
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any

__all__ = ["run", "main"]


PRUNE_REASONS = {
    "hard_violation": "violates a hard constraint",
    "infeasible": "cannot be tested or advanced with the available resources",
    "dominated": "strictly dominated by another branch",
    "repeated_state": "the same state was already explored",
    "exhausted": "no successors left to explore",
}


def run(payload: dict[str, Any]) -> dict[str, Any]:
    """Prune a set of candidate branches.

    Input:
        branches: list of
            {"id": str,
             "hard_violations": [str],   # non-empty => drop
             "feasible": bool,           # False => drop
             "dominated_by": str | None, # set => drop
             "already_seen": bool,       # True => drop
             "has_successors": bool,     # False and not terminal => drop
             "probability": float,       # plausibility in [0, 1]
             "novel": bool,              # unfamiliar branches are never dropped for that
             "value": float}             # what a successful branch is worth
    keep_low_probability: bool  # keep plausible-but-rare branches for exploration

    A branch is dropped only for a stated reason. Low probability and
    unfamiliarity are never reasons: a rare branch may still be the only one
    that works, and an unfamiliar branch may be the only one nobody thought of.
    """
    branches = payload.get("branches") or []
    keep_low = bool(payload.get("keep_low_probability", True))
    low_threshold = float(payload.get("low_probability_threshold", 0.2))

    kept: list[dict[str, Any]] = []
    dropped: list[dict[str, Any]] = []
    exploration: list[str] = []

    for branch in branches:
        branch_id = str(branch.get("id", "<missing>"))
        reason: str | None = None
        detail = ""

        if branch.get("hard_violations"):
            reason = "hard_violation"
            detail = "; ".join(str(v) for v in branch["hard_violations"])
        elif branch.get("feasible") is False:
            reason = "infeasible"
        elif branch.get("dominated_by"):
            reason = "dominated"
            detail = str(branch["dominated_by"])
        elif branch.get("already_seen"):
            reason = "repeated_state"
        elif branch.get("has_successors") is False and not branch.get("terminal"):
            reason = "exhausted"

        if reason:
            dropped.append({"id": branch_id, "reason": reason, "detail": detail,
                             "explanation": PRUNE_REASONS[reason]})
            continue

        probability = float(branch.get("probability", 0.0))
        entry = dict(branch)
        entry["reason_kept"] = (
            "still possible, but rare - kept for exploration"
            if probability < low_threshold else "still possible"
        )
        kept.append(entry)
        if probability < low_threshold:
            exploration.append(branch_id)

    if not keep_low:
        survivors = [b for b in kept if b["id"] not in exploration]
        for entry in kept:
            if entry["id"] in exploration:
                dropped.append({
                    "id": entry["id"],
                    "reason": "low_probability",
                    "detail": "",
                    "explanation": "low probability and exploration of rare branches is disabled",
                })
        kept = survivors
        exploration = []

    kept.sort(key=lambda b: (-float(b.get("value", 0.0)), -float(b.get("probability", 0.0)), str(b.get("id"))))

    return {
        "kept": kept,
        "dropped": dropped,
        "exploration_candidates": exploration,
        "stats": {
            "input": len(branches),
            "kept": len(kept),
            "dropped": len(dropped),
            "dropped_by_reason": {
                reason: sum(1 for d in dropped if d["reason"] == reason)
                for reason in sorted({d["reason"] for d in dropped})
            },
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Prune candidate branches.")
    parser.add_argument("--input", required=True, help="JSON payload file, or - for stdin")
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
        print(f"kept {result['stats']['kept']} of {result['stats']['input']} branches")
        for entry in result["kept"]:
            print(f"  keep  {entry['id']}: {entry['reason_kept']}")
        for entry in result["dropped"]:
            print(f"  drop  {entry['id']}: {entry['reason']} ({entry['explanation']})")
        if result["exploration_candidates"]:
            print("  explore:", ", ".join(result["exploration_candidates"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
