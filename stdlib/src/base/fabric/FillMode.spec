#! Package base:fabric
#! Fill mode for [FillStyle].

Enum is FillMode{
	replace [String] is namespace: ['base', 'fabric'];

	SOLID,
	LINEAR,
	RADIAL,
	GRAIN,
	VORONOI,
	CLOUDS,
	NOISE,
	PERLIN
}
