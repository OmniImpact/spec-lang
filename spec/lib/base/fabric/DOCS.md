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
