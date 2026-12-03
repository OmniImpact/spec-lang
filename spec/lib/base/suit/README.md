# `base:suit` & `base:suit:layout`

Native desktop windowing, DPI-aware scaling, multi-threaded layer composition, input/focus routing, and declarative layout.

## Key Types

- **`base:suit`**: `SuitApp`, `SuitWindow` (Wayland/X11/macOS/Win32), `SuitCanvas`, `SuitFont`, `LayerCompositor`, `LayerBuffer`, `InputEvent`, `KeyCode`, `KeyMod`, `MouseButton`, `FocusNav`, `Theme`, `ThemeEffects`, `ThemeSizes`, `ThemeTextStyles`, `ThemeTints`, `Material`, `Fill`.
- **`base:suit:layout`**: `Node`, `Column`, `Row`, `Stack`, `Grid`, `NavStack`, `NavRoute`, `Padding`, `Spacer`, `Align`, `Axis`, `Flex`, `Scale`, `Rect`, `Size`, `Constraints`.

## Example & Use Cases

Compose UI trees using `Column`, `Row`, `Stack`, `Grid`, and `NavStack` with point (`*Pt`) measurements that scale automatically by `win:scaleFactor()` (`dpi / 72.0`):

```spec
merge [[String]] is using: [
	['base', 'suit', SuitApp],
	['base', 'suit', 'layout', [Column, Padding, Align]],
	['base', 'scrap', [Label, Button]]
];

local SuitApp is app: SuitApp(title: 'App', width: 800, height: 600, centerOnOpen: true);
app:setRoot(root: Padding(
	all: 16.0,
	child: Column(
		gapPt: 8.0,
		crossAlign: Align:START,
		children: Array([
			Label(text: 'Ready'),
			Button(label: 'Close', onClick: local Function(){ app:stop(); })
		])
	)
));
app:run();
```
