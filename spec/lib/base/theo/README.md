# `base:theo`

Reactive terminal UI (TUI) framework with composable widgets, focus management, modal overlays, and syntax-highlighted code areas.

> Related guides: [Terminal Progress (`base:cleo`)](../cleo/README.md) · [Signals (`base:signal`)](../signal/README.md) · [Symbol Guides (`DOCS.md`)](DOCS.md)

---

## Key Types

- [`Frame`](Frame.spec) — Screen/route container with key handling (`onKey`) and overlay stack (`addOverlay`, `showOverlay`, `closeOverlay`).
- [`Col`](Col.spec), [`Center`](Center.spec), [`Button`](Button.spec), [`Dropdown`](Dropdown.spec), [`CodeTextArea`](CodeTextArea.spec) — Reactive TUI widgets.
- [`Color32`](Color32.spec), [`FocusTarget`](FocusTarget.spec) — 32-bit terminal colors and focus routing.
