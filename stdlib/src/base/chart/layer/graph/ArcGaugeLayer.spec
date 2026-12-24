#! Package base:chart:layer:graph
#! Reusable top-two-thirds filled-arc gauge layer driven by [FloatEmitter] and [ChartColorRule].

## Renders a 240-degree arc gauge filling left-to-right with threshold tinting and a centered label.
Class of IChartLayer is ArcGaugeLayer{
	replace [String] is namespace: ['base', 'chart', 'layer', 'graph'];

	merge [[String]] is using: [
		['base', 'chart', [ChartColorRule, ChartViewport, IChartLayer]],
		['base', 'fabric', [Color, DrawContext, FillStyle, SolidFill]],
		['base', 'math', as Math()],
		['base', 'signal', [FloatEmitter, SignalBag, TextEmitter]],
		['base', 'struct', Array],
		['base', 'suit', Theme]
	];

	String is name: 'arc-gauge';
	Boolean is visible: true;
	Float is value: 0.0;
	String is label: '';
	Boolean is showLabel: true;
	String is bottomLabel: '';
	ChartColorRule is colorRule: ();
	Float is strokeWidthPt: 9.0;
	Float is cornerRadiusPt: 2.0;
	local SignalBag is bag: ();
	local Function() is dirtyCb: local Function(){};

	## Initializes an [ArcGaugeLayer] with optional reactive [valueEmitter] and [labelEmitter].
	replace Function is init(
		String is name: 'arc-gauge',
		Boolean is visible: true,
		Float is value: 0.0,
		FloatEmitter is valueEmitter: (initial: 0.0),
		String is label: '',
		TextEmitter is labelEmitter: (initial: ''),
		Boolean is showLabel: true,
		String is bottomLabel: '',
		ChartColorRule is colorRule: (),
		Float is strokeWidthPt: 9.0,
		Float is cornerRadiusPt: 2.0
	){
		:name: name;
		:visible: visible;
		:value: value;
		:label: label;
		:showLabel: showLabel;
		:bottomLabel: bottomLabel;
		:colorRule: colorRule;
		:strokeWidthPt: strokeWidthPt;
		:cornerRadiusPt: cornerRadiusPt;
		local Float is initVal: valueEmitter:current();
		if { value == 0.0 && initVal != 0.0 } then {
			:value: initVal;
		}
		bag:track(slot: 'value', emitter: valueEmitter, collector: valueEmitter:collect(
			onEmit: local Function(Float is next){
				:value: next;
				local Function() is cb: dirtyCb;
				cb();
			}
		));
		local String is initLbl: labelEmitter:current();
		if { label:length() == 0 && initLbl:length() > 0 } then {
			:label: initLbl;
		}
		bag:track(slot: 'label', emitter: labelEmitter, collector: labelEmitter:collect(
			onEmit: local Function(String is next){
				:label: next;
				local Function() is cb: dirtyCb;
				cb();
			}
		));
	}

	replace Function of String is layerName(){ name }
	replace Function of Boolean is isVisible(){ visible }
	replace Function is setVisible(Boolean is next){
		visible: next;
		local Function() is cb: dirtyCb;
		cb();
	}
	replace Function is bindDirty(Function() is onDirty){ dirtyCb: onDirty; }
	replace Function is dispose(){
		bag:clear();
		dirtyCb: local Function(){};
	}
	replace Function of String is hoverText(Int is _relX, ChartViewport is _vp){ return ''; }

	local Function is pushPolar(
		Float is cx, Float is cy,
		Float is r, Float is deg,
		Array of Float is xs, Array of Float is ys
	){
		local Float is rad: deg * 0.017453292519943295;
		xs:add(item: cx + Math:cos(value: rad) * r);
		ys:add(item: cy + Math:sin(value: rad) * r);
	}

	local Function is buildBandPolygonF(
		Float is cx, Float is cy,
		Float is innerR, Float is outerR,
		Float is startDeg, Float is sweepDeg,
		Float is cornerR,
		Int is segments,
		Array of Float is xs,
		Array of Float is ys
	){
		local Float is halfThick: (outerR - innerR) * 0.5;
		local Float is cr: if({ cornerR > halfThick * 0.9 }, { halfThick * 0.9 }, { cornerR });
		if { cr < 0.0 } then { cr: 0.0; }
		local Float is radToDeg: 57.29577951308232;
		local Float is dOut: if({ outerR > 0.0 }, { (cr / outerR) * radToDeg }, { 0.0 });
		local Float is dIn: if({ innerR > 0.0 }, { (cr / innerR) * radToDeg }, { 0.0 });
		if { dOut * 2.2 > sweepDeg } then { dOut: sweepDeg * 0.45; }
		if { dIn * 2.2 > sweepDeg } then { dIn: sweepDeg * 0.45; }
		local Float is endDeg: startDeg + sweepDeg;

		# Start-end flat edge transitioning into outer arc via rounded corner.
		pushPolar(cx: cx, cy: cy, r: innerR + cr, deg: startDeg, xs: xs, ys: ys);
		pushPolar(cx: cx, cy: cy, r: outerR - cr, deg: startDeg, xs: xs, ys: ys);
		pushPolar(cx: cx, cy: cy, r: outerR - cr * 0.28, deg: startDeg + dOut * 0.28, xs: xs, ys: ys);
		local Float is outSpan: sweepDeg - dOut * 2.0;
		local Float is stepOut: outSpan / (segments as Float);
		local Int is i: 0;
		while { i <= segments } {
			pushPolar(cx: cx, cy: cy, r: outerR, deg: startDeg + dOut + stepOut * (i as Float), xs: xs, ys: ys);
			i++;
		}
		# Outer arc transitioning into end-end flat edge via rounded corner.
		pushPolar(cx: cx, cy: cy, r: outerR - cr * 0.28, deg: endDeg - dOut * 0.28, xs: xs, ys: ys);
		pushPolar(cx: cx, cy: cy, r: outerR - cr, deg: endDeg, xs: xs, ys: ys);
		pushPolar(cx: cx, cy: cy, r: innerR + cr, deg: endDeg, xs: xs, ys: ys);
		pushPolar(cx: cx, cy: cy, r: innerR + cr * 0.28, deg: endDeg - dIn * 0.28, xs: xs, ys: ys);
		local Float is inSpan: sweepDeg - dIn * 2.0;
		local Float is stepIn: inSpan / (segments as Float);
		local Int is j: segments;
		while { j >= 0 } {
			pushPolar(cx: cx, cy: cy, r: innerR, deg: startDeg + dIn + stepIn * (j as Float), xs: xs, ys: ys);
			j: j - 1;
		}
		pushPolar(cx: cx, cy: cy, r: innerR + cr * 0.28, deg: startDeg + dIn * 0.28, xs: xs, ys: ys);
	}

	replace Function is draw(DrawContext is ctx, ChartViewport is vp, Theme is theme){
		if { !visible || vp:plotW <= 0 || vp:plotH <= 0 } then { return; }
		local Float is thick: strokeWidthPt * vp:scaleFactor;
		if { thick < 5.0 } then { thick: 5.0; }
		local Float is borderW: 1.0 * vp:scaleFactor;
		if { borderW < 1.0 } then { borderW: 1.0; }
		local Float is crPx: cornerRadiusPt * vp:scaleFactor;
		local Float is availW: vp:plotW as Float;
		local Float is availH: vp:plotH as Float;
		# Tightly fit the 240° top-two-thirds ring (width = 2 * outerR, height = 1.5 * outerR).
		local Float is maxOuterW: (availW - borderW * 2.0) * 0.5;
		local Float is maxOuterH: (availH - borderW * 2.0) / 1.5;
		local Float is outerR: if({ maxOuterW < maxOuterH }, { maxOuterW }, { maxOuterH });
		local Float is innerR: outerR - thick;
		if { innerR < 8.0 } then { return; }
		local Float is bandH: outerR * 1.5;
		local Float is cx: (vp:plotX as Float) + availW * 0.5;
		local Float is topEdge: (vp:plotY as Float) + (availH - bandH) * 0.5;
		local Float is cy: topEdge + outerR;

		local Float is startDeg: 150.0;
		local Float is totalSweep: 240.0;
		local Color is borderColor: theme:foreground:background:fill:baseColorA():withAlphaByte(a: 95);
		local Color is trackBgColor: theme:panel:background:fill:baseColorA();

		# Sub-pixel anti-aliased curved band polygon with rounded progress-bar corners.
		# Layer the translucent border as a solid band fill beneath the inset track fill
		# to avoid double-blended round line caps at vertices.
		local Array of Float is outerXs: Array();
		local Array of Float is outerYs: Array();
		buildBandPolygonF(
			cx: cx, cy: cy, innerR: innerR, outerR: outerR,
			startDeg: startDeg, sweepDeg: totalSweep, cornerR: crPx,
			segments: 64, xs: outerXs, ys: outerYs
		);
		ctx:fillPolygonStyledF(xs: outerXs, ys: outerYs, fill: SolidFill(colorA: borderColor) as FillStyle);

		local Float is inR: innerR + borderW;
		local Float is outR: outerR - borderW;
		local Float is inCr: if({ crPx > borderW }, { crPx - borderW }, { 0.0 });
		local Float is midR: (inR + outR) * 0.5;
		local Float is endInsetDeg: if({ midR > 0.0 }, { (borderW / midR) * 57.29577951308232 }, { 0.0 });
		local Float is inStartDeg: startDeg + endInsetDeg;
		local Float is inTotalSweep: totalSweep - endInsetDeg * 2.0;
		if { outR <= inR || inTotalSweep <= 1.0 } then {
			inR: innerR;
			outR: outerR;
			inCr: crPx;
			inStartDeg: startDeg;
			inTotalSweep: totalSweep;
		}
		local Array of Float is trackXs: Array();
		local Array of Float is trackYs: Array();
		buildBandPolygonF(
			cx: cx, cy: cy, innerR: inR, outerR: outR,
			startDeg: inStartDeg, sweepDeg: inTotalSweep, cornerR: inCr,
			segments: 64, xs: trackXs, ys: trackYs
		);
		ctx:fillPolygonStyledF(xs: trackXs, ys: trackYs, fill: SolidFill(colorA: trackBgColor) as FillStyle);

		local Float is span: vp:maxY - vp:minY;
		local Float is frac: if({ span > 0.0 }, { (value - vp:minY) / span }, { 0.0 });
		if { frac < 0.0 } then { frac: 0.0; }
		if { frac > 1.0 } then { frac: 1.0; }
		if { frac > 0.005 } then {
			local Color is fillCol: colorRule:resolve(value: value, theme: theme):withAlphaByte(a: 215);
			local Int is segs: ((64.0 * frac) + 0.5) as Int;
			if { segs < 2 } then { segs: 2; }
			local Array of Float is fillXs: Array();
			local Array of Float is fillYs: Array();
			buildBandPolygonF(
				cx: cx, cy: cy, innerR: inR, outerR: outR,
				startDeg: inStartDeg, sweepDeg: inTotalSweep * frac, cornerR: inCr,
				segments: segs, xs: fillXs, ys: fillYs
			);
			ctx:fillPolygonStyledF(xs: fillXs, ys: fillYs, fill: SolidFill(colorA: fillCol) as FillStyle);
		}

		if { showLabel && label:length() > 0 } then {
			local Int is ph: (11.0 * vp:scaleFactor + 0.5) as Int;
			if { ph < 10 } then { ph: 10; }
			local Int is tw: DrawContext:measureWidth(text: label, pixelHeight: ph, bold: true);
			local Int is th: DrawContext:measureHeight(pixelHeight: ph);
			local Int is fg: theme:foreground:background:fill:baseColorA():toArgb();
			ctx:drawText(x: (cx + 0.5) as Int - tw / 2, y: (cy + 0.5) as Int - th / 2, text: label, color: fg, pixelHeight: ph, bold: true);
		}

		if { bottomLabel:length() > 0 } then {
			local Int is bph: (8.5 * vp:scaleFactor + 0.5) as Int;
			if { bph < 8 } then { bph: 8; }
			local Int is bth: DrawContext:measureHeight(pixelHeight: bph);
			if { vp:plotY + vp:plotH + 2 + bth <= vp:originY + vp:heightPx } then {
				local Int is btw: DrawContext:measureWidth(text: bottomLabel, pixelHeight: bph);
				local Int is bCol: theme:foreground:background:fill:baseColorA():withAlphaByte(a: 175):toArgb();
				ctx:drawText(x: (cx + 0.5) as Int - btw / 2, y: vp:plotY + vp:plotH + 2, text: bottomLabel, color: bCol, pixelHeight: bph);
			}
		}
	}
}
