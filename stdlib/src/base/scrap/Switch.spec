#! Package base:scrap
#! Boolean toggle switch using [Theme:button] for the outer frame and [Theme:accent] for the filled ON square, morphing from a hollow left rectangle when OFF.

Class of Node is Switch{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'suit', InputEvent],
		['base', 'fabric', [Color, DrawContext, StrokeStyle]],
		['base', 'suit', [EffectConfig, Material, MaterialEdge, MaterialLayer]],
		['base', 'suit', 'layout', [Node, Size, Constraints]],
		['base', 'scrap', ParsedEvent]
	];

	Boolean is checked: false;
	Boolean is hovered: false;
	Boolean is focused: false;
	Function is onChange: local Function(Boolean is next){};

	## Initializes a new [Switch] instance with [checked], [onChange].
	replace Function is init(
		Boolean is checked: false,
		Function is onChange: local Function(Boolean is next){}
	){
		:checked: checked;
		:onChange: onChange;
		anim:offsetX:stop(snapVal: if({ checked }, { 1.0 }, { 0.0 }));
	}

	## Updates checked state to [next] and animates (or snaps) the switch knob.
	Function is setChecked(Boolean is next, Boolean is animate: true){
		if { checked == next } then { return; }
		checked: next;
		local Float is target: if({ next }, { 1.0 }, { 0.0 });
		if { animate } then {
			anim:offsetX:animateTo(target: target, durationMs: 120);
		} else {
			anim:offsetX:stop(snapVal: target);
		}
		invalidate();
	}

	## Returns `true` if this node can accept keyboard focus.
	replace Function of Boolean is canFocus(){ return true; }
	## Returns `true` if this node currently holds keyboard focus.
	replace Function of Boolean is isFocused(){ return focused; }
	## Updates keyboard focus state to [next].
	replace Function is setFocused(Boolean is next){ focused: next; }

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Int is h: px(pt: (activeTheme:sizes:baseTextPt + activeTheme:sizes:controlPaddingPt * 2.0) * uiSf);
		if { h < 12 } then { h: 12; }
		local Int is w: h * 2;
		return Size(width: c:clampW(w: w), height: c:clampH(h: h));
	}

	## Paints this node onto [ctx].
	replace Function is onPaint(DrawContext is ctx){
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Float is sf: activeScale:factor * uiSf;
		local EffectConfig is boxFx: blendInteractiveEffect(effects: activeTheme:effects, active: checked);
		activeTheme:button:render(ctx: ctx, x: bounds:x, y: bounds:y, w: bounds:width, h: bounds:height, scaleFactor: sf, effect: boxFx);

		local MaterialEdge is ed: activeTheme:button:resolvedEdge();
		local Int is btnPx: if({ ed:style != StrokeStyle:NONE && ed:thicknessPt > 0.0 }, {
			local Int is t: px(pt: ed:thicknessPt * uiSf);
			if({ t < 1 }, { 1 }, { t })
		}, { 0 });
		local Int is radPx: px(pt: ed:cornerRadiusPt * uiSf);

		local Int is inset: (bounds:height * 22) / 100;
		local Int is minInset: btnPx + 1;
		if { inset < minInset } then { inset: minInset; }
		local Int is maxInset: (bounds:height - 4) / 2;
		if { maxInset < 1 } then { maxInset: 1; }
		if { inset > maxInset } then { inset: maxInset; }

		local Int is sq: bounds:height - (inset * 2);
		if { sq < 4 } then { sq: 4; }
		local Int is lx: bounds:x + inset;
		local Int is rx: bounds:x + bounds:width - inset - sq;
		local Int is ky: bounds:y + ((bounds:height - sq) / 2);

		local Int is offW: sq / 2;
		if { offW < 3 } then { offW: 3; }
		local Int is maxInnerRad: sq / 2;
		local Int is innerRad: if({ radPx > maxInnerRad }, { maxInnerRad }, { radPx });
		local Int is offRad: if({ innerRad > offW / 2 }, { offW / 2 }, { innerRad });
		local Int is offStroke: if({ btnPx > 0 }, { btnPx }, { 1 });

		local Int is borderCol: if({ ed:style != StrokeStyle:NONE && ed:thicknessPt > 0.0 }, {
			ed:color:toArgb()
		}, {
			activeTheme:foreground:edge:color:toArgb()
		});

		local Float is t: anim:offsetX:current;
		local Int is kx: lx + (((rx - lx) as Float) * t + 0.5) as Int;
		local Int is kw: offW + (((sq - offW) as Float) * t + 0.5) as Int;
		local Int is kRad: offRad + (((innerRad - offRad) as Float) * t + 0.5) as Int;
		if { t >= 0.999 } then {
			local Float is innerRadPt: if({ sf > 0.0 }, { (innerRad as Float) / sf }, { 0.0 });
			local Material is acc: activeTheme:accent;
			local Material is fillMat: (
				name: 'switchFill',
				background: acc:resolvedBackground(),
				edge: MaterialEdge(style: StrokeStyle:NONE, thicknessPt: 0.0, cornerRadiusPt: innerRadPt),
				layer: MaterialLayer()
			);
			if { acc:hasAnchor() } then { fillMat:setAnchor(anchor: acc:anchorMaterial()); }
			fillMat:render(ctx: ctx, x: rx, y: ky, w: sq, h: sq, scaleFactor: sf, effect: boxFx, useCache: false);
		} else {
			if { t > 0.001 } then {
				local Color is accCol: activeTheme:accent:resolvedBackground():fill:baseColorA();
				ctx:fillRoundRect(x: kx, y: ky, w: kw, h: sq, radius: kRad, color: accCol:withAlpha(a: t):toArgb());
			}
		}
		ctx:strokeRoundRect(x: kx, y: ky, w: kw, h: sq, radius: kRad, color: borderCol, thickness: offStroke);
	}

	## Handles the handle event callback with [ev].
	replace Function of Boolean is onHandleEvent(InputEvent is ev){
		local ParsedEvent is pe: ParsedEvent:from(ev: ev);
		if { pe:kind == 1 } then {
			local Boolean is inside: containsPoint(x: pe:x, y: pe:y);
			if { inside != hovered } then {
				hovered: inside;
				anim:hoverT:animateTo(target: if({ inside }, { 1.0 }, { 0.0 }), durationMs: 100);
			}
			return false;
		}
		if { pe:kind == 2 && pe:isLeftButton() && !pe:pressed && containsPoint(x: pe:x, y: pe:y) } then {
			checked: !checked;
			anim:offsetX:animateTo(target: if({ checked }, { 1.0 }, { 0.0 }), durationMs: 120);
			onChange(checked);
			return true;
		}
		return false;
	}
}
