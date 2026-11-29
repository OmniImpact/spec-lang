#! Package base:scrap
#! Theme- and scale-aware toggle switch showing a left empty square when off and a right filled square when on.

Class of SewNode is Switch{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'suit', KeyCode],
		['base', 'sew', SewNode],
		['base', 'fabric', [FillStyle, AnimTrack, AnimState, Color]]
	];

	Boolean is checked: false;
	Boolean is enabled: true;
	Boolean is hovered: false;
	Boolean is focused: false;
	AnimTrack is toggleT: AnimTrack();
	Function is onToggle: local Function(Boolean is _next){};

	replace Function is init(Boolean is checked: false, Boolean is enabled: true, Function is onToggle: local Function(Boolean is _next){}, String is tooltip: ''){
		:checked: checked;
		:enabled: enabled;
		:onToggle: onToggle;
		:hovered: false;
		:focused: false;
		:toggleT: AnimTrack(initial: if({ checked }, { 1.0 }, { 0.0 }));
		:tooltip: tooltip;
	}

	replace Function of Boolean is canFocus(){
		return enabled;
	}

	replace Function of Boolean is isFocused(){
		return focused;
	}

	replace Function is setFocused(Boolean is next){
		if({ focused != next }, {
			:focused: next;
			invalidate();
		});
	}

	replace Function of Boolean is onKey(Int is key, Int is mods){
		if({ enabled && focused && (KeyCode:isEnter(key: key) || key == KeyCode:SPACE) }, {
			:checked: !checked;
			:toggleT:animateTo(target: if({ checked }, { 1.0 }, { 0.0 }), durationMs: 140);
			local Function is cb: onToggle;
			cb(checked);
			invalidate();
			return true;
		});
		return false;
	}

	Function is setChecked(Boolean is next){
		if({ checked != next }, {
			:checked: next;
			:toggleT:animateTo(target: if({ checked }, { 1.0 }, { 0.0 }), durationMs: 140);
			invalidate();
		});
	}


	replace Function of Size is measure(Constraints is c){
		local Int is h: activeScale:px(pt: activeTheme:buttonHeightPt);
		local Int is w: h * 2;
		desiredSize: Size(width: c:clampW(w: w), height: c:clampH(h: h));
		return desiredSize;
	}

	replace Function is paint(DrawContext is ctx){
		local Rect is b: bounds();
		if({ b:width <= 0 || b:height <= 0 }, { return; });
		local Int is bw: activeTheme:buttonBorderPx(scaleFactor: activeScale:factor);
		local Int is radPx: activeScale:px(pt: activeTheme:buttonCornerRadiusPt);
		local Int is shBlur: activeScale:px(pt: activeTheme:buttonShadowBlurPt);
		local Int is shOffX: activeScale:px(pt: activeTheme:buttonShadowOffsetXPt);
		local Int is shOffY: activeScale:px(pt: activeTheme:buttonShadowOffsetYPt);
		local Int is shCol: if({ shBlur > 0 || shOffX != 0 || shOffY != 0 }, { 1426063360 }, { 0 });
		local Float is hT: if({ hasAnim }, { anim:hoverT:current }, { if({ hovered }, { 1.0 }, { 0.0 }) });
		local Float is t: toggleT:current;
		local FillStyle is fill: activeTheme:resolveButtonFillAnimated(
			enabled: enabled, selected: checked, hoverT: hT, focused: focused
		);
		local Int is borderCol: if({ focused }, { activeTheme:textAccent }, { activeTheme:buttonBorderColorArgb() });
		ctx:drawStyledBoxFill(
			x: b:x, y: b:y, w: b:width, h: b:height,
			fill: fill, borderColor: borderCol, thickness: bw, radius: radPx,
			style: activeTheme:buttonBorderStyle,
			shadowOffsetX: shOffX, shadowOffsetY: shOffY, shadowBlur: shBlur, shadowColor: shCol
		);

		local Int is pad: Math:max(a: activeScale:px(pt: activeTheme:padPt(pct: 0.5)), b: bw + 1);
		local Int is sq: Math:max(a: b:height - pad * 2, b: 4);
		local Int is innerRad: Math:min(a: radPx, b: sq / 2);

		local Int is lx: b:x + pad;
		local Int is rx: b:x + b:width - pad - sq;
		local Int is ky: b:y + (b:height - sq) / 2;
		local Int is offW: Math:max(a: sq / 2, b: 3);
		local Int is offRad: if({ innerRad > offW / 2 }, { offW / 2 }, { innerRad });
		local Int is offStroke: if({ bw > 0 }, { bw }, { activeTheme:linePx(scaleFactor: activeScale:factor) });

		if({ t >= 0.999 }, {
			ctx:drawStyledBox(
				x: rx, y: ky, w: sq, h: sq,
				bgColor: activeTheme:textPrimary, borderColor: activeTheme:buttonBorderColorArgb(),
				thickness: bw, radius: innerRad, style: activeTheme:buttonBorderStyle
			);
		}, {
			if({ t <= 0.001 }, {
				local Int is offCol: Color:fromArgb(argb: activeTheme:textMuted):mix(
					other: Color:fromArgb(argb: activeTheme:textPrimary), t: hT
				):toArgb();
				ctx:drawStyledBox(
					x: lx, y: ky, w: offW, h: sq,
					bgColor: 0, borderColor: offCol, thickness: offStroke,
					radius: offRad, style: activeTheme:buttonBorderStyle
				);
			}, {
				local Int is kx: lx + (((rx - lx) as Float) * t + 0.5) as Int;
				local Int is kw: offW + (((sq - offW) as Float) * t + 0.5) as Int;
				local Int is kRad: offRad + (((innerRad - offRad) as Float) * t + 0.5) as Int;
				local Int is fillBg: Color:fromArgb(argb: activeTheme:textPrimary):withAlpha(a: t):toArgb();
				local Int is kStroke: offStroke + (((bw - offStroke) as Float) * t + 0.5) as Int;
				local Int is kBorder: Color:fromArgb(argb: activeTheme:textMuted):mix(
					other: Color:fromArgb(argb: activeTheme:buttonBorderColorArgb()), t: t
				):toArgb();
				ctx:drawStyledBox(
					x: kx, y: ky, w: kw, h: sq,
					bgColor: fillBg, borderColor: kBorder, thickness: kStroke,
					radius: kRad, style: activeTheme:buttonBorderStyle
				);
			});
		});
	}

	replace Function of Boolean is tick(Int is nowMs){
		local Boolean is c1: :stepAnim(nowMs: nowMs);
		local Boolean is c2: :toggleT:step(nowMs: nowMs);
		return c1 || c2;
	}

	replace Function of Boolean is onPointerMove(Int is x, Int is y){
		local Boolean is h: :containsPoint(x: x, y: y);
		if({ h != hovered }, {
			:hovered: h;
			local AnimState is st: :ensureAnim();
			st:hoverT:animateTo(target: if({ h }, { 1.0 }, { 0.0 }), durationMs: 110);
			invalidate();
			return true;
		});
		return false;
	}

	replace Function is clearHover(){
		if({ hovered }, {
			:hovered: false;
			local AnimState is st: :ensureAnim();
			st:hoverT:animateTo(target: 0.0, durationMs: 120);
			invalidate();
		});
	}

	replace Function of Boolean is onPointerClickMod(Int is x, Int is y, Int is mods: 0){
		if({ enabled && :containsPoint(x: x, y: y) }, {
			:checked: !checked;
			:toggleT:animateTo(target: if({ checked }, { 1.0 }, { 0.0 }), durationMs: 140);
			local Function is cb: onToggle;
			cb(checked);
			invalidate();
			return true;
		});
		return false;
	}

	replace Function of CursorShape is cursorAt(Int is x, Int is y){
		if({ enabled && :containsPoint(x: x, y: y) }, { return CursorShape:POINTER; });
		return CursorShape:DEFAULT;
	}
}