# `base:cleo`

Flicker-free rich terminal UI toolkit for Spec CLI tools: bordered sections, live-updating status lines, progress bars, and animated throbbers.

## Key Components

- [Cleo](Cleo.spec): Root terminal UI controller (`Cleo:toolUi(title:)`, `addToolSection`, `addSection`, `render`, `close`).
- [CleoSection](CleoSection.spec): Titled bordered section (`addLine`, `addThrobber`, `updateLine`, `addProgress`).
- **Formatting**: [CleoText](CleoText.spec), [CleoColor](CleoColor.spec), [CleoWidth](CleoWidth.spec), [CleoImage](CleoImage.spec), and [BorderGlyphs](BorderGlyphs.spec).

## Example

```spec
merge [[String]] is using: [
	['base', 'cleo', [Cleo, CleoSection, CleoColor]]
];

local Cleo is ui: Cleo:toolUi(title: 'SpecBuild');
local CleoSection is sec: ui:addToolSection(title: 'Stages');
local Int is row: sec:addThrobber(text: 'Compiling...', color: CleoColor:cyan());
sec:updateLine(lineId: row, text: 'Compiled', color: CleoColor:green(), rightText: '100%');
```
