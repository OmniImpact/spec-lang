#! Package base:fabric:svg
#! Shared fade-in state tracker for widgets rendering asynchronous [SvgRenderer] bitmaps.

Class is SvgFadeTracker{
	replace [String] is namespace: ['base', 'fabric', 'svg'];

	merge [[String]] is using: [
		['base', 'sys', Time],
		['base', 'fabric', 'svg', [SvgAsset, SvgRenderer, SvgBitmap]]
	];

	held Int is FADE_DURATION_MS: 160;

	local Time is clock: ();
	Boolean is awaiting: false;
	Int is startMs: -1;
	String is lastKey: '';

	local Function of Int is resolveOpacityForKey(String is key, SvgBitmap is bmp){
		if { key != lastKey } then {
			lastKey: key;
			awaiting: false;
			startMs: -1;
		}
		if { bmp:width <= 0 || bmp:height <= 0 } then {
			awaiting: true;
			return -1;
		}
		if { awaiting && startMs < 0 } then {
			awaiting: false;
			startMs: clock:monotonicMs();
		}
		if { startMs >= 0 } then {
			local Int is dt: clock:monotonicMs() - startMs;
			if { dt >= SvgFadeTracker:FADE_DURATION_MS } then {
				startMs: -1;
				return 255;
			}
			local Float is t: (dt as Float) / (SvgFadeTracker:FADE_DURATION_MS as Float);
			local Float is inv: 1.0 - t;
			local Float is eased: 1.0 - (inv * inv);
			local Int is op: (eased * 255.0) as Int;
			if { op < 0 } then { return 0; }
			if { op > 255 } then { return 255; }
			return op;
		}
		return 255;
	}

	## Checks [SvgRenderer:shared] for ([svg], [w], [h]). Returns `-1` while rasterizing
	## off-thread, or `0..255` opacity when ready (fading in smoothly if it waited).
	Function of Int is resolveOpacity(String is svg, Int is w, Int is h){
		if { svg == '' || w <= 0 || h <= 0 } then { return -1; }
		local String is key: "{{svg}}:{{w}}x{{h}}";
		local SvgBitmap is bmp: SvgRenderer:shared:tryGetBitmap(svgSrc: svg, widthPx: w, heightPx: h);
		return resolveOpacityForKey(key: key, bmp: bmp);
	}

	## Checks [SvgRenderer:shared] for pre-parsed [asset] at ([w], [h]).
	Function of Int is resolveAssetOpacity(SvgAsset is asset, Int is w, Int is h){
		if { asset:isEmpty() || w <= 0 || h <= 0 } then { return -1; }
		local String is key: "{{asset:svgSrc}}:{{w}}x{{h}}";
		local SvgBitmap is bmp: SvgRenderer:shared:tryGetAssetBitmap(asset: asset, widthPx: w, heightPx: h);
		return resolveOpacityForKey(key: key, bmp: bmp);
	}

	## Returns `true` while a fade-in animation is actively progressing at [nowMs].
	Function of Boolean is isAnimating(Int is nowMs){
		return startMs >= 0 && (nowMs - startMs) < SvgFadeTracker:FADE_DURATION_MS;
	}
}
