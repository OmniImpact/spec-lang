# `specdocbrowser` Symbol Guides

Detailed usage notes and examples for `specdocbrowser`'s MVVM components.

<!-- @before specdocbrowser:viewmodel:BrowserViewModel:navigateToId -->
`navigateToId` accepts `md:<path>`, `pkg:<name>`, or `spec:<path>`, optionally suffixed with `#<anchor>`. When already viewing the same base document, it scrolls directly to `#<anchor>`.
<!-- @after specdocbrowser:viewmodel:BrowserViewModel:navigateToId -->
```spec
merge [[String]] is using: [
	['specdocbrowser', 'viewmodel', BrowserViewModel]
];

local BrowserViewModel is vm: BrowserViewModel();
vm:openProjectSync(dirPath: 'spec/lib/base/core');
vm:navigateToId(targetId: 'pkg:base:core', recordHistory: true);
vm:goBack();
```

<!-- @before specdocbrowser:index:DocParser:parseSpecFile -->
`parseSpecFile` extracts `#! Package`, class/enum/method/field signatures, `#!` / `##` docblocks, and parameter names without requiring a full compiler AST pass.

<!-- @before specdocbrowser:index:DocIndex:indexDirectory -->
`indexDirectory` loads `.specdoc.idx` (v3 binary cache) first, reuses unchanged entries by `(modifiedNs, size)`, follows relative `.md` links via BFS, and persists the updated index.

<!-- @before specdocbrowser:model:NavHistory:goBack -->
Pops the previous target from `backStack` and pushes `currentId` onto `forwardStack`, returning `''` when at the beginning of history.
<!-- @end -->
