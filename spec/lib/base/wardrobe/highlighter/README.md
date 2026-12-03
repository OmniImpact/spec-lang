# `base:wardrobe:highlighter`

Pluggable syntax highlighters and theme palettes for `CodeEditorView` and `MarkdownView`.

## Key Types

- `Highlighter` — Base class for language tokenizers.
- `SyntaxTheme` — Palette derived from `base:suit:Theme` (`fromSuit2Theme`).
- `CodeHighlighter` & `MarkupHighlighter` — Shared tokenizer helpers.
- Language highlighters: `HighlighterSpec`, `HighlighterMarkdown`, `HighlighterC`, `HighlighterPython`, `HighlighterJava`, `HighlighterRust`, `HighlighterRuby`, `HighlighterJavaScript`, `HighlighterKotlin`, `HighlighterCss`, `HighlighterCSharp`, `HighlighterPhp`, `HighlighterSql`, `HighlighterHtml`, `HighlighterXml`, `HighlighterJson`.

## Example

```spec
merge [[String]] is using: [
	['base', 'suit', Theme],
	['base', 'wardrobe', 'highlighter', [SyntaxTheme, HighlighterSpec]]
];

local SyntaxTheme is syn: SyntaxTheme:fromSuit2Theme(t: Theme());
local HighlighterSpec is hl: HighlighterSpec();
```
