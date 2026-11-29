#! Package base:scrap
#! Unified single-line text input with left/right action buttons (icons or text labels), styled like [NumberInput].

Class of SewNode is DecoratedTextInput{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'sew', SewNode],
		['base', 'fabric', FillStyle],
		['base', 'fabric', 'svg', SvgRenderer],
		['base', 'scrap', TextInput]
	];

	TextInput is input: TextInput();
	String is leftLabel: '-';
	String is rightLabel: '+';
	String is leftIconSvg: '';
	String is rightIconSvg: '';
	Function is onLeftClick: local Function(){};
	Function is onRightClick: local Function(){};
	Float is inputMinWidthPt: 52.0;
	Int is hoverZone: 0;

	replace Function is init(
		String is text: '',
		String is placeholder: '',
		String is leftLabel: '-',
		String is rightLabel: '+',
		String is leftIconSvg: '',
		String is rightIconSvg: '',
		Function is onLeftClick: local Function(){},
		Function is onRightClick: local Function(){},
		Function is onChange: local Function(String is _next){},
		Function is onSubmit: local Function(String is _val){},
		Float is inputMinWidthPt: 52.0,
		String is suffix: '',
		String is tooltip: ''
	){
		:tooltip: tooltip;
		:leftLabel: leftLabel;
		:rightLabel: rightLabel;
		:leftIconSvg: leftIconSvg;
		:rightIconSvg: rightIconSvg;
		:onLeftClick: onLeftClick;
		:onRightClick: onRightClick;
		:inputMinWidthPt: inputMinWidthPt;
		:hoverZone: 0;
		:input: TextInput(
			text: text,
			placeholder: placeholder,
			suffix: suffix,
			borderless: true,
			minWidthPt: inputMinWidthPt,
			onChange: onChange,
			onSubmit: onSubmit,
			onUp: onRightClick,
			onDown: onLeftClick,
			tooltip: tooltip
		);
	}

	Function is setText(String is next){
		input:setText(next: next);
	}

	Function of String is currentText(){
		return input:text;
	}

	local Function of Int is btnWidthPx(){
		local Int is bh: bounds():height;
		if({ bh > 0 }, { return bh; });
		return activeScale:px(pt: activeTheme:buttonHeightPt);
	}

	local Function of Int is zoneAtX(Int is x){
		local Rect is b: bounds();
		local Int is bw: :btnWidthPx();
		if({ bw * 2 >= b:width }, { bw: b:width / 3; });
		if({ x < b:x + bw }, { return 1; });
		if({ x >= b:x + b:width - bw }, { return 3; });
		return 2;
	}

	replace Function is applyTheme(Theme is theme){
		:activeTheme: theme;
		input:applyTheme(theme: theme);
	}

	replace Function is setScale(Scale is scale){
		:activeScale: scale;
		input:setScale(scale: scale);
	}

	replace Function is bindDirty(Function is cb){
		:dirtyListeners: Array([cb]);
		input:bindDirty(cb: cb);
	}

	replace Function of Size is measure(Constraints is c){
		local Int is h: activeScale:px(pt: activeTheme:buttonHeightPt);
		local Int is bw: h;
		local Int is divPx: activeTheme:dividerPx(scaleFactor: activeScale:factor);
		local Size is inSz: input:measure(c: Constraints(minW: 0, maxW: c:maxW, minH: h, maxH: h));
		local Int is minW: inSz:width + bw * 2 + divPx * 2;
		desiredSize: Size(width: c:clampW(w: minW), height: c:clampH(h: h));
		return desiredSize;
	}

	replace Function is arrange(Rect is bounds){
		layoutBounds: bounds;
		local Int is btnPx: activeTheme:buttonBorderPx(scaleFactor: activeScale:factor);
		local Int is divPx: activeTheme:dividerPx(scaleFactor: activeScale:factor);
		local Int is bw: :btnWidthPx();
		if({ bw * 2 >= bounds:width }, { bw: bounds:width / 3; });
		local Int is ix: bounds:x + bw + divPx;
		local Int is iy: bounds:y + btnPx;
		local Int is iw: bounds:width - bw * 2 - divPx * 2;
		local Int is ih: bounds:height - btnPx * 2;
		if({ iw < 0 }, { iw: 0; });
		if({ ih < 0 }, { ih: 0; });
		input:arrange(bounds: Rect(x: ix, y: iy, width: iw, height: ih));
	}

	local Function is paintSide(DrawContext is ctx, Int is sx, Int is sy, Int is sw, Int is sh, String is iconSvg, String is lbl, Int is fpx, Int is th){
		local Int is iconSz: activeScale:px(pt: activeTheme:iconSizePt);
		if({ iconSz < 10 }, { iconSz: 10; });
		if({ iconSvg != '' }, {
			local Int is ix: sx + (sw - iconSz) / 2;
			local Int is iy: sy + (sh - iconSz) / 2;
			SvgRenderer:shared:draw(
				ctx: ctx, svgSrc: iconSvg, x: ix, y: iy,
				widthPx: iconSz, heightPx: iconSz, tintColor: activeTheme:textPrimary, useTint: true
			);
		}, {
			if({ lbl != '' }, {
				local Int is lw: ctx:measureTextWidth(text: lbl, pixelHeight: fpx);
				ctx:drawText(
					x: sx + (sw - lw) / 2,
					y: sy + (sh - th) / 2,
					text: lbl,
					color: activeTheme:textPrimary,
					pixelHeight: fpx
				);
			});
		});
	}

	replace Function is paint(DrawContext is ctx){
		local Rect is b: bounds();
		if({ b:width <= 0 || b:height <= 0 }, { return; });
		local Int is btnPx: activeTheme:buttonBorderPx(scaleFactor: activeScale:factor);
		local Float is btnPxF: activeTheme:buttonBorderPxF(scaleFactor: activeScale:factor);
		local Int is divPx: activeTheme:dividerPx(scaleFactor: activeScale:factor);
		local Float is divPxF: activeTheme:dividerPxF(scaleFactor: activeScale:factor);
		local Int is radPx: activeScale:px(pt: activeTheme:buttonCornerRadiusPt);
		local FillStyle is fill: activeTheme:resolveButtonFill(
			enabled: true, selected: false, hovered: hoverZone != 0, focused: input:focused
		);
		local Int is borderCol: if({ input:focused }, { activeTheme:textAccent }, { activeTheme:buttonBorderColorArgb() });
		ctx:drawStyledBoxFill(
			x: b:x, y: b:y, w: b:width, h: b:height,
			fill: fill, borderColor: borderCol, thickness: btnPx, radius: radPx,
			style: activeTheme:buttonBorderStyle, thicknessF: btnPxF
		);

		local Int is bw: :btnWidthPx();
		if({ bw * 2 >= b:width }, { bw: b:width / 3; });
		local Int is fpx: activeScale:px(pt: activeTheme:baseTextPt);
		if({ fpx < 10 }, { fpx: 10; });
		local Int is th: ctx:measureTextHeight(pixelHeight: fpx);

		# Center input background + TextInput
		local Int is cx: b:x + bw + divPx;
		local Int is cw: b:width - bw * 2 - divPx * 2;
		if({ cw > 0 && b:height > btnPx * 2 }, {
			ctx:fillRect(x: cx, y: b:y + btnPx, w: cw, h: b:height - btnPx * 2, color: activeTheme:windowBg);
		});
		input:paint(ctx: ctx);

		# Left button
		if({ hoverZone == 1 && b:height > btnPx * 2 && bw > btnPx }, {
			ctx:fillRect(x: b:x + btnPx, y: b:y + btnPx, w: bw - btnPx, h: b:height - btnPx * 2, color: activeTheme:hoverBg);
		});
		:paintSide(ctx: ctx, sx: b:x, sy: b:y, sw: bw, sh: b:height, iconSvg: leftIconSvg, lbl: leftLabel, fpx: fpx, th: th);

		# Right button
		local Int is rightX: b:x + b:width - bw;
		if({ hoverZone == 3 && b:height > btnPx * 2 && bw > btnPx }, {
			ctx:fillRect(x: rightX, y: b:y + btnPx, w: bw - btnPx, h: b:height - btnPx * 2, color: activeTheme:hoverBg);
		});
		:paintSide(ctx: ctx, sx: rightX, sy: b:y, sw: bw, sh: b:height, iconSvg: rightIconSvg, lbl: rightLabel, fpx: fpx, th: th);

		# Dividers
		if({ divPxF > 0.0 && b:height > btnPx * 2 }, {
			ctx:drawDivider(x: b:x + bw, y: b:y + btnPx, w: divPx, h: b:height - btnPx * 2, color: activeTheme:dividerColorArgb(), thickness: divPx, style: activeTheme:dividerStyle, thicknessF: divPxF);
			ctx:drawDivider(x: rightX - divPx, y: b:y + btnPx, w: divPx, h: b:height - btnPx * 2, color: activeTheme:dividerColorArgb(), thickness: divPx, style: activeTheme:dividerStyle, thicknessF: divPxF);
		});
	}

	replace Function of Boolean is onPointerMove(Int is x, Int is y){
		local Int is nextZone: if({ :containsPoint(x: x, y: y) }, { :zoneAtX(x: x) }, { 0 });
		local Boolean is changed: false;
		if({ nextZone != hoverZone }, {
			:hoverZone: nextZone;
			invalidate();
			changed: true;
		});
		if({ input:onPointerMove(x: x, y: y) }, { changed: true; });
		return changed;
	}

	replace Function is clearHover(){
		if({ hoverZone != 0 }, {
			:hoverZone: 0;
			invalidate();
		});
		input:clearHover();
	}

	replace Function of Boolean is onPointerClickMod(Int is x, Int is y, Int is mods: 0){
		if({ !:containsPoint(x: x, y: y) }, {
			input:onPointerClickMod(x: x, y: y, mods: mods);
			return false;
		});
		local Int is z: :zoneAtX(x: x);
		if({ z == 1 }, {
			local Function is cb: onLeftClick;
			cb();
			return true;
		});
		if({ z == 3 }, {
			local Function is cb: onRightClick;
			cb();
			return true;
		});
		return input:onPointerClickMod(x: x, y: y, mods: mods);
	}

	replace Function of Boolean is onRightClickMod(Int is x, Int is y, Int is mods: 0){
		return input:onRightClickMod(x: x, y: y, mods: mods);
	}

	replace Function of CursorShape is cursorAt(Int is x, Int is y){
		if({ !:containsPoint(x: x, y: y) }, { return CursorShape:DEFAULT; });
		local Int is z: :zoneAtX(x: x);
		if({ z == 1 || z == 3 }, { return CursorShape:POINTER; });
		return input:cursorAt(x: x, y: y);
	}

	replace Function of Boolean is onKey(Int is key, Int is mods){
		return input:onKey(key: key, mods: mods);
	}

	replace Function of Boolean is onText(String is ch, Int is mods){
		return input:onText(ch: ch, mods: mods);
	}

	replace Function of Boolean is tick(Int is nowMs){
		return input:tick(nowMs: nowMs);
	}

	replace Function is collectFocusables(Array of SewNode is out){
		input:collectFocusables(out: out);
	}

	replace Function of String is tooltipAt(Int is x, Int is y){
		if({ !:containsPoint(x: x, y: y) }, { return ''; });
		local String is tip: input:tooltipAt(x: x, y: y);
		if({ tip != '' }, { return tip; });
		return tooltip;
	}
}