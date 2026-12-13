#! Package base:suit
#! Vector SVG-backed [ICursor] implementation with HiDPI rasterization.

## Vector SVG [ICursor] rasterized at the active display scale via [SvgRenderer].
Class of ICursor is SvgCursor{
	replace [String] is namespace: ['base', 'suit'];

	merge [[String]] is using: [
		['base', 'sys', as Mem()],
		['base', 'fabric', 'svg', [SvgAsset, SvgBitmap, SvgRenderer]],
		['base', 'suit', [ICursor, SuitCanvas]]
	];

	SvgAsset is asset: ();
	Int is sizePx: 24;
	Int is hotSpotX: 0;
	Int is hotSpotY: 0;
	Boolean is softwareCursor: false;

	replace Function is init(
		SvgAsset is asset: (),
		Int is sizePx: 24,
		Int is hotX: 0,
		Int is hotY: 0,
		Boolean is softwareCursor: false
	){
		:asset: asset;
		:sizePx: if({ sizePx > 0 }, { sizePx }, { 24 });
		hotSpotX: hotX;
		hotSpotY: hotY;
		:softwareCursor: softwareCursor;
	}

	replace Function of Int is width(){ return sizePx; }
	replace Function of Int is height(){ return sizePx; }
	replace Function of Int is hotX(){ return hotSpotX; }
	replace Function of Int is hotY(){ return hotSpotY; }
	replace Function of Boolean is isSoftwareCursor(){ return softwareCursor; }
	replace Function of Boolean is isAnimated(){ return false; }
	replace Function of Boolean is step(Int is _nowMs){ return false; }

	replace Function is renderFrame(SuitCanvas is target, Float is scale, Int is _nowMs){
		if { asset:isEmpty() } then { return; }
		local Float is s: if({ scale > 0.25 }, { scale }, { 1.0 });
		local Int is px: ((sizePx as Float) * s + 0.5) as Int;
		if { px < 8 } then { px: 8; }
		local SvgBitmap is bmp: SvgRenderer:shared:rasterizeAsset(asset: asset, widthPx: px, heightPx: px);
		if { bmp:argbAddr == 0 || bmp:width <= 0 || bmp:height <= 0 } then { return; }
		target:resize(width: bmp:width, height: bmp:height);
		local Int is dstPtr: target:pixelsAddr();
		if { dstPtr != 0 } then {
			Mem:copy(dst: dstPtr, src: bmp:argbAddr, bytes: bmp:width * bmp:height * 4);
		}
	}
}
