# `spectoolkit` Symbol Guides

Detailed usage notes and examples for `spectoolkit`'s MVVM components.

<!-- @before spectoolkit:coordinator:BrowserCoordinator:navigateToId -->
`navigateToId` accepts `md:<path>`, `pkg:<name>`, or `spec:<path>`, optionally suffixed with `#<anchor>`. When already viewing the same base document, it scrolls directly to `#<anchor>`.
<!-- @after spectoolkit:coordinator:BrowserCoordinator:navigateToId -->
```spec
merge [[String]] is using: [
	['spectoolkit', 'coordinator', BrowserCoordinator]
];

local BrowserCoordinator is vm: BrowserCoordinator();
vm:openProjectSync(dirPath: 'stdlib/src/base/core');
vm:navigateToId(targetId: 'pkg:base:core', recordHistory: true);
vm:goBack();
```

<!-- @before spectoolkit:index:DocParser:parseSpecFile -->
`parseSpecFile` extracts `#! Package`, class/enum/method/field signatures, `#!` / `##` docblocks, and parameter names without requiring a full compiler AST pass.

<!-- @before spectoolkit:index:DocIndex:indexDirectory -->
`indexDirectory` loads `.specdoc.idx` (v4 binary cache) first, reuses unchanged entries by `(modifiedNs, size)`, follows relative `.md` links via BFS, and persists the updated index.

<!-- @before spectoolkit:model:NavHistory:goBack -->
Pops the previous target from `backStack` and pushes `currentId` onto `forwardStack`, returning `''` when at the beginning of history.
<!-- @end -->
