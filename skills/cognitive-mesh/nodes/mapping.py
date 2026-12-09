#!/usr/bin/env python3
"""mapping — measure how well one set of nodes covers another.

Part of the `cognitive-mesh` skill. Every node obeys the same contract:

    run(payload: dict) -> dict

The payload is JSON. The result is JSON. A node is usable on its own, and
also usable as a step of a larger mesh.

CLI:
    python nodes/mapping.py --input payload.json [--json]
    python nodes/mapping.py --input -        # read from stdin

Standard library only. Deterministic for the same input.
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any

__all__ = ["run", "main"]


import math
import re
from collections import Counter

TOKEN_RE = re.compile(r"[\w\u0e00-\u0e7f]+", re.UNICODE)

AXES = ("latent", "intent", "structure")


def _tokens(text: str) -> list[str]:
    return TOKEN_RE.findall(text.lower())


def _vector(texts: list[str]) -> Counter:
    counter: Counter = Counter()
    for text in texts:
        counter.update(_tokens(text))
    return counter


def _idf(documents: list[Counter]) -> dict[str, float]:
    total = len(documents) or 1
    df: Counter = Counter()
    for document in documents:
        for term in set(document):
            df[term] += 1
    return {term: math.log(1 + total / (1 + count)) for term, count in df.items()}


def _weighted(vector: Counter, idf: dict[str, float]) -> dict[str, float]:
    return {term: count * idf.get(term, 1.0) for term, count in vector.items()}


def _cosine(a: dict[str, float], b: dict[str, float]) -> float:
    if not a or not b:
        return 0.0
    common = set(a) & set(b)
    numerator = sum(a[t] * b[t] for t in common)
    norm_a = math.sqrt(sum(v * v for v in a.values()))
    norm_b = math.sqrt(sum(v * v for v in b.values()))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return numerator / (norm_a * norm_b)


def run(payload: dict[str, Any]) -> dict[str, Any]:
    """Map a source node set onto a target node set along three axes.

    Input:
        source: {"nodes": [{"id": str, "text": str, "relations": [str]}]}
        target: {"nodes": [{"id": str, "text": str, "relations": [str]}]}
        threshold: float, cosine similarity above which a pair counts as a match

    Output per axis: coverage (share of target nodes with a match), support
    (how many source nodes back each target node), the matching pairs, and
    the target nodes with no support at all - the mismatches.

    The three axes are views on the same mapping, not three different
    algorithms: latent looks at what the nodes are about, intent at what they
    are for, structure at how they relate.
    """
    source_nodes = (payload.get("source") or {}).get("nodes") or []
    target_nodes = (payload.get("target") or {}).get("nodes") or []
    threshold = float(payload.get("threshold", 0.25))

    def axis_text(nodes: list[dict], axis: str) -> list[str]:
        if axis == "structure":
            return [" ".join(str(r) for r in node.get("relations", [])) or str(node.get("text", "")) for node in nodes]
        if axis == "intent":
            return [str(node.get("intent") or node.get("text", "")) for node in nodes]
        return [str(node.get("text", "")) for node in nodes]

    report: dict[str, Any] = {}
    for axis in AXES:
        source_vectors = [_vector([text]) for text in axis_text(source_nodes, axis)]
        target_vectors = [_vector([text]) for text in axis_text(target_nodes, axis)]
        idf = _idf(source_vectors + target_vectors)
        weighted_source = [_weighted(v, idf) for v in source_vectors]
        weighted_target = [_weighted(v, idf) for v in target_vectors]

        pairs: list[dict[str, Any]] = []
        support: dict[str, int] = {}
        for t_index, t_node in enumerate(target_nodes):
            best_score = 0.0
            best_source = None
            for s_index, s_node in enumerate(source_nodes):
                score = _cosine(weighted_source[s_index], weighted_target[t_index])
                if score > best_score:
                    best_score = score
                    best_source = s_node.get("id")
            if best_score >= threshold and best_source is not None:
                pairs.append({"source": best_source, "target": t_node.get("id"), "score": round(best_score, 4)})
                support[str(t_node.get("id"))] = support.get(str(t_node.get("id")), 0) + 1

        covered = len(pairs)
        total = len(target_nodes) or 1
        mismatches = [
            {"target": node.get("id"), "reason": "no source node supports this target"}
            for node in target_nodes
            if str(node.get("id")) not in {p["target"] for p in pairs}
        ]
        report[axis] = {
            "coverage": round(covered / total, 4),
            "supported_targets": covered,
            "total_targets": len(target_nodes),
            "pairs": pairs,
            "mismatches": mismatches,
        }

    axes = report
    weakest = min(axes, key=lambda name: axes[name]["coverage"])
    return {
        "axes": report,
        "weakest_axis": weakest,
        "verdict": (
            "the mapping holds on every axis"
            if all(axes[name]["coverage"] >= threshold for name in AXES)
            else f"the mapping is weak on the {weakest} axis - treat it as a partial mapping"
        ),
        "note": (
            "Invariants cannot be checked mechanically here. Record the relations "
            "that must stay true for the transfer to work, and test them by hand."
        ),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Map source nodes onto target nodes.")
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
        for axis in AXES:
            entry = result["axes"][axis]
            print(f"{axis:10s} coverage={entry['coverage']:.2f} mismatches={len(entry['mismatches'])}")
        print("verdict:", result["verdict"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
