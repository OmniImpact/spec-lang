# `base:loom`

Fast 2D shape rasterizers drawing into [`base:fiber:FiberTarget`](../fiber/README.md), with selectable `RenderQuality` anti-aliasing tiers.

## Key Types

- [`LoomRect`](LoomRect.spec) — Rectangle, border, and smooth rounded-rectangle drawing.
- [`LoomLine`](LoomLine.spec) — Anti-aliased line, polyline, dashed-line, and arrow drawing.
- [`LoomCurve`](LoomCurve.spec) — Circle, ellipse, and quadratic/cubic Bezier curve drawing.
- [`LoomPolygon`](LoomPolygon.spec) — Fast filled polygons (solid or gradient/sampled).
- [`LoomShadow`](LoomShadow.spec) — Smooth drop-shadow and inner-shadow rendering.
