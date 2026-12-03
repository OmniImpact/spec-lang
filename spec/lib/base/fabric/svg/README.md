# `base:fabric:svg`

Pure-Spec SVG parser and software rasterizer used for window icons, toolbar glyphs, and `ImageSvg` widgets.

## Key Types

- `SvgRenderer` — Parses SVG XML into `SvgDoc` and rasterizes to ARGB `SvgBitmap` buffers (`parse`, `rasterize`, `draw`).
- `SvgDoc` — Parsed SVG document tree and viewBox metadata.
- `SvgShape` — Individual vector primitive (`rect`, `circle`, `line`, `path`, `polygon`).
- `SvgBitmap` — Rasterized ARGB pixel buffer (`argbAddr`, `width`, `height`).

## Example

```spec
merge [[String]] is using: [
	['base', 'fabric', 'svg', [SvgRenderer, SvgBitmap]]
];

local SvgBitmap is bmp: SvgRenderer:shared:rasterize(
	svgSrc: '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect x="2" y="2" width="20" height="20" rx="4" fill="#64d2ff"/></svg>',
	widthPx: 32,
	heightPx: 32
);
```
