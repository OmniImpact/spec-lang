#! Package base:scrap
#! Numeric range slider using [Theme:groove] for the track, [Theme:accent] for the filled bar, and [Theme:button] for the thumb.

Class of Node is Slider{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'suit', [InputEvent, KeyCode]],
		['base', 'fabric', [DrawContext, StrokeStyle]],
		['base', 'suit', [EffectConfig, Material, MaterialEdge, MaterialLayer]],
		['base', 'suit', 'layout', [Node, Size, Constraints]],
		['base', 'scrap', ParsedEvent]
	];

	Float is minVal: 0.0;
	Float is maxVal: 100.0;
	Float is value: 50.0;
	Float is step: 0.0;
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
		Function is onChange: local Function(Float is next){}
	){
		:minVal: minVal;
		:maxVal: maxVal;
		:step: step;
		:onChange: onChange;
		:setValue(next: value);
	}

	## Returns `true` if this node can accept keyboard focus.
	replace Function of Boolean is canFocus(){ return true; }
	## Returns `true` if this node currently holds keyboard focus.
	replace Function of Boolean is isFocused(){ return :focused; }
	## Updates keyboard focus state to [next].
	replace Function is setFocused(Boolean is next){ :focused: next; }

	## Sets value using [next].
	Function is setValue(Float is next){
		local Float is v: next;
		if({ v < :minVal }, { v: :minVal; });
		if({ v > :maxVal }, { v: :maxVal; });
		if({ :step > 0.0 }, {
			local Int is steps: (((v - :minVal) / :step) + 0.5) as Int;
			v: :minVal + ((steps as Float) * :step);
			if({ v > :maxVal }, { v: :maxVal; });
		});
		:value: v;
	}

	local Function of Float is norm(){
		local Float is span: :maxVal - :minVal;
		if({ span <= 0.000001 }, { return 0.0; });
		local Float is t: (:value - :minVal) / span;
		if({ t < 0.0 }, { return 0.0; });
		if({ t > 1.0 }, { return 1.0; });
		return t;
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		local Float is uiSf: :activeTheme:sizes:uiScaleFactor;
		local Int is w: if({ c:isBoundedW() }, { c:maxW }, { :px(pt: (:activeTheme:sizes:baseTextPt * 14.0) * uiSf) });
		local Int is h: :px(pt: (:activeTheme:sizes:baseTextPt + :activeTheme:sizes:compactControlPaddingPt * 2.0) * uiSf);
		if({ h < 12 }, { h: 12; });
		return Size(width: c:clampW(w: w), height: c:clampH(h: h));
	}

	## Paints this node onto [ctx].
	replace Function is onPaint(DrawContext is ctx){
		local Float is uiSf: :activeTheme:sizes:uiScaleFactor;
		local Float is sf: :activeScale:factor * uiSf;
		local Int is th: :px(pt: (:activeTheme:sizes:baseTextPt * 0.4) * uiSf);
		if({ th < 3 }, { th: 3; });
		local Int is thumbW: :px(pt: :activeTheme:sizes:baseTextPt * uiSf);
		if({ thumbW < 6 }, { thumbW: 6; });
		local Int is trackX: :bounds:x + (thumbW / 2);
		local Int is trackW: :bounds:width - thumbW;
		if({ trackW < 4 }, { trackW: 4; });
		local Int is trackY: :bounds:y + ((:bounds:height - th) / 2);

		:activeTheme:groove:render(ctx: ctx, x: trackX, y: trackY, w: trackW, h: th, scaleFactor: sf);

		local Int is fillW: ((trackW as Float) * :norm() + 0.5) as Int;
		if({ fillW > 0 }, {
			local MaterialEdge is grEd: :activeTheme:groove:resolvedEdge();
			local Material is acc: :activeTheme:accent;
			local Material is fillMat: Material(
				name: 'sliderFill',
				background: acc:resolvedBackground(),
				edge: MaterialEdge(style: StrokeStyle:NONE, thicknessPt: 0.0, cornerRadiusPt: grEd:cornerRadiusPt),
				layer: MaterialLayer()
			);
			if({ acc:hasAnchor() }, { fillMat:setAnchor(anchor: acc:anchorMaterial()); });
			fillMat:render(ctx: ctx, x: trackX, y: trackY, w: fillW, h: th, scaleFactor: sf, useCache: false);
		});

		local Int is thumbH: :bounds:height - 2;
		if({ thumbH < 8 }, { thumbH: 8; });
		local Int is thumbX: trackX + fillW - (thumbW / 2);
		local EffectConfig is fx: if({ :dragging }, { :activeTheme:effects:press }, {
			if({ :hovered }, { :activeTheme:effects:hover }, {
				if({ :focused }, { :activeTheme:effects:focus }, { EffectConfig() })
			})
		});
		:activeTheme:button:render(ctx: ctx, x: thumbX, y: :bounds:y + 1, w: thumbW, h: thumbH, scaleFactor: sf, effect: fx);
	}

	local Function is updateFromX(Int is mx){
		local Int is thumbW: :px(pt: :activeTheme:sizes:baseTextPt * :activeTheme:sizes:uiScaleFactor);
		if({ thumbW < 6 }, { thumbW: 6; });
		local Int is trackX: :bounds:x + (thumbW / 2);
		local Int is trackW: :bounds:width - thumbW;
		if({ trackW <= 0 }, { return; });
		local Float is t: ((mx - trackX) as Float) / (trackW as Float);
		if({ t < 0.0 }, { t: 0.0; });
		if({ t > 1.0 }, { t: 1.0; });
		local Float is prev: :value;
		:setValue(next: :minVal + (:maxVal - :minVal) * t);
		if({ :value != prev }, { :onChange(:value); });
	}

	## Handles the handle event callback with [ev].
	replace Function of Boolean is onHandleEvent(InputEvent is ev){
		local ParsedEvent is pe: ParsedEvent:from(ev: ev);
		if({ pe:kind == 1 }, {
			:hovered: :containsPoint(x: pe:x, y: pe:y);
			if({ :dragging }, {
				:updateFromX(mx: pe:x);
				return true;
			});
			return false;
		});
		if({ pe:kind == 2 && pe:isLeftButton() }, {
			if({ pe:pressed && :containsPoint(x: pe:x, y: pe:y) }, {
				:dragging: true;
				:updateFromX(mx: pe:x);
				return true;
			});
			if({ !pe:pressed && :dragging }, {
				:dragging: false;
				return true;
			});
		});
		if({ pe:kind == 4 && pe:pressed && :focused }, {
			local Float is span: :maxVal - :minVal;
			local Float is inc: if({ :step > 0.0 }, { :step }, { span / 20.0 });
			if({ inc <= 0.0 }, { inc: 1.0; });
			local Float is prev: :value;
			if({ pe:key == KeyCode:LEFT || pe:key == KeyCode:DOWN }, {
				:setValue(next: :value - inc);
				if({ :value != prev }, { :onChange(:value); });
				return true;
			});
			if({ pe:key == KeyCode:RIGHT || pe:key == KeyCode:UP }, {
				:setValue(next: :value + inc);
				if({ :value != prev }, { :onChange(:value); });
				return true;
			});
			if({ pe:key == KeyCode:HOME }, {
				:setValue(next: :minVal);
				if({ :value != prev }, { :onChange(:value); });
				return true;
			});
			if({ pe:key == KeyCode:END }, {
				:setValue(next: :maxVal);
				if({ :value != prev }, { :onChange(:value); });
				return true;
			});
		});
		return false;
	}
}
