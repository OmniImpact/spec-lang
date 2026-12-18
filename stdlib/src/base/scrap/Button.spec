#! Package base:scrap
#! Interactive button rendering [Theme:button] with `hover`, `press`, and `active` [EffectConfig] states.

Class of Node is Button{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'suit', [AccessibleRole, InputEvent]],
		['base', 'fabric', [Color, DrawContext, StrokeStyle]],
		['base', 'fabric', 'svg', SvgRenderer],
		['base', 'suit', [EffectConfig, Material, MaterialEdge]],
		['base', 'suit', 'layout', [Node, Size, Constraints, Rect]],
		['base', 'scrap', [DragDropState, Gripper, ParsedEvent, Triangle]]
	];

	held String is ICON_CLOSE_SVG: "<svg viewBox=\"0 0 16 16\"><path d=\"M4.5 4.5L11.5 11.5M11.5 4.5L4.5 11.5\" fill=\"none\" stroke=\"#ffffff\" stroke-width=\"1.7\" stroke-linecap=\"round\"/></svg>";

	String is label: '';
	Boolean is selected: false;
	Boolean is hovered: false;
	Boolean is pressed: false;
	Boolean is focused: false;
	Boolean is compact: false;
	Boolean is expand: false;
	Boolean is closable: false;
	String is dragPayload: '';
	Boolean is showGrip: false;
	Int is triangleDir: -1;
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
	Function is onClose: local Function(){};
	local Boolean is closeHovered: false;
	local Boolean is closePressed: false;
	local Boolean is dragPressActive: false;
	local Boolean is dragStarted: false;
	local Int is dragStartX: 0;
	local Int is dragStartY: 0;

	## Initializes a new [Button] instance with [label], [enabled], [selected], [compact], ....
	replace Function is init(
		String is label: '',
		Boolean is enabled: true,
		Boolean is selected: false,
		Boolean is compact: false,
		Boolean is expand: false,
		Boolean is closable: false,
		String is dragPayload: '',
		Float is padXPt: -1.0,
		Float is padYPt: -1.0,
		Function is onClick: local Function(){},
		Function is onClose: local Function(){}
	){
		:label: label;
		:enabled: enabled;
		:selected: selected;
		:compact: compact;
		:expand: expand;
		:closable: closable;
		:dragPayload: dragPayload;
		:padXPt: padXPt;
		:padYPt: padYPt;
		:onClick: onClick;
		:onClose: onClose;
	}

	## Returns the semantic accessibility role (`BUTTON`).
	replace Function of AccessibleRole is accessibleRole(){ return AccessibleRole:BUTTON; }

	## Returns the button's label (falling back to [tooltip]).
	replace Function of String is accessibleLabel(){ return if({ label != '' }, { label }, { tooltip }); }

	local Function of Boolean is isUnicodeIcon(){
		return label:runeCount() == 1 && label:codePointAtRune(runeIndex: 0) > 127;
	}

	local Function of Int is textPx(){
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Float is mult: if({ isUnicodeIcon() }, { 1.35 }, { 1.0 });
		return px(pt: activeTheme:sizes:baseTextPt * mult * uiSf);
	}

	## Returns `true` if this node can accept keyboard focus.
	replace Function of Boolean is canFocus(){ return enabled; }
	## Returns `true` if this node currently holds keyboard focus.
	replace Function of Boolean is isFocused(){ return focused; }
	## Updates keyboard focus state to [next].
	replace Function is setFocused(Boolean is next){ focused: next; }

	local Function of Int is gripReservePx(){
		if { !showGrip } then { return 0; }
		local Float is sf: activeScale:factor * activeTheme:sizes:uiScaleFactor;
		local Int is gripW: Gripper:shared:gridWidthPx(cols: 2, baseTextPt: activeTheme:sizes:baseTextPt, scaleFactor: sf);
		return gripW + px(pt: activeTheme:sizes:controlPaddingPt * activeTheme:sizes:uiScaleFactor);
	}

	local Function of Int is padXPx(){
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Float is pxPt: if({ padXPt >= 0.0 }, { padXPt }, {
			if({ compact }, { activeTheme:sizes:compactControlPaddingPt * 2.0 }, { activeTheme:sizes:controlPaddingPt * 2.0 })
		});
		return px(pt: pxPt * uiSf);
	}

	local Function of Int is closeBtnSizePx(){
		local Int is cs: DrawContext:measureHeight(pixelHeight: textPx());
		if { cs < 12 } then { cs: 12; }
		return cs;
	}

	local Function of Int is closeReservePx(){
		if { !closable } then { return 0; }
		return closeBtnSizePx() + padXPx();
	}

	local Function of Rect is closeBtnRect(){
		local Int is padX: padXPx();
		local Int is cs: closeBtnSizePx();
		local Int is cx: bounds:x + bounds:width - padX - cs;
		local Int is cy: bounds:y + ((bounds:height - cs) / 2);
		return Rect(x: cx, y: cy, width: cs, height: cs);
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Int is ph: textPx();
		local Int is th: DrawContext:measureHeight(pixelHeight: ph);
		local Int is tw: if({ label != '' }, {
			DrawContext:measureWidth(text: label, pixelHeight: ph)
		}, {
			if({ triangleDir >= 0 }, { (th * 65) / 100 }, { 0 })
		});
		local Float is pyPt: if({ padYPt >= 0.0 }, { padYPt }, {
			if({ compact }, { activeTheme:sizes:compactControlPaddingPt * 0.75 }, { activeTheme:sizes:controlPaddingPt })
		});
		local Int is w: tw + (padXPx() * 2) + gripReservePx() + closeReservePx();
		if { expand && c:maxW > 0 && c:maxW > w } then { w: c:maxW; }
		local Int is h: th + (px(pt: pyPt * uiSf) * 2);
		return Size(width: c:clampW(w: w), height: c:clampH(h: h));
	}

	local Function is paintSegmentedButton(DrawContext is ctx, Float is sf, EffectConfig is fx){
		local Material is btn: activeTheme:button;
		local MaterialEdge is ed: btn:resolvedEdge();
		local Boolean is hasOuterRound: (roundTL || roundTR || roundBR || roundBL) && ed:cornerRadiusPt > 0.0;
		local Int is thPx: px(pt: ed:thicknessPt * activeTheme:sizes:uiScaleFactor);
		if { thPx < 1 } then { thPx: 1; }
		local Color is edgeC: fx:applyToColor(c: ed:color);
		local Int is ec: edgeC:toArgb();

		local Float is divRatio: activeTheme:sizes:dividerRatio;
		if { divRatio < 0.0 } then { divRatio: 0.0; }
		local Float is rawDivPx: ed:thicknessPt * divRatio * activeTheme:sizes:uiScaleFactor * activeScale:factor;
		local Int is divPx: if({ divRatio <= 0.0 }, { 0 }, {
			local Int is d: px(pt: ed:thicknessPt * divRatio * activeTheme:sizes:uiScaleFactor);
			if({ d < 1 }, { 1 }, { d })
		});
		local Int is divEc: ec;
		if { divPx == 1 && rawDivPx > 0.0 && rawDivPx < 1.0 } then {
			local Int is da: ((edgeC:alpha() as Float) * rawDivPx) as Int;
			if { da < 0 } then { da: 0; }
			if { da > 255 } then { da: 255; }
			divEc: Color(r: edgeC:red(), g: edgeC:green(), b: edgeC:blue(), a: da):toArgb();
		}

		if { hasOuterRound } then {
			local Int is radPx: px(pt: ed:cornerRadiusPt * sf);
			if { radPx < 2 } then { radPx: 2; }
			local Int is padL: if({ !roundTL && !roundBL }, { radPx }, { 0 });
			local Int is padR: if({ !roundTR && !roundBR }, { radPx }, { 0 });
			local Int is padT: if({ !roundTL && !roundTR }, { radPx }, { 0 });
			local Int is padB: if({ !roundBL && !roundBR }, { radPx }, { 0 });
			ctx:setClip(x: bounds:x, y: bounds:y, w: bounds:width, h: bounds:height);
			btn:render(
				ctx: ctx,
				x: bounds:x - padL,
				y: bounds:y - padT,
				w: bounds:width + padL + padR,
				h: bounds:height + padT + padB,
				scaleFactor: sf,
				effect: fx,
				useCache: false
			);
			ctx:clearClip();
			if { ed:style != StrokeStyle:NONE && ed:thicknessPt > 0.0 } then {
				if { drawTop && dividerTop && divPx > 0 } then { ctx:fillRect(x: bounds:x, y: bounds:y, w: bounds:width, h: divPx, color: divEc); }
				if { drawBottom && dividerBottom && divPx > 0 } then {
					ctx:fillRect(x: bounds:x, y: bounds:y + bounds:height - divPx, w: bounds:width, h: divPx, color: divEc);
				}
				if { drawLeft && dividerLeft && divPx > 0 } then { ctx:fillRect(x: bounds:x, y: bounds:y, w: divPx, h: bounds:height, color: divEc); }
				if { drawRight && dividerRight && divPx > 0 } then {
					ctx:fillRect(x: bounds:x + bounds:width - divPx, y: bounds:y, w: divPx, h: bounds:height, color: divEc);
				}
			}
			return;
		}
		local Material is fillOnly: (
			name: 'segBtnFill',
			background: btn:resolvedBackground(),
			edge: MaterialEdge(style: StrokeStyle:NONE, thicknessPt: 0.0, cornerRadiusPt: 0.0),
			layer: btn:resolvedLayer()
		);
		if { btn:hasAnchor() } then { fillOnly:setAnchor(anchor: btn:anchorMaterial()); }
		fillOnly:render(ctx: ctx, x: bounds:x, y: bounds:y, w: bounds:width, h: bounds:height, scaleFactor: sf, effect: fx, useCache: false);
		if { ed:style != StrokeStyle:NONE && ed:thicknessPt > 0.0 } then {
			if { drawTop } then {
				local Int is hTop: if({ dividerTop }, { divPx }, { thPx });
				if { hTop > 0 } then { ctx:fillRect(x: bounds:x, y: bounds:y, w: bounds:width, h: hTop, color: if({ dividerTop }, { divEc }, { ec })); }
			}
			if { drawBottom } then {
				local Int is hBot: if({ dividerBottom }, { divPx }, { thPx });
				if { hBot > 0 } then {
					ctx:fillRect(x: bounds:x, y: bounds:y + bounds:height - hBot, w: bounds:width, h: hBot, color: if({ dividerBottom }, { divEc }, { ec }));
				}
			}
			if { drawLeft } then {
				local Int is wLeft: if({ dividerLeft }, { divPx }, { thPx });
				if { wLeft > 0 } then { ctx:fillRect(x: bounds:x, y: bounds:y, w: wLeft, h: bounds:height, color: if({ dividerLeft }, { divEc }, { ec })); }
			}
			if { drawRight } then {
				local Int is wRight: if({ dividerRight }, { divPx }, { thPx });
				if { wRight > 0 } then {
					ctx:fillRect(x: bounds:x + bounds:width - wRight, y: bounds:y, w: wRight, h: bounds:height, color: if({ dividerRight }, { divEc }, { ec }));
				}
			}
		}
	}

	local Function of EffectConfig is resolveEffect(){
		if { !enabled } then {
			return EffectConfig(brightness: -0.08, saturationShift: -0.5);
		}
		local EffectConfig is fx: blendInteractiveEffect(effects: activeTheme:effects, active: selected);
		if { focused && !hovered && !pressed } then {
			fx: EffectConfig(
				brightness: fx:brightness + activeTheme:effects:focus:brightness,
				saturationShift: fx:saturationShift + activeTheme:effects:focus:saturationShift,
				tintShiftDeg: fx:tintShiftDeg + activeTheme:effects:focus:tintShiftDeg,
				glowBoostPt: fx:glowBoostPt + activeTheme:effects:focus:glowBoostPt
			);
		}
		return fx;
	}

	## Paints this node onto [ctx].
	replace Function is onPaint(DrawContext is ctx){
		local EffectConfig is fx: resolveEffect();
		local Float is sf: activeScale:factor * activeTheme:sizes:uiScaleFactor;
		if { drawTop && drawRight && drawBottom && drawLeft && !flatCorners } then {
			activeTheme:button:render(
				ctx: ctx,
				x: bounds:x,
				y: bounds:y,
				w: bounds:width,
				h: bounds:height,
				scaleFactor: sf,
				effect: fx
			);
		} else {
			paintSegmentedButton(ctx: ctx, sf: sf, fx: fx);
		}
		local Int is gripOff: gripReservePx();
		if { showGrip } then {
			local Int is gPad: px(pt: activeTheme:sizes:controlPaddingPt * activeTheme:sizes:uiScaleFactor);
			local Int is gx: bounds:x + gPad;
			local Int is gy: bounds:y + ((bounds:height - Gripper:shared:gridHeightPx(rows: 3, baseTextPt: activeTheme:sizes:baseTextPt, scaleFactor: sf)) / 2);
			local Int is gCol: if({ enabled }, {
				activeTheme:foreground:edge:color:toArgb()
			}, {
				activeTheme:foreground:edge:color:withAlpha(a: 0.5):toArgb()
			});
			Gripper:shared:draw(ctx: ctx, x: gx, y: gy, color: gCol, baseTextPt: activeTheme:sizes:baseTextPt, scaleFactor: sf);
		}
		if { label != '' } then {
			local Int is ph: textPx();
			if { isUnicodeIcon() && bounds:height > 6 && ph > bounds:height - 4 } then { ph: bounds:height - 4; }
			local Int is tw: DrawContext:measureWidth(text: label, pixelHeight: ph);
			local Int is th: DrawContext:measureHeight(pixelHeight: ph);
			local Int is textAreaX: bounds:x + gripOff;
			local Int is textAreaW: bounds:width - gripOff - closeReservePx();
			local Int is padX: padXPx();
			local Int is maxTxtW: textAreaW - padX * 2;
			local Int is tx: if({ tw <= maxTxtW }, { textAreaX + ((textAreaW - tw) / 2) }, { textAreaX + padX });
			local Int is ty: bounds:y + ((bounds:height - th) / 2);
			local Int is col: if({ enabled }, {
				activeTheme:foreground:background:fill:baseColorA():toArgb()
			}, {
				activeTheme:foreground:background:fill:baseColorA():withAlpha(a: 0.45):toArgb()
			});
			local Int is clipW: if({ closable }, { textAreaW - padX }, { bounds:width });
			if { clipW > 0 } then {
				ctx:setClip(x: bounds:x, y: bounds:y, w: clipW, h: bounds:height);
				ctx:drawText(x: tx, y: ty, text: label, color: col, pixelHeight: ph);
				ctx:clearClip();
			}
		}
		if { triangleDir >= 0 && label == '' } then {
			local Int is triAreaW: bounds:width - gripOff - closeReservePx();
			local Int is triSz: (bounds:height * 46) / 100;
			if { triSz < 6 } then { triSz: 6; }
			if { triSz % 2 == 0 } then { triSz: triSz + 1; }
			local Int is triCol: if({ enabled }, {
				activeTheme:foreground:background:fill:baseColorA():toArgb()
			}, {
				activeTheme:foreground:background:fill:baseColorA():withAlpha(a: 0.45):toArgb()
			});
			local Int is tx: bounds:x + gripOff + ((triAreaW - triSz) / 2);
			local Int is ty: bounds:y + ((bounds:height - triSz) / 2);
			Triangle:draw(ctx: ctx, x: tx, y: ty, w: triSz, h: triSz, color: triCol, direction: triangleDir);
		}
		if { closable } then {
			local Rect is cr: closeBtnRect();
			if { enabled && (closeHovered || closePressed) } then {
				local EffectConfig is cfx: if({ closePressed }, { activeTheme:effects:active }, { activeTheme:effects:hover });
				activeTheme:button:render(
					ctx: ctx,
					x: cr:x,
					y: cr:y,
					w: cr:width,
					h: cr:height,
					scaleFactor: sf,
					effect: cfx
				);
			}
			local Int is iconSz: (cr:width * 7) / 10;
			if { iconSz < 6 } then { iconSz: 6; }
			local Int is iconCol: if({ enabled }, {
				activeTheme:foreground:background:fill:baseColorA():toArgb()
			}, {
				activeTheme:foreground:background:fill:baseColorA():withAlpha(a: 0.45):toArgb()
			});
			SvgRenderer:shared:draw(
				ctx: ctx,
				svgSrc: Button:ICON_CLOSE_SVG,
				x: cr:x + ((cr:width - iconSz) / 2),
				y: cr:y + ((cr:height - iconSz) / 2),
				widthPx: iconSz,
				heightPx: iconSz,
				tintColor: iconCol,
				useTint: true
			);
		}
	}

	## Executes paint overlay with [ctx].
	replace Function is paintOverlay(DrawContext is ctx){
		if { dragStarted && DragDropState:shared:active } then {
			DragDropState:shared:paintOverlay(ctx: ctx, theme: activeTheme, scale: activeScale);
		}
	}

	## Processes overlay input [ev] and returns `true` if handled.
	replace Function of Boolean is onOverlayEvent(InputEvent is ev){
		if { !dragPressActive && !dragStarted } then { return false; }
		local ParsedEvent is pe: ParsedEvent:from(ev: ev);
		if { pe:kind == 1 } then {
			if { dragPressActive && !dragStarted } then {
				local Int is dx: pe:x - dragStartX;
				local Int is dy: pe:y - dragStartY;
				if { dx * dx + dy * dy > 36 } then {
					dragStarted: true;
					pressed: false;
					anim:pressT:animateTo(target: 0.0, durationMs: 70);
					DragDropState:shared:beginDrag(payload: dragPayload, label: label, x: pe:x, y: pe:y);
					return true;
				}
				return false;
			}
			if { dragStarted } then {
				DragDropState:shared:updatePointer(x: pe:x, y: pe:y);
				return false;
			}
		}
		if { pe:kind == 2 && pe:isLeftButton() && !pe:pressed } then {
			if { dragStarted } then {
				dragStarted: false;
				dragPressActive: false;
				DragDropState:shared:finishDrag();
				return true;
			}
			dragPressActive: false;
		}
		return false;
	}

	## Handles the handle event callback with [ev].
	replace Function of Boolean is onHandleEvent(InputEvent is ev){
		if { !enabled } then { return false; }
		local ParsedEvent is pe: ParsedEvent:from(ev: ev);
		if { pe:kind == 1 } then {
			local Boolean is inside: containsPoint(x: pe:x, y: pe:y);
			if { inside != hovered } then {
				hovered: inside;
				anim:hoverT:animateTo(target: if({ inside }, { 1.0 }, { 0.0 }), durationMs: 110);
			}
			closeHovered: closable && inside && closeBtnRect():contains(px: pe:x, py: pe:y);
			if { !inside && pressed } then {
				pressed: false;
				anim:pressT:animateTo(target: 0.0, durationMs: 70);
			}
			if { !inside && closePressed } then {
				closePressed: false;
			}
			return false;
		}
		if { pe:kind == 2 && pe:isLeftButton() } then {
			local Boolean is inside: containsPoint(x: pe:x, y: pe:y);
			local Boolean is onCloseBtn: closable && inside && closeBtnRect():contains(px: pe:x, py: pe:y);
			if { pe:pressed && inside } then {
				if { onCloseBtn } then {
					closePressed: true;
					return true;
				}
				pressed: true;
				anim:pressT:animateTo(target: 1.0, durationMs: 70);
				if { dragPayload != '' } then {
					dragPressActive: true;
					dragStarted: false;
					dragStartX: pe:x;
					dragStartY: pe:y;
				}
				return true;
			}
			if { !pe:pressed && closePressed } then {
				closePressed: false;
				if { onCloseBtn } then { onClose(); }
				return true;
			}
			if { !pe:pressed && pressed } then {
				pressed: false;
				dragPressActive: false;
				anim:pressT:animateTo(target: 0.0, durationMs: 70);
				if { inside } then { onClick(); }
				return true;
			}
		}
		return false;
	}
}
