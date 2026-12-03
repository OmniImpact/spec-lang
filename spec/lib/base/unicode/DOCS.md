# `base:unicode` Symbol Guides

<!-- @before base:unicode:Unicode -->
Provides Unicode codepoint classification, case mapping, and UTF-8 helpers for text processing and lexers.
<!-- @after base:unicode:Unicode -->
```spec
merge [[String]] is using: [
	['base', 'unicode', as Unicode()]
];

local Int is runes: 'Spec 🚀':runeCount();
```
<!-- @end -->
