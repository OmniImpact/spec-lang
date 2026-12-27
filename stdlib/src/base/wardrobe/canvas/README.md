# `base:wardrobe:canvas`

Reusable interactive 2D canvas `Node` composed of a background stage, ordered document layers, and screen-space interactive overlays with theme-driven embossed primitives. Powers `examples/specdraw` and `examples/specwidgets`.

## Components

| Type | Role | File |
|---|---|---|
| `CanvasView` | Interactive 2D `Node` managing pan/zoom, drop shadow, async/sync stage compositing, and input routing | [CanvasView.spec](CanvasView.spec) |
| `ICanvasBackground` / `CanvasBackground` | Document background contract and default solid/checkerboard renderer with optional border | [ICanvasBackground.spec](ICanvasBackground.spec), [CanvasBackground.spec](CanvasBackground.spec) |
| `ICanvasLayer` / `CanvasLayer` | Document layer contract and callback-backed layer (`name`, `visible`, `onPaint`) | [ICanvasLayer.spec](ICanvasLayer.spec), [CanvasLayer.spec](CanvasLayer.spec) |
| `ICanvasOverlay` / `CanvasOverlay` | Interactive screen-space overlay contract and callback-backed overlay (`onPaint`, `onDown`, `onMove`, `onUp`, `onKeyInput`, `onTextInput`) | [ICanvasOverlay.spec](ICanvasOverlay.spec), [CanvasOverlay.spec](CanvasOverlay.spec) |
| `CanvasOverlayPrimitives` | Theme-driven embossed screen-space geometry helpers (lines, boundaries, selection boxes, polylines, handles) | [CanvasOverlayPrimitives.spec](CanvasOverlayPrimitives.spec) |
| `OverlayHandleKind` | Standard handle shapes and directional orientations (`SQUARE`, `CIRCLE`, `SPIKE`, `CORNER_*`, `CURVE_*`, `TRIANGLE_*`) | [OverlayHandleKind.spec](OverlayHandleKind.spec) |
| `CanvasSurfaceSlot` | Double-buffered off-thread `PixelCanvas` slot used by `CanvasView` stages | [CanvasSurfaceSlot.spec](CanvasSurfaceSlot.spec) |

---

## Rendering & Stage Pipeline

`CanvasView` renders three ordered stages inside a padded viewport (`padPx`, default `32`) with a cached document drop shadow:

1. **Background (`ICanvasBackground`)**: Paints the document paper (and automatic transparency checkerboard in `CanvasBackground` when `fillColor` alpha `< 255`, plus optional `borderColor` / `borderThickness`).
2. **Layers (`Array of ICanvasLayer`)**: Paints each visible layer in order, optionally clipped to the document bounds (`clipLayers: true`).
3. **Overlays (`Array of ICanvasOverlay`)**: Paints top-to-bottom in screen space at `(ox, oy)` with `zoom`, keeping selection boxes, grids, and handles sharp at any zoom level.

### `CanvasView` Key Properties & Defaults

| Property | Default | Purpose |
|---|---|---|
| `docWidth` / `docHeight` | `800` / `600` | Logical document size in pixels at `zoom: 1.0` |
| `zoom` | `1.0` | Scale factor (clamped to `1.0` in `init` when `<= 0.05`) |
| `panX` / `panY` | `0` / `0` | Pan offset applied when computing `originX()` / `originY()` |
| `quality` | `RenderQuality:MEDIUM` | Sampling/blitting quality for cached/scaled surfaces |
| `active` | `true` | Enables/disables active rendering and interaction |
| `padPx` | `32` | Viewport margin around the document frame (room for drop shadow) |
| `clipLayers` | `true` | Clips document layers to `[0..docWidth, 0..docHeight]` |
| `enableLayerCache` | `false` | Caches flattened layers across frames until `docRev`, size, `zoom`, or `quality` changes |
| `threadedBackground` | `false` | Rasterizes background off-thread into a `CanvasSurfaceSlot` |
| `threadedLayers` | `true` | Rasterizes each layer off-thread into its own `CanvasSurfaceSlot` |
| `threadedOverlay` | `false` | Rasterizes overlays off-thread into a `CanvasSurfaceSlot` |
| `applyLayerZoomVisual` | `true` | Scales cached `1.0x` layers by `zoom` (`false` = redraw crisp vectors at live `zoom`) |
| `stablePainting` | `true` | Keeps displaying the previous completed async buffer while the next renders |
| `docRev` | `0` | Bump to invalidate `enableLayerCache` |

### Threading, Caching & Vector Zooming

`CanvasView` supports both synchronous and off-thread double-buffered rendering (`CanvasSurfaceSlot`):

- `onLockRenderState` / `onUnlockRenderState`: Optional mutex hooks invoked around off-thread stage callbacks when reading shared document state.
- `revision` (`IntEmitter`): Emitting a new value triggers relayout and repaint.
- `originX()` / `originY()`: Public helpers returning the document's screen-space origin after padding and pan offset.

