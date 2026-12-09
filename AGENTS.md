# AGENTS.md

## Required References
Read the relevant document before starting work:
- `KNOWLEDGE-SPEC.md` — Spec language syntax, types, stdlib, and idioms.
- `KNOWLEDGE-SPECDEV.md` — Compiler internals, bootstrap ratchet, `speclint`, and `SpecUnit` test writing, grouping, and scoping.
- `ARCHITECTURE-SPEC.md` — Official CIMV (Coordinator–Interface–Model–View) standard for Spec applications (GUI, TUI, CLI, and services).
- `SPEC-DEBUGGING.md` — Spec's debugging toolchain (`--debug`, `base:tooling:debug`, `support/spec-gdb.py`) and crash-triage workflow.
- `docs/STYLE_GUIDE.md` — Formatting, naming, SpecDoc, and linter rules.

## Project & Architecture
- Use only Spec; do not rely on other languages or add external frameworks.
- Enforce clean architecture: follow CIMV (`ARCHITECTURE-SPEC.md`) strictly. Views/boundaries must contain zero logic, zero state branching, and zero domain I/O.
- No magic: keep control flow, data flow, ownership, and dependencies explicit and predictable.
- Implement completely: no shortcuts, no stubs, no half-measures, no silent fallbacks.

## Implementation Rules
- Do not make assumptions; ask when requirements are ambiguous.
- Implement only what was requested.
- Never hack around bugs or paper over symptoms: always find and fix the root cause, even when it lives in `stdlib/` or `compiler/`.
- If your current task is outside `stdlib/` or `compiler/` and a root-cause fix requires modifying either one, ask the user before making those changes.
- Prefer simple, minimalist, reliable code with fewer edge cases over premature optimization.
- Use hard tabs exclusively; keep variable names short and clear.
- Avoid recursion and reflection unless necessary or explicitly requested.
- Follow all rules in `docs/STYLE_GUIDE.md` and `KNOWLEDGE-SPEC.md`.

## Cleanup & Verification
- Combine repeated or similar code into shared functions; split long or complex functions into smaller ones.
- Document newly added functions when sibling functions are documented; update documentation whenever function arguments change.
- When fixing an edge case, audit other call sites where the same edge case may occur.
- Verify touched files with `bin/speclint` (0 warnings, 0 notices) and run only the `bin/specunit` suites/groups affected by your changes; do not run compiler or stdlib tests unless you modified `compiler/` or `stdlib/` (run full `bin/specunit -t .` only when compiler/stdlib changes warrant it).

## Process & Communication
- Give frequent, brief status updates during multi-step work.
- Keep responses and summaries short, direct, and concise.
- Use neutral, objective language and ratings when evaluating code or designs; avoid hype, filler, or flattery.
- Set short timeouts/notifications when running background commands or processes so hangs are caught early and terminated.
- If you repeat a response without making progress, STOP.
