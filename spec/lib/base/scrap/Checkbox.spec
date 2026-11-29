#! Package base:scrap
#! Theme- and scale-aware checkbox control with optional label, keyboard focus, and state effects.

Class of SewNode is Checkbox{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'sys', Conditional],
		['base', 'suit', KeyCode],
		['base', 'sew', SewNode],
		['base', 'fabric', [Color, FillMode, FillStyle, AnimTrack, AnimState]]
	];

	Boolean is checked: false;
	String is label: '';
	Boolean is enabled: true;
	Boolean is hovered: false;
	Boolean is focused: false;
	AnimTrack is checkT: AnimTrack();
	Function is onToggle: local Function(Boolean is _next){};

	replace Function is init(
		Boolean is checked: false,
		String is label: '',
		Boolean is enabled: true,
		Function is onToggle: local Function(Boolean is _next){},
		String is tooltip: ''
	){
		:checked: checked;
		:label: label;
		:enabled: enabled;
		:hovered: false;
		:focused: false;
		:checkT: AnimTrack(initial: if({ checked }, { 1.0 }, { 0.0 }));
		:onToggle: onToggle;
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

	Function is setChecked(Boolean is next){
		if({ checked != next }, {
			:checked: next;
			:checkT:animateTo(target: if({ next }, { 1.0 }, { 0.0 }), durationMs: 130);
			invalidate();
		});
	}

	local Function is toggleValue(){
		if({ !enabled }, { return; });
		:checked: !checked;
		:checkT:animateTo(target: if({ checked }, { 1.0 }, { 0.0 }), durationMs: 130);
		local Function is cb: onToggle;
		cb(checked);
		invalidate();
	}

	replace Function of Boolean is onKey(Int is key, Int is mods){
		if({ enabled && focused && (KeyCode:isEnter(key: key) || key == KeyCode:SPACE) }, {
			:toggleValue();
			return true;
		});
		return false;
	}


	local Function of Int is boxSizePx(){
		local Int is px: activeScale:px(pt: activeTheme:baseTextPt);
		return if({ px < 12 }, { 12 }, { px });
	}


	replace Function of Size is measure(Constraints is c){
		local Int is boxPx: :boxSizePx();
		local Int is fpx: activeScale:px(pt: activeTheme:baseTextPt);
		local Int is padX: activeScale:px(pt: activeTheme:paddingPt);
		local Int is textW: if({ label != '' }, { padX + DrawContext:measureWidth(text: label, pixelHeight: fpx) }, { 0 });
		local Int is textH: if({ label != '' }, { DrawContext:measureHeight(pixelHeight: fpx) }, { 0 });
		local Int is h: if({ textH > boxPx }, { textH }, { boxPx }) + activeScale:px(pt: activeTheme:paddingSmallPt) * 2;
		local Int is w: boxPx + textW + activeScale:px(pt: activeTheme:paddingSmallPt);
		desiredSize: Size(width: c:clampW(w: w), height: c:clampH(h: h));
		return desiredSize;
	}

	## Paints the themed checkbox indicator square at ([x], [y]) with size [sizePx].
	held Function is paintIndicator(
		DrawContext is ctx,
		Theme is theme,
		Scale is scale,
		Int is x,
		Int is y,
		Int is sizePx,
		Boolean is checked,
		Boolean is enabled: true,
		Boolean is hovered: false,
		Boolean is focused: false,
		Float is hoverT: -1.0,
		Float is checkT: -1.0
	){
		local Int is btnPx: theme:buttonBorderPx(scaleFactor: scale:factor);
		local Int is radPx: scale:px(pt: theme:buttonCornerRadiusPt);
		local Float is effHover: Conditional:if(check: { hoverT >= 0.0 }, then: { hoverT }, else: { Conditional:if(check: { hovered }, then: { 1.0 }, else: { 0.0 }) });
		local Float is effCheck: Conditional:if(check: { checkT >= 0.0 }, then: { checkT }, else: { Conditional:if(check: { checked }, then: { 1.0 }, else: { 0.0 }) });
		local FillStyle is fill: theme:resolveButtonFillAnimated(enabled: enabled, selected: checked, hoverT: effHover, focused: focused);
		ctx:drawStyledBoxFill(
			x: x, y: y, w: sizePx, h: sizePx,
			fill: fill, borderColor: theme:buttonBorderColorArgb(),
			thickness: btnPx, radius: radPx, style: theme:buttonBorderStyle
		);
		Conditional:if(check: { effCheck > 0.01 }, then: {
			local Int is ckCol: Conditional:if(check: { enabled }, then: { theme:textPrimary }, else: { theme:textMuted });
			Conditional:if(check: { effCheck < 0.999 }, then: {
				ckCol: Color:fromArgb(argb: ckCol):withAlpha(a: effCheck):toArgb();
			});
			local Int is inset: (sizePx * 22) / 100;
			local Int is minInset: btnPx + 1;
			Conditional:if(check: { inset < minInset }, then: { inset: minInset; });
			local Int is maxInset: (sizePx - 4) / 2;
			Conditional:if(check: { maxInset < 1 }, then: { maxInset: 1; });
			Conditional:if(check: { inset > maxInset }, then: { inset: maxInset; });
			local Int is fullInner: sizePx - inset * 2;
			local Int is innerPx: Conditional:if(check: { effCheck >= 0.999 }, then: { fullInner }, else: { ((fullInner as Float) * effCheck + 0.5) as Int });
			Conditional:if(check: { innerPx > 0 }, then: {
				local Int is ix: x + (sizePx - innerPx) / 2;
				local Int is iy: y + (sizePx - innerPx) / 2;
				local Int is maxOuterRad: sizePx / 2;
				local Int is clampedRad: Conditional:if(check: { radPx > maxOuterRad }, then: { maxOuterRad }, else: { radPx });
				local Int is innerRad: 0;
				Conditional:if(check: { clampedRad > 0 }, then: {
					innerRad: (clampedRad * innerPx + sizePx / 2) / sizePx;
					Conditional:if(check: { innerRad < 1 }, then: { innerRad: 1; });
					local Int is maxInnerRad: innerPx / 2;
					Conditional:if(check: { innerRad > maxInnerRad }, then: { innerRad: maxInnerRad; });
				});
				ctx:fillRoundRectStyled(
					x: ix, y: iy, w: innerPx, h: innerPx,
					radius: innerRad,
					fill: FillStyle(mode: FillMode:SOLID, colorA: Color:fromArgb(argb: ckCol))
				);
			});
		});
	}

	replace Function is paint(DrawContext is ctx){
		local Rect is b: bounds();
		if({ b:width <= 0 || b:height <= 0 }, { return; });

		local Int is boxPx: :boxSizePx();
		local Int is bx: b:x;
		local Int is by: b:y + (b:height - boxPx) / 2;
		local Float is hT: if({ hasAnim }, { anim:hoverT:current }, { if({ hovered }, { 1.0 }, { 0.0 }) });
		Checkbox:paintIndicator(
			ctx: ctx, theme: activeTheme, scale: activeScale,
			x: bx, y: by, sizePx: boxPx,
			checked: checked, enabled: enabled, hovered: hovered, focused: focused,
			hoverT: hT, checkT: checkT:current
		);

		if({ label != '' }, {
			local Int is fpx: activeScale:px(pt: activeTheme:baseTextPt);
			local Int is th: ctx:measureTextHeight(pixelHeight: fpx);
			local Int is padX: activeScale:px(pt: activeTheme:paddingPt);
			local Int is tcol: if({ enabled }, { activeTheme:textPrimary }, { activeTheme:textMuted });
			ctx:drawText(x: bx + boxPx + padX, y: b:y + (b:height - th) / 2, text: label, color: tcol, pixelHeight: fpx);
		});
	}

	replace Function of Boolean is tick(Int is nowMs){
		local Boolean is c1: :stepAnim(nowMs: nowMs);
		local Boolean is c2: :checkT:step(nowMs: nowMs);
		return c1 || c2;
	}

	replace Function of Boolean is onPointerMove(Int is x, Int is y){
		local Boolean is h: enabled && :containsPoint(x: x, y: y);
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
			:toggleValue();
			return true;
		});
		return false;
	}

	replace Function of CursorShape is cursorAt(Int is x, Int is y){
		if({ enabled && :containsPoint(x: x, y: y) }, { return CursorShape:POINTER; });
		return CursorShape:DEFAULT;
	}
}
