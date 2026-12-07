#! Package base:scrap
#! Reusable dot-grid drag gripper indicator derived from `ThemeSizes:baseTextPt` and scale.

Class is Gripper{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'fabric', DrawContext]
	];

	held Gripper is shared: Gripper();

	## Computes/returns dot size px (`Int`) from [baseTextPt], [scaleFactor].
	Function of Int is dotSizePx(Float is baseTextPt: 10.0, Float is scaleFactor: 1.0){
		local Int is d: (((baseTextPt * 0.15) * scaleFactor) + 0.5) as Int;
		return if({ d < 1 }, { 1 }, { d });
	}

	## Computes/returns step size px (`Int`) from [baseTextPt], [scaleFactor].
	Function of Int is stepSizePx(Float is baseTextPt: 10.0, Float is scaleFactor: 1.0){
		local Int is s: (((baseTextPt * 0.30) * scaleFactor) + 0.5) as Int;
		return if({ s < 2 }, { 2 }, { s });
	}

	## Computes/returns grid width px (`Int`) from [cols], [baseTextPt], [scaleFactor].
	Function of Int is gridWidthPx(Int is cols: 2, Float is baseTextPt: 10.0, Float is scaleFactor: 1.0){
		if({ cols <= 0 }, { return 0; });
		return (cols - 1) * stepSizePx(baseTextPt: baseTextPt, scaleFactor: scaleFactor) + dotSizePx(baseTextPt: baseTextPt, scaleFactor: scaleFactor);
	}

	## Computes/returns grid height px (`Int`) from [rows], [baseTextPt], [scaleFactor].
	Function of Int is gridHeightPx(Int is rows: 3, Float is baseTextPt: 10.0, Float is scaleFactor: 1.0){
		if({ rows <= 0 }, { return 0; });
		return (rows - 1) * stepSizePx(baseTextPt: baseTextPt, scaleFactor: scaleFactor) + dotSizePx(baseTextPt: baseTextPt, scaleFactor: scaleFactor);
	}

	## Draws a [cols] x [rows] dot gripper starting at ([x], [y]).
	Function is draw(DrawContext is ctx, Int is x, Int is y, Int is color, Int is cols: 2, Int is rows: 3, Float is baseTextPt: 10.0, Float is scaleFactor: 1.0){
		local Int is dot: dotSizePx(baseTextPt: baseTextPt, scaleFactor: scaleFactor);
		local Int is step: stepSizePx(baseTextPt: baseTextPt, scaleFactor: scaleFactor);
		local Int is r: 0;
		while({ r < rows }, {
			local Int is c: 0;
			while({ c < cols }, {
				ctx:fillRect(
					x: x + c * step,
					y: y + r * step,
					w: dot,
					h: dot,
					color: color
				);
				c: c + 1;
			});
			r: r + 1;
		});
	}

	## Draws a [cols] x [rows] dot gripper centered inside ([x], [y], [w], [h]).
	Function is drawCentered(
		DrawContext is ctx,
		Int is x,
		Int is y,
		Int is w,
		Int is h,
		Int is color,
		Int is cols: 2,
		Int is rows: 3,
		Float is baseTextPt: 10.0,
		Float is scaleFactor: 1.0
	){
		local Int is gw: gridWidthPx(cols: cols, baseTextPt: baseTextPt, scaleFactor: scaleFactor);
		local Int is gh: gridHeightPx(rows: rows, baseTextPt: baseTextPt, scaleFactor: scaleFactor);
		draw(ctx: ctx, x: x + (w - gw) / 2, y: y + (h - gh) / 2, color: color, cols: cols, rows: rows, baseTextPt: baseTextPt, scaleFactor: scaleFactor);
	}
}
