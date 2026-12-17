#! Package theofractal:model
#! Registry of available [Fractal] implementations and selector option names.

Class is FractalRegistry{
	replace [String] is namespace: ['theofractal', 'model'];

	merge [[String]] is using: [
		['theofractal', 'model', [Fractal, FractalKind]],
		['theofractal', 'model', 'fractals', [SierpinskiFractal, SnowflakeFractal, MandelbrotFractal, BarnsleyFernFractal, JuliaFractal, BurningShipFractal, DragonFractal]]
	];

	Array of Fractal is fractals: Array([
		SierpinskiFractal(),
		SnowflakeFractal(),
		MandelbrotFractal(),
		BarnsleyFernFractal(),
		JuliaFractal(),
		BurningShipFractal(),
		DragonFractal()
	]);

	## Returns a 0-or-1-element array containing the [Fractal] matching [kind], or empty if none.
	Function of Array of Fractal is findByKind(FractalKind is kind){
		local Int is i: 0;
		while { i < fractals:length() } {
			local Fractal is f: fractals:get(index: i);
			if { f:kind() == kind } then {
				return Array([f]);
			}
			i++;
		}
		return Array();
	}
}
