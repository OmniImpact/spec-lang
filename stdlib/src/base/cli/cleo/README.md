# `base:cli:cleo`

Flicker-free rich terminal UI toolkit for Spec CLI tools: themed bordered sections, typed `CleoSlot` handles, reactive `base:signal` `Emitter` bindings, live-updating status lines, two-stage progress bars, and animated throbbers.

## Key Components

- [Cleo](Cleo.spec): Root terminal UI surface (`Cleo:toolUi(title:)`, `Cleo:open(scope:, body:)`, `addSection`, `addToolSection`, `section()`, `render`, `start`, `finish`).
- [CleoTheme](CleoTheme.spec): Cohesive border and color theme (`CleoTheme:tool()`, `CleoTheme:rounded()`, `CleoTheme:plain()`).
- [CleoSection](CleoSection.spec): Titled bordered section (`addLine`, `addThrobber`, `addShapeThrobber`, `addProgress`, `addImage`, `addBoundLine`, `addBoundProgress`, `bindLines`).
- [CleoSlot](CleoSlot.spec) & [CleoSlotKind](CleoSlotKind.spec): Typed row/block handles (`update`, `setColor`, `resolve`, `reopen`, `updateProgress`, `updateImage`, `remove`).
- **Support**: [CleoSurfaceState](CleoSurfaceState.spec), [CleoRenderer](CleoRenderer.spec), [CleoText](CleoText.spec), [CleoColor](CleoColor.spec), [CleoWidth](CleoWidth.spec), [CleoImage](CleoImage.spec), and [BorderGlyphs](BorderGlyphs.spec).

## Examples

### Direct CLI Tool & Typed Slot Handle
```spec
merge [[String]] is using: [
	['base', 'cli', 'cleo', [Cleo, CleoSection, CleoSlot, as CleoColor()]]
];

local Cleo is ui: Cleo:toolUi(title: ' SpecBuild ');
local CleoSection is sec: ui:addToolSection(title: ' Stages ');
local CleoSlot is row: sec:addThrobber(text: 'Compiling...', color: CleoColor:ansi(code: 250));
row:resolve(badge: '✔', text: 'Compiled', color: CleoColor:ansi(code: 255), rightText: '100%');
ui:render();
```

### Reactive CIMV Section (`base:signal`)
```spec
sec:addBoundLine(text: coord:statusText(), rightText: coord:statusPct(), bold: true);
sec:addBoundProgress(text: coord:progressText(), stage1: coord:progressFraction());
listSec:bindLines(items: coord:domainRows());
```
