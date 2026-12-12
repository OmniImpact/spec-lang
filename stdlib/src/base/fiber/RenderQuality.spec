#! Package base:fiber
#! Rendering quality tiers controlling anti-aliasing and curve tessellation resolution.

## Quality tier for 2D canvas and [DrawContext] rasterization.
Enum is RenderQuality{
	replace [String] is namespace: ['base', 'fiber'];

	LOW,
	MEDIUM,
	HIGH
}
