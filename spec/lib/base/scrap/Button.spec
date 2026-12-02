#! Package base:scrap
#! Interactive button rendering [Theme:button] with `hover`, `press`, and `active` [EffectConfig] states.

Class of Node is Button{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'suit', InputEvent],
		['base', 'fabric', [Color, DrawContext, StrokeStyle]],
		['base', 'suit', [EffectConfig, Material, MaterialEdge]],
		['base', 'suit', 'layout', [Node, Size, Constraints]],
		['base', 'scrap', [Gripper, ParsedEvent]]
	];

	String is label: '';
	Boolean is enabled: true;
	Boolean is selected: false;
	Boolean is hovered: false;
	Boolean is pressed: false;
	Boolean is focused: false;
	Boolean is compact: false;
	Boolean is showGrip: false;
	Float is padXPt: -1.0;
	Float is padYPt: -1.0;
	Boolean is drawTop: true;
	Boolean is drawRight: true;
	Boolean is drawBottom: true;
	Boolean is drawLeft: true;
	Boolean is dividerTop: false;
	Boolean is dividerRight: false;
	Boolean is dividerBottom: false;
	Boolean is dividerLeft: false;
	Boolean is flatCorners: false;
	Boolean is roundTL: true;
	Boolean is roundTR: true;
	Boolean is roundBR: true;
	Boolean is roundBL: true;
	Function is onClick: local Function(){};

	replace Function is init(
		String is label: '',
		Boolean is enabled: true,
		Boolean is selected: false,
		Boolean is compact: false,
		Float is padXPt: -1.0,
		Float is padYPt: -1.0,
		Function is onClick: local Function(){}
	){
		:label: label;
		:enabled: enabled;
		:selected: selected;
		:compact: compact;
		:padXPt: padXPt;
		:padYPt: padYPt;
		:onClick: onClick;
	}

	local Function of Boolean is isUnicodeIcon(){
		return :label:runeCount() == 1 && :label:codePointAtRune(runeIndex: 0) > 127;
	}

	local Function of Int is textPx(){
		local Float is uiSf: :activeTheme:sizes:uiScaleFactor;
		local Float is mult: if({ :isUnicodeIcon() }, { 1.35 }, { 1.0 });
		return :px(pt: :activeTheme:sizes:baseTextPt * mult * uiSf);
	}

	replace Function of Boolean is canFocus(){ return :enabled; }
	replace Function of Boolean is isFocused(){ return :focused; }
	replace Function is setFocused(Boolean is next){ :focused: next; }

	local Function of Int is gripReservePx(){
		if({ !:showGrip }, { return 0; });
		local Float is sf: :activeScale:factor * :activeTheme:sizes:uiScaleFactor;
		return Gripper:shared:gridWidthPx(cols: 2, baseTextPt: :activeTheme:sizes:baseTextPt, scaleFactor: sf) + :px(pt: :activeTheme:sizes:controlPaddingPt * :activeTheme:sizes:uiScaleFactor);
	}

	replace Function of Size is onMeasure(Constraints is c){
		local Float is uiSf: :activeTheme:sizes:uiScaleFactor;
		local Int is ph: :textPx();
		local Int is tw: if({ :label != '' }, { DrawContext:measureWidth(text: :label, pixelHeight: ph) }, { 0 });
		local Int is th: DrawContext:measureHeight(pixelHeight: ph);
		local Float is pxPt: if({ :padXPt >= 0.0 }, { :padXPt }, {
			if({ :compact }, { :activeTheme:sizes:compactControlPaddingPt * 2.0 }, { :activeTheme:sizes:controlPaddingPt * 2.0 })
		});
		local Float is pyPt: if({ :padYPt >= 0.0 }, { :padYPt }, {
			if({ :compact }, { :activeTheme:sizes:compactControlPaddingPt * 0.75 }, { :activeTheme:sizes:controlPaddingPt })
		});
		local Int is w: tw + (:px(pt: pxPt * uiSf) * 2) + :gripReservePx();
		local Int is h: th + (:px(pt: pyPt * uiSf) * 2);
		return Size(width: c:clampW(w: w), height: c:clampH(h: h));
	}

	replace Function is onPaint(DrawContext is ctx){
		local EffectConfig is fx: :blendInteractiveEffect(effects: :activeTheme:effects, active: :selected);
		if({ :enabled && :focused && !:hovered && !:pressed }, {
			fx: EffectConfig(
				brightness: fx:brightness + :activeTheme:effects:focus:brightness,
				saturationShift: fx:saturationShift + :activeTheme:effects:focus:saturationShift,
				tintShiftDeg: fx:tintShiftDeg + :activeTheme:effects:focus:tintShiftDeg,
				glowBoostPt: fx:glowBoostPt + :activeTheme:effects:focus:glowBoostPt
			);
		});
		local Float is sf: :activeScale:factor * :activeTheme:sizes:uiScaleFactor;
		if({ :drawTop && :drawRight && :drawBottom && :drawLeft && !:flatCorners }, {
			:activeTheme:button:render(
				ctx: ctx,
				x: :bounds:x,
				y: :bounds:y,
				w: :bounds:width,
				h: :bounds:height,
				scaleFactor: sf,
				effect: fx
			);
		}, {
			local Material is btn: :activeTheme:button;
			local MaterialEdge is ed: btn:resolvedEdge();
			local Boolean is hasOuterRound: (:roundTL || :roundTR || :roundBR || :roundBL) && ed:cornerRadiusPt > 0.0;
			local Int is thPx: :px(pt: ed:thicknessPt * :activeTheme:sizes:uiScaleFactor);
			if({ thPx < 1 }, { thPx: 1; });
			local Color is edgeC: fx:applyToColor(c: ed:color);
			local Int is ec: edgeC:toArgb();

			local Float is divRatio: :activeTheme:sizes:dividerRatio;
			if({ divRatio < 0.0 }, { divRatio: 0.0; });
			local Float is rawDivPx: ed:thicknessPt * divRatio * :activeTheme:sizes:uiScaleFactor * :activeScale:factor;
			local Int is divPx: if({ divRatio <= 0.0 }, { 0 }, {
				local Int is d: :px(pt: ed:thicknessPt * divRatio * :activeTheme:sizes:uiScaleFactor);
				if({ d < 1 }, { 1 }, { d })
			});
			local Int is divEc: ec;
			if({ divPx == 1 && rawDivPx > 0.0 && rawDivPx < 1.0 }, {
				local Int is da: ((edgeC:alpha() as Float) * rawDivPx) as Int;
				if({ da < 0 }, { da: 0; });
				if({ da > 255 }, { da: 255; });
				divEc: Color(r: edgeC:red(), g: edgeC:green(), b: edgeC:blue(), a: da):toArgb();
			});

			if({ hasOuterRound }, {
				local Int is radPx: :px(pt: ed:cornerRadiusPt * sf);
				if({ radPx < 2 }, { radPx: 2; });
				local Int is padL: if({ !:roundTL && !:roundBL }, { radPx }, { 0 });
				local Int is padR: if({ !:roundTR && !:roundBR }, { radPx }, { 0 });
				local Int is padT: if({ !:roundTL && !:roundTR }, { radPx }, { 0 });
				local Int is padB: if({ !:roundBL && !:roundBR }, { radPx }, { 0 });
				ctx:setClip(x: :bounds:x, y: :bounds:y, w: :bounds:width, h: :bounds:height);
				btn:render(
					ctx: ctx,
					x: :bounds:x - padL,
					y: :bounds:y - padT,
					w: :bounds:width + padL + padR,
					h: :bounds:height + padT + padB,
					scaleFactor: sf,
					effect: fx,
					useCache: false
				);
				ctx:clearClip();
				if({ ed:style != StrokeStyle:NONE && ed:thicknessPt > 0.0 }, {
					if({ :drawTop && :dividerTop && divPx > 0 }, {
						ctx:fillRect(x: :bounds:x, y: :bounds:y, w: :bounds:width, h: divPx, color: divEc);
					});
					if({ :drawBottom && :dividerBottom && divPx > 0 }, {
						ctx:fillRect(x: :bounds:x, y: :bounds:y + :bounds:height - divPx, w: :bounds:width, h: divPx, color: divEc);
					});
					if({ :drawLeft && :dividerLeft && divPx > 0 }, {
						ctx:fillRect(x: :bounds:x, y: :bounds:y, w: divPx, h: :bounds:height, color: divEc);
					});
					if({ :drawRight && :dividerRight && divPx > 0 }, {
						ctx:fillRect(x: :bounds:x + :bounds:width - divPx, y: :bounds:y, w: divPx, h: :bounds:height, color: divEc);
					});
				});
			}, {
				local Material is fillOnly: Material(
					name: 'segBtnFill',
					background: btn:resolvedBackground(),
					edge: MaterialEdge(style: StrokeStyle:NONE, thicknessPt: 0.0, cornerRadiusPt: 0.0),
					layer: btn:resolvedLayer()
				);
				if({ btn:hasAnchor() }, { fillOnly:setAnchor(anchor: btn:anchorMaterial()); });
				fillOnly:render(ctx: ctx, x: :bounds:x, y: :bounds:y, w: :bounds:width, h: :bounds:height, scaleFactor: sf, effect: fx, useCache: false);
				if({ ed:style != StrokeStyle:NONE && ed:thicknessPt > 0.0 }, {
					if({ :drawTop }, {
						local Int is hTop: if({ :dividerTop }, { divPx }, { thPx });
						if({ hTop > 0 }, { ctx:fillRect(x: :bounds:x, y: :bounds:y, w: :bounds:width, h: hTop, color: if({ :dividerTop }, { divEc }, { ec })); });
					});
					if({ :drawBottom }, {
						local Int is hBot: if({ :dividerBottom }, { divPx }, { thPx });
						if({ hBot > 0 }, { ctx:fillRect(x: :bounds:x, y: :bounds:y + :bounds:height - hBot, w: :bounds:width, h: hBot, color: if({ :dividerBottom }, { divEc }, { ec })); });
					});
					if({ :drawLeft }, {
						local Int is wLeft: if({ :dividerLeft }, { divPx }, { thPx });
						if({ wLeft > 0 }, { ctx:fillRect(x: :bounds:x, y: :bounds:y, w: wLeft, h: :bounds:height, color: if({ :dividerLeft }, { divEc }, { ec })); });
					});
					if({ :drawRight }, {
						local Int is wRight: if({ :dividerRight }, { divPx }, { thPx });
						if({ wRight > 0 }, { ctx:fillRect(x: :bounds:x + :bounds:width - wRight, y: :bounds:y, w: wRight, h: :bounds:height, color: if({ :dividerRight }, { divEc }, { ec })); });
					});
				});
			});
		});
		local Int is gripOff: :gripReservePx();
		if({ :showGrip }, {
			local Int is gPad: :px(pt: :activeTheme:sizes:controlPaddingPt * :activeTheme:sizes:uiScaleFactor);
			local Int is gx: :bounds:x + gPad;
			local Int is gy: :bounds:y + ((:bounds:height - Gripper:shared:gridHeightPx(rows: 3, baseTextPt: :activeTheme:sizes:baseTextPt, scaleFactor: sf)) / 2);
			local Int is gCol: if({ :enabled }, {
				:activeTheme:foreground:edge:color:toArgb()
			}, {
				:activeTheme:foreground:edge:color:withAlpha(a: 0.5):toArgb()
			});
			Gripper:shared:draw(ctx: ctx, x: gx, y: gy, color: gCol, baseTextPt: :activeTheme:sizes:baseTextPt, scaleFactor: sf);
		});
		if({ :label != '' }, {
			local Int is ph: :textPx();
			if({ :isUnicodeIcon() && :bounds:height > 6 && ph > :bounds:height - 4 }, { ph: :bounds:height - 4; });
			local Int is tw: DrawContext:measureWidth(text: :label, pixelHeight: ph);
			local Int is th: DrawContext:measureHeight(pixelHeight: ph);
			local Int is textAreaX: :bounds:x + gripOff;
			local Int is textAreaW: :bounds:width - gripOff;
			local Int is tx: textAreaX + ((textAreaW - tw) / 2);
			local Int is ty: :bounds:y + ((:bounds:height - th) / 2);
			local Int is col: if({ :enabled }, {
				:activeTheme:foreground:background:fill:baseColorA():toArgb()
			}, {
				:activeTheme:foreground:edge:color:toArgb()
			});
			ctx:drawText(x: tx, y: ty, text: :label, color: col, pixelHeight: ph);
		});
	}

	replace Function of Boolean is onHandleEvent(InputEvent is ev){
		if({ !:enabled }, { return false; });
		local ParsedEvent is pe: ParsedEvent:from(ev: ev);
		if({ pe:kind == 1 }, {
			local Boolean is inside: :containsPoint(x: pe:x, y: pe:y);
			if({ inside != :hovered }, {
				:hovered: inside;
				:anim:hoverT:animateTo(target: if({ inside }, { 1.0 }, { 0.0 }), durationMs: 110);
			});
			if({ !inside && :pressed }, {
				:pressed: false;
				:anim:pressT:animateTo(target: 0.0, durationMs: 70);
			});
			return false;
		});
		if({ pe:kind == 2 && pe:isLeftButton() }, {
			local Boolean is inside: :containsPoint(x: pe:x, y: pe:y);
			if({ pe:pressed && inside }, {
				:pressed: true;
				:anim:pressT:animateTo(target: 1.0, durationMs: 70);
				return true;
			});
			if({ !pe:pressed && :pressed }, {
				:pressed: false;
				:anim:pressT:animateTo(target: 0.0, durationMs: 70);
				if({ inside }, { :onClick(); });
				return true;
			});
		});
		return false;
	}
}
