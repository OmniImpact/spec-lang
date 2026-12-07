#! Package base:fabric:svg
#! Cached rasterized SVG bitmap holding both alpha-coverage mask and pre-colored ARGB8888 buffer.

Class is SvgBitmap{
	replace [String] is namespace: ['base', 'fabric', 'svg'];

	merge [[String]] is using: [
		['base', 'sys', as Mem()]
	];

	Int is width: 0;
	Int is height: 0;
	Int is maskAddr: 0;
	Int is argbAddr: 0;

	## Destroys native/backing storage owned by this instance.
	Function is destroy(){
		if { maskAddr != 0 } then { Mem:free(ptr: maskAddr); maskAddr: 0; }
		if { argbAddr != 0 } then { Mem:free(ptr: argbAddr); argbAddr: 0; }
	}
}
