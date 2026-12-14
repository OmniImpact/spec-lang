# Agentic Development with Spec

Spec includes a default `AGENTS.md` and companion reference documents designed to help coding agents write idiomatic, clean, well-tested Spec code out of the box.

Anyone using an AI coding agent to develop in Spec is encouraged to copy `AGENTS.md` and the relevant companion documents into their own repository as a starting baseline and tailor them to their project.

## Provided Reference Files

- **`AGENTS.md`** — Auto-discovered workspace ruleset enforcing Spec-only implementation, clean architecture, `speclint`/`specunit` verification, and concise communication.
- **[KNOWLEDGE-SPEC.md](KNOWLEDGE-SPEC.md)** — Compact language, type system, control-flow, and standard library reference.
- **[ARCHITECTURE-SPEC.md](ARCHITECTURE-SPEC.md)** — Official **CIMV** (Coordinator–Interface–Model–View) standard for Spec applications (GUI, TUI, CLI, and services).
- **[SPEC-DEBUGGING.md](SPEC-DEBUGGING.md)** — Spec's debugging toolchain (`--debug`, `base:tooling:debug`, `support/spec-gdb.py`) and crash-triage workflow.
- **[docs/STYLE-GUIDE.md](docs/STYLE-GUIDE.md)** — Formatting, naming, SpecDoc, and linter conventions.
- **[KNOWLEDGE-SPECDEV.md](KNOWLEDGE-SPECDEV.md)** — Compiler internals, bootstrap ratchet, `speclint`, and `SpecUnit` test writing, grouping, and scoping (primarily for compiler and tooling contributors).
- **[.agents/skills/spec-arch-review/SKILL.md](.agents/skills/spec-arch-review/SKILL.md)** & **[.agents/hooks.json](.agents/hooks.json)** — Two-tier Spec architecture/lint review skill and hook configuration (`spechook`).

## Using in Your Own Project

The easiest way to set up a standalone project with all agentic files pre-configured is `specinit --agentic`:

```bash
specinit my_app --agentic          # or: specinit --gui my_gui --agentic
```

This copies `AGENTS.md` (with a `## Standard Library Location` pointing to your installed `stdlib/src`), `KNOWLEDGE-SPEC.md`, `KNOWLEDGE-SPECDEV.md`, `ARCHITECTURE-SPEC.md`, `SPEC-DEBUGGING.md`, `docs/STYLE-GUIDE.md`, and `.agents/` (`spec-arch-review` skill + hooks).

Or copy them manually:
1. Copy `AGENTS.md`, `KNOWLEDGE-SPEC.md`, `ARCHITECTURE-SPEC.md`, `SPEC-DEBUGGING.md`, and `docs/STYLE-GUIDE.md` into your project (include `KNOWLEDGE-SPECDEV.md` if working on compiler/tooling internals).
2. Update `AGENTS.md` with the path to your installed `stdlib/src` (`~/.local/share/spec/stdlib/src`) if needed.
3. Add any project-specific domain rules, build manifests, or test commands underneath the baseline rules.
