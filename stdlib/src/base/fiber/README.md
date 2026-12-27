# `base:fiber`

Pixel blending, image blitting, and filtering helpers backing `base:loom` and `base:fabric`.

## Key Types

- [`FiberTarget`](FiberTarget.spec) — Lightweight drawing target wrapping a pixel buffer with clipping and opacity bounds.
- [`FiberBlend`](FiberBlend.spec) — Alpha blending and color-channel helpers (premultiplied internally, standard ARGB at the API boundary).
- [`FiberBlit`](FiberBlit.spec) — Clipped image, alpha-mask, and tinted buffer copying helpers.
- [`FiberFilter`](FiberFilter.spec) — In-place region pixel filters (grayscale, invert, tint, separable box blur).
- [`RenderQuality`](RenderQuality.spec) — Quality tier enum controlling anti-aliasing and curve tessellation resolution.
