#! Package base:scrap
#! Horizontal progress indicator with smooth animated value transitions and optional percentage readout.

Class of Node is ProgressBar{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'fabric', [DrawContext, StrokeStyle]],
		['base', 'suit', [AccessibleRole, Material, MaterialEdge, MaterialLayer]],
		['base', 'suit', 'layout', [Node, Size, Constraints]]
	];

	Float is value: 0.0;
	Boolean is showPercent: false;
	Boolean is showLabel: false;
	String is label: '';

	## Returns the semantic accessibility role (`PROGRESS_BAR`).
	replace Function of AccessibleRole is accessibleRole(){ return AccessibleRole:PROGRESS_BAR; }

	## Returns the progress bar label (falling back to [tooltip]).
	replace Function of String is accessibleLabel(){ return if({ label != '' }, { label }, { tooltip }); }
	Boolean is indeterminate: false;
	Float is minWidthPt: 160.0;
	Float is maxWidthPt: 0.0;
	Float is heightPt: 14.0;

	local Float is animPhase: 0.0;
	local Int is lastTickMs: 0;

	## Initializes a new [ProgressBar] instance with [value], [showPercent], [showLabel], [label], ....
	replace Function is init(
		Float is value: 0.0,
		Boolean is showPercent: false,
		Boolean is showLabel: false,
		String is label: '',
		Boolean is indeterminate: false,
		Float is minWidthPt: 160.0,
		Float is maxWidthPt: 0.0,
		Float is heightPt: 14.0,
		String is tooltip: ''
	){
		:value: clamp01(v: value);
		:showPercent: showPercent;
		:showLabel: showLabel;
		:label: label;
		:indeterminate: indeterminate;
		:minWidthPt: minWidthPt;
		:maxWidthPt: maxWidthPt;
		:heightPt: heightPt;
		:tooltip: tooltip;
		anim:offsetX:stop(snapVal: :value);
		pointerTransparent: true;
	}

	local Function of Float is clamp01(Float is v){
		if { v < 0.0 } then { return 0.0; }
		if { v > 1.0 } then { return 1.0; }
		return v;
	}

	## Sets value using [next].
	Function is setValue(Float is next){
		value: clamp01(v: next);
		anim:offsetX:animateTo(target: value, durationMs: 160);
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
		local Boolean is baseActive: anim:step(nowMs: nowMs);
		if { !indeterminate } then { return baseActive; }
		if { lastTickMs > 0 } then {
			local Int is dt: nowMs - lastTickMs;
			if { dt > 0 && dt < 500 } then {
				animPhase: animPhase + (dt as Float) / 1400.0;
				while { animPhase >= 1.0 } { animPhase: animPhase - 1.0; }
			}
		}
		lastTickMs: nowMs;
		return true;
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Int is maxPx: if({ maxWidthPt > 0.0 }, { px(pt: maxWidthPt * uiSf) }, { c:maxW });
		local Int is w: if({ c:isBoundedW() }, {
			if({ c:maxW < maxPx }, { c:maxW }, { maxPx })
		}, {
			local Int is mw: px(pt: minWidthPt * uiSf);
			if({ maxWidthPt > 0.0 && mw > maxPx }, { maxPx }, { mw })
		});
		local Int is h: px(pt: heightPt * uiSf);
		if { showPercent || showLabel } then {
			local Int is minH: px(pt: activeTheme:sizes:baseTextPt * uiSf) + 6;
			if { h < minH } then { h: minH; }
		}
		return Size(width: c:clampW(w: w), height: c:clampH(h: h));
	}

	## Paints this node onto [ctx].
	replace Function is onPaint(DrawContext is ctx){
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Float is sf: activeScale:factor * uiSf;
		activeTheme:groove:render(
			ctx: ctx,
			x: bounds:x,
			y: bounds:y,
			w: bounds:width,
			h: bounds:height,
			scaleFactor: sf
		);

		local MaterialEdge is grEd: activeTheme:groove:resolvedEdge();
		local Int is ins: if({ grEd:style != StrokeStyle:NONE && grEd:thicknessPt > 0.0 }, {
			local Int is t: px(pt: grEd:thicknessPt * uiSf);
			if({ t < 1 }, { 1 }, { t })
		}, { 0 });
		local Int is trackX: bounds:x + ins;
		local Int is trackY: bounds:y + ins;
		local Int is trackW: bounds:width - (ins * 2);
		local Int is trackH: bounds:height - (ins * 2);
		if { trackW > 0 && trackH > 0 } then {
			local Float is radPt: grEd:cornerRadiusPt;
			local Int is radPx: px(pt: radPt * uiSf);
			local Int is fillRadPx: if({ radPx > ins }, { radPx - ins }, { 0 });
			if { fillRadPx > trackH / 2 } then { fillRadPx: trackH / 2; }
			local Float is fillRadPt: if({ sf > 0.0 }, { (fillRadPx as Float) / sf }, { 0.0 });
			local Material is acc: activeTheme:accent;
			local Material is barMat: (
				name: 'progressBarFill',
				background: acc:resolvedBackground(),
				edge: MaterialEdge(style: StrokeStyle:NONE, thicknessPt: 0.0, cornerRadiusPt: fillRadPt),
				layer: MaterialLayer()
			);
			if { acc:hasAnchor() } then { barMat:setAnchor(anchor: acc:anchorMaterial()); }

			ctx:setClip(x: trackX, y: trackY, w: trackW, h: trackH);
			if { indeterminate } then {
				local Int is segW: trackW / 3;
				if { segW < 18 } then { segW: 18; }
				if { segW > trackW } then { segW: trackW; }
				local Int is span: trackW + segW;
				local Int is sx: trackX + (((:animPhase * (span as Float)) + 0.5) as Int) - segW;
				local Int is sx2: sx + segW;
				if { sx < trackX } then { sx: trackX; }
				if { sx2 > trackX + trackW } then { sx2: trackX + trackW; }
				local Int is visW: sx2 - sx;
				if { visW > 0 } then {
					barMat:render(ctx: ctx, x: sx, y: trackY, w: visW, h: trackH, scaleFactor: sf, useCache: false);
				}
			} else {
				local Int is fw: ((trackW as Float) * :anim:offsetX:current + 0.5) as Int;
				if { fw > trackW } then { fw: trackW; }
				if { fw > 0 } then {
					barMat:render(ctx: ctx, x: trackX, y: trackY, w: fw, h: trackH, scaleFactor: sf, useCache: false);
				}
			}
			ctx:clearClip();
		}

		if { showPercent || showLabel } then {
			local String is txt: if({ label != '' }, { label }, {
				if({ indeterminate }, { '...' }, { "{{((:value * 100.0) + 0.5) as Int}}%" })
			});
			local Int is ph: px(pt: (activeTheme:sizes:baseTextPt * 0.85) * uiSf);
			if { ph < 9 } then { ph: 9; }
			local Int is tw: DrawContext:measureWidth(text: txt, pixelHeight: ph, bold: true);
			local Int is th: DrawContext:measureHeight(pixelHeight: ph);
			ctx:drawText(
				x: bounds:x + ((bounds:width - tw) / 2),
				y: bounds:y + ((bounds:height - th) / 2),
				text: txt,
				color: activeTheme:foreground:background:fill:baseColorA():toArgb(),
				pixelHeight: ph,
				bold: true
			);
		}
	}
}
