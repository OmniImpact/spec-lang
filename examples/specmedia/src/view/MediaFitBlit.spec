#! Package specmedia:view
#! Aspect-preserving fit-to-bounds raster blitter for [PixelCanvas] images and video frames.

## Aspect-preserving [PixelCanvas] blitter using [DrawContext:blitArgbScaled].
Class is MediaFitBlit{
	replace [String] is namespace: ['specmedia', 'view'];

	merge [[String]] is using: [
		['base', 'fabric', [DrawContext, PixelCanvas]],
		['base', 'suit', 'layout', Rect]
	];

	## Draws [src] centered and scaled to fit within [bounds] on [ctx], preserving aspect ratio.
	held Function is drawFit(DrawContext is ctx, PixelCanvas is src, Rect is bounds){
		if { bounds:width <= 0 || bounds:height <= 0 || src:width <= 0 || src:height <= 0 } then { return; }
		local Int is srcAddr: src:pixelsAddr();
		if { srcAddr == 0 } then { return; }

		local Float is sx: (bounds:width as Float) / (src:width as Float);
		local Float is sy: (bounds:height as Float) / (src:height as Float);
		local Float is scale: if({ sx < sy }, { sx }, { sy });
		local Int is fitW: ((src:width as Float) * scale) as Int;
		local Int is fitH: ((src:height as Float) * scale) as Int;
		if { fitW < 1 } then { fitW: 1; }
		if { fitH < 1 } then { fitH: 1; }

		local Int is ox: bounds:x + ((bounds:width - fitW) / 2);
		local Int is oy: bounds:y + ((bounds:height - fitH) / 2);
		ctx:blitArgbScaled(x: ox, y: oy, w: fitW, h: fitH, srcAddr: srcAddr, srcW: src:width, srcH: src:height);
	}
}
