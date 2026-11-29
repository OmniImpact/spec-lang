#! Package base:scrap
#! Theme- and scale-aware circular radio button control with optional label, keyboard focus, and state effects.

Class of SewNode is RadioButton{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'sys', Conditional],
		['base', 'suit', KeyCode],
		['base', 'sew', SewNode],
		['base', 'fabric', [Color, FillMode, FillStyle, AnimTrack, AnimState]]
	];

	Boolean is selected: false;
	String is label: '';
	Boolean is enabled: true;
	Boolean is hovered: false;
	Boolean is focused: false;
	AnimTrack is selectT: AnimTrack();
	Function is onSelect: local Function(){};

	replace Function is init(
		Boolean is selected: false,
		String is label: '',
		Boolean is enabled: true,
		Function is onSelect: local Function(){},
		String is tooltip: ''
	){
		:selected: selected;
		:label: label;
		:enabled: enabled;
		:hovered: false;
		:focused: false;
		:selectT: AnimTrack(initial: if({ selected }, { 1.0 }, { 0.0 }));
		:onSelect: onSelect;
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

	Function is setSelected(Boolean is next){
		if({ selected != next }, {
			:selected: next;
			:selectT:animateTo(target: if({ next }, { 1.0 }, { 0.0 }), durationMs: 140);
			invalidate();
		});
	}

	local Function is selectSelf(){
		if({ !enabled }, { return; });
		:selected: true;
		:selectT:animateTo(target: 1.0, durationMs: 140);
		local Function is cb: onSelect;
		cb();
		invalidate();
	}

	replace Function of Boolean is onKey(Int is key, Int is mods){
		if({ enabled && focused && (KeyCode:isEnter(key: key) || key == KeyCode:SPACE) }, {
			:selectSelf();
			return true;
		});
		return false;
	}


	local Function of Int is circleSizePx(){
		local Int is px: activeScale:px(pt: activeTheme:baseTextPt);
		return if({ px < 12 }, { 12 }, { px });
	}


	replace Function of Size is measure(Constraints is c){
		local Int is circPx: :circleSizePx();
		local Int is fpx: activeScale:px(pt: activeTheme:baseTextPt);
		local Int is padX: activeScale:px(pt: activeTheme:paddingPt);
		local Int is textW: if({ label != '' }, { padX + DrawContext:measureWidth(text: label, pixelHeight: fpx) }, { 0 });
		local Int is textH: if({ label != '' }, { DrawContext:measureHeight(pixelHeight: fpx) }, { 0 });
		local Int is h: if({ textH > circPx }, { textH }, { circPx }) + activeScale:px(pt: activeTheme:paddingSmallPt) * 2;
		local Int is w: circPx + textW + activeScale:px(pt: activeTheme:paddingSmallPt);
		desiredSize: Size(width: c:clampW(w: w), height: c:clampH(h: h));
		return desiredSize;
	}

	## Paints the themed circular radio indicator at ([x], [y]) with diameter [sizePx].
	held Function is paintIndicator(
		DrawContext is ctx,
		Theme is theme,
		Scale is scale,
		Int is x,
		Int is y,
		Int is sizePx,
		Boolean is selected,
		Boolean is enabled: true,
		Boolean is hovered: false,
		Boolean is focused: false,
		Float is hoverT: -1.0,
		Float is selectT: -1.0
	){
		local Int is btnPx: theme:buttonBorderPx(scaleFactor: scale:factor);
		local Float is effHover: Conditional:if(check: { hoverT >= 0.0 }, then: { hoverT }, else: { Conditional:if(check: { hovered }, then: { 1.0 }, else: { 0.0 }) });
		local Float is effSel: Conditional:if(check: { selectT >= 0.0 }, then: { selectT }, else: { Conditional:if(check: { selected }, then: { 1.0 }, else: { 0.0 }) });
		local FillStyle is fill: theme:resolveButtonFillAnimated(enabled: enabled, selected: selected, hoverT: effHover, focused: focused);
		ctx:drawStyledBoxFill(
			x: x, y: y, w: sizePx, h: sizePx,
			fill: fill, borderColor: theme:buttonBorderColorArgb(),
			thickness: btnPx, radius: sizePx / 2, style: theme:buttonBorderStyle
		);
		Conditional:if(check: { effSel > 0.01 }, then: {
			local Int is inset: (sizePx * 22) / 100;
			local Int is minInset: btnPx + 1;
			Conditional:if(check: { inset < minInset }, then: { inset: minInset; });
			local Int is maxInset: (sizePx - 4) / 2;
			Conditional:if(check: { maxInset < 1 }, then: { maxInset: 1; });
			Conditional:if(check: { inset > maxInset }, then: { inset: maxInset; });
			local Int is fullDot: sizePx - inset * 2;
			local Int is dotPx: Conditional:if(check: { effSel >= 0.999 }, then: { fullDot }, else: { ((fullDot as Float) * effSel + 0.5) as Int });
			Conditional:if(check: { dotPx > 0 }, then: {
				local Int is dx: x + (sizePx - dotPx) / 2;
				local Int is dy: y + (sizePx - dotPx) / 2;
				local Int is dotCol: Conditional:if(check: { enabled }, then: { theme:textPrimary }, else: { theme:textMuted });
				Conditional:if(check: { effSel < 0.999 }, then: {
					dotCol: Color:fromArgb(argb: dotCol):withAlpha(a: effSel):toArgb();
				});
				ctx:fillRoundRectStyled(
					x: dx, y: dy, w: dotPx, h: dotPx,
					radius: dotPx / 2,
					fill: FillStyle(mode: FillMode:SOLID, colorA: Color:fromArgb(argb: dotCol))
				);
			});
		});
	}

	replace Function is paint(DrawContext is ctx){
		local Rect is b: bounds();
		if({ b:width <= 0 || b:height <= 0 }, { return; });

		local Int is circPx: :circleSizePx();
		local Int is cx: b:x;
		local Int is cy: b:y + (b:height - circPx) / 2;
		local Float is hT: if({ hasAnim }, { anim:hoverT:current }, { if({ hovered }, { 1.0 }, { 0.0 }) });
		RadioButton:paintIndicator(
			ctx: ctx, theme: activeTheme, scale: activeScale,
			x: cx, y: cy, sizePx: circPx,
			selected: selected, enabled: enabled, hovered: hovered, focused: focused,
			hoverT: hT, selectT: selectT:current
		);

		if({ label != '' }, {
			local Int is fpx: activeScale:px(pt: activeTheme:baseTextPt);
			local Int is th: ctx:measureTextHeight(pixelHeight: fpx);
			local Int is padX: activeScale:px(pt: activeTheme:paddingPt);
			local Int is tcol: if({ enabled }, { activeTheme:textPrimary }, { activeTheme:textMuted });
			ctx:drawText(x: cx + circPx + padX, y: b:y + (b:height - th) / 2, text: label, color: tcol, pixelHeight: fpx);
		});
	}

	replace Function of Boolean is tick(Int is nowMs){
		local Boolean is c1: :stepAnim(nowMs: nowMs);
		local Boolean is c2: :selectT:step(nowMs: nowMs);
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
			:selectSelf();
			return true;
		});
		return false;
	}

	replace Function of CursorShape is cursorAt(Int is x, Int is y){
		if({ enabled && :containsPoint(x: x, y: y) }, { return CursorShape:POINTER; });
		return CursorShape:DEFAULT;
	}
}
