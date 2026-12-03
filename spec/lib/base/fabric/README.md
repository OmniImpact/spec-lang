# `base:fabric` & `base:fabric:svg`

2D vector graphics, procedural fills, SVG rasterization, animation tracks, and theme presets.

## Key Types

- **`base:fabric`**: `DrawContext`, `Color`, `Theme`, `ThemePreset`, `TextStyle`, `AnimTrack`/`AnimKind`/`AnimEasing`/`AnimState`, fills (`SolidFill`, `LinearFill`, `RadialFill`, `NoiseFill`, `PerlinFill`, `VoronoiFill`, `CloudsFill`, `GrainFill`), `StrokeStyle`, `ShadowStyle`, `BorderStyleBox`.
- **`base:fabric:svg`**: `SvgDoc`, `SvgShape`, `SvgBitmap`, `SvgRenderer`.

## Use Cases

Shared 2D rendering and theming engine backing `base:suit`, `base:scrap`, and `base:wardrobe`.
