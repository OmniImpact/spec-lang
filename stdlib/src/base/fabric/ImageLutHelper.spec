#! Package base:fabric
#! Shared 256-entry per-channel RGB lookup-table applicator for ARGB32 [PixelCanvas] effects.

Class is ImageLutHelper{
	replace [String] is namespace: ['base', 'fabric'];

	merge [[String]] is using: [
		['base', 'fabric', PixelCanvas],
		['base', 'sys', as Mem()]
	];

	## Applies a 256-entry channel LUT [lut] to the R, G, B bytes of every pixel in [canvas],
	## preserving the alpha channel unchanged.
	held Function is applyRgbLut(PixelCanvas is canvas, [Int] is lut){
		local Int is addr: canvas:pixelsAddr();
		if { addr == 0 || canvas:width <= 0 || canvas:height <= 0 || lut:length() < 256 } then { return; }
		local Int is count: canvas:width * canvas:height;
		local Int is i: 0;
		while { i < count } {
			local Int is off: i * 4;
			local Int is px: Mem:loadS32(ptr: addr, byteOffset: off);
			local Int is a: px & -16777216;
			local Int is r: lut:get(index: (px >> 16) & 255, default: 0);
			local Int is g: lut:get(index: (px >> 8) & 255, default: 0);
			local Int is b: lut:get(index: px & 255, default: 0);
			Mem:storeI32(ptr: addr, byteOffset: off, val: a | (r << 16) | (g << 8) | b);
			i++;
		}
	}
}
