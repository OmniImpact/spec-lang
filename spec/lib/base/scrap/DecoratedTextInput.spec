#! Package base:scrap
#! Unified single-line text input with left/right action buttons and vertical dividers.

Class of Node is DecoratedTextInput{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'suit', InputEvent],
		['base', 'fabric', [DrawContext, StrokeStyle]],
		['base', 'suit', [EffectConfig, Material, MaterialEdge, MaterialLayer]],
		['base', 'suit', 'layout', [Node, Size, Rect, Constraints]],
		['base', 'scrap', [Icon, ParsedEvent, TextInput]]
	];

	TextInput is input: TextInput();
	String is leftLabel: '-';
	String is rightLabel: '+';
	String is leftIconSvg: '';
	String is rightIconSvg: '';
	Function is onLeftClick: local Function(){};
	Function is onRightClick: local Function(){};
	Float is inputMinWidthPt: 52.0;
	local Int is hoverZone: 0;
	local Boolean is hovered: false;

	## Initializes a new [DecoratedTextInput] instance with [text], [placeholder], [leftLabel], [rightLabel], ....
	replace Function is init(
		String is text: '',
		String is placeholder: '',
		String is leftLabel: '-',
		String is rightLabel: '+',
		String is leftIconSvg: '',
		String is rightIconSvg: '',
		Function is onLeftClick: local Function(){},
		Function is onRightClick: local Function(){},
		Function is onChange: local Function(String is next){},
		Function is onSubmit: local Function(String is val){},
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
		:input: TextInput(
			text: text,
			placeholder: placeholder,
			suffix: suffix,
			borderless: true,
			minWidthPt: inputMinWidthPt,
			tooltip: tooltip,
			onChange: onChange,
			onSubmit: onSubmit,
			onUp: onRightClick,
			onDown: onLeftClick
		);
		:addChild(child: :input);
	}

	## Sets text using [next].
	Function is setText(String is next){
		:input:setText(next: next);
	}

	## Computes/returns current text (`String`).
	Function of String is currentText(){
		return :input:text;
	}

	## Returns `true` if this node can accept keyboard focus.
	replace Function of Boolean is canFocus(){ return :input:canFocus(); }
	## Returns `true` if this node currently holds keyboard focus.
	replace Function of Boolean is isFocused(){ return :input:isFocused(); }
	## Updates keyboard focus state to [next].
	replace Function is setFocused(Boolean is next){ :input:setFocused(next: next); }

	## Executes collect focusables with [out].
	replace Function is collectFocusables(Array of Node is out){
		if({ !:visible }, { return; });
		if({ :focusPriority != 0 && :input:focusPriority == 0 }, {
			:input:focusPriority: :focusPriority;
		});
		:input:collectFocusables(out: out);
	}

	local Function of Int is btnWidthPx(){
		if({ :bounds:height > 0 }, { return :bounds:height; });
		local Float is uiSf: :activeTheme:sizes:uiScaleFactor;
		local Int is ph: :px(pt: :activeTheme:sizes:baseTextPt * uiSf);
		return DrawContext:measureHeight(pixelHeight: ph) + :px(pt: :activeTheme:sizes:controlPaddingPt * 2.0 * uiSf);
	}

	local Function of Int is zoneAtX(Int is x){
		local Int is bw: :btnWidthPx();
		if({ bw * 2 >= :bounds:width }, { bw: :bounds:width / 3; });
		if({ x < :bounds:x + bw }, { return 1; });
		if({ x >= :bounds:x + :bounds:width - bw }, { return 3; });
		return 2;
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		local Float is uiSf: :activeTheme:sizes:uiScaleFactor;
		local Int is ph: :px(pt: :activeTheme:sizes:baseTextPt * uiSf);
		local Int is h: DrawContext:measureHeight(pixelHeight: ph) + :px(pt: :activeTheme:sizes:controlPaddingPt * 2.0 * uiSf);
		local Int is bw: h;
		local Size is inSz: :input:measure(c: Constraints(minW: 0, maxW: c:maxW, minH: h, maxH: h));
		local Int is w: inSz:width + (bw * 2) + 2;
		return Size(width: c:clampW(w: w), height: c:clampH(h: h));
	}

	## Arranges this node and its children inside [bounds].
	replace Function is onArrange(Rect is bounds){
		local Float is uiSf: :activeTheme:sizes:uiScaleFactor;
		local MaterialEdge is ed: :activeTheme:button:resolvedEdge();
		local Int is btnPx: if({ ed:style != StrokeStyle:NONE && ed:thicknessPt > 0.0 }, {
			local Int is t: :px(pt: ed:thicknessPt * uiSf);
			if({ t < 1 }, { 1 }, { t })
		}, { 0 });
		local Int is bw: :btnWidthPx();
		if({ bw * 2 >= bounds:width }, { bw: bounds:width / 3; });
		local Int is ix: bounds:x + bw + 1;
		local Int is iy: bounds:y + btnPx;
		local Int is iw: bounds:width - (bw * 2) - 2;
		local Int is ih: bounds:height - (btnPx * 2);
		if({ iw < 0 }, { iw: 0; });
		if({ ih < 0 }, { ih: 0; });
		:input:arrange(bounds: Rect(x: ix, y: iy, width: iw, height: ih));
	}

	## Paints this node onto [ctx].
	replace Function is onPaint(DrawContext is ctx){
		local Float is uiSf: :activeTheme:sizes:uiScaleFactor;
		local Float is sf: :activeScale:factor * uiSf;
		local EffectConfig is fx: :blendInteractiveEffect(effects: :activeTheme:effects, active: :input:focused);
		:activeTheme:button:render(ctx: ctx, x: :bounds:x, y: :bounds:y, w: :bounds:width, h: :bounds:height, scaleFactor: sf, effect: fx);

		local MaterialEdge is ed: :activeTheme:button:resolvedEdge();
		local Int is btnPx: if({ ed:style != StrokeStyle:NONE && ed:thicknessPt > 0.0 }, {
			local Int is t: :px(pt: ed:thicknessPt * uiSf);
			if({ t < 1 }, { 1 }, { t })
		}, { 0 });
		local Int is bw: :btnWidthPx();
		if({ bw * 2 >= :bounds:width }, { bw: :bounds:width / 3; });
		local Int is rightX: :bounds:x + :bounds:width - bw;

		# Center borderless surface fill behind borderless TextInput
		local Int is cx: :bounds:x + bw + 1;
		local Int is cw: :bounds:width - (bw * 2) - 2;
		local Int is ch: :bounds:height - (btnPx * 2);
		if({ cw > 0 && ch > 0 }, {
			local Material is surfFill: Material(
				name: 'decCenterFill',
				background: :activeTheme:surface:resolvedBackground(),
				edge: MaterialEdge(style: StrokeStyle:NONE, thicknessPt: 0.0),
				layer: MaterialLayer()
			);
			if({ :activeTheme:surface:hasAnchor() }, { surfFill:setAnchor(anchor: :activeTheme:surface:anchorMaterial()); });
			surfFill:render(ctx: ctx, x: cx, y: :bounds:y + btnPx, w: cw, h: ch, scaleFactor: sf, useCache: false);
		});

		# Left and right hover highlights
		if({ :hoverZone == 1 && ch > 0 && bw > btnPx }, {
			:activeTheme:button:render(ctx: ctx, x: :bounds:x + btnPx, y: :bounds:y + btnPx, w: bw - btnPx, h: ch, scaleFactor: sf, effect: :activeTheme:effects:hover);
		});
		if({ :hoverZone == 3 && ch > 0 && bw > btnPx }, {
			:activeTheme:button:render(ctx: ctx, x: rightX, y: :bounds:y + btnPx, w: bw - btnPx, h: ch, scaleFactor: sf, effect: :activeTheme:effects:hover);
		});

		local Int is ph: :px(pt: :activeTheme:sizes:baseTextPt * uiSf);
		local Int is fg: :activeTheme:foreground:background:fill:baseColorA():toArgb();
		local Int is iconSz: :px(pt: (:activeTheme:sizes:baseTextPt * 1.2) * uiSf);
		if({ iconSz < 10 }, { iconSz: 10; });
		if({ :leftIconSvg != '' }, {
			local Int is lx: :bounds:x + ((bw - iconSz) / 2);
			local Int is ly: :bounds:y + ((:bounds:height - iconSz) / 2);
			Icon:draw(ctx: ctx, svg: :leftIconSvg, x: lx, y: ly, w: iconSz, h: iconSz, tint: :activeTheme:foreground);
		}, {
			if({ :leftLabel != '' }, {
				local Boolean is isIconL: :leftLabel:runeCount() == 1 && :leftLabel:codePointAtRune(runeIndex: 0) > 127;
				local Int is lph: if({ isIconL }, { :px(pt: (:activeTheme:sizes:baseTextPt * 1.35) * uiSf) }, { ph });
				if({ isIconL && :bounds:height > 6 && lph > :bounds:height - 4 }, { lph: :bounds:height - 4; });
				local Int is lw: DrawContext:measureWidth(text: :leftLabel, pixelHeight: lph);
				local Int is lth: DrawContext:measureHeight(pixelHeight: lph);
				ctx:drawText(x: :bounds:x + ((bw - lw) / 2), y: :bounds:y + ((:bounds:height - lth) / 2), text: :leftLabel, color: fg, pixelHeight: lph);
			});
		});
		if({ :rightIconSvg != '' }, {
			local Int is rx: rightX + ((bw - iconSz) / 2);
			local Int is ry: :bounds:y + ((:bounds:height - iconSz) / 2);
			Icon:draw(ctx: ctx, svg: :rightIconSvg, x: rx, y: ry, w: iconSz, h: iconSz, tint: :activeTheme:foreground);
		}, {
			if({ :rightLabel != '' }, {
				local Boolean is isIconR: :rightLabel:runeCount() == 1 && :rightLabel:codePointAtRune(runeIndex: 0) > 127;
				local Int is rph: if({ isIconR }, { :px(pt: (:activeTheme:sizes:baseTextPt * 1.35) * uiSf) }, { ph });
				if({ isIconR && :bounds:height > 6 && rph > :bounds:height - 4 }, { rph: :bounds:height - 4; });
				local Int is rw: DrawContext:measureWidth(text: :rightLabel, pixelHeight: rph);
				local Int is rth: DrawContext:measureHeight(pixelHeight: rph);
				ctx:drawText(x: rightX + ((bw - rw) / 2), y: :bounds:y + ((:bounds:height - rth) / 2), text: :rightLabel, color: fg, pixelHeight: rph);
			});
		});

		local Int is divCol: ed:color:toArgb();
		if({ ch > 0 }, {
			ctx:fillRect(x: :bounds:x + bw, y: :bounds:y + btnPx, w: 1, h: ch, color: divCol);
			ctx:fillRect(x: rightX - 1, y: :bounds:y + btnPx, w: 1, h: ch, color: divCol);
		});
	}

	## Handles the handle event callback with [ev].
	replace Function of Boolean is onHandleEvent(InputEvent is ev){
		local ParsedEvent is pe: ParsedEvent:from(ev: ev);
		if({ pe:kind == 1 }, {
			local Boolean is inside: :containsPoint(x: pe:x, y: pe:y);
			:hoverZone: if({ inside }, { :zoneAtX(x: pe:x) }, { 0 });
			if({ inside != :hovered }, {
				:hovered: inside;
				:anim:hoverT:animateTo(target: if({ inside }, { 1.0 }, { 0.0 }), durationMs: 100);
			});
			:input:onEvent(ev: ev);
			return false;
		});
		if({ pe:kind == 2 && pe:isLeftButton() && !pe:pressed }, {
			if({ !:containsPoint(x: pe:x, y: pe:y) }, {
				:input:onEvent(ev: ev);
				return false;
			});
			local Int is z: :zoneAtX(x: pe:x);
			if({ z == 1 }, {
				:onLeftClick();
				return true;
			});
			if({ z == 3 }, {
				:onRightClick();
				return true;
			});
		});
		return :input:onEvent(ev: ev);
	}
}
