#! Package base:fabric:svg
#! Shared fade-in state tracker for widgets rendering asynchronous [SvgRenderer] bitmaps.

Class is SvgFadeTracker{
	replace [String] is namespace: ['base', 'fabric', 'svg'];

	merge [[String]] is using: [
		['base', 'sys', Time],
		['base', 'fabric', 'svg', [SvgRenderer, SvgBitmap]]
	];

	held Int is FADE_DURATION_MS: 160;

	local Time is clock: Time();
	Boolean is awaiting: false;
	Int is startMs: -1;
	String is lastKey: '';

	## Checks [SvgRenderer:shared] for ([svg], [w], [h]). Returns `-1` while rasterizing
	## off-thread, or `0..255` opacity when ready (fading in smoothly if it waited).
	Function of Int is resolveOpacity(String is svg, Int is w, Int is h){
		if({ svg == '' || w <= 0 || h <= 0 }, { return -1; });
		local String is key: svg . ':' . (w as String) . 'x' . (h as String);
		if({ key != :lastKey }, {
			:lastKey: key;
			:awaiting: false;
			:startMs: -1;
		});
		local SvgBitmap is bmp: SvgRenderer:shared:tryGetBitmap(svgSrc: svg, widthPx: w, heightPx: h);
		if({ bmp:width <= 0 || bmp:height <= 0 }, {
			:awaiting: true;
			return -1;
		});
		if({ :awaiting && :startMs < 0 }, {
			:awaiting: false;
			:startMs: :clock:monotonicMs();
		});
		if({ :startMs >= 0 }, {
			local Int is dt: :clock:monotonicMs() - :startMs;
			if({ dt >= SvgFadeTracker:FADE_DURATION_MS }, {
				:startMs: -1;
				return 255;
			});
			local Float is t: (dt as Float) / (SvgFadeTracker:FADE_DURATION_MS as Float);
			local Float is inv: 1.0 - t;
			local Float is eased: 1.0 - (inv * inv);
			local Int is op: (eased * 255.0) as Int;
			if({ op < 0 }, { return 0; });
			if({ op > 255 }, { return 255; });
			return op;
		});
		return 255;
	}

	## Returns `true` while a fade-in animation is actively progressing at [nowMs].
	Function of Boolean is isAnimating(Int is nowMs){
		return :startMs >= 0 && (nowMs - :startMs) < SvgFadeTracker:FADE_DURATION_MS;
	}
}
