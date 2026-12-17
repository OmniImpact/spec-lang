#! Package theofractal:model
#! Enumeration of available fractal types in TheoFractal.

Enum is FractalKind{
	replace [String] is namespace: ['theofractal', 'model'];

	SIERPINSKI,
	SNOWFLAKE,
	MANDELBROT,
	BARNSLEY_FERN,
	JULIA,
	BURNING_SHIP,
	DRAGON
}
