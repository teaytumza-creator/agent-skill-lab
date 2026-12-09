#!/usr/bin/env python3
"""compose — assemble the available nodes into a dependency ordered plan.

Part of the `cognitive-mesh` skill. Every node obeys the same contract:

    run(payload: dict) -> dict

The payload is JSON. The result is JSON. A node is usable on its own, and
also usable as a step of a larger mesh.

CLI:
    python nodes/compose.py --input payload.json [--json]
    python nodes/compose.py --input -        # read from stdin

Standard library only. Deterministic for the same input.
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any

__all__ = ["run", "main"]


def run(payload: dict[str, Any]) -> dict[str, Any]:
    """Compose a plan out of independent node steps.

    Input:
        goal: str
        steps: list of
            {"id": str,
             "produces": str,       # what the step yields
             "requires": [str],     # ids of the steps it needs
             "node": str,           # which node script runs it
             "standalone": bool}    # True when the step works on its own

    Output:
        order: the steps in dependency order
        standalone_ok: True when every standalone step really is independent
        errors: cycles and missing dependencies

    A step that claims to be standalone but needs another step is a lie that
    would break the moment someone runs it alone, so it is reported.
    """
    goal = str(payload.get("goal", ""))
    steps = payload.get("steps") or []
    by_id = {str(step.get("id", "<missing>")): step for step in steps}

    errors: list[str] = []
    for step in steps:
        step_id = str(step.get("id", "<missing>"))
        for requirement in step.get("requires", []) or []:
            if str(requirement) not in by_id:
                errors.append(f"{step_id}: requires '{requirement}', which does not exist")

    # dependency order (stable, deterministic)
    order: list[str] = []
    visiting: set[str] = set()
    visited: set[str] = set()

    def visit(step_id: str, trail: list[str]) -> None:
        if step_id in visited:
            return
        if step_id in visiting:
            cycle = " -> ".join(trail + [step_id])
            errors.append(f"dependency cycle: {cycle}")
            return
        visiting.add(step_id)
        for requirement in by_id.get(step_id, {}).get("requires", []) or []:
            if str(requirement) in by_id:
                visit(str(requirement), trail + [step_id])
        visiting.discard(step_id)
        visited.add(step_id)
        order.append(step_id)

    for step in steps:
        visit(str(step.get("id", "<missing>")), [])

    standalone_ok = True
    for step in steps:
        if step.get("standalone") and step.get("requires"):
            standalone_ok = False
            errors.append(
                f"{step.get('id')}: marked standalone but depends on {', '.join(map(str, step['requires']))}"
            )

    plan = [
        {
            "position": index + 1,
            "id": step_id,
            "node": by_id[step_id].get("node"),
            "produces": by_id[step_id].get("produces"),
            "requires": by_id[step_id].get("requires", []) or [],
            "standalone": bool(by_id[step_id].get("standalone", False)),
        }
        for index, step_id in enumerate(order)
    ]

    return {
        "goal": goal,
        "order": plan,
        "standalone_ok": standalone_ok,
        "errors": errors,
        "status": "ok" if not errors else "needs_attention",
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Compose a node plan.")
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
        for row in result["order"]:
            print(f"  {row['position']}. {row['id']} -> {row['produces']} (node: {row['node']})")
        if result["errors"]:
            print("errors:")
            for error in result["errors"]:
                print(f"  - {error}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
