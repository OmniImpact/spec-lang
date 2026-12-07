# `base:wardrobe:highlighter` Symbol Guides

<!-- @before base:wardrobe:highlighter:SyntaxTheme:fromSuitTheme -->
Derives light- or dark-adapted syntax colors from any `base:suit:Theme` preset or custom theme.
<!-- @after base:wardrobe:highlighter:SyntaxTheme:fromSuitTheme -->
```spec
merge [[String]] is using: [
	['base', 'fabric', ThemePreset],
	['base', 'suit', Theme],
	['base', 'wardrobe', 'highlighter', SyntaxTheme]
];

local Theme is t: Theme();
t:applyPreset(preset: ThemePreset:DARK);
local SyntaxTheme is syn: SyntaxTheme:fromSuitTheme(t: t);
```
<!-- @end -->

<!-- @before base:wardrobe:highlighter:Highlighter:matchesExtension -->
Checks whether a lowercased file path matches one of the highlighter's supported source extensions (`.spec`, `.c`, `.py`, `.md`, etc.).
<!-- @after base:wardrobe:highlighter:Highlighter:matchesExtension -->
```spec
local HighlighterSpec is hl: HighlighterSpec();
if({ hl:matchesExtension(lowPath: 'src/main.spec') }, {
	local String is lang: hl:languageId();
});
```
<!-- @end -->

<!-- @before base:wardrobe:highlighter:Highlighter -->
`Highlighter` is the base class for pluggable syntax highlighters used by `CodeEditorView` (`languageId`, `displayName`, `matchesExtension`, `clone`, and line-tokenization/painting helpers).
<!-- @after base:wardrobe:highlighter:Highlighter -->
```spec
local HighlighterSpec is hl: HighlighterSpec();
local String is lang: hl:languageId();
```

<!-- @before base:wardrobe:highlighter:CodeHighlighter -->
`CodeHighlighter` is the data-driven base highlighter for C-family and scripting languages, parameterized by keyword sets, comment delimiters, string quotes, and number rules.
<!-- @after base:wardrobe:highlighter:CodeHighlighter -->
```spec
# Subclass CodeHighlighter for brace/keyword-based languages.
```

<!-- @before base:wardrobe:highlighter:MarkupHighlighter -->
`MarkupHighlighter` is the data-driven base highlighter for tag-based markup languages ([HighlighterHtml], [HighlighterXml]).
<!-- @after base:wardrobe:highlighter:MarkupHighlighter -->
```spec
# Subclass MarkupHighlighter for angle-bracket tag languages.
```

<!-- @before base:wardrobe:highlighter:SyntaxTheme -->
`SyntaxTheme` maps semantic token kinds (keyword, type, string, comment, number, operator) to `Color` values, or derives a matching palette via `SyntaxTheme:fromSuitTheme`.
<!-- @after base:wardrobe:highlighter:SyntaxTheme -->
```spec
local SyntaxTheme is st: SyntaxTheme:fromSuitTheme(t: theme);
```

<!-- @before base:wardrobe:highlighter:HighlighterSpec -->
`HighlighterSpec` highlights Spec (`.spec`) source files, including `#` comments, `'...'`/`"..."`/`'''...'''`/```` ```...``` ```` strings, numeric literals (including `0x`/`0b`/`0o` and `_` separators), keywords, and PascalCase type names.
<!-- @after base:wardrobe:highlighter:HighlighterSpec -->
```spec
local HighlighterSpec is hl: HighlighterSpec();
```

<!-- @before base:wardrobe:highlighter:HighlighterC -->
`HighlighterC` highlights C and C++ source files (`.c`, `.h`, `.cpp`, `.hpp`, `.cc`).
<!-- @after base:wardrobe:highlighter:HighlighterC -->
```spec
local HighlighterC is hl: HighlighterC();
```

<!-- @before base:wardrobe:highlighter:HighlighterCSharp -->
`HighlighterCSharp` highlights C# source files (`.cs`).
<!-- @after base:wardrobe:highlighter:HighlighterCSharp -->
```spec
local HighlighterCSharp is hl: HighlighterCSharp();
```

