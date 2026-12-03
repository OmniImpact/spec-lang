# `base:fabric` Symbol Guides

<!-- @before base:fabric:Color -->
Represents an RGBA color with luminance, mixing (`mix`), lightening/darkening, and ARGB integer conversion (`toArgb`).
<!-- @after base:fabric:Color -->
```spec
merge [[String]] is using: [
	['base', 'fabric', Color]
];

local Color is accent: Color(r: 100, g: 210, b: 255, a: 255);
local Color is darker: accent:darken(amount: 0.35);
local Int is argb: darker:toArgb();
```

<!-- @before base:fabric:DrawContext -->
`DrawContext` provides immediate-mode 2D text measurement, clipping, shapes, and SVG/image blitting on Suit canvases.
<!-- @end -->

<!-- @before base:fabric:Color:fromArgb -->
Decodes a packed 32-bit `0xAARRGGBB` integer into a `Color` and exposes `red()`, `green()`, `blue()`, and `alpha()` channels.
<!-- @after base:fabric:Color:fromArgb -->
```spec
local Color is accent: Color:fromArgb(argb: (255 << 24) | (100 << 16) | (210 << 8) | 255);
local Int is r: accent:red();
local Int is a: accent:alpha();
```

<!-- @before base:fabric:DrawContext:measureWidth -->
Measures rendered text width in pixels for a given pixel height and font style (`bold`, `italic`, `mono`) without allocating a canvas.
<!-- @after base:fabric:DrawContext:measureWidth -->
```spec
local Int is wPx: DrawContext:measureWidth(text: 'Hello Spec', pixelHeight: 16, bold: true);
local Int is hPx: DrawContext:measureHeight(pixelHeight: 16);
```

<!-- @before base:fabric:DrawContext:setClip -->
Restricts subsequent drawing calls on `DrawContext` to a clipping rectangle, then restores with `clearClip()`.
<!-- @after base:fabric:DrawContext:setClip -->
```spec
ctx:setClip(x: 10, y: 10, w: 200, h: 120);
# Draw clipped content
ctx:clearClip();
```
<!-- @end -->

<!-- @before base:fabric:Theme -->
`Theme` in `base:fabric` defines the core color palette, typography scale, padding, and surface styles (`forPreset`, `setBaseTextPt`, `setBasePaddingPt`) used by [DrawContext] and `base:suit`.
<!-- @after base:fabric:Theme -->
```spec
local Theme is th: Theme:forPreset(preset: ThemePreset:DARK);
```

<!-- @before base:fabric:SolidFill -->
`SolidFill` paints a uniform opaque or translucent [Color] across a region and serves as the simplest [FillStyle] implementation.
<!-- @after base:fabric:SolidFill -->
```spec
local SolidFill is fill: SolidFill(color: Color:rgba(r: 40, g: 120, b: 220, a: 1.0));
```

<!-- @before base:fabric:LinearFill -->
`LinearFill` renders a multi-stop linear color gradient at a configurable angle (`angleDeg`) across widget surfaces.
<!-- @after base:fabric:LinearFill -->
```spec
local LinearFill is grad: LinearFill(startColor: c1, endColor: c2, angleDeg: 90.0);
```

<!-- @before base:fabric:RadialFill -->
`RadialFill` renders a smooth circular/elliptical gradient radiating from a center point (`cx`, `cy`, `radius`).
<!-- @after base:fabric:RadialFill -->
```spec
local RadialFill is rad: RadialFill(innerColor: c1, outerColor: c2);
```

<!-- @before base:fabric:GrainFill -->
`GrainFill` generates subtle film/paper grain noise over a base color for tactile material surfaces.
<!-- @after base:fabric:GrainFill -->
```spec
local GrainFill is gf: GrainFill(baseColor: c1, intensity: 0.08);
```

<!-- @before base:fabric:VoronoiFill -->
`VoronoiFill` renders procedural cellular/Voronoi patterns parameterized by cell scale and palette colors.
<!-- @after base:fabric:VoronoiFill -->
```spec
local VoronoiFill is vf: VoronoiFill(baseColor: c1, accentColor: c2);
```

<!-- @before base:fabric:CloudsFill -->
`CloudsFill` synthesizes soft procedural cloud/fBm textures for backgrounds and decorative panels.
<!-- @after base:fabric:CloudsFill -->
```spec
local CloudsFill is cf: CloudsFill(baseColor: c1, cloudColor: c2);
```

