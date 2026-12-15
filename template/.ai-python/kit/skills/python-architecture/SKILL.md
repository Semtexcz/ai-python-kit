---
name: python-architecture
description: Select or assess proportionate Python module boundaries, dependency direction, component metrics, and static import contracts. Use when adding a component, choosing modular, layered, hexagonal, or custom structure, deciding between flat and contract mode, reviewing size or complexity triggers, or fixing architecture contract failures.
---

# Python architecture

Use the shared [design and architecture card](../../engineering/tasks.md#design-and-architecture). For structural review, open the optional [modularity skill](../../engineering/skills/reviewing-code-modularity-skill/SKILL.md).

## Selection

1. Read `[architecture]` and `[review]` in `.ai-python/policy.toml` and the reference document it names.
2. Map the actual modules. Do not invent modules to satisfy a label or a line trigger.
3. Choose `modular` for independent cohesive components, `layered` for an explicit presentation/application/domain direction, `hexagonal` for an independent domain with ports and adapters, or `custom` for a documented project-specific boundary.
4. Use `graph = "flat"` only when no internal boundary is intended and the package has at most one immediate importable production child excluding `__init__.py`. Record the reason in the reference.
5. Otherwise use `contracts` and at least one meaningful Import Linter contract.

## Contracts

Edit `.ai-python/config/importlinter.ini` and keep the root package aligned with policy. Use `layers`, `forbidden`, `independence`, `protected`, or `acyclic_siblings` as appropriate. Preserve the intended direction of existing modules.

Run the architecture and metrics stages through the unified check. Add both positive and negative fixtures when changing a contract: a valid edge must pass, and a direct or transitive forbidden edge must fail. For flat mode, verify that a second importable sibling makes policy validation fail rather than silently skipping the contract.

## Component metrics and review

Treat size and complexity triggers as signals, not verdicts. Inspect responsibilities, cohesion, public surface, dependency direction, runtime coupling, state transitions and size trends alongside the metric. For substantial growth or repeated local patches, compare cohesive decomposition and simplification with existing alternatives before adding another mechanism; record why the design is proportionate to supported use cases.

Keep a cohesive component above a review trigger when its responsibility is one bounded concern and a split would only create coupled fragments. Reject mechanical splitting: two smaller modules that share private mutable state or require lock-step edits have not reduced complexity. No universal architecture or added indirection is required merely to satisfy a number. Use [ENG-ARCH-01](../../engineering/requirements.md#eng-arch-01), [ENG-DES-01](../../engineering/requirements.md#eng-des-01) and [ENG-QUAL-01](../../engineering/requirements.md#eng-qual-01).

## Review

Inspect Python runtime imports, callbacks, dependency injection, and configuration-based coupling alongside the static graph. Check the project map against actual packaging and entry points.

## Example

Positive: domain code imports a port interface; the adapter implements it; the composition root wires the concrete adapter; the forbidden contract rejects a domain import of the adapter. A justified cohesive parser slightly above the line trigger keeps its boundary with a recorded review disposition.

Negative: adding empty `domain/` and `infrastructure/` packages to a small script, splitting a 500-line state machine into two 250-line modules that share private state and call each other, or deleting a contract because a new import violates its direction.
