# `base:wardrobe:highlighter`

Pluggable syntax-highlighting framework for `CodeEditorView`, with a shared [SyntaxTheme](SyntaxTheme.spec) and 17 built-in language highlighters.

## Architecture

- **Base Classes**: [Highlighter](Highlighter.spec) (common interface and line painting), [CodeHighlighter](CodeHighlighter.spec) (C-family/scripting languages), and [MarkupHighlighter](MarkupHighlighter.spec) (tag-based HTML/XML languages).
- **Theme Integration**: [SyntaxTheme](SyntaxTheme.spec) derives token colors automatically from the active Suit2 `Theme` via `SyntaxTheme:fromSuit2Theme(theme:)`.
- **Supported Languages**: [HighlighterSpec](HighlighterSpec.spec), [HighlighterC](HighlighterC.spec), [HighlighterCSharp](HighlighterCSharp.spec), [HighlighterCss](HighlighterCss.spec), [HighlighterHtml](HighlighterHtml.spec), [HighlighterJava](HighlighterJava.spec), [HighlighterJavaScript](HighlighterJavaScript.spec), [HighlighterJson](HighlighterJson.spec), [HighlighterKotlin](HighlighterKotlin.spec), [HighlighterMarkdown](HighlighterMarkdown.spec), [HighlighterPhp](HighlighterPhp.spec), [HighlighterPython](HighlighterPython.spec), [HighlighterRuby](HighlighterRuby.spec), [HighlighterRust](HighlighterRust.spec), [HighlighterSql](HighlighterSql.spec), [HighlighterXml](HighlighterXml.spec).

## Example

```spec
merge [[String]] is using: [
	['base', 'wardrobe', 'highlighter', [HighlighterSpec, SyntaxTheme]]
];

local HighlighterSpec is hl: HighlighterSpec();
local Boolean is isSpec: hl:matchesExtension(lowPath: 'src/main.spec');
local SyntaxTheme is synTheme: SyntaxTheme:fromSuit2Theme(theme: theme);
```
