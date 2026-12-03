# `base:fabric:svg`

Pure-Spec SVG parser, 4x4 subpixel supersampled rasterizer, off-thread worker pipeline, and fade-in tracker.

## How SVG Rendering Works

1. **Parse once**: [SvgRenderer](SvgRenderer.spec) parses `<svg>` XML into an [SvgDoc](SvgDoc.spec) of [SvgShape](SvgShape.spec) vector primitives and caches the AST by source string.
2. **Rasterize off-thread**: When `SuitApp` is running, `SvgRenderer:shared` queues cache misses as [SvgRasterJob](SvgRasterJob.spec) items to a background worker (`workerLoop()`), which produces [SvgBitmap](SvgBitmap.spec) buffers and returns [SvgRasterResult](SvgRasterResult.spec) back to the UI thread cache (`drainCompleted()`).
3. **Fade in smoothly**: [SvgFadeTracker](SvgFadeTracker.spec) tracks readiness per `(svg, width, height)` key and eases opacity from `0` to `255` over `160 ms` once the bitmap arrives.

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