---

## Input Routing

`CanvasView` converts pointer/touch/drop coordinates into document space before dispatching to callbacks and overlays:

- **Overlays (`ICanvasOverlay`)**: `onPointerDown(docX, docY)`, `onPointerMove(docX, docY)`, `onPointerUp(docX, docY)`, `onKey(key, pressed, mods)`, and `onText(codepoint, mods)` are dispatched in reverse overlay order (topmost first) until one returns `true`.
- **Navigation & Gestures**:
  - Middle-mouse drag (or two-finger touch pan) invokes `onPanDelta(dx, dy)`.
  - Scroll wheel invokes `onScroll(axis, delta, precise)`.
  - Touch pinch invokes `onPinch(phase, scale, dx, dy)`.
- **File Drop**: Drag-and-drop onto the canvas invokes `onFileDrop(path, docX, docY)`.
- **Layout Sync**: `onBeforePaint()` runs before measure/paint; `onViewportResize(w, h)` and `onPanScrollAdjust(dx, dy)` notify enclosing scroll containers when viewport size or out-of-frame pan bounds change.

---

## Overlay Primitives & Handles

`CanvasOverlayPrimitives` maps document coordinates to screen space (`docToScreenX`, `docToScreenY`, `docToScreenDim`) and draws theme-derived embossed geometry using `Theme` light/dark/surface colors:

- **Boundaries & Lines**: `paintEmbossedLine`, `paintBoundaryRect`, `paintBoundaryEllipse`, `paintPolyline`, `paintControlArm`.
- **Selection & Handles**: `paintSelectionBox`, `paintSelectionHandles`, `paintHandle`, `paintControlHandle`.
- **Consistent Handle Sizing (`OverlayHandleKind`)**:
  - `SQUARE` and `CORNER_TL/TR/BL/BR/T/B/L/R` share uniform `bevel`-inset thickness (`outerR = r + bevel - 1`, `sqSz = outerR * 2 + 1`) and `3`-pass rounded bevels.
  - `CIRCLE` uses `outerR = r + bevel` for visual weight parity with `SQUARE`.
  - `CURVE_*`, `SPIKE`, and `TRIANGLE_*` scale their stroke/polygon bevel offsets with `handleBevelPx(scale)`.
- **Convenience Shortcuts**: `CanvasOverlay:paintSelectionBox(...)` and `CanvasOverlay:paintHandle(...)` forward directly to `CanvasOverlayPrimitives`.

---

## Examples

### Crisp Vector Canvas with Interactive Overlay

```spec
merge [[String]] is using: [
	['base', 'signal', IntEmitter],
	['base', 'fabric', DrawContext],
	['base', 'suit', Theme],
	['base', 'struct', Array],
	['base', 'wardrobe', 'canvas', [
		CanvasBackground, CanvasLayer, CanvasOverlay,
		CanvasOverlayPrimitives, CanvasView, OverlayHandleKind
	]]
];

local IntEmitter is rev: (initial: 0);
local Float is docZoom: 1.5;

local CanvasLayer is vecLayer: (
	name: 'Shapes',
	onPaint: local Function(DrawContext is ctx, Int is ox, Int is oy, Int is _w, Int is _h){
		# With applyLayerZoomVisual: false, draw crisp vector shapes scaled by docZoom
		ctx:fillRoundRect(
			x: ox + ((40.0 * docZoom) as Int),
			y: oy + ((40.0 * docZoom) as Int),
			w: (120.0 * docZoom) as Int,
			h: (80.0 * docZoom) as Int,
			radius: (8.0 * docZoom) as Int,
			color: 0xFF3B82F6
		);
	}
);

local CanvasOverlay is selOverlay: (
	onPaint: local Function(DrawContext is ctx, Int is ox, Int is oy, Int is _w, Int is _h, Float is z){
		CanvasOverlayPrimitives:paintSelectionBox(
			ctx: ctx, ox: ox, oy: oy, x: 40, y: 40, w: 120, h: 80,
			zoom: z, theme: Theme(), scale: 1.0, handleRadius: 4
		);
		CanvasOverlayPrimitives:paintControlHandle(
			ctx: ctx, ox: ox, oy: oy, x: 160, y: 48,
			zoom: z, kind: OverlayHandleKind:CIRCLE, theme: Theme(), accent: true
		);
	}
);

local CanvasView is canvas: (
	docWidth: 400,
	docHeight: 300,
	zoom: docZoom,
	applyLayerZoomVisual: false,
	background: CanvasBackground(fillColor: 0xFFFFFFFF, borderColor: 0xFF3E3E46),
	layers: Array([vecLayer]),
	overlays: Array([selOverlay]),
	revision: rev
);
```
