#! Package base:scrap
#! Horizontal or vertical line primitive ([Node] and inline `draw` helper) for dividers, bar caps, and rules.

Class of Node is Line{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'fabric', [DrawContext, StrokeStyle]],
		['base', 'suit', 'layout', [Node, Size, Constraints]]
	];

	held Int is HORIZONTAL: 0;
	held Int is VERTICAL: 1;
	held Int is DIAGONAL: 2;

	Int is orientation: 0;
	Float is lengthPt: 0.0;
	Float is thicknessPt: 0.0;
	Int is color: 0;
	Int is secondaryColor: 0;
	StrokeStyle is style: StrokeStyle:SINGLE;

	## Initializes a new [Line] instance with [orientation], [lengthPt], [thicknessPt], [color], ....
	replace Function is init(
		Int is orientation: 0,
		Float is lengthPt: 0.0,
		Float is thicknessPt: 0.0,
		Int is color: 0,
		Int is secondaryColor: 0,
		StrokeStyle is style: StrokeStyle:SINGLE
	){
		:orientation: orientation;
		:lengthPt: lengthPt;
		:thicknessPt: thicknessPt;
		:color: color;
		:secondaryColor: secondaryColor;
		:style: style;
		pointerTransparent: true;
	}

	## Draws a line of [length] and [thickness] starting at ([x], [y]) in [orientation] (`HORIZONTAL` or `VERTICAL`).
	held Function is draw(
		DrawContext is ctx,
		Int is x,
		Int is y,
		Int is length,
		Int is thickness,
		Int is color,
		Int is orientation: 0,
		StrokeStyle is style: StrokeStyle:SINGLE,
		Int is secondaryColor: 0
	){
		Conditional:if({ length <= 0 || thickness <= 0 }, { return; });
		Conditional:if({ orientation == 0 }, {
			ctx:drawDivider(x: x, y: y, w: length, h: thickness, color: color, thickness: thickness, style: style, secondaryColor: secondaryColor);
		}, {
			ctx:drawDivider(x: x, y: y, w: thickness, h: length, color: color, thickness: thickness, style: style, secondaryColor: secondaryColor);
		});
	}

	## Draws an anti-aliased line segment from ([x0], [y0]) to ([x1], [y1]) with [thickness] in pixels.
	held Function is drawSegment(
		DrawContext is ctx,
		Int is x0,
		Int is y0,
		Int is x1,
		Int is y1,
		Int is color,
		Float is thickness: 1.0
	){
		Conditional:if({ thickness <= 0.0 || color == 0 }, { return; });
		ctx:drawLine(x0: x0, y0: y0, x1: x1, y1: y1, color: color, thickness: thickness);
	}

	local Function of Int is effThicknessPx(){
		local Float is tPt: if({ thicknessPt > 0.0 }, {
			thicknessPt
		}, {
			activeTheme:panel:resolvedEdge():thicknessPt
		});
		local Int is t: px(pt: tPt * activeTheme:sizes:uiScaleFactor);
		return if({ t < 1 }, { 1 }, { t });
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Int is th: effThicknessPx();
		local Int is len: if({ lengthPt > 0.0 }, {
			px(pt: lengthPt * uiSf)
		}, {
			if({ orientation == 0 }, {
				if({ c:isBoundedW() }, { c:maxW }, { px(pt: (activeTheme:sizes:baseTextPt * 4.0) * uiSf) })
			}, {
				if({ c:isBoundedH() }, { c:maxH }, { px(pt: (activeTheme:sizes:baseTextPt * 4.0) * uiSf) })
			})
		});
		if { orientation == 0 } then {
			return Size(width: c:clampW(w: len), height: c:clampH(h: th));
		}
		return Size(width: c:clampW(w: th), height: c:clampH(h: len));
	}

	## Paints this node onto [ctx].
	replace Function is onPaint(DrawContext is ctx){
		if { bounds:width <= 0 || bounds:height <= 0 } then { return; }
		local Int is col: if({ color != 0 }, {
			color
		}, {
			activeTheme:foreground:edge:color:toArgb()
		});
		if { orientation == 0 } then {
			Line:draw(
				ctx: ctx,
				x: bounds:x,
				y: bounds:y,
				length: bounds:width,
				thickness: bounds:height,
				color: col,
				orientation: 0,
				style: style,
				secondaryColor: secondaryColor
			);
		} else {
			Line:draw(
				ctx: ctx,
				x: bounds:x,
				y: bounds:y,
				length: bounds:height,
				thickness: bounds:width,
				color: col,
				orientation: 1,
				style: style,
				secondaryColor: secondaryColor
			);
		}
	}
}
