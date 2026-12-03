#! Package base:scrap
#! Standalone color swatch history strip/grid widget with optional custom palette and click selection.

Class of Node is ColorSwatchHistory{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', InputEvent],
		['base', 'fabric', [Color, DrawContext, StrokeStyle]],
		['base', 'suit', [EffectConfig, MaterialEdge]],
		['base', 'suit', 'layout', [Node, Size, Rect, Constraints]],
		['base', 'scrap', ParsedEvent]
	];

	Array of Color is colors: Array();
	Int is maxColors: 10;
	Float is swatchSizePt: 18.0;
	Boolean is compact: false;
	Boolean is showEmptySlots: false;
	Int is hoverIdx: -1;
	Function is onSelect: local Function(Color is _c){};

	## Initializes a new [ColorSwatchHistory] instance with [colors].
	replace Function is init(
		Array of Color is colors: Array(),
		Int is maxColors: 10,
		Float is swatchSizePt: 18.0,
		Boolean is compact: false,
		Boolean is showEmptySlots: false,
		Function is onSelect: local Function(Color is _c){}
	){
		:colors: colors;
		:maxColors: if({ maxColors > 0 }, { maxColors }, { 10 });
		:swatchSizePt: swatchSizePt;
		:compact: compact;
		:showEmptySlots: showEmptySlots;
		:hoverIdx: -1;
		:onSelect: onSelect;
	}

	## Prepends [c] to the history strip, deduplicating and capping at [maxColors].
	Function is addColor(Color is c){
		local Int is targetArgb: c:toArgb();
		local Array of Color is next: Array([c]);
		local Int is i: 0;
		while({ i < :colors:length() && next:length() < :maxColors }, {
			local Color is existing: :colors:get(index: i);
			if({ existing:toArgb() != targetArgb }, {
				next:add(item: existing);
			});
			i: i + 1;
		});
		:colors: next;
	}

	local Function of Int is swatchPx(){
		local Float is uiSf: :activeTheme:sizes:uiScaleFactor;
		local Float is pt: if({ :compact }, { :swatchSizePt * 0.5 }, { :swatchSizePt });
		local Int is minPx: if({ :compact }, { 8 }, { 12 });
		local Int is p: :px(pt: pt * uiSf);
		return if({ p < minPx }, { minPx }, { p });
	}

	local Function of Int is gapPx(){
		local Float is uiSf: :activeTheme:sizes:uiScaleFactor;
		local Float is pt: if({ :compact }, { :activeTheme:sizes:compactControlPaddingPt * 0.5 }, { :activeTheme:sizes:compactControlPaddingPt });
		local Int is minPx: if({ :compact }, { 2 }, { 3 });
		local Int is g: :px(pt: pt * uiSf);
		return if({ g < minPx }, { minPx }, { g });
	}

	local Function of Int is colsForWidth(Int is availW, Int is sw, Int is gap){
		if({ availW <= sw }, { return 1; });
		local Int is cols: (availW + gap) / (sw + gap);
		if({ cols < 1 }, { cols: 1; });
		return cols;
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		local Int is n: if({ :showEmptySlots }, { if({ :maxColors > :colors:length() }, { :maxColors }, { :colors:length() }) }, { :colors:length() });
		if({ n == 0 }, {
			return Size(width: c:clampW(w: 0), height: c:clampH(h: 0));
		});
		local Int is sw: :swatchPx();
		local Int is gap: :gapPx();
		local Int is cols: :colsForWidth(availW: c:maxW, sw: sw, gap: gap);
		if({ cols > n }, { cols: n; });
		local Int is rows: (n + cols - 1) / cols;
		local Int is w: cols * sw + (cols - 1) * gap;
		local Int is h: rows * sw + (rows - 1) * gap;
		return Size(width: c:clampW(w: w), height: c:clampH(h: h));
	}

	local Function of Int is indexAt(Int is x, Int is y){
		local Int is n: :colors:length();
		if({ n == 0 || !:containsPoint(x: x, y: y) }, { return -1; });
		local Int is sw: :swatchPx();
		local Int is gap: :gapPx();
		local Int is cols: :colsForWidth(availW: :bounds:width, sw: sw, gap: gap);
		local Int is cell: sw + gap;
		local Int is col: (x - :bounds:x) / cell;
		local Int is row: (y - :bounds:y) / cell;
		if({ col < 0 || col >= cols || row < 0 }, { return -1; });
		if({ (x - :bounds:x) - col * cell >= sw || (y - :bounds:y) - row * cell >= sw }, { return -1; });
		local Int is idx: row * cols + col;
		if({ idx >= 0 && idx < n }, { return idx; });
		return -1;
	}

	## Handles the handle event callback with [ev].
	replace Function of Boolean is onHandleEvent(InputEvent is ev){
		local ParsedEvent is pe: ParsedEvent:from(ev: ev);
		if({ pe:kind == 1 }, {
			local Int is nextHover: :indexAt(x: pe:x, y: pe:y);
			if({ nextHover != :hoverIdx }, {
				:hoverIdx: nextHover;
				return true;
			});
			return false;
		});
		if({ pe:kind == 2 && pe:isLeftButton() && !pe:pressed }, {
			local Int is idx: :indexAt(x: pe:x, y: pe:y);
			if({ idx >= 0 && idx < :colors:length() }, {
				local Function is cb: :onSelect;
				cb(:colors:get(index: idx));
				return true;
			});
		});
		return false;
	}

	## Computes/returns tooltip at (`String`) from [x], [y].
	replace Function of String is tooltipAt(Int is x, Int is y){
		local Int is idx: :indexAt(x: x, y: y);
		if({ idx >= 0 && idx < :colors:length() }, {
			return :colors:get(index: idx):toHex();
		});
		return :tooltip;
	}

	local Function is drawCheckerRect(DrawContext is ctx, Int is x, Int is y, Int is w, Int is h){
		local Int is cy: 0;
		while({ cy < h }, {
			local Int is ch: if({ cy + 4 <= h }, { 4 }, { h - cy });
			local Int is cx: 0;
			while({ cx < w }, {
				local Int is cw: if({ cx + 4 <= w }, { 4 }, { w - cx });
				local Int is col: if({ ((((x + cx) >> 2) + ((y + cy) >> 2)) & 1) == 0 }, { -3618616 }, { -8224126 });
				ctx:fillRect(x: x + cx, y: y + cy, w: cw, h: ch, color: col);
				cx: cx + 4;
			});
			cy: cy + 4;
		});
	}

	## Paints this node onto [ctx].
	replace Function is onPaint(DrawContext is ctx){
		local Int is filled: :colors:length();
		local Int is n: if({ :showEmptySlots }, { if({ :maxColors > filled }, { :maxColors }, { filled }) }, { filled });
		if({ n == 0 || :bounds:width <= 0 || :bounds:height <= 0 }, { return; });
		local Float is uiSf: :activeTheme:sizes:uiScaleFactor;
		local Float is sf: :activeScale:factor * uiSf;
		local Int is sw: :swatchPx();
		local Int is gap: :gapPx();
		local Int is cols: :colsForWidth(availW: :bounds:width, sw: sw, gap: gap);
		local Int is cell: sw + gap;

		local MaterialEdge is ed: :activeTheme:button:resolvedEdge();
		local Int is radPx: :px(pt: ed:cornerRadiusPt * uiSf);
		local Int is swRad: if({ radPx > sw / 2 }, { sw / 2 }, { radPx });
		local Int is bw: if({ ed:style != StrokeStyle:NONE && ed:thicknessPt > 0.0 }, {
			local Int is t: :px(pt: ed:thicknessPt * uiSf);
			if({ t < 1 }, { 1 }, { t })
		}, { 0 });
		local Int is accentCol: :activeTheme:accent:background:fill:baseColorA():toArgb();
		local Color is bgCol: :activeTheme:background:background:fill:baseColorA();
		local Color is surfCol: :activeTheme:surface:background:fill:baseColorA();
		local Int is emptyBg: bgCol:mix(other: surfCol, t: 0.35):toArgb();
		local Int is emptyBorder: ed:color:withAlphaByte(a: 110):toArgb();

		local Int is i: 0;
		while({ i < n }, {
			local Int is col: i % cols;
			local Int is row: i / cols;
			local Int is sx: :bounds:x + col * cell;
			local Int is sy: :bounds:y + row * cell;
			if({ i < filled }, {
				local Color is c: :colors:get(index: i);
				:activeTheme:button:renderShadow(ctx: ctx, x: sx, y: sy, w: sw, h: sw, radiusPx: swRad, scaleFactor: sf);
				if({ c:alpha() < 255 }, {
					:drawCheckerRect(ctx: ctx, x: sx, y: sy, w: sw, h: sw);
				});
				ctx:fillRoundRect(x: sx, y: sy, w: sw, h: sw, radius: swRad, color: c:toArgb());
				if({ i == :hoverIdx }, {
					:activeTheme:button:renderEdge(ctx: ctx, x: sx, y: sy, w: sw, h: sw, radiusPx: swRad, scaleFactor: sf, effect: :activeTheme:effects:hover);
					local Int is hbw: if({ bw > 0 }, { bw }, { 1 });
					ctx:strokeRoundRect(x: sx, y: sy, w: sw, h: sw, radius: swRad, color: accentCol, thickness: hbw);
				}, {
					:activeTheme:button:renderEdge(ctx: ctx, x: sx, y: sy, w: sw, h: sw, radiusPx: swRad, scaleFactor: sf);
				});
			}, {
				ctx:fillRoundRect(x: sx, y: sy, w: sw, h: sw, radius: swRad, color: emptyBg);
				if({ bw > 0 }, {
					ctx:strokeRoundRect(x: sx, y: sy, w: sw, h: sw, radius: swRad, color: emptyBorder, thickness: bw);
				});
			});
			i: i + 1;
		});
	}
}
