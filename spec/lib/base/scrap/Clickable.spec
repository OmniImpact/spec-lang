#! Package base:scrap
#! Borderless clickable widget participating in Sew layout and Theme propagation.

Class of SewNode is Clickable{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'suit', KeyCode],
		['base', 'sew', SewNode],
		['base', 'sew', Pt],
		['base', 'fabric', [FillStyle, AnimState]]
	];

	String is label: '';
	SewNode is child: SewNode();
	Boolean is hasChild: false;
	Boolean is expand: false;
	Boolean is compact: false;
	Function is onClick: local Function(){};
	Float is minWidthPt: 0.0;
	Float is heightPt: 0.0;
	SuitUnit is widthUnit: Pt(value: 0.0);
	SuitUnit is heightUnit: Pt(value: 0.0);
	Boolean is hasWidthUnit: false;
	Boolean is hasHeightUnit: false;
	Float is padXPt: 0.0;
	Boolean is selected: false;
	Boolean is enabled: true;
	Boolean is hovered: false;
	Boolean is focused: false;
	Boolean is roundLeft: true;
	Boolean is roundRight: true;
	Boolean is roundTop: true;
	Boolean is roundBottom: true;
	Boolean is insetLeft: true;
	Boolean is insetRight: true;
	Boolean is insetTop: true;
	Boolean is insetBottom: true;

	replace Function is init(
		String is label: '',
		SewNode is child: SewNode(),
		Boolean is hasChild: false,
		Boolean is expand: false,
		Boolean is compact: false,
		Function is onClick: local Function(){},
		Float is minWidthPt: 0.0,
		Float is heightPt: 0.0,
		SuitUnit is width: Pt(value: 0.0),
		SuitUnit is height: Pt(value: 0.0),
		Boolean is hasWidth: false,
		Boolean is hasHeight: false,
		Float is padXPt: 0.0,
		Boolean is selected: false,
		Boolean is enabled: true,
		String is tooltip: ''
	){
		:label: label;
		:child: child;
		:hasChild: hasChild;
		:expand: expand;
		:compact: compact;
		:onClick: onClick;
		:minWidthPt: minWidthPt;
		:heightPt: heightPt;
		:widthUnit: width;
		:heightUnit: height;
		:hasWidthUnit: hasWidth;
		:hasHeightUnit: hasHeight;
		:padXPt: padXPt;
		:selected: selected;
		:enabled: enabled;
		:hovered: false;
		:focused: false;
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
			local Function is cb: onClick;
			cb();
			return true;
		});
		return false;
	}

	replace Function of Boolean is isSelected(){
		return selected;
	}

	Function is setSelected(Boolean is next){
		if({ selected != next }, {
			:selected: next;
			invalidate();
		});
	}

	Function is setLabel(String is next){
		if({ label != next }, {
			:label: next;
			invalidate();
		});
	}

	Function is setEnabled(Boolean is next){
		if({ enabled != next }, {
			:enabled: next;
			invalidate();
		});
	}

	local Function of Int is fontPx(){
		local Int is px: activeScale:px(pt: activeTheme:baseTextPt);
		return if({ px < 10 }, { 10 }, { px });
	}


	replace Function is applyTheme(Theme is theme){
		:activeTheme: theme;
		if({ hasChild }, { child:applyTheme(theme: theme); });
	}

	replace Function is setScale(Scale is scale){
		:activeScale: scale;
		if({ hasChild }, { child:setScale(scale: scale); });
	}

	replace Function is bindDirty(Function is cb){
		:dirtyListeners: Array([cb]);
		if({ hasChild }, { child:bindDirty(cb: cb); });
	}

	replace Function of Size is measure(Constraints is c){
		local Float is pxPt: if({ padXPt > 0.0 }, { padXPt }, { if({ compact }, { 4.0 }, { activeTheme:paddingMediumPt }) });
		local Int is padPx: activeScale:px(pt: pxPt * 2.0);
		local Int is minW: if({ hasWidthUnit }, { :unitPx(unit: widthUnit) }, {
			if({ compact }, {
				if({ minWidthPt > 0.0 }, { activeScale:px(pt: minWidthPt) }, { 0 })
			}, {
				activeScale:px(pt: if({ minWidthPt > 0.0 }, { minWidthPt }, { activeTheme:buttonMinWidthPt }))
			})
		});
		local Int is contentW: 0;
		local Int is contentH: 0;
		local Int is fpx: :fontPx();
		if({ hasChild }, {
			local Constraints is childC: c:deflate(dw: padPx, dh: 0);
			local Size is cs: child:measure(c: childC);
			contentW: cs:width;
			contentH: cs:height;
		}, {
			contentW: DrawContext:measureWidth(text: label, pixelHeight: fpx);
			contentH: DrawContext:measureHeight(pixelHeight: fpx);
		});
		local Int is w: if({ contentW + padPx > minW }, { contentW + padPx }, { minW });
		if({ expand && c:maxW < 100000 && c:maxW > w }, { w: c:maxW; });
		local Int is h: if({ hasHeightUnit }, { :unitPx(unit: heightUnit) }, {
			if({ heightPt > 0.0 }, {
				activeScale:px(pt: heightPt)
			}, {
				if({ compact }, { contentH + 4 }, { activeScale:px(pt: activeTheme:buttonHeightPt) })
			})
		});
		if({ hasChild && contentH > h }, { h: contentH; });
		desiredSize: Size(width: c:clampW(w: w), height: c:clampH(h: h));
		return desiredSize;
	}

	replace Function is arrange(Rect is bounds){
		layoutBounds: bounds;
		if({ hasChild }, {
			local Float is pxPt: if({ padXPt > 0.0 }, { padXPt }, { if({ compact }, { 4.0 }, { activeTheme:paddingMediumPt }) });
			local Int is padOne: activeScale:px(pt: pxPt);
			local Int is cw: if({ bounds:width > padOne * 2 }, { bounds:width - padOne * 2 }, { bounds:width });
			local Int is cx: if({ bounds:width > padOne * 2 }, { bounds:x + padOne }, { bounds:x });
			child:measure(c: Constraints(minW: cw, maxW: cw, minH: 0, maxH: bounds:height));
			child:arrange(bounds: Rect(x: cx, y: bounds:y, width: cw, height: bounds:height));
		});
	}

	replace Function is clearHover(){
		if({ hasChild }, { child:clearHover(); });
		if({ hovered }, {
			:hovered: false;
			local AnimState is st: :ensureAnim();
			st:hoverT:animateTo(target: 0.0, durationMs: 120);
			invalidate();
		});
	}

	replace Function of Boolean is onPointerMove(Int is x, Int is y){
		local Boolean is childChanged: if({ hasChild }, { child:onPointerMove(x: x, y: y) }, { false });
		local Boolean is inside: enabled && :containsPoint(x: x, y: y);
		if({ inside != hovered }, {
			hovered: inside;
			local AnimState is st: :ensureAnim();
			st:hoverT:animateTo(target: if({ inside }, { 1.0 }, { 0.0 }), durationMs: 110);
			invalidate();
			return true;
		});
		return childChanged;
	}

	replace Function of Boolean is onPointerClickMod(Int is x, Int is y, Int is mods: 0){
		if({ enabled && :containsPoint(x: x, y: y) }, {
			if({ hasChild && child:onPointerClickMod(x: x, y: y, mods: mods) }, {
				return true;
			});
			local AnimState is st: :ensureAnim();
			st:pressT:animate(startVal: 1.0, endVal: 0.0, durationMs: 180);
			local Function is cb: onClick;
			cb();
			return true;
		});
		return false;
	}

	replace Function of Boolean is tick(Int is nowMs){
		local Boolean is selfTick: :stepAnim(nowMs: nowMs);
		local Boolean is childTick: if({ hasChild }, { child:tick(nowMs: nowMs) }, { false });
		return selfTick || childTick;
	}

	replace Function of CursorShape is cursorAt(Int is x, Int is y){
		if({ enabled && :containsPoint(x: x, y: y) }, {
			if({ hasChild }, {
				local CursorShape is cs: child:cursorAt(x: x, y: y);
				if({ cs != CursorShape:DEFAULT }, { return cs; });
			});
			return CursorShape:POINTER;
		});
		return CursorShape:DEFAULT;
	}

	replace Function of String is tooltipAt(Int is x, Int is y){
		if({ hasChild }, {
			local String is ctip: child:tooltipAt(x: x, y: y);
			if({ ctip != '' }, { return ctip; });
		});
		if({ tooltip != '' && :containsPoint(x: x, y: y) }, { return tooltip; });
		return '';
	}

	replace Function is paint(DrawContext is ctx){
		local Rect is b: bounds();
		if({ b:width <= 0 || b:height <= 0 }, { return; });
		local Boolean is pushedVis: :pushAnimVisual(ctx: ctx);
		local Float is hT: if({ hasAnim }, { anim:hoverT:current }, { if({ hovered }, { 1.0 }, { 0.0 }) });
		local Float is pT: if({ hasAnim }, { anim:pressT:current }, { 0.0 });
		local FillStyle is fill: activeTheme:resolveButtonFillAnimated(enabled: enabled, selected: selected, hoverT: hT, pressT: pT, focused: focused);
		local Int is btnPx: activeTheme:buttonBorderPx(scaleFactor: activeScale:factor);
		local Int is iL: if({ insetLeft }, { btnPx }, { 0 });
		local Int is iR: if({ insetRight }, { btnPx }, { 0 });
		local Int is iT: if({ insetTop }, { btnPx }, { 0 });
		local Int is iB: if({ insetBottom }, { btnPx }, { 0 });
		local Int is fx: b:x + iL;
		local Int is fy: b:y + iT;
		local Int is fw: b:width - iL - iR;
		local Int is fh: b:height - iT - iB;
		local Int is radPx: activeScale:px(pt: activeTheme:buttonCornerRadiusPt);
		local Int is fillRad: if({ radPx > btnPx }, { radPx - btnPx }, { 0 });
		if({ fw > 0 && fh > 0 }, {
			if({ !roundLeft && !roundRight && !roundTop && !roundBottom }, {
				ctx:fillRoundRectStyled(x: fx, y: fy, w: fw, h: fh, radius: 0, fill: fill);
			}, {
			if({ roundLeft && roundRight && roundTop && roundBottom }, {
				ctx:fillRoundRectStyled(x: fx, y: fy, w: fw, h: fh, radius: fillRad, fill: fill);
			}, {
				local Int is padL: if({ roundLeft }, { 0 }, { fillRad });
				local Int is padR: if({ roundRight }, { 0 }, { fillRad });
				local Int is padT: if({ roundTop }, { 0 }, { fillRad });
				local Int is padB: if({ roundBottom }, { 0 }, { fillRad });
				ctx:setClip(x: fx, y: fy, w: fw, h: fh);
				ctx:fillRoundRectStyled(x: fx - padL, y: fy - padT, w: fw + padL + padR, h: fh + padT + padB, radius: fillRad, fill: fill);
				ctx:clearClip();
			}); });
		});
		if({ hasChild }, {
			child:paint(ctx: ctx);
			if({ pushedVis }, { ctx:popVisual(); });
			return;
		});
		local Int is fpx: :fontPx();
		local Int is tw: ctx:measureTextWidth(text: label, pixelHeight: fpx);
		local Int is th: ctx:measureTextHeight(pixelHeight: fpx);
		local Int is tx: b:x + (b:width - tw) / 2;
		local Int is ty: b:y + (b:height - th) / 2;
		local Int is fg: if({ !enabled }, { activeTheme:textMuted }, { activeTheme:textPrimary });
		ctx:drawText(x: tx, y: ty, text: label, color: fg, pixelHeight: fpx);
		if({ pushedVis }, { ctx:popVisual(); });
	}
}
