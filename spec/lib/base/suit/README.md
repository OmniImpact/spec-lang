# `base:suit` & `base:suit:layout`

Multi-threaded 3-layer desktop GUI runtime, windowing, theming, and constraint layout engine.

> Related guides: [Layout (`base:suit:layout`)](layout/README.md) · [2D Engine (`base:fabric`)](../fabric/README.md) · [Widgets (`base:scrap`)](../scrap/README.md) · [Composite Views (`base:wardrobe`)](../wardrobe/README.md) · [Symbol Guides (`DOCS.md`)](DOCS.md)

---

## Key Types

### Application, Windowing & Rendering
- [`SuitApp`](SuitApp.spec) — Multi-threaded 3-layer application runner (OS event thread + Layer 1 UI worker + Layer 2 Vulkan + Layer 3 overlay).
- [`SuitWindow`](SuitWindow.spec) — Native OS window wrapper (size, scale factor, icon, OS menu bar).
- [`SuitCanvas`](SuitCanvas.spec), [`SuitFont`](SuitFont.spec), [`LayerBuffer`](LayerBuffer.spec), [`LayerCompositor`](LayerCompositor.spec) — Offscreen ARGB surfaces, font rasterization, and layer composition.

### Theming, Materials & Fills
- [`Theme`](Theme.spec), [`ThemeTints`](ThemeTints.spec), [`ThemeSizes`](ThemeSizes.spec), [`ThemeEffects`](ThemeEffects.spec), [`ThemeTextStyles`](ThemeTextStyles.spec), [`TextStyleSpec`](TextStyleSpec.spec) — Complete light/dark theme tokens and typography roles.
- [`Material`](Material.spec), [`MaterialBackground`](MaterialBackground.spec), [`MaterialLayer`](MaterialLayer.spec), [`MaterialEdge`](MaterialEdge.spec), [`MaterialBlendMode`](MaterialBlendMode.spec), [`MaterialBlendShape`](MaterialBlendShape.spec), [`MaterialTexEntry`](MaterialTexEntry.spec) — Layered surface materials.
- [`Fill`](Fill.spec), [`ColorFill`](ColorFill.spec), [`PatternFill`](PatternFill.spec), [`FillPropSpec`](FillPropSpec.spec), [`FillPropKind`](FillPropKind.spec), [`EffectConfig`](EffectConfig.spec) — Fill and effect descriptors.

### Input & Focus
- [`InputEvent`](InputEvent.spec), [`InputQueue`](InputQueue.spec), [`KeyCode`](KeyCode.spec), [`KeyMod`](KeyMod.spec), [`MouseButton`](MouseButton.spec), [`FocusNav`](FocusNav.spec) — Thread-safe input queue and keyboard focus navigation.
- **Layout**: See [`base:suit:layout`](layout/README.md) for [`Node`](layout/Node.spec), [`Column`](layout/Column.spec), [`Row`](layout/Row.spec), [`Flex`](layout/Flex.spec), [`GridFlexH`](layout/GridFlexH.spec), [`GridFlexV`](layout/GridFlexV.spec), and [`NavStack`](layout/NavStack.spec).

---

## Example

```spec
merge [[String]] is using: [
	['base', 'fabric', ThemePreset],
	['base', 'suit', [SuitApp, Theme]],
	['base', 'scrap', Label]
];

local SuitApp is app: SuitApp(title: 'Suit2 App', width: 800, height: 600, centerOnOpen: true);
local Theme is theme: Theme();
theme:applyPreset(preset: ThemePreset:LIGHT);
app:setRoot(root: Label(text: 'Hello, Suit2!'));
app:setTheme(theme: theme);
app:run(durationMs: 0);
```
