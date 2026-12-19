# `base:fabric:svg`

Pure-Spec SVG parser, `DrawContext`/`PixelCanvas` vector rasterizer, and thread-safe size-keyed cache.

## How SVG Rendering Works

1. **Parse once**: [SvgRenderer](SvgRenderer.spec) parses `<svg>` XML (including `M/L/H/V/Q/C/S/A/Z` path commands and opacity attributes) into an [SvgDoc](SvgDoc.spec) of [SvgShape](SvgShape.spec) primitives and caches the AST in a `SpinLock`-guarded map.
2. **Rasterize fast**: `rasterizeDoc()` renders directly through `DrawContext` + `PixelCanvas` (`fillPolygonStyledF`, `strokePolygonF`, `drawPolylineF`, `blitArgbScaled`) into a cached [SvgBitmap](SvgBitmap.spec).
3. **Async widgets**: `Icon`, `ImageSvg`, and `IconButton` embed `base:scrap:Patch`, sharing `PatchWorkerPool` (configured via `SuitApp(patchWorkers: 2)`) for off-thread rendering, fade-in, and blit-time tinting. Legacy inline `SvgRenderer:shared:draw(...)` callers remain supported via `workerLoop()` / `drainCompleted()`.

## Examples

### Drawing a Tinted SVG Icon

```spec
merge [[String]] is using: [
	['base', 'fabric', [Color, DrawContext]],
	['base', 'fabric', 'svg', SvgRenderer]
];

SvgRenderer:shared:draw(
	ctx: ctx,
	svgSrc: iconSvg,
	x: 12,
	y: 12,
	widthPx: 16,
	heightPx: 16,
	tintColor: Color:rgba(r: 230, g: 235, b: 245, a: 1.0):toArgb(),
	useTint: true
);
```

### Pre-Rasterizing an `SvgBitmap`

```spec
local SvgBitmap is bmp: SvgRenderer:shared:rasterize(svgSrc: iconSvg, widthPx: 32, heightPx: 32);
```
