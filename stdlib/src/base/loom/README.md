# `base:loom`

Low-level pure-Spec 2D geometry rasterizers targeting [`base:fiber:FiberTarget`](../fiber/README.md), using Active Edge Tables, SIMD spans, and `RenderQuality` anti-aliasing tiers.

## Key Types

- [`LoomRect`](LoomRect.spec) — Rectangle, border, and anti-aliased rounded-rectangle rasterization primitives.
- [`LoomLine`](LoomLine.spec) — Anti-aliased line, polyline, dashed-line, and arrow rasterizers.
- [`LoomCurve`](LoomCurve.spec) — Circle, ellipse, and quadratic/cubic Bezier curve rasterizers.
- [`LoomPolygon`](LoomPolygon.spec) — Even-odd scanline polygon fill (solid or sampled, integer or float) with Active Edge Table and SIMD spans.
- [`LoomShadow`](LoomShadow.spec) — Soft drop-shadow and inner-shadow rasterizers via 9-slice and corner SDFs.
