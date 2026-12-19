# Specifide (`specifide`)

Specifide — the Spec IDE, built with Spec's `base:suit`, `base:scrap`, `base:stitch`, and `base:wardrobe` GUI stack using strict CIMV architecture.

## Features

- **Project Explorer, Editor & Terminals**: Multi-tab code editor with syntax highlighting, find/replace, undo history, build/run/debug panels, and background parser/PTY terminals.
- **Integrated Lint (`LintView`)**: Multi-facet rule and file `MultiCheckDropdown` filters plus severity toggles, with a side-by-side synced-scroll before/after auto-fix diff preview (**Apply Fix** / **Dismiss**).
- **Integrated Tests (`TestsView`)**: Live compile/run progress across `SpecUnit` suites, suite-level `#!` doc summaries, and pre-expanded pass/fail-tinted `Accordion` test case results with extracted method docstrings.
- **Docs Browser (`DocIndexer`)**: Persistent `.specifide-docs.idx` binary cache (`modifiedNs` + `size` validation) and weighted multi-token search ranking via `DocSearchRanker`.

## Build & Run

```bash
bin/specbuild utilities/specifide/specifide.json
./bin/specifide
```

## Run Tests

```bash
bin/specunit -t utilities/specifide/tests
```
