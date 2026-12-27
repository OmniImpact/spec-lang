# `base:wardrobe:canvas` Symbol Guides

<!-- @before base:wardrobe:canvas:CanvasView -->
`CanvasView` is an interactive 2D `Node` that composes an `ICanvasBackground`, ordered `ICanvasLayer`s, and screen-space `ICanvasOverlay`s with pan/zoom, drop shadow, and optional off-thread stage rendering (`threadedBackground`, `threadedLayers`, `threadedOverlay`, `applyLayerZoomVisual`).
<!-- @after base:wardrobe:canvas:CanvasView -->
```spec
merge [[String]] is using: [
	['base', 'signal', IntEmitter],
	['base', 'struct', Array],
	['base', 'wardrobe', 'canvas', [CanvasBackground, CanvasLayer, CanvasOverlay, CanvasView]]
];

local CanvasView is view: (
	docWidth: 800,
	docHeight: 600,
	zoom: 1.0,
	applyLayerZoomVisual: false,
	background: CanvasBackground(),
	layers: Array([CanvasLayer()]),
	overlays: Array([CanvasOverlay()]),
	revision: IntEmitter(initial: 0)
);
```
<!-- @end -->

<!-- @before base:wardrobe:canvas:CanvasBackground -->
`CanvasBackground` is the default `ICanvasBackground` implementation; when `fillColor` has alpha `< 255`, it automatically paints a transparency checkerboard underneath.
<!-- @after base:wardrobe:canvas:CanvasBackground -->
```spec
local CanvasBackground is bg: (
	fillColor: 0x80FFFFFF,
	borderColor: 0xFF3E3E46,
	borderThickness: 1
);
```
<!-- @end -->

<!-- @before base:wardrobe:canvas:CanvasLayer -->
`CanvasLayer` is a callback-backed `ICanvasLayer` (`name`, `visible`, `onPaint`) for rendering document content inside `CanvasView`.
<!-- @after base:wardrobe:canvas:CanvasLayer -->
```spec
local CanvasLayer is layer: (
	name: 'Vector Layer',
	visible: true,
	onPaint: local Function(DrawContext is ctx, Int is ox, Int is oy, Int is w, Int is h){
		ctx:fillRect(x: ox, y: oy, w: w, h: h, color: 0xFFFFFFFF);
	}
);
```
<!-- @end -->

<!-- @before base:wardrobe:canvas:CanvasOverlay -->
`CanvasOverlay` is a callback-backed `ICanvasOverlay` receiving screen-space `onPaint` and document-space `onDown`, `onMove`, `onUp`, plus `onKeyInput` and `onTextInput` when focused.
<!-- @after base:wardrobe:canvas:CanvasOverlay -->
```spec
local CanvasOverlay is overlay: (
	visible: true,
	onPaint: local Function(DrawContext is ctx, Int is ox, Int is oy, Int is _w, Int is _h, Float is z){
		CanvasOverlay:paintSelectionBox(ctx: ctx, ox: ox, oy: oy, x: 20, y: 20, w: 100, h: 60, zoom: z);
	},
	onTextInput: local Function of Boolean (Int is codepoint, Int is _mods){
		return codepoint >= 32;
	}
);
```
<!-- @end -->

<!-- @before base:wardrobe:canvas:CanvasOverlayPrimitives -->
`CanvasOverlayPrimitives` provides theme-driven embossed screen-space lines, boundaries, selection boxes, polylines, control arms, and uniform `OverlayHandleKind` handles.
<!-- @after base:wardrobe:canvas:CanvasOverlayPrimitives -->
```spec
CanvasOverlayPrimitives:paintSelectionBox(
	ctx: ctx, ox: ox, oy: oy, x: 10, y: 10, w: 120, h: 80,
	zoom: zoom, theme: theme, scale: 1.0, handleRadius: 4
);
CanvasOverlayPrimitives:paintControlHandle(
	ctx: ctx, ox: ox, oy: oy, x: 130, y: 18,
	zoom: zoom, kind: OverlayHandleKind:CIRCLE, theme: theme, accent: true
);
```
<!-- @end -->

<!-- @before base:wardrobe:canvas:OverlayHandleKind -->
`OverlayHandleKind` enumerates the embossed handle shapes (`SQUARE`, `CIRCLE`, `SPIKE`) and directional variants (`CORNER_*`, `CURVE_*`, `TRIANGLE_*`) rendered by `CanvasOverlayPrimitives:paintHandle`.
<!-- @after base:wardrobe:canvas:OverlayHandleKind -->
```spec
CanvasOverlayPrimitives:paintHandle(
	ctx: ctx, hx: 100, hy: 100,
	kind: OverlayHandleKind:CORNER_TL, theme: theme, scale: 1.0, radius: 4
);
```
<!-- @end -->

<!-- @before base:wardrobe:canvas:ICanvasBackground -->
Implement `ICanvasBackground` to replace `CanvasBackground` with a custom document background (e.g. rulers, dot grid, or bleed margins). `CanvasView` invokes it before all layers and overlays.
<!-- @end -->

<!-- @before base:wardrobe:canvas:ICanvasLayer -->
Implement `ICanvasLayer` for custom document layers that participate in `CanvasView`'s z-ordered stack and optional off-thread `CanvasSurfaceSlot` rasterization.
<!-- @end -->

<!-- @before base:wardrobe:canvas:ICanvasOverlay -->
Implement `ICanvasOverlay` for interactive tools (selection, path editing, marquee zoom, measurement). Overlays paint in screen space and receive document-space pointer events in reverse order (topmost first) until one returns `true`.
<!-- @end -->

<!-- @before base:wardrobe:canvas:CanvasSurfaceSlot -->
Internal double-buffered off-thread `PixelCanvas` slot used by `CanvasView` when `threadedBackground`, `threadedLayers`, or `threadedOverlay` is enabled. Keeps presenting the last completed buffer while `stablePainting` is `true` to prevent flicker during pan/zoom.
<!-- @end -->

<!-- @before base:wardrobe:canvas:CanvasView:originX -->
Returns the screen-space X coordinate of document pixel `0`, accounting for `padPx` and `panX`. Pair with `originY()` when converting external overlays or cursor readouts.
<!-- @end -->

<!-- @before base:wardrobe:canvas:CanvasView:originY -->
Returns the screen-space Y coordinate of document pixel `0`, accounting for `padPx` and `panY`. Pair with `originX()` when converting external overlays or cursor readouts.
<!-- @end -->
