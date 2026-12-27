# Specifide (`specifide`)

Specifide — the Spec IDE, built with Spec's `base:suit`, `base:scrap`, `base:stitch`, and `base:wardrobe` GUI stack using strict CIMV architecture.

## Features

- **Project Explorer, Editor & Terminals**: Multi-tab code editor with syntax highlighting, find/replace, undo history, build/run/debug panels, and built-in terminals.
- **Integrated Lint (`LintView`)**: Filter lint issues by rule, file, or severity, with side-by-side before/after auto-fix diff previews (**Apply Fix** / **Dismiss**).
- **Integrated Tests (`TestsView`)**: Live compile and run progress across test suites, with suite summaries, pass/fail-colored expandable results, and test descriptions.
- **Docs Browser (`DocIndexer`)**: Fast indexed documentation search with a cached index that updates automatically when files change.

## Build & Run

```bash
bin/specbuild utilities/specifide/specifide.json
./bin/specifide
```

## Run Tests

```bash
bin/specunit -t utilities/specifide/tests
```
