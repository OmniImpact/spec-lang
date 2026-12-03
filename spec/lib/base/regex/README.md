# `base:regex`

Pure-Spec regular expression engine (`Arex`) with compiled pattern caching, lookaround/backreference toggles, and typed errors.

> Related guides: [Strings (`base:core`)](../core/README.md) · [Unicode (`base:unicode`)](../unicode/README.md) · [Symbol Guides (`DOCS.md`)](DOCS.md)

---

## Key Types

- [`Arex`](Arex.spec) — Regex matcher and compiler (`rCompile`, `rContains`, `rEquals`, `setFlags`, `enableLookaround`, `enableBackreference`).
- [`ArexPattern`](ArexPattern.spec) — Precompiled reusable regex pattern.
- [`RegexError`](RegexError.spec) — Typed compilation and execution error enum.
