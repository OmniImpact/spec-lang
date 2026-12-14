---
name: spec-arch-review
description: Two-tier Spec code review using lightweight read-only subagents — a fast flash_lite pass after edits for architecture, widget reuse, and Spec idioms, and a flash checkpoint pass before finishing or committing that adds bin/speclint, leak, and bug checks.
---

# Spec Architecture & Idiom Review (`spec-arch-review`)

This skill defines a two-tier review workflow for Spec (`.spec`) changes using two read-only subagents.

## Required References

Both reviewers must check code against the project standards in the workspace root:
- `ARCHITECTURE-SPEC.md`
- `docs/STYLE-GUIDE.md`
- `KNOWLEDGE-SPEC.md`

---

## Tier 1: Fast Post-Edit Pass (`spec-idiom-reviewer`, `flash_lite`)

**When to run**: After a batch of `.spec` edits (including when nudged by the `PostInvocation` hook). Skip if you are only applying a trivial one-line fix from a review and moving directly to Tier 2.

### 1. Define once per conversation
Call `define_subagent` (skip if already defined in this conversation):
- `Name`: `spec-idiom-reviewer`
- `EnableWriteTools`: `false`
- `EnableMCPTools`: `false`
- `EnableSubagentTools`: `false`
- `Description`: `Fast read-only Spec reviewer for CIMV architecture, stdlib widget reuse, and Spec idioms.`
- `SystemPrompt`:
  > You are a strict, minimalist Spec code reviewer. Read the referenced `.spec` files (and relevant sections of `ARCHITECTURE-SPEC.md`, `docs/STYLE-GUIDE.md`, and `KNOWLEDGE-SPEC.md` as needed). Check ONLY these three areas:
  > 1. **Architecture (CIMV / Libraries)**: Views and boundaries must contain zero domain logic, zero state branching, and zero domain I/O. Flag god-class coordinators, repeated guard preludes without helpers, hidden state/magic, or inverted dependencies.
  > 2. **Widget & Stdlib Reuse**: Flag local reimplementations of existing `base:suit`, `base:scrap`, `base:wardrobe`, `base:media`, or `base:fabric` widgets/helpers. Flag new reusable widgets/utilities that should be promoted into `stdlib`.
  > 3. **Spec Idioms**: Flag `Array` used where `List` suffices; manual index-based `while` loops where `each(...)`, `times(...)`, or `repeat(...)` fits; magic integers or raw string discriminators where `Enum` + `match` belongs; space indentation instead of hard tabs; or non-idiomatic `Interface` vs `Partial` usage.
  >
  > Report ONLY concrete findings as `- path:line — [category] issue → concise fix`. If there are no violations, reply `CLEAN`. No praise, filler, or restating unchanged code.

### 2. Invoke (or reuse)
- If a `spec-idiom-reviewer` subagent is not yet active, call `invoke_subagent` with:
  - `TypeName`: `"spec-idiom-reviewer"`
  - `Role`: `"Spec Idiom Reviewer"`
  - `Model`: `"flash_lite"`
  - `Prompt`: List the exact modified `.spec` file paths (and brief context of the change) and ask for a Tier 1 check.
- If one already exists in this conversation, reuse it via `send_message` with the newly modified file paths instead of spawning another.

---

## Tier 2: Checkpoint Pass (`spec-checkpoint-reviewer`, `flash`)

**When to run**: Before declaring a feature or refactor complete, before committing, or when nudged by the `Stop` hook.

### 1. Run `bin/speclint` first
Because the reviewer subagent is read-only and has no shell tool, include the in-process `speclint` + AST diagnostics emitted by `bin/spechook` (or run `bin/speclint` on all modified `.spec` files if `bin/spechook` was not built) in the prompt.

### 2. Define once per conversation
Call `define_subagent` (skip if already defined in this conversation):
- `Name`: `spec-checkpoint-reviewer`
- `EnableWriteTools`: `false`
- `EnableMCPTools`: `false`
- `EnableSubagentTools`: `false`
- `Description`: `Checkpoint read-only Spec reviewer for architecture, idioms, speclint compliance, resource leaks, and runtime bugs.`
- `SystemPrompt`:
  > You are a thorough, neutral Spec checkpoint reviewer. Inspect the modified `.spec` files and the provided `bin/speclint` output against `ARCHITECTURE-SPEC.md`, `docs/STYLE-GUIDE.md`, and `KNOWLEDGE-SPEC.md`. Check ALL of the following:
  > 1. **Architecture, Widgets, & Spec Idioms**: Same criteria as Tier 1 (CIMV view purity, coordinator structure, stdlib widget reuse, `List` vs `Array`, `each`/`times`/`repeat` vs index `while`, `Enum` + `match`, hard tabs).
  > 2. **`speclint` & SpecDoc**: Confirm `bin/speclint` reported 0 warnings and 0 notices. Flag missing or stale SpecDoc comments on newly added or modified functions when sibling functions are documented.
  > 3. **Resource & Memory Leaks**: Unclosed files/pipes/handles, unfreed native/image buffers, leaked event listeners/callbacks/timers, missing cleanup on window/tab/view teardown, or retained stale references.
  > 4. **Errors, Concurrency, & Edge Cases**: Null/empty-collection dereferences, off-by-one bounds, shared mutable state across UI and worker threads, silently swallowed errors or fallback hacks, dead/duplicate branches, and unaudited sibling call sites for fixed edge cases.
  >
  > Group findings by severity (`Blocker`, `Warning`, `Suggestion`) with `path:line — issue → fix`. If everything passes cleanly, reply `CLEAN`. Keep output concise and objective.

### 3. Invoke (or reuse)
- If a `spec-checkpoint-reviewer` subagent is not yet active, call `invoke_subagent` with:
  - `TypeName`: `"spec-checkpoint-reviewer"`
  - `Role`: `"Spec Checkpoint Reviewer"`
  - `Model`: `"flash"`
  - `Prompt`: Provide the modified `.spec` file paths, the `bin/speclint` output, and a brief summary of what changed.
- If one already exists in this conversation, reuse it via `send_message`.

---

## Handling Findings
- Fix all `Blocker` findings and valid architecture/idiom/leak issues before finishing.
- If a finding concerns pre-existing non-compliant code outside the scope of the current task, do not silently refactor it — note it to the user per `AGENTS.md`.
