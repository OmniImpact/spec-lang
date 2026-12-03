# `base:fabric` & `base:fabric:svg`

2D vector graphics, color manipulation, procedural fills, animations, and pure-Spec SVG rendering.

> Related guides: [SVG Renderer (`base:fabric:svg`)](svg/README.md) · [Suit2 (`base:suit`)](../suit/README.md) · [Symbol Guides (`DOCS.md`)](DOCS.md)

---

## Key Types

- [`Color`](Color.spec) — RGBA/ARGB color value with `luminance()`, `mix()`, `darken()`, `lighten()`, and `fromHex()`.
- [`DrawContext`](DrawContext.spec) — Immediate-mode 2D drawing surface (`drawText`, `drawRect`, `drawLine`, `drawDivider`, `measureWidth`, `measureHeight`).
- [`AnimTrack`](AnimTrack.spec), [`AnimEasing`](AnimEasing.spec), [`AnimKind`](AnimKind.spec), [`AnimState`](AnimState.spec) — Smooth frame-interpolated animations.
- [`ThemePreset`](ThemePreset.spec), [`TextStyle`](TextStyle.spec), [`StrokeStyle`](StrokeStyle.spec), [`BorderStyleBox`](BorderStyleBox.spec), [`CloudsFill`](CloudsFill.spec).
- **SVG Subpackage**: [`base:fabric:svg`](svg/README.md) ([`SvgRenderer`](svg/SvgRenderer.spec), [`SvgDoc`](svg/SvgDoc.spec), [`SvgShape`](svg/SvgShape.spec), [`SvgBitmap`](svg/SvgBitmap.spec)).
