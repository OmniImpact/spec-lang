#! Package base:scrap
#! Filled directional triangle primitive ([Node] and inline `draw` helper) for arrows, chevrons, and indicators.

Class of Node is Triangle{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'sys', as Conditional()],
		['base', 'fabric', DrawContext],
		['base', 'suit', 'layout', [Node, Size, Constraints]]
	];

	held Int is UP: 0;
	held Int is DOWN: 1;
	held Int is LEFT: 2;
	held Int is RIGHT: 3;
	held Triangle is shared: Triangle();

	Int is direction: 1;
	Float is sizePt: 0.0;
	Int is color: 0;

	## Initializes a new [Triangle] instance with [direction], [sizePt], [color].
	replace Function is init(
		Int is direction: 1,
		Float is sizePt: 0.0,
		Int is color: 0
	){
		:direction: direction;
		:sizePt: sizePt;
		:color: color;
		:pointerTransparent: true;
	}

	## Draws a crisp filled triangle pointing in [direction] (`UP`, `DOWN`, `LEFT`, `RIGHT`) centered in ([x], [y], [w], [h]).
	held Function is draw(
		DrawContext is ctx,
		Int is x,
		Int is y,
		Int is w,
		Int is h,
		Int is color,
		Int is direction: 1
	){
		Triangle:shared:drawImpl(ctx: ctx, x: x, y: y, w: w, h: h, color: color, direction: direction);
	}

	## Executes draw impl with [ctx], [x], [y], [w], ....
	Function is drawImpl(
		DrawContext is ctx,
		Int is x,
		Int is y,
		Int is w,
		Int is h,
		Int is color,
		Int is direction: 1
	){
		if({ w <= 0 || h <= 0 }, { return; });
		local Int is span: if({ direction == 0 || direction == 1 }, {
			local Int is base: if({ w < h * 2 - 1 }, { w }, { h * 2 - 1 });
			if({ base % 2 == 0 }, { base - 1 }, { base })
		}, {
			local Int is base: if({ h < w * 2 - 1 }, { h }, { w * 2 - 1 });
			if({ base % 2 == 0 }, { base - 1 }, { base })
		});
		if({ span < 1 }, { return; });
		local Int is depth: (span + 1) / 2;
		local Int is ox: x + ((w - (if({ direction == 0 || direction == 1 }, { span }, { depth }))) / 2);
		local Int is oy: y + ((h - (if({ direction == 0 || direction == 1 }, { depth }, { span }))) / 2);

		local Int is step: 0;
		while({ step < depth }, {
			local Int is runLen: 1 + (step * 2);
			local Int is inset: (span - runLen) / 2;
			if({ direction == 0 }, {
				ctx:fillRect(x: ox + inset, y: oy + step, w: runLen, h: 1, color: color);
			});
			if({ direction == 1 }, {
				ctx:fillRect(x: ox + inset, y: oy + (depth - 1 - step), w: runLen, h: 1, color: color);
			});
			if({ direction == 2 }, {
				ctx:fillRect(x: ox + step, y: oy + inset, w: 1, h: runLen, color: color);
			});
			if({ direction == 3 }, {
				ctx:fillRect(x: ox + (depth - 1 - step), y: oy + inset, w: 1, h: runLen, color: color);
			});
			step: step + 1;
		});
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		local Float is uiSf: :activeTheme:sizes:uiScaleFactor;
		local Float is pt: if({ :sizePt > 0.0 }, { :sizePt }, { :activeTheme:sizes:baseTextPt * 0.6 });
		local Int is s: :px(pt: pt * uiSf);
		if({ s < 4 }, { s: 4; });
		return Size(width: c:clampW(w: s), height: c:clampH(h: s));
	}

	## Paints this node onto [ctx].
	replace Function is onPaint(DrawContext is ctx){
		if({ :bounds:width <= 0 || :bounds:height <= 0 }, { return; });
		local Int is col: if({ :color != 0 }, {
			:color
		}, {
			:activeTheme:foreground:background:fill:baseColorA():toArgb()
		});
		Triangle:draw(
			ctx: ctx,
			x: :bounds:x,
			y: :bounds:y,
			w: :bounds:width,
			h: :bounds:height,
			color: col,
			direction: :direction
		);
	}
}
