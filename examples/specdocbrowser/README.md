# SpecDocBrowser

A native GUI documentation browser for Spec projects, built on `base:suit`, `base:scrap`, `base:wardrobe`, `base:data`, and `base:sys`.

Point `specdocbrowser` at any Spec project directory (such as `spec/`) to index `.spec` docblocks, package `README.md` overviews, `DOCS.md` symbol guides, and linked Markdown documents into a unified, searchable browser.

---

## Architecture (MVVM)

- **`src/SpecDocBrowser.spec`** — Thin composition root wiring `Cli` → `BrowserViewModel` → `BrowserView` → `SuitApp`.
- **`src/model/`** (`specdocbrowser:model`) — [`DocSymbol`](src/model/DocSymbol.spec), [`DocFileEntry`](src/model/DocFileEntry.spec), [`DocPackage`](src/model/DocPackage.spec), and [`NavHistory`](src/model/NavHistory.spec).
- **`src/index/`** (`specdocbrowser:index`) — [`DocParser`](src/index/DocParser.spec) (`.spec` `#!` / `##` docblocks, `paramNames`, `DOCS.md` anchors, primary headers, Markdown links) and [`DocIndex`](src/index/DocIndex.spec) (BFS link-following, `.specdoc.idx` binary cache via `BinaryWriter`/`BinaryReader`, `FileWatcher` live updates, cross-reference resolution, and Markdown synthesis).
- **`src/util/`** (`specdocbrowser:util`) — [`BrowserIcons`](src/util/BrowserIcons.spec), [`BrowserStrings`](src/util/BrowserStrings.spec), and [`RecentHistoryStore`](src/util/RecentHistoryStore.spec) (`AppConfig`-backed 10-entry MRU).
- **`src/viewmodel/`** (`specdocbrowser:viewmodel`) — [`BrowserViewModel`](src/viewmodel/BrowserViewModel.spec) managing state emitters, navigation history, search, link resolution, and indexing lifecycle without widget dependencies.
- **`src/view/`** (`specdocbrowser:view`) — Pure views: [`BrowserView`](src/view/BrowserView.spec), [`BrowserMenuBar`](src/view/BrowserMenuBar.spec), and [`AboutDialogView`](src/view/AboutDialogView.spec).

---

## Documentation Model

1. **`README.md` (Package-Level Overview)**
   Each directory's `README.md` provides the package introduction and key types. Relative Markdown links from `README.md` and `DOCS.md` (such as `STYLE_GUIDE.md` or subpackages) are followed via BFS during indexing. If a `.md` file's first line is a `# ` primary header, that title is used in the tree.

2. **`DOCS.md` (Namespaced & Symbol-Level Guides)**
   `DOCS.md` holds detailed narrative notes and runnable examples keyed to specific symbols via Markdown-safe HTML comment anchors:

```markdown
<!-- @before base:data:Json:parseObjectText -->
Detailed notes shown immediately *before* `Json:parseObjectText`.
<!-- @after base:data:Json:parseObjectText -->
Extended example shown immediately *after* `Json:parseObjectText`.
<!-- @end -->
```

3. **`.spec` `#!` & `##` Doc Comments**
   Concise docblocks attached to classes, enums, methods, and fields supply signatures and API summaries. `[Symbol]` / `[package:Class]` cross-references resolve to clickable links, and `[paramName]` argument references render as monospace pills that highlight the parameter in the signature on hover.

---

## Build, Run & Test

```bash
# Build debug binary
bin/specbuild examples/specdocbrowser/specdocbrowser.json

# Run interactively (or pass --dir=spec)
bin/specdocbrowser

# Run SpecUnit test suite
bin/specunit --spec=bin/spec --tests=examples/specdocbrowser/tests
```