<!-- @before base:fabric:PerlinFill -->
`PerlinFill` renders smooth 2D Perlin noise fills for organic gradients and textured materials.
<!-- @after base:fabric:PerlinFill -->
```spec
local PerlinFill is pf: PerlinFill(baseColor: c1, altColor: c2);
```

<!-- @before base:fabric:NoiseFill -->
`NoiseFill` renders fast pseudo-random value noise fills across rectangular bounds.
<!-- @after base:fabric:NoiseFill -->
```spec
local NoiseFill is nf: NoiseFill(baseColor: c1, amount: 0.1);
```

<!-- @before base:fabric:FillStyle -->
`FillStyle` is the polymorphic base interface for all solid, gradient, and procedural fills rendered onto [DrawContext].
<!-- @after base:fabric:FillStyle -->
```spec
local FillStyle is f: SolidFill(color: Color:fromArgb(argb: -1));
```

<!-- @before base:fabric:FillStyleBase -->
`FillStyleBase` provides shared color-stop, opacity, and bounds helpers inherited by concrete [FillStyle] subclasses.
<!-- @after base:fabric:FillStyleBase -->
```spec
# Subclass FillStyleBase when implementing custom procedural fills.
```

<!-- @before base:fabric:FillStyleParams -->
`FillStyleParams` packages editable property values (`color`, `angle`, `scale`, `seed`) for serialization and the `MaterialEditor` inspector.
<!-- @after base:fabric:FillStyleParams -->
```spec
local FillStyleParams is p: FillStyleParams();
```

<!-- @before base:fabric:FillStyleProvider -->
`FillStyleProvider` is the factory interface used by [FillStyleRegistry] to instantiate a [FillStyle] from [FillStyleParams].
<!-- @after base:fabric:FillStyleProvider -->
```spec
# Register FillStyleProvider instances with FillStyleRegistry.
```

<!-- @before base:fabric:FillStyleRegistry -->
`FillStyleRegistry` maps [FillMode] names to [FillStyleProvider] factories so themes and material editors can construct fills dynamically.
<!-- @after base:fabric:FillStyleRegistry -->
```spec
local FillStyleRegistry is reg: FillStyleRegistry();
```

<!-- @before base:fabric:LineStyle -->
`LineStyle` describes stroke appearance (color, width, dash/stroke style) for borders, rules, and cursors.
<!-- @after base:fabric:LineStyle -->
```spec
local LineStyle is ls: LineStyle(color: Color:rgba(r: 200, g: 200, b: 200, a: 1.0), widthPt: 1.0);
```

<!-- @before base:fabric:LineColorStyle -->
`LineColorStyle` pairs a [Color] token with line stroke rendering helpers.
<!-- @after base:fabric:LineColorStyle -->
```spec
local LineColorStyle is lcs: LineColorStyle();
```

<!-- @before base:fabric:LineWidthStyle -->
`LineWidthStyle` encapsulates point-based stroke thickness tokens (`hairline`, `thin`, `medium`, `thick`).
<!-- @after base:fabric:LineWidthStyle -->
```spec
local LineWidthStyle is lws: LineWidthStyle();
```

<!-- @before base:fabric:BorderStyleBox -->
`BorderStyleBox` holds per-edge border thicknesses and corner radii for rectangular widget frames.
<!-- @after base:fabric:BorderStyleBox -->
```spec
local BorderStyleBox is box: BorderStyleBox();
```

<!-- @before base:fabric:ShadowStyle -->
`ShadowStyle` defines drop-shadow offset, blur radius, spread, and color for elevated cards, popovers, and dialogs.
<!-- @after base:fabric:ShadowStyle -->
```spec
local ShadowStyle is sh: ShadowStyle();
```

<!-- @before base:fabric:AnimTrack -->
`AnimTrack` interpolates scalar `Float` values over time using `AnimEasing` curves (`start`, `step`, `value`, `isActive`) for smooth UI transitions.
<!-- @after base:fabric:AnimTrack -->
```spec
local AnimTrack is tr: AnimTrack();
```

<!-- @before base:fabric:AnimState -->
`AnimState` tracks multi-channel widget interaction states (hover, press, focus) driven by [AnimTrack] transitions.
<!-- @after base:fabric:AnimState -->
```spec
local AnimState is st: AnimState();
```
<!-- @end -->