<!-- @before base:wardrobe:highlighter:HighlighterCss -->
`HighlighterCss` highlights CSS stylesheets (`.css`), selectors, properties, and color literals.
<!-- @after base:wardrobe:highlighter:HighlighterCss -->
```spec
local HighlighterCss is hl: HighlighterCss();
```

<!-- @before base:wardrobe:highlighter:HighlighterHtml -->
`HighlighterHtml` highlights HTML documents (`.html`, `.htm`, `.xhtml`).
<!-- @after base:wardrobe:highlighter:HighlighterHtml -->
```spec
local HighlighterHtml is hl: HighlighterHtml();
```

<!-- @before base:wardrobe:highlighter:HighlighterJava -->
`HighlighterJava` highlights Java source files (`.java`).
<!-- @after base:wardrobe:highlighter:HighlighterJava -->
```spec
local HighlighterJava is hl: HighlighterJava();
```

<!-- @before base:wardrobe:highlighter:HighlighterJavaScript -->
`HighlighterJavaScript` highlights JavaScript/JSX source files (`.js`, `.mjs`, `.cjs`, `.jsx`).
<!-- @after base:wardrobe:highlighter:HighlighterJavaScript -->
```spec
local HighlighterJavaScript is hl: HighlighterJavaScript();
```

<!-- @before base:wardrobe:highlighter:HighlighterJson -->
`HighlighterJson` highlights JSON files (`.json`), distinguishing keys, strings, numbers, booleans, and `null`.
<!-- @after base:wardrobe:highlighter:HighlighterJson -->
```spec
local HighlighterJson is hl: HighlighterJson();
```

<!-- @before base:wardrobe:highlighter:HighlighterKotlin -->
`HighlighterKotlin` highlights Kotlin source files (`.kt`, `.kts`).
<!-- @after base:wardrobe:highlighter:HighlighterKotlin -->
```spec
local HighlighterKotlin is hl: HighlighterKotlin();
```

<!-- @before base:wardrobe:highlighter:HighlighterMarkdown -->
`HighlighterMarkdown` highlights Markdown documents (`.md`, `.markdown`), headings, links, and fenced code spans.
<!-- @after base:wardrobe:highlighter:HighlighterMarkdown -->
```spec
local HighlighterMarkdown is hl: HighlighterMarkdown();
```

<!-- @before base:wardrobe:highlighter:HighlighterPhp -->
`HighlighterPhp` highlights PHP source files (`.php`, `.phtml`).
<!-- @after base:wardrobe:highlighter:HighlighterPhp -->
```spec
local HighlighterPhp is hl: HighlighterPhp();
```

<!-- @before base:wardrobe:highlighter:HighlighterPython -->
`HighlighterPython` highlights Python source files (`.py`).
<!-- @after base:wardrobe:highlighter:HighlighterPython -->
```spec
local HighlighterPython is hl: HighlighterPython();
```

<!-- @before base:wardrobe:highlighter:HighlighterRuby -->
`HighlighterRuby` highlights Ruby source files (`.rb`).
<!-- @after base:wardrobe:highlighter:HighlighterRuby -->
```spec
local HighlighterRuby is hl: HighlighterRuby();
```

<!-- @before base:wardrobe:highlighter:HighlighterRust -->
`HighlighterRust` highlights Rust source files (`.rs`).
<!-- @after base:wardrobe:highlighter:HighlighterRust -->
```spec
local HighlighterRust is hl: HighlighterRust();
```

<!-- @before base:wardrobe:highlighter:HighlighterSql -->
`HighlighterSql` highlights SQL queries and DDL scripts (`.sql`).
<!-- @after base:wardrobe:highlighter:HighlighterSql -->
```spec
local HighlighterSql is hl: HighlighterSql();
```

<!-- @before base:wardrobe:highlighter:HighlighterXml -->
`HighlighterXml` highlights XML, SVG, and XSD documents (`.xml`, `.svg`, `.xsd`).
<!-- @after base:wardrobe:highlighter:HighlighterXml -->
```spec
local HighlighterXml is hl: HighlighterXml();
```
<!-- @end -->
