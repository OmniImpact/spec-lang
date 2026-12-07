# `base:theo`

Legacy terminal UI widget toolkit (`TheoApp`, `TheoScreen`, `TheoBuffer`, `Widget`, `ListView`, `TextInput`, `TextArea`, `PixelCanvas`).

> **Note**: For new desktop GUI apps use `base:suit` / `base:scrap` / `base:wardrobe`. For new rich CLI tools use `base:cleo`.

## Key Components

- **App & Screen**: [TheoApp](TheoApp.spec), [TheoScreen](TheoScreen.spec), [TheoBuffer](TheoBuffer.spec), [TheoRenderer](TheoRenderer.spec), [TheoTheme](TheoTheme.spec).
- **Layout & Widgets**: [Widget](Widget.spec), [Frame](Frame.spec), [Panel](Panel.spec), [Col](Col.spec), [Row](Row.spec), [Grid](Grid.spec), [Button](Button.spec), [TextInput](TextInput.spec), [TextArea](TextArea.spec), [ListView](ListView.spec), [PixelCanvas](PixelCanvas.spec).

## Example

```spec
merge [[String]] is using: [
	['base', 'theo', [TheoBuffer, TheoColor]]
];

local TheoBuffer is buf: TheoBuffer();
local TheoColor is fg: TheoColor();
```
