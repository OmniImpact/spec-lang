# `base:cli`

Manifest-driven command-line argument parser supporting flags, typed getters, positionals, and automatic `--help` generation.

> Related guides: [System I/O (`base:sys`)](../sys/README.md) · [JSON (`base:data`)](../data/README.md) · [Symbol Guides (`DOCS.md`)](DOCS.md)

---

## Key Types

- [`Cli`](Cli.spec) — Parses `CliArgs` against an optional `cli.json` schema (`parse`, `parseOrExit`, `getString`, `getInt`, `getBool`, `getList`, `positionals`, `formatHelp`).
- [`CliOption`](CliOption.spec) — Individual option descriptor (long/short flags, type, default, description).
