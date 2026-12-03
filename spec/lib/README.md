# Spec Standard Library (`spec/lib`)

The Spec standard library is implemented in pure Spec on top of `base:sysinternal` and organized under [`base`](base/README.md).

## Packages

- **[`base`](base/README.md)** — Core types, collections, data formats, math & cryptography, networking, structured concurrency, terminal UI, audio, and the Suit2 desktop GUI stack.

## Documentation Layout

Each package directory under `spec/lib` provides:

- **`README.md`** — Package overview, key types, and getting-started examples.
- **`DOCS.md`** — Symbol-level guides and runnable examples anchored with `<!-- @before ... -->` / `<!-- @after ... -->`.
- **`.spec` files** — Inline `#!` and `##` SpecDoc API comments on classes, enums, fields, and functions.
