#! Package specdraw:view
#! Reusable color swatch [Node] supporting transparent checkerboard and reactive [IntEmitter] colors.

## Small rectangular swatch node rendering a solid color or transparent checkerboard.
Class of Node is ColorSwatchNode{
	replace [String] is namespace: ['specdraw', 'view'];

	merge [[String]] is using: [
		['base', 'signal', [IntEmitter, SignalBag]],
		['base', 'fabric', DrawContext],
		['base', 'suit', 'layout', [Constraints, Node, Size]]
	];

	Int is swatchColor: 0xFFFFFFFF;
	Int is widthPx: 18;
	Int is heightPx: 18;
	Int is borderColor: 0xFF666670;

	local SignalBag is bag: ();

	## Initializes a [ColorSwatchNode] with static or [IntEmitter]-backed [color].
	replace Function is init(
		Int | IntEmitter is color: 0xFFFFFFFF,
		Int is widthPx: 18,
		Int is heightPx: 18,
		Int is borderColor: 0xFF666670
	){
		:widthPx: widthPx;
		:heightPx: heightPx;
		:borderColor: borderColor;
		match color when [
			IntEmitter: { (IntEmitter is em)
				swatchColor: em:current();
				bag:track(slot: 'col', emitter: em, collector: em:collect(onEmit: local Function(Int is v){
					swatchColor: v;
					invalidate();
				}));
			},
			Int: { (Int is v)
				swatchColor: v;
			}
		]
	}

	replace Function is onDispose(){
		bag:clear();
	}

	replace Function of Size is onMeasure(Constraints is c){
		return Size(width: widthPx, height: heightPx);
	}

	replace Function is onPaint(DrawContext is ctx){
		local Int is x: bounds:x;
		local Int is y: bounds:y;
		local Int is w: bounds:width;
		local Int is h: bounds:height;
		if { w <= 0 || h <= 0 } then { return; }
		local Int is alpha: (swatchColor >> 24) & 255;
		if { alpha < 255 } then {
			paintCheckerboard(ctx: ctx, ox: x, oy: y, w: w, h: h);
		}
		if { alpha > 0 } then {
			ctx:fillRect(x: x, y: y, w: w, h: h, color: swatchColor);
		}
		ctx:strokeRect(x: x, y: y, w: w, h: h, color: borderColor, thickness: 1);
	}

	local Function is paintCheckerboard(DrawContext is ctx, Int is ox, Int is oy, Int is w, Int is h){
		local Int is cell: 5;
		ctx:fillRect(x: ox, y: oy, w: w, h: h, color: 0xFFE8E8E8);
		local Int is py: 0;
		local Int is row: 0;
		while { py < h } {
			local Int is ch: if({ py + cell <= h }, { cell }, { h - py });
			local Int is px: if({ (row & 1) == 1 }, { cell }, { 0 });
			while { px < w } {
				local Int is cw: if({ px + cell <= w }, { cell }, { w - px });
				ctx:fillRect(x: ox + px, y: oy + py, w: cw, h: ch, color: 0xFFB8B8B8);
				px: px + cell * 2;
			}
			py: py + cell;
			row: row + 1;
		}
	}
}
