#!/usr/bin/env python3
"""Bounded best-first search over a small option space.

Part of the `epistemic-reasoning` skill: the scripted mode. It explores a
graph of candidate options under an explicit budget and explicit hard
constraints, and returns the branch worth testing next.

It does not decide anything. It produces a *path worth testing* plus the
budget that was consumed. A prompt that mentions UCT does not run UCT; this
script does, under stated limits.

Usage (library):
    from bounded_search import bounded_search
    result = bounded_search(nodes, start=1, goal=10, budget=20, forbidden=(), seed=7)

Usage (CLI):
    python bounded_search.py --nodes graph.json --budget 20 --start 1 --goal 10 \
        [--forbidden "3,4"] [--seed 7] [--json]

The nodes file is JSON:
    {"nodes": [{"id": 1, "successors": [2], "hard": false, "score": 1.0}]}

Contract:
    bounded_search(nodes, start, goal, budget, forbidden=None, seed=0) -> dict
    returns {"path": [int], "score": float, "expanded": int,
             "status": "goal" | "budget" | "exhausted"}

Rules the implementation guarantees:
  * a node whose id is in `forbidden`, or whose `hard` flag is true, is never
    expanded and never entered on a returned path;
  * the number of expanded nodes never exceeds `budget`;
  * reaching the goal node returns status "goal";
  * the result is fully deterministic for a given seed (ties are broken by a
    seeded random draw, then by the lowest node id).
"""

from __future__ import annotations

import argparse
import heapq
import json
import random
import sys
from typing import Any, Iterable, Sequence

__all__ = ["bounded_search", "load_nodes", "main"]


def _normalise(nodes: Iterable[dict[str, Any]]) -> dict[int, dict[str, Any]]:
    index: dict[int, dict[str, Any]] = {}
    for raw in nodes:
        node_id = int(raw["id"])
        index[node_id] = {
            "id": node_id,
            "successors": [int(s) for s in raw.get("successors", [])],
            "hard": bool(raw.get("hard", False)),
            "score": float(raw.get("score", 0.0)),
            "label": raw.get("label", str(node_id)),
        }
    return index


def bounded_search(
    nodes: Sequence[dict[str, Any]],
    start: int,
    goal: int,
    budget: int,
    forbidden: Iterable[int] | None = None,
    seed: int = 0,
) -> dict[str, Any]:
    """Best-first search that returns the branch most worth testing next."""
    index = _normalise(nodes)
    blocked = set(int(f) for f in (forbidden or ()))
    rng = random.Random(seed)

    if start not in index or goal not in index:
        return {"path": [], "score": 0.0, "expanded": 0, "status": "exhausted"}

    if start in blocked or index[start]["hard"]:
        # The starting point itself is not allowed; nothing to explore.
        return {"path": [], "score": 0.0, "expanded": 0, "status": "exhausted"}

    # heap entries: (-cumulative_score, tie_break, node_id)
    heap: list[tuple[float, float, int]] = [(-index[start]["score"], rng.random(), start)]
    parent: dict[int, int] = {}
    best_score: dict[int, float] = {start: index[start]["score"]}
    visited: set[int] = set()

    expanded = 0
    status = "exhausted"
    reached: int | None = None

    while heap and expanded < budget:
        neg_score, _tie, node_id = heapq.heappop(heap)
        if node_id in visited:
            continue
        visited.add(node_id)
        expanded += 1
        score = -neg_score

        if node_id == goal:
            reached = node_id
            status = "goal"
            break

        for succ in index[node_id]["successors"]:
            if succ in blocked or succ not in index:
                continue
            if index[succ]["hard"]:
                continue
            new_score = score + index[succ]["score"]
            previous = best_score.get(succ)
            if previous is None or new_score > previous:
                best_score[succ] = new_score
                parent[succ] = node_id
                heapq.heappush(heap, (-new_score, rng.random(), succ))

    if reached is None:
        status = "budget" if heap else "exhausted"

    # Rebuild the path: goal if reached, otherwise the best branch explored.
    if reached is not None:
        end = reached
    elif visited:
        end = max(visited, key=lambda n: (best_score.get(n, 0.0), -n))
    else:
        end = start

    path: list[int] = []
    cursor: int | None = end
    while cursor is not None:
        path.append(cursor)
        cursor = parent.get(cursor)
    path.reverse()

    return {
        "path": path,
        "score": float(best_score.get(end, 0.0)),
        "expanded": expanded,
        "status": status,
    }


def load_nodes(path: str) -> list[dict[str, Any]]:
    with open(path, "r", encoding="utf-8") as handle:
        payload = json.load(handle)
    if isinstance(payload, dict):
        return list(payload.get("nodes", []))
    return list(payload)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Bounded best-first search over candidate options."
    )
    parser.add_argument("--nodes", required=True, help="JSON file with the option graph")
    parser.add_argument("--budget", type=int, default=20, help="maximum nodes to expand")
    parser.add_argument("--start", type=int, required=True, help="starting node id")
    parser.add_argument("--goal", type=int, required=True, help="target node id")
    parser.add_argument("--forbidden", default="", help="comma separated node ids to skip")
    parser.add_argument("--seed", type=int, default=0, help="seed for deterministic tie breaking")
    parser.add_argument("--json", action="store_true", help="print the result as JSON")
    args = parser.parse_args(argv)

    try:
        nodes = load_nodes(args.nodes)
    except (OSError, json.JSONDecodeError) as exc:
        print(f"error: cannot read nodes file: {exc}", file=sys.stderr)
        return 2

    forbidden = [int(part) for part in args.forbidden.split(",") if part.strip()]
    result = bounded_search(
        nodes,
        start=args.start,
        goal=args.goal,
        budget=args.budget,
        forbidden=forbidden,
        seed=args.seed,
    )

    if args.json:
        print(json.dumps(result, ensure_ascii=False))
    else:
        print("path      :", " -> ".join(str(n) for n in result["path"]) or "(none)")
        print("score     :", result["score"])
        print("expanded  :", result["expanded"], "/", args.budget)
        print("status    :", result["status"])
        print()
        print("This is a branch worth testing, not a conclusion. Check it against")
        print("done_criteria and the hard constraints before acting on it.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
