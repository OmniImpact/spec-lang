#! Package specmedia:view
#! Aspect-preserving fit-to-bounds raster blitter for [PixelCanvas] images and video frames.

Class is MediaFitBlit{
	replace [String] is namespace: ['specmedia', 'view'];

	merge [[String]] is using: [
		['base', 'sys', as Mem()],
		['base', 'fabric', [DrawContext, PixelCanvas]],
		['base', 'suit', 'layout', Rect]
	];

	## Draws [src] centered and scaled to fit within [bounds] on [ctx], preserving aspect ratio.
	held Function is drawFit(DrawContext is ctx, PixelCanvas is src, Rect is bounds){
		if { bounds:width <= 0 || bounds:height <= 0 || src:width <= 0 || src:height <= 0 } then { return; }
		local Int is dstAddr: ctx:canvas:pixelsAddr();
		local Int is srcAddr: src:pixelsAddr();
		if { dstAddr == 0 || srcAddr == 0 } then { return; }

		local Float is sx: (bounds:width as Float) / (src:width as Float);
		local Float is sy: (bounds:height as Float) / (src:height as Float);
		local Float is scale: if({ sx < sy }, { sx }, { sy });
		local Int is fitW: ((src:width as Float) * scale) as Int;
		local Int is fitH: ((src:height as Float) * scale) as Int;
		if { fitW < 1 } then { fitW: 1; }
		if { fitH < 1 } then { fitH: 1; }

		local Int is ox: bounds:x + ((bounds:width - fitW) / 2);
		local Int is oy: bounds:y + ((bounds:height - fitH) / 2);
		local Int is cw: ctx:canvas:width;
		local Int is ch: ctx:canvas:height;
		local Int is sw: src:width;
		local Int is sh: src:height;

		local Int is y0: if({ oy < 0 }, { 0 }, { oy });
		local Int is y1: if({ oy + fitH > ch }, { ch }, { oy + fitH });
		local Int is x0: if({ ox < 0 }, { 0 }, { ox });
		local Int is x1: if({ ox + fitW > cw }, { cw }, { ox + fitW });
		if { x0 >= x1 || y0 >= y1 } then { return; }

		local Int is dy: y0;
		while { dy < y1 } {
			local Int is srcY: ((dy - oy) * sh) / fitH;
			if { srcY >= sh } then { srcY: sh - 1; }
			local Int is srcRow: srcAddr + (srcY * sw * 4);
			local Int is dstRow: dstAddr + (dy * cw * 4);
			local Int is dx: x0;
			while { dx < x1 } {
				local Int is srcX: ((dx - ox) * sw) / fitW;
				if { srcX >= sw } then { srcX: sw - 1; }
				local Int is px: Mem:loadI32(ptr: srcRow, byteOffset: srcX * 4);
				Mem:storeI32(ptr: dstRow, byteOffset: dx * 4, val: px);
				dx: dx + 1;
			}
			dy: dy + 1;
		}
	}
}
