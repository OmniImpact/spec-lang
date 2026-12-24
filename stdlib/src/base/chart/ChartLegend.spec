#! Package base:chart
#! Reusable theme-aware inline legend strip rendering color swatches and labels.

## Displays a horizontal row of semantic [ChartLegendItem] swatches and labels.
Class of Node is ChartLegend{
	replace [String] is namespace: ['base', 'chart'];

	merge [[String]] is using: [
		['base', 'chart', [ChartLegendItem, ChartViewport]],
		['base', 'fabric', DrawContext],
		['base', 'struct', Array],
		['base', 'suit', 'layout', [Constraints, Node, Size]]
	];

	Array of ChartLegendItem is items: Array();

	## Initializes a [ChartLegend] with [items].
	replace Function is init(Array of ChartLegendItem is items: Array()){
		:items: items;
	}

	local Function of Int is fontPx(){
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Int is ph: px(pt: activeTheme:sizes:baseTextPt * uiSf);
		return if({ ph < 10 }, { 10 }, { ph });
	}

	replace Function of Size is onMeasure(Constraints is c){
		local Int is n: items:length();
		if { n == 0 } then { return Size(width: 0, height: 0); }
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Int is ph: fontPx();
		local Int is th: DrawContext:measureHeight(pixelHeight: ph);
		local Int is sw: px(pt: 7.0 * uiSf);
		local Int is itemGap: px(pt: 8.0 * uiSf);
		local Int is swatchGap: px(pt: 3.0 * uiSf);
		local Int is totalW: 0;
		times n { (Int is i)
			if { i > 0 } then { totalW: totalW + itemGap; }
			local String is lbl: items:get(index: i):label;
			totalW: totalW + sw + swatchGap + DrawContext:measureWidth(text: lbl, pixelHeight: ph);
		}
		return Size(width: c:clampW(w: totalW), height: c:clampH(h: th));
	}

	replace Function is onPaint(DrawContext is ctx){
		local Int is n: items:length();
		if { n == 0 } then { return; }
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Int is ph: fontPx();
		local Int is th: DrawContext:measureHeight(pixelHeight: ph);
		local Int is fg: activeTheme:foreground:background:fill:baseColorA():withAlphaByte(a: 215):toArgb();
		local Int is sw: px(pt: 7.0 * uiSf);
		local Int is itemGap: px(pt: 8.0 * uiSf);
		local Int is swatchGap: px(pt: 3.0 * uiSf);
		local Int is x: bounds:x;
		local Int is sy: bounds:y + (bounds:height - sw) / 2;
		local Int is ty: bounds:y + (bounds:height - th) / 2;
		times n { (Int is i)
			if { i > 0 } then { x: x + itemGap; }
			local ChartLegendItem is it: items:get(index: i);
			local Int is col: ChartViewport:resolveColor(theme: activeTheme, color: it:color):withAlphaByte(a: 255):toArgb();
			ctx:fillRect(x: x, y: sy, w: sw, h: sw, color: col);
			x: x + sw + swatchGap;
			ctx:drawText(x: x, y: ty, text: it:label, color: fg, pixelHeight: ph);
			x: x + DrawContext:measureWidth(text: it:label, pixelHeight: ph);
		}
	}
}
