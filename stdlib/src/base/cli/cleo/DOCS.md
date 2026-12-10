# `base:cli:cleo` Symbol Guides

- [Cleo](Cleo.spec): Root terminal surface controller (`Cleo:toolUi`, `Cleo:open`, `addSection`, `addToolSection`, `section`, `render`, `start`, `startDirect`, `flush`, `finish`, `commitLine`, `commitSlot`).
- [CleoTheme](CleoTheme.spec): Theme value object with `CleoTheme:tool()`, `CleoTheme:rounded()`, and `CleoTheme:plain()` presets.
- [CleoSurfaceState](CleoSurfaceState.spec): Per-surface mutex-synchronized state (`sync(action:)`) shared across `Cleo`, `CleoSection`, and `CleoSlot`.
- [CleoSection](CleoSection.spec): Titled bordered section with direct slot factories (`addLine`, `addThrobber`, `addShapeThrobber`, `addProgress`, `addImage`, `addAsciiImage`) and reactive `base:signal` bindings (`addBoundLine`, `addBoundProgress`, `bindLines`).
- [CleoSlot](CleoSlot.spec): Typed row/block handle (`CleoSlotKind`) with thread-safe `update`, `setColor`, `resolve`, `reopen`, `updateProgress`, `updateImage`, and `remove`.
- [CleoRenderer](CleoRenderer.spec): Stateless frame layout builder and ANSI diff/rewind terminal emitter.
- [CleoText](CleoText.spec): ANSI-aware UTF-8 display-width measurement, wrapping, truncation, and padding.
- [CleoColor](CleoColor.spec): Unified terminal color (`default`, `ansi`, `rgb`) backed by `CleoColorSpec`.
- [CleoWidth](CleoWidth.spec): Surface width resolver (`percent`, `px`, `cols`) backed by `CleoWidthSpec`.
- [CleoImage](CleoImage.spec): Half-block 24-bit TrueColor pixel canvas.
- [BorderGlyphs](BorderGlyphs.spec): Border and divider glyph sets for `BorderStyle`.
