# `base:theo`

Retained + reactive terminal UI (TUI) framework.

## Key Types

- **App & Navigation**: `TheoApp`, `TheoScreen`, `Frame`, `Overlay`, `TheoTheme`, `SyntaxTheme`, `SyntaxHighlighter`.
- **Layout**: `Grid`, `GridPane`, `Row`, `Col`, `Center`, `Spacer`, `Surface`, `Panel`.
- **Widgets**: `Widget`, `TextLine`, `TextGraphic`, `TextInput`, `TextArea`, `CodeTextArea`, `ListView`, `Button`, `Switch`, `Dropdown`, `Tooltip`, `FocusTarget`, `ShortcutKey`.

## Use Cases

Build full-screen interactive terminal apps (`examples/theoedit`, `examples/theojack`, `examples/theofractal`, `examples/theosynth`) using composable `Widget` builder methods inside `Frame:ui()`.
