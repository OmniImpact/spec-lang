#! Package base:suit
#! Static ARGB bitmap-backed [ICursor] implementation.

## Static bitmap [ICursor] rendered from a [SuitCanvas] with configurable hotspot and [softwareCursor] mode.
Class of ICursor is BitmapCursor{
	replace [String] is namespace: ['base', 'suit'];

	merge [[String]] is using: [
		['base', 'sys', as Mem()],
		['base', 'suit', [ICursor, SuitCanvas]]
	];

	SuitCanvas is canvas: (width: 0, height: 0);
	Int is hotSpotX: 0;
	Int is hotSpotY: 0;
	Boolean is softwareCursor: false;

	replace Function is init(
		SuitCanvas is canvas: (width: 0, height: 0),
		Int is hotX: 0,
		Int is hotY: 0,
		Boolean is softwareCursor: false
	){
		:canvas: canvas;
		hotSpotX: hotX;
		hotSpotY: hotY;
		:softwareCursor: softwareCursor;
	}

	replace Function of Int is width(){ return canvas:width; }
	replace Function of Int is height(){ return canvas:height; }
	replace Function of Int is hotX(){ return hotSpotX; }
	replace Function of Int is hotY(){ return hotSpotY; }
	replace Function of Boolean is isSoftwareCursor(){ return softwareCursor; }
	replace Function of Boolean is isAnimated(){ return false; }
	replace Function of Boolean is step(Int is _nowMs){ return false; }

	replace Function is renderFrame(SuitCanvas is target, Float is _scale, Int is _nowMs){
		local Int is w: canvas:width;
		local Int is h: canvas:height;
		if { w <= 0 || h <= 0 } then { return; }
		target:resize(width: w, height: h);
		local Int is srcPtr: canvas:pixelsAddr();
		local Int is dstPtr: target:pixelsAddr();
		if { srcPtr != 0 && dstPtr != 0 } then {
			Mem:copy(dst: dstPtr, src: srcPtr, bytes: w * h * 4);
		}
	}
}
