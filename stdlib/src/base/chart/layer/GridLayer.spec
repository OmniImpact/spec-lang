#! Package base:chart:layer
#! Theme-aware background grid with Y-axis and optional X-axis labels.

## Draws a subtle plot surface, grid lines, border, and axis tick labels.
Class of IChartLayer is GridLayer{
	replace [String] is namespace: ['base', 'chart', 'layer'];

	merge [[String]] is using: [
		['base', 'chart', [ChartViewport, IChartLayer]],
		['base', 'fabric', DrawContext],
		['base', 'struct', Array],
		['base', 'suit', Theme]
	];

	String is name: 'grid';
	Boolean is visible: true;
	Int is rows: 4;
	Int is cols: 6;
	Boolean is showBackground: true;
	Boolean is showBorder: true;
	Boolean is showYLabels: true;
	Array of String is xLabels: Array();
	String is unitSuffix: '%';
	Int is lineAlpha: 44;
	local Function() is dirtyCb: local Function(){};

	## Initializes a [GridLayer] with divisions, borders, and optional axis labels.
	replace Function is init(
		String is name: 'grid',
		Boolean is visible: true,
		Int is rows: 4,
		Int is cols: 6,
		Boolean is showBackground: true,
		Boolean is showBorder: true,
		Boolean is showYLabels: true,
		Array of String is xLabels: Array(),
		String is unitSuffix: '%',
		Int is lineAlpha: 44
	){
		:name: name;
		:visible: visible;
		:rows: rows;
		:cols: cols;
		:showBackground: showBackground;
		:showBorder: showBorder;
		:showYLabels: showYLabels;
		:xLabels: xLabels;
		:unitSuffix: unitSuffix;
		:lineAlpha: lineAlpha;
	}

	replace Function of String is layerName(){ name }
	replace Function of Boolean is isVisible(){ visible }
	## Requests a chart redraw via the callback registered by [bindDirty].
	Function is markDirty(){
		local Function() is cb: dirtyCb;
		cb();
	}

	replace Function is setVisible(Boolean is next){
		visible: next;
		markDirty();
	}
	replace Function is bindDirty(Function() is onDirty){ dirtyCb: onDirty; }
	## Subclass hook called during [dispose] before clearing the dirty callback.
	Function is onLayerDispose(){}

	replace Function is dispose(){
		onLayerDispose();
		dirtyCb: local Function(){};
	}
	replace Function of String is hoverText(Int is _relX, ChartViewport is _vp){ return ''; }
	replace Function of Boolean is stepAnimation(Int is _nowMs){ return false; }

	local held Function of String is formatTickValue(Float is val){
		local Boolean is neg: val < 0.0;
		local Float is absVal: if { val < 0.0 } then { 0.0 - val } else { val };
		local Int is tenths: ((absVal * 10.0) + 0.5) as Int;
		local Int is whole: tenths / 10;
		local Int is frac: tenths % 10;
		local String is prefix: if { neg && tenths > 0 } then { '-' } else { '' };
		if { frac == 0 } then { return "{{prefix}}{{whole}}"; }
		return "{{prefix}}{{whole}}.{{frac}}";
	}

	replace Function is draw(DrawContext is ctx, ChartViewport is vp, Theme is theme){
		if { !visible || vp:plotW <= 0 || vp:plotH <= 0 } then { return; }
		if { showBackground } then {
			local Int is bgCol: theme:panel:background:fill:baseColorA():toArgb();
			ctx:fillRect(x: vp:plotX, y: vp:plotY, w: vp:plotW, h: vp:plotH, color: bgCol);
		}
		local Int is gridCol: theme:foreground:background:fill:baseColorA():withAlphaByte(a: lineAlpha):toArgb();
		local Int is lblCol: theme:foreground:background:fill:baseColorA():withAlphaByte(a: 175):toArgb();
		local Int is ph: (9.0 * vp:scaleFactor + 0.5) as Int;
		if { ph < 9 } then { ph: 9; }
		local Int is th: DrawContext:measureHeight(pixelHeight: ph);

		if { rows > 0 } then {
			local Int is r: 0;
			while { r <= rows } {
				local Float is frac: (r as Float) / (rows as Float);
				local Int is y: vp:plotY + ((vp:plotH as Float) * frac + 0.5) as Int;
				if { r > 0 && r < rows } then {
					ctx:fillRect(x: vp:plotX, y: y, w: vp:plotW, h: 1, color: gridCol);
				}
				if { showYLabels && vp:plotX > 6 } then {
					local Float is val: vp:maxY - frac * (vp:maxY - vp:minY);
					local String is txt: "{{GridLayer:formatTickValue(val: val)}}{{unitSuffix}}";
					local Int is tw: DrawContext:measureWidth(text: txt, pixelHeight: ph);
					local Int is lx: vp:plotX - tw - 6;
					if { lx < vp:originX + 2 } then { lx: vp:originX + 2; }
					local Int is ly: y - th / 2;
					if { ly < vp:originY + 1 } then { ly: vp:originY + 1; }
					if { ly + th > vp:originY + vp:heightPx - 1 } then { ly: vp:originY + vp:heightPx - th - 1; }
					ctx:drawText(x: lx, y: ly, text: txt, color: lblCol, pixelHeight: ph);
				}
				r++;
			}
		}

		if { cols > 0 } then {
			local Int is c: 1;
			while { c < cols } {
				local Int is x: vp:plotX + (((vp:plotW as Float) * (c as Float)) / (cols as Float) + 0.5) as Int;
				ctx:fillRect(x: x, y: vp:plotY, w: 1, h: vp:plotH, color: gridCol);
				c++;
			}
		}

		local Int is xCount: xLabels:length();
		if { xCount > 0 } then {
			local Int is ly: vp:plotY + vp:plotH + 3;
			if { ly + th <= vp:originY + vp:heightPx } then {
				times xCount { (Int is xi)
					local String is lbl: xLabels:get(index: xi, default: '');
					local Int is tw: DrawContext:measureWidth(text: lbl, pixelHeight: ph);
					local Float is xPos: vp:xForIndex(index: xi, total: xCount);
					local Int is lx: ((xPos + 0.5) as Int) - (tw / 2);
					if { lx < vp:plotX } then { lx: vp:plotX; }
					if { lx + tw > vp:plotX + vp:plotW } then { lx: vp:plotX + vp:plotW - tw; }
					ctx:drawText(x: lx, y: ly, text: lbl, color: lblCol, pixelHeight: ph);
				}
			}
		}

		if { showBorder } then {
			local Int is borderCol: theme:foreground:background:fill:baseColorA():withAlphaByte(a: 80):toArgb();
			ctx:fillRect(x: vp:plotX, y: vp:plotY, w: vp:plotW, h: 1, color: borderCol);
			ctx:fillRect(x: vp:plotX, y: vp:plotY + vp:plotH - 1, w: vp:plotW, h: 1, color: borderCol);
			ctx:fillRect(x: vp:plotX, y: vp:plotY, w: 1, h: vp:plotH, color: borderCol);
			ctx:fillRect(x: vp:plotX + vp:plotW - 1, y: vp:plotY, w: 1, h: vp:plotH, color: borderCol);
		}
	}
}
