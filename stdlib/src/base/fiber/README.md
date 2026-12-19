# `base:fiber`

Low-level pure-Spec ARGB8888 pixel-blending, blitting, and filtering primitives backing `base:loom` and `base:fabric`.

## Key Types

- [`FiberTarget`](FiberTarget.spec) — Lightweight raster target descriptor holding a raw ARGB8888 pixel buffer pointer and effective clip/opacity bounds.
- [`FiberBlend`](FiberBlend.spec) — Stateless Porter-Duff src-over alpha blending and ARGB8888 channel helpers (premultiplied internal buffers with straight-ARGB API boundaries).
- [`FiberBlit`](FiberBlit.spec) — Clipped ARGB8888, alpha-mask, and luminance-tinted buffer blitting primitives.
- [`FiberFilter`](FiberFilter.spec) — In-place region pixel filters (grayscale, invert, tint, separable box blur).
- [`RenderQuality`](RenderQuality.spec) — Quality tier enum controlling anti-aliasing and curve tessellation resolution.
