# AGENTS.md

## Required References
Read the relevant document before starting work:
- `KNOWLEDGE-SPEC.md` — Spec language syntax, types, stdlib, and idioms.
- `KNOWLEDGE-SPECDEV.md` — Compiler internals, bootstrap ratchet, `speclint`, and `SpecUnit` test writing, grouping, and scoping.
- `ARCHITECTURE-SPEC.md` — Official CIMV (Coordinator–Interface–Model–View) standard for Spec applications (GUI, TUI, CLI, and services).
- `docs/STYLE_GUIDE.md` — Formatting, naming, SpecDoc, and linter rules.

## Project & Architecture
- Use only Spec; do not rely on other languages or add external frameworks.
- Enforce clean architecture: follow CIMV (`ARCHITECTURE-SPEC.md`) strictly. Views/boundaries must contain zero logic, zero state branching, and zero domain I/O.
- No magic: keep control flow, data flow, ownership, and dependencies explicit and predictable.
- Implement completely: no shortcuts, no stubs, no half-measures, no silent fallbacks.

## Implementation Rules
- Do not make assumptions; ask when requirements are ambiguous.
- Implement only what was requested.
- Prefer simple, minimalist, reliable code with fewer edge cases over premature optimization.
- Use hard tabs exclusively; keep variable names short and clear.
- Avoid recursion and reflection unless necessary or explicitly requested.
- Follow all rules in `docs/STYLE_GUIDE.md` and `KNOWLEDGE-SPEC.md`.

## Cleanup & Verification
- Combine repeated or similar code into shared functions; split long or complex functions into smaller ones.
- Document newly added functions when sibling functions are documented; update documentation whenever function arguments change.
- When fixing an edge case, audit other call sites where the same edge case may occur.
- Verify touched files with `bin/speclint` (0 warnings, 0 notices) and run relevant `bin/specunit` groups/scopes (and full `bin/specunit -t .` before final completion).

## Process & Communication
- Give frequent, brief status updates during multi-step work.
- Keep responses and summaries short, direct, and concise.
- Use neutral, objective language and ratings when evaluating code or designs; avoid hype, filler, or flattery.
- Set short timeouts/notifications when running background commands or processes so hangs are caught early and terminated.
- If you repeat a response without making progress, STOP.
