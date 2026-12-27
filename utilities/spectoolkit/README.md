# SpecToolkit

A native Suit GUI developer toolkit for Spec projects, built on `base:suit`, `base:scrap`, `base:wardrobe`, `base:data`, `base:sys`, `base:tooling:lint`, and `base:tooling:unit`.

Point `spectoolkit` at any Spec project directory (such as `spec/`) to browse `.spec` docblocks, package `README.md` overviews, `DOCS.md` symbol guides, and linked Markdown documents, run live `speclint` static analysis, and execute `specunit` test suites from one searchable desktop app.

---

## Architecture (CIMV)

- **`src/SpecToolkit.spec`** — Thin composition root wiring `Cli` → `BrowserCoordinator` → `BrowserView` → `SuitApp`.
- **`src/model/`** (`spectoolkit:model`) — [`DocSymbol`](src/model/DocSymbol.spec), [`DocFileEntry`](src/model/DocFileEntry.spec), [`DocPackage`](src/model/DocPackage.spec), [`NavHistory`](src/model/NavHistory.spec), [`DocTabKind`](src/model/DocTabKind.spec), [`DocTabState`](src/model/DocTabState.spec), [`SearchHitKind`](src/model/SearchHitKind.spec), [`SearchHit`](src/model/SearchHit.spec), [`SearchResultBatch`](src/model/SearchResultBatch.spec), [`SuiteDocSummary`](src/model/SuiteDocSummary.spec), [`UnitDiscoveryBatch`](src/model/UnitDiscoveryBatch.spec), [`UnitProgressEvent`](src/model/UnitProgressEvent.spec), [`UnitProgressKind`](src/model/UnitProgressKind.spec), and [`UnitRunRequest`](src/model/UnitRunRequest.spec).
- **`src/index/`** (`spectoolkit:index`) — [`DocParser`](src/index/DocParser.spec), [`DocIndex`](src/index/DocIndex.spec), [`DocIndexCache`](src/index/DocIndexCache.spec) (`.specdoc.idx` v4 binary cache), [`DocMarkdownRenderer`](src/index/DocMarkdownRenderer.spec), [`DocSearcher`](src/index/DocSearcher.spec), [`DocSearchRanker`](src/index/DocSearchRanker.spec), and [`DocTreeBuilder`](src/index/DocTreeBuilder.spec).
- **`src/util/`** (`spectoolkit:util`) — [`BrowserIcons`](src/util/BrowserIcons.spec), [`BrowserStrings`](src/util/BrowserStrings.spec), [`RecentHistoryStore`](src/util/RecentHistoryStore.spec) (`AppConfig`-backed MRU), and [`SettingsStore`](src/util/SettingsStore.spec).
- **`src/coordinator/`** (`spectoolkit:coordinator`) — [`BrowserCoordinator`](src/coordinator/BrowserCoordinator.spec), [`IBrowserHost`](src/coordinator/interfaces/IBrowserHost.spec), [`NoOpBrowserHost`](src/coordinator/NoOpBrowserHost.spec), [`LintAnalysisCoordinator`](src/coordinator/LintAnalysisCoordinator.spec), and [`TestRunnerCoordinator`](src/coordinator/TestRunnerCoordinator.spec).
- **`src/view/`** (`spectoolkit:view`) — [`BrowserView`](src/view/BrowserView.spec), [`BrowserMenuBar`](src/view/BrowserMenuBar.spec), [`BrowserWorkers`](src/view/BrowserWorkers.spec), [`DocTabsHost`](src/view/DocTabsHost.spec), [`WelcomeView`](src/view/WelcomeView.spec), [`SearchCardView`](src/view/SearchCardView.spec), [`SearchResultsTabView`](src/view/SearchResultsTabView.spec), [`LintAnalysisTabView`](src/view/LintAnalysisTabView.spec), [`TestRunnerTabView`](src/view/TestRunnerTabView.spec), [`UnitWorkerListener`](src/view/UnitWorkerListener.spec), and [`MultiCheckDropdown`](src/view/MultiCheckDropdown.spec) (uses the shared `base:wardrobe:AboutDialog`).

---

## Documentation Model

1. **`README.md` (Package-Level Overview)**
   Each directory's `README.md` provides the package introduction and key types. Relative Markdown links from `README.md` and `DOCS.md` (such as `STYLE-GUIDE.md` or subpackages) are discovered and indexed automatically. If a `.md` file starts with a `# ` heading, that title is shown in the sidebar tree.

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
bin/specbuild utilities/spectoolkit/spectoolkit.json

# Run interactively (or pass --dir=spec)
bin/spectoolkit

# Run SpecUnit test suite
bin/specunit --spec=bin/spec --tests=utilities/spectoolkit/tests
```
