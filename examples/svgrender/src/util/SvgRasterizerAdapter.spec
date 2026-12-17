#! Package svgrender:util
#! Filesystem and `SvgRenderer` adapter implementing [ISvgRasterizer].

## Concrete [ISvgRasterizer] backed by `base:fabric:svg:SvgRenderer` and `base:sys:File`.
Class of ISvgRasterizer is SvgRasterizerAdapter{
	replace [String] is namespace: ['svgrender', 'util'];

	merge [[String]] is using: [
		['base', 'fabric', [DrawContext, PixelCanvas]],
		['base', 'fabric', 'svg', SvgRenderer],
		['base', 'struct', Array],
		['base', 'sys', [as Defer(), as File(), as Mem()]],
		['svgrender', 'coordinator', 'interfaces', ISvgRasterizer]
	];

	replace Function of String is readSvgFile(String is path){
		return File:fileReadResult(path: path):unwrapOr(default: '');
	}

	replace Function of PixelCanvas is renderSvg(String is svgSrc, Int is size, Int is bgArgb){
		local PixelCanvas is canvas: (width: size, height: size);
		canvas:clear(color: bgArgb);
		local DrawContext is dc: (canvas: canvas);
		SvgRenderer:shared:draw(ctx: dc, svgSrc: svgSrc, x: 0, y: 0, widthPx: size, heightPx: size);
		return canvas;
	}

	replace Function of Boolean is writeTextFile(String is path, String is content){
		return File:fileWriteResult(path: path, content: content):isOk();
	}

	local Function of Int is allocCstr(String is s){
		local Int is len: s:length();
		local Int is ptr: Mem:alloc(bytes: len + 1);
		times len { (Int is i)
			Mem:storeByte(ptr: ptr, byteOffset: i, val: s:byteAt(index: i, default: 0));
		}
		Mem:storeByte(ptr: ptr, byteOffset: len, val: 0);
		return ptr;
	}

	replace Function of Boolean is writeBytesFile(String is path, Array of Int is bytes){
		local Int is len: bytes:length();
		if { len == 0 } then { return false; }
		local Int is buf: Mem:alloc(bytes: len);
		if { buf == 0 } then { return false; }
		Defer:push(action: { Mem:free(ptr: buf); });

		times len { (Int is i)
			Mem:storeByte(ptr: buf, byteOffset: i, val: bytes:get(index: i));
		}

		local Int is pCstr: allocCstr(s: path);
		local Int is mCstr: allocCstr(s: 'wb');
		Defer:push(action: { Mem:free(ptr: pCstr); Mem:free(ptr: mCstr); });

		local Int is handle: File:rawOpen(pathCstr: pCstr, modeCstr: mCstr);
		if { handle == 0 } then { return false; }
		Defer:push(action: { File:rawClose(handle: handle); });

		local Int is written: File:rawWriteChunk(handle: handle, srcAddr: buf, len: len);
		return written == len;
	}
}
