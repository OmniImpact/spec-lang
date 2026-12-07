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

<!-- @before base:fabric:svg:SvgRenderer:draw -->
Draws an SVG string directly onto `DrawContext` at `(x, y)` scaled to `(widthPx, heightPx)`, optionally tinted with `tintColor`. When `SuitApp` is running, `draw` automatically uses off-thread rasterization.
<!-- @after base:fabric:svg:SvgRenderer:draw -->
```spec
SvgRenderer:shared:draw(
	ctx: ctx,
	svgSrc: iconSvg,
	x: 8,
	y: 8,
	widthPx: 16,
	heightPx: 16,
	tintColor: theme:foreground:background:fill:baseColorA():toArgb(),
	useTint: true
);
```

<!-- @before base:fabric:svg:SvgFadeTracker:resolveOpacity -->
Tracks asynchronous SVG rasterization readiness and computes an ease-out `0..255` fade-in opacity once the bitmap arrives.
<!-- @after base:fabric:svg:SvgFadeTracker:resolveOpacity -->
```spec
local Int is opacity: :svgFade:resolveOpacity(svg: :svg, w: :bounds:width, h: :bounds:height);
if({ opacity > 0 }, {
	SvgRenderer:shared:draw(ctx: ctx, svgSrc: :svg, x: :bounds:x, y: :bounds:y, widthPx: :bounds:width, heightPx: :bounds:height, opacity: opacity);
});
```
<!-- @end -->

<!-- @before base:fabric:svg:SvgBitmap -->
`SvgBitmap` holds a rasterized ARGB8888 pixel buffer (`argbAddr`, `maskAddr`, `width`, `height`) produced by [SvgRenderer].
<!-- @after base:fabric:svg:SvgBitmap -->
```spec
local SvgBitmap is bmp: SvgRenderer:shared:rasterize(svgSrc: svgStr, widthPx: 16, heightPx: 16);
```

<!-- @before base:fabric:svg:SvgDoc -->
`SvgDoc` represents a parsed SVG document (`viewX`, `viewY`, `viewW`, `viewH`, and `shapes` of [SvgShape]) cached by [SvgRenderer] so repeated rasterizations at different DPI scales skip XML parsing.
<!-- @after base:fabric:svg:SvgDoc -->
```spec
local SvgDoc is doc: SvgRenderer:shared:parse(svgSrc: svgStr);
```

<!-- @before base:fabric:svg:SvgShape -->
`SvgShape` stores one parsed vector primitive (polygon/polyline vertices, fill color, stroke color, and stroke width) inside an [SvgDoc].
<!-- @after base:fabric:svg:SvgShape -->
```spec
local SvgShape is sh: SvgShape();
```

<!-- @before base:fabric:svg:SvgRasterJob -->
`SvgRasterJob` is the immutable work item queued to [SvgRenderer]`::workerLoop` for off-thread SVG rasterization.
<!-- @after base:fabric:svg:SvgRasterJob -->
```spec
local SvgRasterJob is job: SvgRasterJob(cacheKey: 'k', svgSrc: svgStr, widthPx: 16, heightPx: 16);
```

<!-- @before base:fabric:svg:SvgRasterResult -->
`SvgRasterResult` returns a completed [SvgBitmap] and its `cacheKey` from the background SVG worker back to the UI thread cache.
<!-- @after base:fabric:svg:SvgRasterResult -->
```spec
local SvgRasterResult is res: SvgRasterResult(cacheKey: 'k', bitmap: bmp);
```
<!-- @end -->
