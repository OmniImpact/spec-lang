#! Package base:fabric
#! Off-screen ARGB8888 pixel canvas backing 2D software rendering in [DrawContext].

Class is PixelCanvas{
	replace [String] is namespace: ['base', 'fabric'];

	merge [[String]] is using: [
		['base', 'sys', as Mem()]
	];

	held PixelCanvas is EMPTY: (width: 0, height: 0);

	Int is width: 0;
	Int is height: 0;
	Int is pixelsPtr: 0;
	Int is byteSize: 0;

	## Initializes a new [PixelCanvas] with [width] and [height].
	replace Function is init(Int is width: 800, Int is height: 600){
		resize(width: width, height: height);
	}

	## Resizes (reallocating if needed) the backing ARGB8888 buffer.
	Function is resize(Int is width, Int is height){
		if { width <= 0 || height <= 0 } then { return; }
		if { :width == width && :height == height && pixelsPtr != 0 } then { return; }
		local Int is needed: width * height * 4;
		if { pixelsPtr == 0 } then {
			pixelsPtr: Mem:alloc(bytes: needed);
			byteSize: needed;
		} else {
			if { needed > byteSize } then {
				pixelsPtr: Mem:realloc(ptr: pixelsPtr, bytes: needed);
				byteSize: needed;
			}
		}
		:width: width;
		:height: height;
	}

	## Packs 8-bit R, G, B, A channels into an ARGB8888 integer.
	Function of Int is argb(Int is r, Int is g, Int is b, Int is a: 255){
		return ((a & 255) << 24) | ((r & 255) << 16) | ((g & 255) << 8) | (b & 255);
	}

	## Writes a single ARGB8888 pixel at ([x], [y]) with bounds clipping.
	Function is setPixel(Int is x, Int is y, Int is color){
		if { pixelsPtr == 0 || x < 0 || y < 0 || x >= width || y >= height } then { return; }
		Mem:storeI32(ptr: pixelsPtr, byteOffset: ((y * width) + x) * 4, val: color);
	}

	## Reads a single ARGB8888 pixel at ([x], [y]), returning 0 when out of bounds.
	Function of Int is getPixel(Int is x, Int is y){
		if { pixelsPtr == 0 || x < 0 || y < 0 || x >= width || y >= height } then { return 0; }
		return Mem:loadI32(ptr: pixelsPtr, byteOffset: ((y * width) + x) * 4);
	}

	## Fills a rectangle ([x], [y], [w], [h]) with [color].
	Function is fillRect(Int is x, Int is y, Int is w, Int is h, Int is color){
		if { pixelsPtr == 0 || w <= 0 || h <= 0 } then { return; }
		local Int is x0: if({ x < 0 }, { 0 }, { x });
		local Int is y0: if({ y < 0 }, { 0 }, { y });
		local Int is x1: if({ x + w > width }, { width }, { x + w });
		local Int is y1: if({ y + h > height }, { height }, { y + h });
		local Int is rw: x1 - x0;
		local Int is rh: y1 - y0;
		if { rw <= 0 || rh <= 0 } then { return; }

		if { color == 0 && x0 == 0 && rw == width } then {
			Mem:set(dst: pixelsPtr + (y0 * width) * 4, byteVal: 0, bytes: rh * width * 4);
			return;
		}

		local Int is row0Addr: pixelsPtr + (y0 * width + x0) * 4;
		Mem:storeI32(ptr: row0Addr, byteOffset: 0, val: color);
		local Int is filled: 1;
		while { filled < rw } {
			local Int is chunk: if({ filled <= rw - filled }, { filled }, { rw - filled });
			Mem:copy(dst: row0Addr + filled * 4, src: row0Addr, bytes: chunk * 4);
			filled: filled + chunk;
		}

		local Int is rowBytes: rw * 4;
		local Int is strideBytes: width * 4;
		local Int is py: 1;
		while { py < rh } {
			Mem:copy(dst: row0Addr + py * strideBytes, src: row0Addr, bytes: rowBytes);
			py: py + 1;
		}
	}

	## Clears the entire canvas to [color] (premultiplied when translucent).
	Function is clear(Int is color){
		local Int is a: (color >> 24) & 255;
		local Int is effCol: color;
		if { a <= 0 } then {
			effCol: 0;
		} else if { a < 255 } then {
			local Int is pr: (((color >> 16) & 255) * a + 127) / 255;
			local Int is pg: (((color >> 8) & 255) * a + 127) / 255;
			local Int is pb: ((color & 255) * a + 127) / 255;
			effCol: (a << 24) | (pr << 16) | (pg << 8) | pb;
		}
		fillRect(x: 0, y: 0, w: width, h: height, color: effCol);
	}

	## Returns the raw pointer to the ARGB8888 pixel buffer.
	Function of Int is pixelsAddr(){
		return pixelsPtr;
	}

	## Frees the backing pixel buffer.
	Function is dispose(){
		if { pixelsPtr != 0 } then {
			Mem:free(ptr: pixelsPtr);
			pixelsPtr: 0;
			byteSize: 0;
			width: 0;
			height: 0;
		}
	}

	## Ensures the backing pixel buffer is freed on ARC destruction.
	replace Function is destroy(){
		dispose();
	}
}
