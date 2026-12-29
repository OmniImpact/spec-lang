#! Package base:scrap
#! Numeric range slider using [Theme:groove] for the track, [Theme:accent] for the filled bar, and [Theme:button] for the thumb.

Class of Node is Slider{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'suit', [AccessibleRole, InputEvent, KeyCode]],
		['base', 'fabric', [DrawContext, StrokeStyle]],
		['base', 'suit', [EffectConfig, Material, MaterialEdge, MaterialLayer]],
		['base', 'suit', 'layout', [Node, Size, Constraints]],
		['base', 'scrap', ParsedEvent]
	];

	Float is minVal: 0.0;
	Float is maxVal: 100.0;

	## Returns the semantic accessibility role (`SLIDER`).
	replace Function of AccessibleRole is accessibleRole(){ return AccessibleRole:SLIDER; }
	Float is value: 50.0;
	Float is step: 0.0;
	Float is widthPt: 0.0;
	Boolean is hovered: false;
	Boolean is dragging: false;
	Boolean is focused: false;
	Function is onChange: local Function(Float is next){};

	## Initializes a new [Slider] instance with [minVal], [maxVal], [value], [step], ....
	replace Function is init(
		Float is minVal: 0.0,
		Float is maxVal: 100.0,
		Float is value: 50.0,
		Float is step: 0.0,
		Float is widthPt: 0.0,
		Function is onChange: local Function(Float is next){}
	){
		:minVal: minVal;
		:maxVal: maxVal;
		:step: step;
		:widthPt: widthPt;
		:onChange: onChange;
		setValue(next: value);
	}

	## Returns `true` if this node can accept keyboard focus.
	replace Function of Boolean is canFocus(){ return true; }
	## Returns `true` if this node currently holds keyboard focus.
	replace Function of Boolean is isFocused(){ return focused; }
	## Updates keyboard focus state to [next].
	replace Function is setFocused(Boolean is next){ focused: next; }

	## Sets value using [next].
	Function is setValue(Float is next){
		local Float is v: next;
		if { v < minVal } then { v: minVal; }
		if { v > maxVal } then { v: maxVal; }
		if { step > 0.0 } then {
			local Int is steps: (((v - :minVal) / :step) + 0.5) as Int;
			v: minVal + ((steps as Float) * step);
			if { v > maxVal } then { v: maxVal; }
		}
		value: v;
	}

	local Function of Float is norm(){
		local Float is span: maxVal - minVal;
		if { span <= 0.000001 } then { return 0.0; }
		local Float is t: (value - minVal) / span;
		if { t < 0.0 } then { return 0.0; }
		if { t > 1.0 } then { return 1.0; }
		return t;
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Int is prefW: px(pt: (if({ widthPt > 0.0 }, { widthPt }, { activeTheme:sizes:baseTextPt * 14.0 })) * uiSf);
		local Int is w: if({ widthPt > 0.0 }, { prefW }, { if({ c:isBoundedW() }, { c:maxW }, { prefW }) });
		local Int is h: px(pt: (activeTheme:sizes:baseTextPt + activeTheme:sizes:compactControlPaddingPt * 2.0) * uiSf);
		if { h < 12 } then { h: 12; }
		return Size(width: c:clampW(w: w), height: c:clampH(h: h));
	}

	## Paints this node onto [ctx].
	replace Function is onPaint(DrawContext is ctx){
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Float is sf: activeScale:factor * uiSf;
		local Int is th: px(pt: (activeTheme:sizes:baseTextPt * 0.4) * uiSf);
		if { th < 3 } then { th: 3; }
		local Int is thumbW: px(pt: activeTheme:sizes:baseTextPt * uiSf);
		if { thumbW < 6 } then { thumbW: 6; }
		local Int is trackX: bounds:x + (thumbW / 2);
		local Int is trackW: bounds:width - thumbW;
		if { trackW < 4 } then { trackW: 4; }
		local Int is trackY: bounds:y + ((bounds:height - th) / 2);

		activeTheme:groove:render(ctx: ctx, x: trackX, y: trackY, w: trackW, h: th, scaleFactor: sf);

		local Int is fillW: ((trackW as Float) * :norm() + 0.5) as Int;
		if { fillW > 0 } then {
			local MaterialEdge is grEd: activeTheme:groove:resolvedEdge();
			local Material is acc: activeTheme:accent;
			local Material is fillMat: (
				name: 'sliderFill',
				background: acc:resolvedBackground(),
				edge: MaterialEdge(style: StrokeStyle:NONE, thicknessPt: 0.0, cornerRadiusPt: grEd:cornerRadiusPt),
				layer: MaterialLayer()
			);
			if { acc:hasAnchor() } then { fillMat:setAnchor(anchor: acc:anchorMaterial()); }
			fillMat:render(ctx: ctx, x: trackX, y: trackY, w: fillW, h: th, scaleFactor: sf, useCache: false);
		}

		local Int is thumbH: bounds:height - 2;
		if { thumbH < 8 } then { thumbH: 8; }
		local Int is thumbX: trackX + fillW - (thumbW / 2);
		local EffectConfig is fx: if({ dragging }, { activeTheme:effects:press }, {
			if({ hovered }, { activeTheme:effects:hover }, { EffectConfig() })
		});
		if { focused && !hovered && !dragging } then { fx: fx:combine(other: activeTheme:effects:focus); }
		activeTheme:button:render(ctx: ctx, x: thumbX, y: bounds:y + 1, w: thumbW, h: thumbH, scaleFactor: sf, effect: fx);
	}

	local Function is updateFromX(Int is mx){
		local Int is thumbW: px(pt: activeTheme:sizes:baseTextPt * activeTheme:sizes:uiScaleFactor);
		if { thumbW < 6 } then { thumbW: 6; }
		local Int is trackX: bounds:x + (thumbW / 2);
		local Int is trackW: bounds:width - thumbW;
		if { trackW <= 0 } then { return; }
		local Float is t: ((mx - trackX) as Float) / (trackW as Float);
		if { t < 0.0 } then { t: 0.0; }
		if { t > 1.0 } then { t: 1.0; }
		local Float is prev: value;
		setValue(next: minVal + (maxVal - minVal) * t);
		if { value != prev } then { onChange(value); }
	}

	## Handles the handle event callback with [ev].
	replace Function of Boolean is onHandleEvent(InputEvent is ev){
		local ParsedEvent is pe: ParsedEvent:from(ev: ev);
		if { pe:kind == 1 } then {
			hovered: containsPoint(x: pe:x, y: pe:y);
			if { dragging } then {
				updateFromX(mx: pe:x);
				return true;
			}
			return false;
		}
		if { pe:kind == 2 && pe:isLeftButton() } then {
			if { pe:pressed && containsPoint(x: pe:x, y: pe:y) } then {
				dragging: true;
				updateFromX(mx: pe:x);
				return true;
			}
			if { !pe:pressed && dragging } then {
				dragging: false;
				return true;
			}
		}
		if { pe:kind == 4 && pe:pressed && focused } then {
			local Float is span: maxVal - minVal;
			local Float is inc: if({ step > 0.0 }, { step }, { span / 20.0 });
			if { inc <= 0.0 } then { inc: 1.0; }
			local Float is prev: value;
			if { pe:key == KeyCode:LEFT || pe:key == KeyCode:DOWN } then {
				setValue(next: value - inc);
				if { value != prev } then { onChange(value); }
				return true;
			}
			if { pe:key == KeyCode:RIGHT || pe:key == KeyCode:UP } then {
				setValue(next: value + inc);
				if { value != prev } then { onChange(value); }
				return true;
			}
			if { pe:key == KeyCode:HOME } then {
				setValue(next: minVal);
				if { value != prev } then { onChange(value); }
				return true;
			}
			if { pe:key == KeyCode:END } then {
				setValue(next: maxVal);
				if { value != prev } then { onChange(value); }
				return true;
			}
		}
		return false;
	}
}
