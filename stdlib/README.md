# Spec Standard Library (`stdlib/src`)

The Spec standard library is implemented in pure Spec on top of `base:sysinternal` and organized under [`base`](src/base/README.md).

## Packages

- **[`base`](src/base/README.md)**: Core types, collections, data formats, math and cryptography, networking, structured concurrency, terminal UI, audio, opt-in media codecs, and the Suit desktop GUI stack.

## Documentation Layout

Each package directory under `stdlib/src` provides:

- **`README.md`**: Package overview, key types, and getting-started examples.
- **`DOCS.md`**: Symbol-level guides and runnable examples anchored with `<!-- @before ... -->` / `<!-- @after ... -->`.
- **`.spec` files**: Inline `#!` and `##` SpecDoc API comments on classes, enums, fields, and functions.
