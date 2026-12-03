# `base:cleo`

Thread-safe terminal UI library for progress bars, bordered sections, ANSI colorized output, and inline terminal images.

> Related guides: [ANSI & Output (`base:sys`)](../sys/README.md) · [Reactive TUI (`base:theo`)](../theo/README.md) · [Symbol Guides (`DOCS.md`)](DOCS.md)

---

## Key Types

- [`Cleo`](Cleo.spec) — Terminal session coordinator and section factory.
- [`CleoSection`](CleoSection.spec), [`CleoSlot`](CleoSlot.spec) — Thread-safe log and progress regions.
- [`CleoText`](CleoText.spec), [`CleoColor`](CleoColor.spec), [`CleoImage`](CleoImage.spec) — Styled text, color palettes, and terminal graphics.
- [`BorderStyle`](BorderStyle.spec), [`BorderGlyphs`](BorderGlyphs.spec) — Box-drawing border presets.
