#! Package base:chart:layer:graph
#! Pure vertical bar-chart layer driven by [ChartColor] and [ChartColorRule].

## Draws evenly spaced vertical bars scaled to the [ChartViewport] value range.
Class of IChartLayer is BarLayer{
	replace [String] is namespace: ['base', 'chart', 'layer', 'graph'];

	merge [[String]] is using: [
		['base', 'chart', [ChartColor, ChartColorRule, ChartViewport, IChartLayer]],
		['base', 'fabric', [Color, DrawContext]],
		['base', 'math', as Math()],
		['base', 'struct', Array],
		['base', 'suit', Theme]
	];

	String is name: 'bars';
	Boolean is visible: true;
	Array of Float is values: Array();
	Array of ChartColor is colors: Array();
	ChartColorRule is colorRule: ();
	Int is fillAlpha: 215;
	Float is gapPx: 3.0;
	Boolean is showBackground: true;
	Boolean is showBorder: true;
	Boolean is showBarLabels: false;
	Array of String is barLabels: Array();
	local Function() is dirtyCb: local Function(){};
	local Array of Float is displayValues: Array();
	local Int is lastStepMs: 0;

	## Initializes a [BarLayer] with static [values] and styling.
	replace Function is init(
		String is name: 'bars',
		Boolean is visible: true,
		Array of Float is values: Array(),
		Array of ChartColor is colors: Array(),
		ChartColorRule is colorRule: (),
		Int is fillAlpha: 215,
		Float is gapPx: 3.0,
		Boolean is showBackground: true,
		Boolean is showBorder: true,
		Boolean is showBarLabels: false,
		Array of String is barLabels: Array()
	){
		:name: name;
		:visible: visible;
		:values: values;
		:colors: colors;
		:colorRule: colorRule;
		:fillAlpha: fillAlpha;
		:gapPx: gapPx;
		:showBackground: showBackground;
		:showBorder: showBorder;
		:showBarLabels: showBarLabels;
		:barLabels: barLabels;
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

	replace Function of String is hoverText(Int is relX, ChartViewport is vp){
		if { !visible || values:length() == 0 || vp:plotW <= 0 } then { return ''; }
		local Int is n: values:length();
		local Int is gap: (gapPx * vp:scaleFactor + 0.5) as Int;
		if { gap < 1 } then { gap: 1; }
		local Int is availW: vp:plotW - gap * (n + 1);
		if { availW < n } then { availW: n; }
		local Int is barW: availW / n;
		if { barW < 1 } then { barW: 1; }
		local Int is stride: barW + gap;
		local Int is idx: (relX - vp:plotX - gap) / stride;
		if { idx < 0 } then { idx: 0; }
		if { idx >= n } then { idx: n - 1; }
		local Float is v: values:get(index: idx, default: 0.0);
		local Int is tenths: (v * 10.0 + 0.5) as Int;
		local Int is whole: tenths / 10;
		local Int is frac: tenths % 10;
		return "#{{idx}}: {{whole}}.{{frac}}%";
	}

	replace Function of Boolean is stepAnimation(Int is nowMs){
		local Int is n: values:length();
		if { n == 0 } then {
			displayValues: Array();
			return false;
		}
		local Int is dtMs: if({ lastStepMs > 0 }, { nowMs - lastStepMs }, { 16 });
		if { dtMs < 1 } then { dtMs: 1; }
		if { dtMs > 100 } then { dtMs: 100; }
		lastStepMs: nowMs;
		local Float is alpha: 1.0 - Math:exp(value: -(dtMs as Float) / 110.0);
		while { displayValues:length() < n } { displayValues:add(item: values:get(index: displayValues:length(), default: 0.0)); }
		while { displayValues:length() > n } { displayValues:removeAt(index: displayValues:length() - 1); }
		local Boolean is busy: false;
		times n { (Int is i)
			local Float is target: values:get(index: i, default: 0.0);
			local Float is cur: displayValues:get(index: i, default: target);
			local Float is diff: target - cur;
			local Float is absDiff: if({ diff < 0.0 }, { 0.0 - diff }, { diff });
			if { absDiff > 0.05 } then {
				displayValues:set(index: i, item: cur + diff * alpha);
				busy: true;
			} else {
				displayValues:set(index: i, item: target);
			}
		}
		return busy;
	}

	replace Function is draw(DrawContext is ctx, ChartViewport is vp, Theme is theme){
		if { !visible || vp:plotW <= 0 || vp:plotH <= 0 } then { return; }
		if { showBackground } then {
			local Int is bgCol: theme:panel:background:fill:baseColorA():toArgb();
			ctx:fillRect(x: vp:plotX, y: vp:plotY, w: vp:plotW, h: vp:plotH, color: bgCol);
		}
		local Int is n: values:length();
		if { n > 0 } then {
			ctx:setClip(x: vp:plotX, y: vp:plotY, w: vp:plotW, h: vp:plotH);
			local Int is gap: (gapPx * vp:scaleFactor + 0.5) as Int;
			if { gap < 1 } then { gap: 1; }
			local Int is availW: vp:plotW - gap * (n + 1);
			if { availW < n } then { availW: n; }
			local Int is barW: availW / n;
			if { barW < 1 } then { barW: 1; }
			local Int is baseY: vp:plotY + vp:plotH - 1;
			local Int is x: vp:plotX + gap;
			local Int is ph: (8.5 * vp:scaleFactor + 0.5) as Int;
			if { ph < 8 } then { ph: 8; }
			local Int is th: DrawContext:measureHeight(pixelHeight: ph);
			local Int is lblCol: theme:foreground:background:fill:baseColorA():withAlphaByte(a: 175):toArgb();
			local Boolean is drawLbls: showBarLabels && (vp:plotY + vp:plotH + 2 + th <= vp:originY + vp:heightPx);
			times n { (Int is i)
				local Float is v: if({ i < displayValues:length() }, {
					displayValues:get(index: i, default: 0.0)
				}, {
					values:get(index: i, default: 0.0)
				});
				local Int is topY: (vp:yForValue(value: v) + 0.5) as Int;
				local Int is h: baseY - topY;
				if { h < 1 && v > 0.0 } then { h: 1; }
				if { h > 0 } then {
					local Color is col: if({ i < colors:length() }, {
						ChartViewport:resolveColor(theme: theme, color: colors:get(index: i, default: ChartColor:MUTED))
					}, {
						colorRule:resolve(value: v, theme: theme)
					});
					ctx:fillRect(x: x, y: baseY - h, w: barW, h: h, color: col:withAlphaByte(a: fillAlpha):toArgb());
					ctx:fillRect(x: x, y: baseY - h, w: barW, h: 1, color: col:withAlphaByte(a: 255):toArgb());
				}
				x: x + barW + gap;
			}
			ctx:clearClip();
			if { drawLbls } then {
				local Int is rx: vp:plotX + gap;
				times n { (Int is i)
					local String is lbl: if({ i < barLabels:length() }, {
						barLabels:get(index: i, default: "{{i}}")
					}, {
						"{{i}}"
					});
					local Int is tw: DrawContext:measureWidth(text: lbl, pixelHeight: ph);
					if { tw <= barW + gap && rx + barW <= vp:plotX + vp:plotW } then {
						local Int is lx: rx + (barW - tw) / 2;
						local Int is ly: vp:plotY + vp:plotH + 2;
						ctx:drawText(x: lx, y: ly, text: lbl, color: lblCol, pixelHeight: ph);
					}
					rx: rx + barW + gap;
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
