#! Package base:scrap
#! Compact animated loading spinner driven by [Node:stepAnimations].

Class of Node is Spinner{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'math', as Math()],
		['base', 'fabric', [DrawContext, StrokeStyle]],
		['base', 'suit', MaterialEdge],
		['base', 'suit', 'layout', [Node, Size, Constraints]]
	];

	Boolean is active: true;
	Float is sizePt: 26.0;
	Boolean is indeterminate: true;
	Float is progress: 0.0;
	Boolean is showLabel: false;
	String is label: '';

	local Float is animPhase: 0.0;
	local Int is lastTickMs: 0;

	## Initializes a new [Spinner] instance with [active], [sizePt], [indeterminate], [progress], ....
	replace Function is init(
		Boolean is active: true,
		Float is sizePt: 26.0,
		Boolean is indeterminate: true,
		Float is progress: 0.0,
		Boolean is showLabel: false,
		String is label: '',
		String is tooltip: ''
	){
		:active: active;
		:sizePt: sizePt;
		:indeterminate: indeterminate;
		:progress: :clamp01(v: progress);
		:showLabel: showLabel;
		:label: label;
		:tooltip: tooltip;
		pointerTransparent: true;
	}

	local Function of Float is clamp01(Float is v){
		if { v < 0.0 } then { return 0.0; }
		if { v > 1.0 } then { return 1.0; }
		return v;
	}

	## Sets progress using [next].
	Function is setProgress(Float is next){
		progress: :clamp01(v: next);
	}

	## Sets value using [next].
	Function is setValue(Float is next){
		:setProgress(next: next);
	}

	## Sets indeterminate using [next].
	Function is setIndeterminate(Boolean is next){
		if { indeterminate != next } then {
			indeterminate: next;
			lastTickMs: 0;
		}
	}

	## Advances active animations to [nowMs], returning `true` while still animating.
	replace Function of Boolean is stepAnimations(Int is nowMs){
		if { !active || !indeterminate } then { return false; }
		if { lastTickMs > 0 } then {
			local Int is dt: nowMs - lastTickMs;
			if { dt > 0 && dt < 500 } then {
				animPhase: animPhase + (dt as Float) / 1100.0;
				while { animPhase >= 1.0 } { animPhase: animPhase - 1.0; }
			}
		}
		lastTickMs: nowMs;
		return true;
	}

	local Function of Int is blendArgb(Int is c0, Int is c1, Float is t){
		local Float is k: :clamp01(v: t);
		local Int is a0: (c0 >> 24) & 255;
		local Int is r0: (c0 >> 16) & 255;
		local Int is g0: (c0 >> 8) & 255;
		local Int is b0: c0 & 255;
		local Int is a1: (c1 >> 24) & 255;
		local Int is r1: (c1 >> 16) & 255;
		local Int is g1: (c1 >> 8) & 255;
		local Int is b1: c1 & 255;
		local Int is a: a0 + ((((a1 - a0) as Float) * k) + 0.5) as Int;
		local Int is r: r0 + ((((r1 - r0) as Float) * k) + 0.5) as Int;
		local Int is g: g0 + ((((g1 - g0) as Float) * k) + 0.5) as Int;
		local Int is b: b0 + ((((b1 - b0) as Float) * k) + 0.5) as Int;
		return (a << 24) | (r << 16) | (g << 8) | b;
	}

	local Function of Int is scaleAlpha(Int is argb, Float is alpha){
		local Float is k: :clamp01(v: alpha);
		local Int is srcA: (argb >> 24) & 255;
		local Int is a: ((((srcA as Float) * k)) + 0.5) as Int;
		if { a <= 0 } then { return 0; }
		if { a > 255 } then { a: 255; }
		return (a << 24) | (argb & 16777215);
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Int is sz: :px(pt: sizePt * uiSf);
		if { sz < 16 } then { sz: 16; }
		local Int is w: sz;
		if { label != '' } then {
			local Int is ph: :px(pt: activeTheme:sizes:baseTextPt * uiSf);
			local Int is gap: :px(pt: activeTheme:sizes:compactControlPaddingPt * uiSf);
			w: w + gap + DrawContext:measureWidth(text: label, pixelHeight: ph);
		}
		return Size(width: c:clampW(w: w), height: c:clampH(h: sz));
	}

	## Paints this node onto [ctx].
	replace Function is onPaint(DrawContext is ctx){
		if { !active } then { return; }
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Int is sz: :px(pt: sizePt * uiSf);
		if { sz < 16 } then { sz: 16; }

		local Float is cx: (:bounds:x as Float) + (sz as Float) * 0.5;
		local Float is cy: (:bounds:y as Float) + (:bounds:height as Float) * 0.5;
		local Float is outerR: (sz as Float) * 0.45;
		local Float is innerR: outerR * 0.60;
		local MaterialEdge is ed: activeTheme:button:resolvedEdge();
		local Int is bwPx: if({ ed:style != StrokeStyle:NONE && ed:thicknessPt > 0.0 }, {
			local Int is t: :px(pt: ed:thicknessPt * uiSf);
			if({ t < 1 }, { 1 }, { t })
		}, { 0 });
		local Float is borderW: if({ bwPx > 0 }, { bwPx as Float }, { 1.0 });

		local Int is trackCol: activeTheme:groove:resolvedBackground():fill:baseColorA():toArgb();
		local Int is fillCol: activeTheme:accent:resolvedBackground():fill:baseColorA():toArgb();
		local Int is borderCol: ed:color:toArgb();

		local Float is twoPi: 6.283185307;
		local Float is startAng: if({ indeterminate }, { animPhase * twoPi }, { 0.0 });
		local Float is sweepAng: if({ indeterminate }, { 1.75 }, { progress * twoPi });
		local Float is midR: (outerR + innerR) * 0.5;
		local Float is aaAng: if({ midR > 1.0 }, { 1.0 / midR }, { 0.08 });

		local Int is rCeil: (outerR + 2.0) as Int;
		local Int is cxInt: toInt(value: cx);
		local Int is cyInt: toInt(value: cy);
		local Int is py: cyInt - rCeil;
		local Int is yEnd: cyInt + rCeil;
		local Int is xStart: cxInt - rCeil;
		local Int is xEnd: cxInt + rCeil;

		while { py <= yEnd } {
			local Float is dy: ((py as Float) + 0.5) - cy;
			local Int is px: xStart;
			while { px <= xEnd } {
				local Float is dx: ((px as Float) + 0.5) - cx;
				local Float is dist: Math:sqrt(value: dx * dx + dy * dy);
				local Float is outerCov: :clamp01(v: (outerR + 0.5) - dist);
				local Float is innerCov: :clamp01(v: dist - (innerR - 0.5));
				local Float is ringCov: outerCov * innerCov;

				if { ringCov > 0.01 } then {
					local Float is ang: Math:atan2(y: dx, x: 0.0 - dy);
					if { ang < 0.0 } then { ang: ang + twoPi; }

					local Float is rel: ang - startAng;
					while { rel < 0.0 } { rel: rel + twoPi; }
					while { rel >= twoPi } { rel: rel - twoPi; }

					local Float is arcCov: computeArcCov(rel: rel, sweepAng: sweepAng, twoPi: twoPi, aaAng: aaAng);
					local Int is interiorCol: :blendArgb(c0: trackCol, c1: fillCol, t: arcCov);
					local Float is bOuter: :clamp01(v: dist - (outerR - borderW - 0.5));
					local Float is bInner: :clamp01(v: (innerR + borderW + 0.5) - dist);
					local Float is bCov: if({ bOuter > bInner }, { bOuter }, { bInner });
					local Int is pxCol: :blendArgb(c0: interiorCol, c1: borderCol, t: bCov);
					local Int is outArgb: :scaleAlpha(argb: pxCol, alpha: ringCov);
					if { outArgb != 0 } then {
						ctx:fillRect(x: px, y: py, w: 1, h: 1, color: outArgb);
					}
				}
				px: px + 1;
			}
			py: py + 1;
		}

		if { showLabel && !indeterminate } then {
			local Int is pct: ((:progress * 100.0) + 0.5) as Int;
			local String is pctTxt: "{{pct}}%";
			local Int is ph: :px(pt: (activeTheme:sizes:baseTextPt * 0.78) * uiSf);
			if { ph < 8 } then { ph: 8; }
			local Int is tw: DrawContext:measureWidth(text: pctTxt, pixelHeight: ph, bold: true);
			local Int is th: DrawContext:measureHeight(pixelHeight: ph);
			ctx:drawText(
				x: toInt(value: cx) - (tw / 2),
				y: toInt(value: cy) - (th / 2),
				text: pctTxt,
				color: activeTheme:foreground:background:fill:baseColorA():toArgb(),
				pixelHeight: ph,
				bold: true
			);
		}

		if { label != '' } then {
			local Int is ph: :px(pt: activeTheme:sizes:baseTextPt * uiSf);
			local Int is th: DrawContext:measureHeight(pixelHeight: ph);
			local Int is gap: :px(pt: activeTheme:sizes:compactControlPaddingPt * uiSf);
			ctx:drawText(
				x: bounds:x + sz + gap,
				y: bounds:y + ((bounds:height - th) / 2),
				text: label,
				color: activeTheme:foreground:edge:color:toArgb(),
				pixelHeight: ph
			);
		}
	}

	local Function of Float is computeArcCov(Float is rel, Float is sweepAng, Float is twoPi, Float is aaAng){
		if { sweepAng >= twoPi - 0.001 } then { return 1.0; }
		if { sweepAng <= 0.001 || rel > sweepAng + aaAng } then { return 0.0; }
		local Float is covStart: :clamp01(v: rel / aaAng + 0.5);
		local Float is covEnd: :clamp01(v: (sweepAng - rel) / aaAng + 0.5);
		return if({ covStart < covEnd }, { covStart }, { covEnd });
	}
}
