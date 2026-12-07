#! Package base:fabric:svg
#! Completed background SVG rasterization result returned to the UI thread cache.

Class is SvgRasterResult{
	replace [String] is namespace: ['base', 'fabric', 'svg'];

	merge [[String]] is using: [
		['base', 'fabric', 'svg', SvgBitmap]
	];

	String is cacheKey: '';
	SvgBitmap is bitmap: SvgBitmap();
}
