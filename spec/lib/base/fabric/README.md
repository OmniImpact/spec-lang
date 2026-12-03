# `base:fabric`

2D software rendering, color math, typography metrics, procedural fills, and animation primitives for Suit2.

## Overview

`base:fabric` sits directly below `base:suit` and provides the visual building blocks used by every widget:

- **Drawing & Color**: [Color](Color.spec) (`0xAARRGGBB` ARGB channels, alpha blending, interpolation) and [DrawContext](DrawContext.spec) (clipped rectangles, lines, rounded boxes, glyph rendering, and ARGB buffer blitting).
- **Theming Tokens**: [Theme](Theme.spec), [ThemePreset](ThemePreset.spec) (`LIGHT` / `DARK`), [LineStyle](LineStyle.spec), [BorderStyleBox](BorderStyleBox.spec), [ShadowStyle](ShadowStyle.spec), and [TextStyle](TextStyle.spec).
- **Procedural Fills**: [FillStyle](FillStyle.spec) implementations including [SolidFill](SolidFill.spec), [LinearFill](LinearFill.spec), [RadialFill](RadialFill.spec), [GrainFill](GrainFill.spec), [VoronoiFill](VoronoiFill.spec), [CloudsFill](CloudsFill.spec), [PerlinFill](PerlinFill.spec), and [NoiseFill](NoiseFill.spec), managed by [FillStyleRegistry](FillStyleRegistry.spec).
- **Animations**: [AnimTrack](AnimTrack.spec), [AnimState](AnimState.spec), and [AnimEasing](AnimEasing.spec) for smooth hover, press, and reveal transitions.

## Examples

### Measuring Text & Drawing Clipped Regions

```spec
merge [[String]] is using: [
	['base', 'fabric', [Color, DrawContext, Theme, ThemePreset]]
];

local Theme is th: Theme:forPreset(preset: ThemePreset:DARK);
local Int textW: DrawContext:measureWidth(text: 'Spec Language', pixelHeight: 16, bold: true);
local Int lineH: DrawContext:measureHeight(pixelHeight: 16);

ctx:setClip(x: 0, y: 0, w: 300, h: 100);
ctx:fillRect(x: 0, y: 0, w: textW + 16, h: lineH + 12, color: Color:rgba(r: 30, g: 36, b: 48, a: 1.0):toArgb());
ctx:clearClip();
```

### Creating Procedural Fills

```spec
local SolidFill is bg: SolidFill(color: Color:rgba(r: 24, g: 28, b: 36, a: 1.0));
local LinearFill is grad: LinearFill(startColor: c1, endColor: c2, angleDeg: 45.0);
```
