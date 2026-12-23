# AGENTS.md

## Required References
Read the relevant document before starting work:
- `KNOWLEDGE-SPEC.md` — Spec language syntax, types, stdlib, and idioms.
- `KNOWLEDGE-SPECDEV.md` — Compiler internals, bootstrap ratchet, `speclint`, and `SpecUnit` test writing, grouping, and scoping.
- `ARCHITECTURE-SPEC.md` — Official Spec software architecture standard: CIMV for applications (GUI, TUI, CLI, services) and architecture patterns for libraries and utilities. **MUST be referenced before any code architecture or design work.**
- `SPEC-DEBUGGING.md` — Spec's debugging toolchain (`bin/specdbg`, `--debug`, `base:tooling:debug`, `support/spec-gdb.py`) and crash-triage workflow.
- `docs/STYLE-GUIDE.md` — Formatting, naming, API design conventions, SpecDoc, and linter rules. **MUST be followed for all Spec code.**

## Project & Architecture
- Use only Spec; do not rely on other languages or add external frameworks.
- Enforce clean architecture: consult and follow `ARCHITECTURE-SPEC.md` for **all** code architecture and design — CIMV strictly for applications (Views/boundaries must contain zero logic, zero state branching, and zero domain I/O), and Sections 7–9 for libraries and utilities.
- Strictly follow `docs/STYLE-GUIDE.md` for all formatting, naming, API design (`Interface` vs. `Partial`, `Enum`s, shallow dependencies), and SpecDoc conventions.
- **Non-compliant existing code**: If an existing library, utility, or application violates `ARCHITECTURE-SPEC.md` or `docs/STYLE-GUIDE.md`:
  - **Do not** make unrequested summary refactors; instead, consistently flag the specific violations and advise refactoring.
  - **Push back before building on top of it**: If a requested new feature relies deeply on non-compliant code, **stop before implementing**, explain the concrete violations, and recommend refactoring the underlying library, utility, or app first. Proceed without refactoring only after an **explicit user override**.
- No magic: keep control flow, data flow, ownership, and dependencies explicit and predictable.
- Implement completely: no shortcuts, no stubs, no half-measures, no silent fallbacks.

## Implementation Rules
- Do not make assumptions; ask when requirements are ambiguous.
- Implement only what was requested.
- Never hack around bugs or paper over symptoms: always find and fix the root cause, even when it lives in `stdlib/` or `compiler/`.
- Never perpetuate historic workarounds or add to hardcoded exemption lists when an accurate, general root-cause fix exists.
- If your current task is outside `stdlib/` or `compiler/` and a root-cause fix requires modifying either one, ask the user before making those changes.
- Prefer simple, minimalist, reliable code with fewer edge cases over premature optimization.
- Use hard tabs exclusively; keep variable names short and clear.
- Avoid recursion and reflection unless necessary or explicitly requested.
- **Use `bin/specdbg` first when debugging**: When triaging crashes, segfaults, hangs, or runtime failures, always run `bin/specdbg` first (see `SPEC-DEBUGGING.md`) before dropping to raw `gdb`, `lldb`, or ad-hoc prints.
- Follow all rules in `docs/STYLE-GUIDE.md` and `KNOWLEDGE-SPEC.md`.

## Cleanup & Verification
- Combine repeated or similar code into shared functions; split long or complex functions into smaller ones.
- Document newly added functions when sibling functions are documented; update documentation whenever function arguments change.
- When fixing an edge case, audit other call sites where the same edge case may occur.
- Verify touched files with `bin/speclint` (0 warnings, 0 notices) and run only the `bin/specunit` suites/groups affected by your changes; do not run compiler or stdlib tests unless you modified `compiler/` or `stdlib/` (run full `bin/specunit -t .` only when compiler/stdlib changes warrant it).
- Follow the `spec-arch-review` skill (`.agents/skills/spec-arch-review/SKILL.md`) for `.spec` changes: run the `flash_lite` idiom/architecture reviewer after edit batches and the `flash` checkpoint reviewer (with `bin/speclint` output, leak, and bug checks) before finishing or committing.

## Process & Communication
- Give frequent, brief status updates during multi-step work.
- Keep responses and summaries short, direct, and concise.
- Use neutral, objective language and ratings when evaluating code or designs; avoid hype, filler, or flattery.
- Set short timeouts/notifications when running background commands or processes so hangs are caught early and terminated.
- If you repeat a response without making progress, STOP.
