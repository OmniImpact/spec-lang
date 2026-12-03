# `base:fabric:svg` Symbol Guides

<!-- @before base:fabric:svg:SvgRenderer:rasterize -->
Parses an SVG XML string and rasterizes it into an ARGB `SvgBitmap` at the requested pixel dimensions.
<!-- @after base:fabric:svg:SvgRenderer:rasterize -->
```spec
merge [[String]] is using: [
	['base', 'fabric', 'svg', [SvgRenderer, SvgBitmap]]
];

local SvgBitmap is icon: SvgRenderer:shared:rasterize(
	svgSrc: '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><circle cx="12" cy="12" r="9" fill="#64d2ff"/></svg>',
	widthPx: 48,
	heightPx: 48
);
```
<!-- @end -->
