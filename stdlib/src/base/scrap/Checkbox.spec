#! Package base:scrap
#! Interactive boolean checkbox with smooth hover and check-state animation.

Class of Node is Checkbox{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'suit', [AccessibleRole, InputEvent, KeyCode]],
		['base', 'fabric', [Color, DrawContext, StrokeStyle]],
		['base', 'suit', [EffectConfig, Material, MaterialEdge, MaterialLayer]],
		['base', 'suit', 'layout', [Node, Size, Constraints]],
		['base', 'scrap', ParsedEvent]
	];

	Boolean is checked: false;
	String is label: '';

	## Returns the semantic accessibility role (`CHECKBOX`).
	replace Function of AccessibleRole is accessibleRole(){ return AccessibleRole:CHECKBOX; }

	## Returns the checkbox label (falling back to [tooltip]).
	replace Function of String is accessibleLabel(){ return if({ label != '' }, { label }, { tooltip }); }
	Boolean is hovered: false;
	Boolean is focused: false;
	Function is onChange: local Function(Boolean is next){};

	## Initializes a new [Checkbox] instance with [label], [checked], [enabled], [onChange].
	replace Function is init(
		String is label: '',
		Boolean is checked: false,
		Boolean is enabled: true,
		Function is onChange: local Function(Boolean is next){},
		String is tooltip: ''
	){
		:label: label;
		:checked: checked;
		:enabled: enabled;
		:onChange: onChange;
		:tooltip: tooltip;
		anim:offsetX:stop(snapVal: if({ checked }, { 1.0 }, { 0.0 }));
	}

	## Returns `true` if this node can accept keyboard focus.
	replace Function of Boolean is canFocus(){ return enabled; }
	## Returns `true` if this node currently holds keyboard focus.
	replace Function of Boolean is isFocused(){ return focused; }
	## Updates keyboard focus state to [next].
	replace Function is setFocused(Boolean is next){ focused: next; }

	## Sets checked using [next].
	Function is setChecked(Boolean is next){
		if { checked != next } then {
			checked: next;
			anim:offsetX:animateTo(target: if({ next }, { 1.0 }, { 0.0 }), durationMs: 130);
			invalidate();
		}
	}

	local Function of Int is boxSizePx(){
		local Int is px: :px(pt: activeTheme:sizes:baseTextPt * activeTheme:sizes:uiScaleFactor);
		return if({ px < 12 }, { 12 }, { px });
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Int is box: boxSizePx();
		local Int is ph: px(pt: activeTheme:sizes:baseTextPt * uiSf);
		local Int is padX: px(pt: activeTheme:sizes:controlPaddingPt * uiSf);
		local Int is padSmall: px(pt: activeTheme:sizes:compactControlPaddingPt * uiSf);
		local Int is textW: if({ label != '' }, { padX + DrawContext:measureWidth(text: label, pixelHeight: ph) }, { 0 });
		local Int is textH: if({ label != '' }, { DrawContext:measureHeight(pixelHeight: ph) }, { 0 });
		local Int is h: if({ textH > box }, { textH }, { box }) + (padSmall * 2);
		local Int is w: box + textW + padSmall;
		return Size(width: c:clampW(w: w), height: c:clampH(h: h));
	}

	## Paints this node onto [ctx].
	replace Function is onPaint(DrawContext is ctx){
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Float is sf: activeScale:factor * uiSf;
		local Int is box: boxSizePx();
		local Int is bx: bounds:x;
		local Int is by: bounds:y + ((bounds:height - box) / 2);

		local EffectConfig is fx: if({ enabled }, {
			blendInteractiveEffect(effects: activeTheme:effects, active: checked)
		}, { EffectConfig() });
		activeTheme:button:render(ctx: ctx, x: bx, y: by, w: box, h: box, scaleFactor: sf, effect: fx);

		local MaterialEdge is ed: activeTheme:button:resolvedEdge();
		local Int is btnPx: if({ ed:style != StrokeStyle:NONE && ed:thicknessPt > 0.0 }, {
			local Int is t: px(pt: ed:thicknessPt * uiSf);
			if({ t < 1 }, { 1 }, { t })
		}, { 0 });
		local Int is radPx: px(pt: ed:cornerRadiusPt * uiSf);

		local Float is effCheck: anim:offsetX:current;
		if { effCheck > 0.01 } then {
			local Int is inset: (box * 22) / 100;
			local Int is minInset: btnPx + 1;
			if { inset < minInset } then { inset: minInset; }
			local Int is maxInset: (box - 4) / 2;
			if { maxInset < 1 } then { maxInset: 1; }
			if { inset > maxInset } then { inset: maxInset; }
			local Int is fullInner: box - (inset * 2);
			local Int is innerPx: if({ effCheck >= 0.999 }, { fullInner }, { ((fullInner as Float) * effCheck + 0.5) as Int });
			if { innerPx > 0 } then {
				local Int is ix: bx + ((box - innerPx) / 2);
				local Int is iy: by + ((box - innerPx) / 2);
				local Int is maxOuterRad: box / 2;
				local Int is clampedRad: if({ radPx > maxOuterRad }, { maxOuterRad }, { radPx });
				local Int is innerRad: 0;
				if { clampedRad > 0 } then {
					innerRad: (clampedRad * innerPx + (box / 2)) / box;
					if { innerRad < 1 } then { innerRad: 1; }
					local Int is maxInnerRad: innerPx / 2;
					if { innerRad > maxInnerRad } then { innerRad: maxInnerRad; }
				}
				if { enabled && effCheck >= 0.999 } then {
					local Float is innerRadPt: if({ sf > 0.0 }, { (innerRad as Float) / sf }, { 0.0 });
					local Material is acc: activeTheme:accent;
					local Material is fillMat: (
						name: 'checkboxFill',
						background: acc:resolvedBackground(),
						edge: MaterialEdge(style: StrokeStyle:NONE, thicknessPt: 0.0, cornerRadiusPt: innerRadPt),
						layer: MaterialLayer()
					);
					if { acc:hasAnchor() } then { fillMat:setAnchor(anchor: acc:anchorMaterial()); }
					fillMat:render(ctx: ctx, x: ix, y: iy, w: innerPx, h: innerPx, scaleFactor: sf, effect: fx, useCache: false);
				} else {
					local Color is baseCk: if({ enabled }, {
						activeTheme:accent:resolvedBackground():fill:baseColorA()
					}, {
						activeTheme:foreground:edge:color
					});
					local Int is ckCol: if({ effCheck < 0.999 }, {
						baseCk:withAlpha(a: effCheck):toArgb()
					}, { baseCk:toArgb() });
					ctx:fillRoundRect(x: ix, y: iy, w: innerPx, h: innerPx, radius: innerRad, color: ckCol);
				}
			}
		}

		if { label != '' } then {
			local Int is ph: px(pt: activeTheme:sizes:baseTextPt * uiSf);
			local Int is th: DrawContext:measureHeight(pixelHeight: ph);
			local Int is padX: px(pt: activeTheme:sizes:controlPaddingPt * uiSf);
			local Int is fg: if({ enabled }, {
				activeTheme:foreground:background:fill:baseColorA():toArgb()
			}, {
				activeTheme:foreground:edge:color:toArgb()
			});
			ctx:drawText(
				x: bx + box + padX,
				y: bounds:y + ((bounds:height - th) / 2),
				text: label,
				color: fg,
				pixelHeight: ph
			);
		}
	}

	## Handles the handle event callback with [ev].
	replace Function of Boolean is onHandleEvent(InputEvent is ev){
		local ParsedEvent is pe: ParsedEvent:from(ev: ev);
		if { pe:kind == 1 } then {
			local Boolean is inside: enabled && containsPoint(x: pe:x, y: pe:y);
			if { inside != hovered } then {
				hovered: inside;
				anim:hoverT:animateTo(target: if({ inside }, { 1.0 }, { 0.0 }), durationMs: 110);
			}
			return false;
		}
		if { !enabled } then { return false; }
		if { pe:kind == 2 && pe:isLeftButton() && !pe:pressed && containsPoint(x: pe:x, y: pe:y) } then {
			setChecked(next: !checked);
			onChange(checked);
			return true;
		}
		if { pe:kind == 4 && pe:pressed && focused && (KeyCode:isEnter(key: pe:key) || pe:key == KeyCode:SPACE) } then {
			setChecked(next: !checked);
			onChange(checked);
			return true;
		}
		return false;
	}
}
