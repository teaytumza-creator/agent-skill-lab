---
name: cognitive-mesh
description: >
  Work on a problem as a mesh of small, independently runnable nodes instead of one
  long procedure. The skill frames the goal, decomposes the work into nodes that
  each work on their own, prunes the branches that cannot work while keeping the
  rare ones that still might, measures how well a source structure covers the
  target along the latent, intent and structure axes, spreads a search budget by
  risk and uncertainty rather than a fixed threshold, composes the surviving
  nodes into a dependency ordered plan, and verifies the result against the done
  criteria. Use it when the user asks to explore a wide space of options, to
  transfer a known pattern into a new domain, to break a vague problem into
  parts that can be worked separately, to allocate effort across competing
  directions, or to design something that has to be assembled from modular
  pieces. Do NOT use for a single obvious answer, for a routine edit, for
  creative exploration with no verification goal, and do NOT use it to claim a
  search algorithm ran when only a script was written.
license: Apache-2.0
metadata:
  version: "0.1.0"
  status: draft
---

# Cognitive Mesh

## Purpose

Most reasoning problems arrive as one blob: a goal, a pile of possibilities, and a
request for "the answer". This skill refuses the blob. It breaks the work into
**nodes** — small parts that each run on their own, each with a declared input
and output — prunes the parts that cannot work, measures how well the surviving
structure covers the goal, spends a bounded budget where the uncertainty is, and
composes the parts into an order that can be executed.

The point is not that the parts are clever. The point is that **each part is
checkable on its own**, so when the composed result is wrong, the failure is
localised to a node instead of diffused across the whole chain.

This is a procedural framework. It adds no tools, no permissions, no model
capacity. The nodes under `nodes/` are ordinary Python scripts: they compute
something small, they are testable, and they can be replaced.

## When to use

- The user wants several directions explored, not one answer.
- A known pattern has to be transferred into a new domain and the fit is unclear.
- A vague problem has to be cut into parts that can be worked separately, then
  reassembled.
- Effort has to be split across competing directions and the split matters.
- The user wants the structure of a solution, not only the solution.

Near misses, and what to do instead:

- One obvious answer — answer it.
- A routine edit or a lookup — do the edit.
- Open ended brainstorming with nothing to verify — brainstorm; this skill will
  only add ceremony.
- A request to "run MCTS" or "use a graph neural network" — this skill does not
  provide those runtimes. Say so plainly, and use the bounded comparison path
  in `references/methodology.md`.

## Procedure

1. **FRAME** — write the goal and the done criteria. If the criteria cannot be
   measured, name a proxy and say so. A mesh without a success condition is
   decoration.
2. **DECOMPOSE** — cut the work into nodes. Every node must be runnable on its
   own: it takes its own inputs and produces its own outputs, without needing
   the other nodes to have run first. A node that secretly depends on the
   network is a monolith wearing a costume.
3. **PRUNE** — remove branches that violate a hard constraint, cannot be tested
   with the available resources, are strictly dominated, repeat a state already
   explored, or have nothing left to explore. Keep the rare ones that still
   might work; keep the unfamiliar ones. Pruning needs a stated reason.
4. **MAP** — measure how well the surviving structure covers the goal along
   three axes: latent (what the nodes are about), intent (what they are for),
   and structure (how they relate). Record the target nodes that no source
   node supports: those are the gaps, and gaps are where the work is.
5. **EQUILIBRIUM** — allocate the search budget. Effort goes where the belief
   is uncertain and the consequences are hard to undo, and a share stays
   unallocated as a reserve for the branch nobody predicted. This is a moving
   target, not a fixed threshold.
6. **COMPOSE** — order the nodes by dependency and state what each one
   produces. Every node keeps its own contract.
7. **VERIFY** — run the composed plan against the done criteria, and say what
   was actually checked versus what is still a claim.

## Nodes

The scripts under `nodes/` are the executable part of this skill. Each one has
the same contract, so it can be called alone, chained, or replaced:

```
python nodes/<name>.py --input payload.json [--json]
```

| Node | Does | Standalone |
|---|---|---|
| `nodes/prune.py` | Drops branches that cannot work, keeps the rare ones | yes — needs only the branch list |
| `nodes/mapping.py` | Measures coverage, support and mismatches along three axes | yes — needs only two node sets |
| `nodes/equilibrium.py` | Spreads a bounded budget by risk and uncertainty | yes — needs only branches and a budget |
| `nodes/compose.py` | Orders the nodes into a dependency ordered plan | yes — needs only the step list |

A node returns JSON. A node never asks you to trust it; it returns the number
it computed, and the number is the claim.

## Hard rules

- Never prune a branch because it is unlikely or unfamiliar. Only prune for a
  stated reason: hard constraint violation, infeasibility, domination, a
  repeated state, or nothing left to explore.
- Never let a node stand in for a decision it did not make. "The script ran" is
  not "the question is answered".
- If a node cannot run alone, say so and fix the decomposition. A mesh of
  hidden dependencies is one procedure wearing many names.
- Thresholds are moving targets. Use the budget allocation, not a fixed cut-off
  you invented.
- Claims about how the model works internally are not part of this skill. It
  controls the procedure, not the architecture.
- The mapping tells you where the structure does not fit. Do not smooth that
  over; the mismatches are the work.

## Answer format

- **goal** and **done criteria**
- **node plan** — the nodes in order, what each produces, which script runs it
- **mapping** — coverage per axis plus the unsupported target nodes
- **budget** — how the exploration effort was split and what stayed in reserve
- **verdict** — complete, partial, needs_input, blocked, infeasible, or
  unverified, with what was actually verified
- **unknowns** — what the mesh did not answer

## References

- [references/fundamentals.md](references/fundamentals.md) — the node contract, the
  invariants every node must respect, and what the mesh is allowed to claim.
- [references/methodology.md](references/methodology.md) — the procedure in
  detail: decomposition, pruning, mapping, budget, composition, verification.
- [references/cognitive-maths.md](references/cognitive-maths.md) — latent, intent
  and structure; coverage, support and mismatches; dynamic equilibrium.
- [references/epistemology-maths.md](references/epistemology-maths.md) — evidence
  tags, invariance, falsification, and the ledger that keeps the mesh honest.
- [references/provenance.md](references/provenance.md) — where this design comes
  from, what is implemented, what is only vocabulary, and what is out of scope.
