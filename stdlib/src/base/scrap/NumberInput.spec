#! Package base:scrap
#! Numeric stepper with [- | value | +] layout, direct text entry, selection, blinking caret, and wheel/arrow support.

Class of Node is NumberInput{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'sys', Time],
		['base', 'suit', [AccessibleRole, InputEvent, KeyCode, KeyMod]],
		['base', 'fabric', [DrawContext, StrokeStyle]],
		['base', 'suit', [EffectConfig, Material, MaterialEdge, MaterialLayer]],
		['base', 'suit', 'layout', [Node, Size, Rect, Constraints]],
		['base', 'scrap', [KeyRepeatState, ParsedEvent, TextCursor, TextEditUtil]]
	];

	Float is value: 0.0;

	## Returns the semantic accessibility role (`NUMBER_INPUT`).
	replace Function of AccessibleRole is accessibleRole(){ return AccessibleRole:NUMBER_INPUT; }
	Float is minVal: 0.0;
	Float is maxVal: 100.0;
	Float is step: 1.0;
	Int is decimals: 0;
	String is suffix: '';
	Float is minWidthPt: 110.0;
	Float is heightPt: 0.0;
	Boolean is hovered: false;
	Boolean is focused: false;
	Function is onChange: local Function(Float is next){};

	local Rect is minusRect: ();
	local Rect is plusRect: ();
	local Int is hoverZone: 0;
	Boolean is editing: false;
	String is editBuffer: '';
	Boolean is allSelected: false;
	TextCursor is caret: ();
	KeyRepeatState is keyRepeat: ();
	Boolean is caretVisible: true;
	local Int is lastClickMs: 0;
	local Int is clickStreak: 0;
	local Time is clock: ();

	## Initializes a new [NumberInput] instance with [value], [minVal], [maxVal], [step], ....
	replace Function is init(
		Float is value: 0.0,
		Float is minVal: 0.0,
		Float is maxVal: 100.0,
		Float is step: 1.0,
		Int is decimals: 0,
		String is suffix: '',
		Float is minWidthPt: 110.0,
		Float is heightPt: 0.0,
		String is tooltip: '',
		Function is onChange: local Function(Float is next){}
	){
		:minVal: minVal;
		:maxVal: maxVal;
		:step: if({ step > 0.0 }, { step }, { 1.0 });
		:decimals: if({ decimals < 0 }, { 0 }, { decimals });
		:suffix: suffix;
		:minWidthPt: minWidthPt;
		:heightPt: heightPt;
		:tooltip: tooltip;
		:onChange: onChange;
		:value: clampVal(v: value);
	}

	## Returns `true` if this node can accept keyboard focus.
	replace Function of Boolean is canFocus(){ return true; }
	## Returns `true` if this node currently holds keyboard focus.
	replace Function of Boolean is isFocused(){ return focused; }

	## Updates keyboard focus state to [next].
	replace Function is setFocused(Boolean is next){
		if { !next && editing } then { commitEdit(); }
		focused: next;
		if { next } then {
			caret:resetBlink();
		} else {
			keyRepeat:clear();
			caret:clearFocus();
		}
		caretVisible: caret:visibleBlink;
	}

	local Function of Float is clampVal(Float is v){
		if { v < minVal } then { return minVal; }
		if { v > maxVal } then { return maxVal; }
		return v;
	}

	## Sets value using [next].
	Function is setValue(Float is next){
		local Float is c: clampVal(v: next);
		editing: false;
		if { c != value } then {
			value: c;
			onChange(value);
		}
	}

	local Function of Int is roundFloat(Float is v){
		if { v >= 0.0 } then { return (v + 0.5) as Int; }
		return (v - 0.5) as Int;
	}

	local Function of String is formatValue(Float is v){
		if { decimals <= 0 } then {
			local Int is iv: roundFloat(v: v);
			return (iv as String) . suffix;
		}
		local Float is mult: 1.0;
		local Int is d: 0;
		while { d < decimals } {
			mult: mult * 10.0;
			d: d + 1;
		}
		local Int is scaled: roundFloat(v: v * mult);
		local Boolean is neg: scaled < 0;
		if { neg } then { scaled: 0 - scaled; }
		local Int is imult: roundFloat(v: mult);
		local Int is whole: scaled / imult;
		local Int is frac: scaled - whole * imult;
		local String is fracStr: (frac as String):padStart(width: decimals, fill: '0');
		local String is sign: if({ neg && (whole > 0 || frac > 0) }, { '-' }, { '' });
		return "{{sign}}{{whole}}.{{fracStr}}{{suffix}}";
	}

	local Function of Float is parseBuffer(String is s){
		local Int is n: s:runeCount();
		if { n == 0 } then { return value; }
		local Int is i: 0;
		local Boolean is neg: false;
		if { s:codePointAtRune(runeIndex: 0) == 45 } then {
			neg: true;
			i: 1;
		} else {
			if { s:codePointAtRune(runeIndex: 0) == 43 } then { i: 1; }
		}
		local Float is intPart: 0.0;
		local Float is fracPart: 0.0;
		local Float is fracDiv: 1.0;
		local Boolean is seenDot: false;
		local Boolean is seenDigit: false;
		while { i < n } {
			local Int is cp: s:codePointAtRune(runeIndex: i);
			if { cp >= 48 && cp <= 57 } then {
				seenDigit: true;
				local Float is digit: (cp - 48) as Float;
				if { seenDot } then {
					fracDiv: fracDiv * 10.0;
					fracPart: fracPart + digit / fracDiv;
				} else {
					intPart: intPart * 10.0 + digit;
				}
			} else {
				if { cp == 46 && !seenDot } then { seenDot: true; }
			}
			i: i + 1;
		}
		if { !seenDigit } then { return value; }
		local Float is res: intPart + fracPart;
		if { neg } then { res: 0.0 - res; }
		return clampVal(v: res);
	}

	local Function is commitEdit(){
		if { !editing } then { return; }
		local Float is next: parseBuffer(s: editBuffer);
		editing: false;
		allSelected: false;
		if { next != value } then {
			value: next;
			onChange(value);
		}
	}

	local Function is stepBy(Float is delta){
		if { editing } then { commitEdit(); }
		setValue(next: value + delta);
	}

	## Advances active animations to [nowMs], returning `true` while still animating.
	replace Function of Boolean is stepAnimations(Int is nowMs){
		local Boolean is baseActive: anim:step(nowMs: nowMs);
		local Boolean is blinkActive: caret:stepBlink(nowMs: nowMs, active: focused && editing);
		local Boolean is repActive: if({ keyRepeat:active }, {
			keyRepeat:step(
				nowMs: nowMs,
				delayMs: activeTheme:sizes:keyRepeatDelayMs,
				intervalMs: activeTheme:sizes:keyRepeatIntervalMs,
				onRepeatKey: local Function(Int is k, Int is m){
					handleKeyDown(key: k, mods: m);
				},
				onRepeatChar: local Function(Int is cp, Int is m){
					insertCodePoint(codepoint: cp, mods: m);
				}
			)
		}, { false });
		caretVisible: caret:visibleBlink;
		return baseActive || blinkActive || repActive;
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Int is ph: px(pt: activeTheme:sizes:baseTextPt * uiSf);
		local Int is h: if({ heightPt > 0.0 }, {
			px(pt: heightPt * uiSf)
		}, {
			DrawContext:measureHeight(pixelHeight: ph) + px(pt: activeTheme:sizes:controlPaddingPt * 2.0 * uiSf)
		});
		local Int is w: px(pt: minWidthPt * uiSf);
		return Size(width: c:clampW(w: w), height: c:clampH(h: h));
	}

	## Arranges this node and its children inside [bounds].
	replace Function is onArrange(Rect is bounds){
		local Int is btnW: bounds:height;
		if { btnW * 2 >= bounds:width } then { btnW: bounds:width / 3; }
		minusRect: Rect(x: bounds:x, y: bounds:y, width: btnW, height: bounds:height);
		plusRect: Rect(x: bounds:x + bounds:width - btnW, y: bounds:y, width: btnW, height: bounds:height);
	}

	## Paints this node onto [ctx].
	replace Function is onPaint(DrawContext is ctx){
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Float is sf: activeScale:factor * uiSf;
		local EffectConfig is fx: blendInteractiveEffect(effects: activeTheme:effects, active: focused);
		activeTheme:button:render(ctx: ctx, x: bounds:x, y: bounds:y, w: bounds:width, h: bounds:height, scaleFactor: sf, effect: fx);

		local MaterialEdge is ed: activeTheme:button:resolvedEdge();
		local Int is btnPx: if({ ed:style != StrokeStyle:NONE && ed:thicknessPt > 0.0 }, {
			local Int is t: px(pt: ed:thicknessPt * uiSf);
			if({ t < 1 }, { 1 }, { t })
		}, { 0 });
		local Int is bw: minusRect:width;
		local Int is ch: bounds:height - (btnPx * 2);

		local Int is centerX: bounds:x + bw + 1;
		local Int is centerW: bounds:width - (bw * 2) - 2;
		if { centerW > 0 && ch > 0 } then {
			local Material is numFill: (
				name: 'numCenterFill',
				background: activeTheme:surface:resolvedBackground(),
				edge: MaterialEdge(style: StrokeStyle:NONE, thicknessPt: 0.0),
				layer: MaterialLayer()
			);
			if { activeTheme:surface:hasAnchor() } then { numFill:setAnchor(anchor: activeTheme:surface:anchorMaterial()); }
			numFill:render(ctx: ctx, x: centerX, y: bounds:y + btnPx, w: centerW, h: ch, scaleFactor: sf, useCache: false);
		}

		if { hoverZone == 1 && ch > 0 && bw > btnPx } then {
			activeTheme:button:render(ctx: ctx, x: bounds:x + btnPx, y: bounds:y + btnPx, w: bw - btnPx, h: ch, scaleFactor: sf, effect: activeTheme:effects:hover);
		}
		if { hoverZone == 3 && ch > 0 && bw > btnPx } then {
			activeTheme:button:render(ctx: ctx, x: plusRect:x, y: bounds:y + btnPx, w: bw - btnPx, h: ch, scaleFactor: sf, effect: activeTheme:effects:hover);
		}

		local Int is ph: px(pt: activeTheme:sizes:baseTextPt * uiSf);
		local Int is th: DrawContext:measureHeight(pixelHeight: ph);
		local Int is fg: activeTheme:foreground:background:fill:baseColorA():toArgb();
		local Int is muted: activeTheme:foreground:edge:color:toArgb();

		local Int is mw: DrawContext:measureWidth(text: '-', pixelHeight: ph);
		local Int is pw: DrawContext:measureWidth(text: '+', pixelHeight: ph);
		local Int is minusCol: if({ value <= minVal }, { muted }, { fg });
		ctx:drawText(
			x: minusRect:x + ((minusRect:width - mw) / 2),
			y: minusRect:y + ((minusRect:height - th) / 2),
			text: '-',
			color: minusCol,
			pixelHeight: ph
		);
		local Int is plusCol: if({ value >= maxVal }, { muted }, { fg });
		ctx:drawText(
			x: plusRect:x + ((plusRect:width - pw) / 2),
			y: plusRect:y + ((plusRect:height - th) / 2),
			text: '+',
			color: plusCol,
			pixelHeight: ph
		);

		if { ch > 0 } then {
			local Int is divCol: ed:color:toArgb();
			ctx:fillRect(x: bounds:x + bw, y: bounds:y + btnPx, w: 1, h: ch, color: divCol);
			ctx:fillRect(x: plusRect:x - 1, y: bounds:y + btnPx, w: 1, h: ch, color: divCol);
		}

		if { centerW > 0 } then {
			local String is txt: if({ editing }, { editBuffer }, { formatValue(v: value) });
			local Int is tw: DrawContext:measureWidth(text: txt, pixelHeight: ph, mono: true);
			ctx:setClip(x: centerX, y: bounds:y, w: centerW, h: bounds:height);
			local Int is tx: centerX + ((centerW - tw) / 2);
			if { tx < centerX + 4 } then { tx: centerX + 4; }
			local Int is ty: bounds:y + ((bounds:height - th) / 2);
			if { focused && editing && allSelected && tw > 0 } then {
				activeTheme:highlight:render(ctx: ctx, x: tx, y: ty, w: tw, h: th, scaleFactor: sf);
			}
			ctx:drawText(x: tx, y: ty, text: txt, color: fg, pixelHeight: ph, mono: true);
			if { focused && editing } then {
				local Int is cx: tx + tw + 1;
				if { cx >= centerX && cx < centerX + centerW } then {
					caret:paintAt(ctx: ctx, x: cx, y: ty - 1, h: th + 2, theme: activeTheme, scaleFactor: sf);
				}
			}
			ctx:clearClip();
		}
	}

	local Function of Boolean is handleCtrlKey(Int is key){
		if { key == 97 || key == 65 || key == 1 } then {
			if { !editing } then { editing: true; editBuffer: formatValue(v: value); }
			allSelected: true;
			caret:resetBlink();
			caretVisible: caret:visibleBlink;
			return true;
		}
		if { key == 99 || key == 67 || key == 3 } then {
			local String is txt: if({ editing }, { editBuffer }, { formatValue(v: value) });
			if { txt != '' } then { TextEditUtil:shared:writeClipboard(text: txt); }
			return true;
		}
		if { key == 120 || key == 88 || key == 24 } then {
			local String is txt: if({ editing }, { editBuffer }, { formatValue(v: value) });
			if { txt != '' } then { TextEditUtil:shared:writeClipboard(text: txt); }
			editing: true;
			editBuffer: '';
			allSelected: false;
			return true;
		}
		if { key == 118 || key == 86 || key == 22 } then {
			local String is clip: TextEditUtil:shared:readClipboard();
			if { clip != '' } then {
				if { !editing || allSelected } then { editing: true; editBuffer: clip; } else { editBuffer: editBuffer . clip; }
				allSelected: false;
			}
			return true;
		}
		return false;
	}

	## Handles the handle event callback with [ev].
	replace Function of Boolean is onHandleEvent(InputEvent is ev){
		local ParsedEvent is pe: ParsedEvent:from(ev: ev);
		if { pe:kind == 1 } then {
			local Boolean is inside: containsPoint(x: pe:x, y: pe:y);
			if { inside != hovered } then {
				hovered: inside;
				anim:hoverT:animateTo(target: if({ inside }, { 1.0 }, { 0.0 }), durationMs: 100);
			}
			hoverZone: if({ !inside }, { 0 }, {
				if({ minusRect:contains(px: pe:x, py: pe:y) }, { 1 }, {
					if({ plusRect:contains(px: pe:x, py: pe:y) }, { 3 }, { 2 })
				})
			});
			return false;
		}

		if { pe:kind == 3 && hovered } then {
			if { pe:delta > 0 } then { stepBy(delta: step); } else {
				if { pe:delta < 0 } then { stepBy(delta: 0.0 - step); }
			}
			return true;
		}

		if { pe:kind == 2 && pe:isLeftButton() && !pe:pressed } then {
			if { !containsPoint(x: pe:x, y: pe:y) } then {
				setFocused(next: false);
				return false;
			}
			focused: true;
			if { minusRect:contains(px: pe:x, py: pe:y) } then {
				stepBy(delta: 0.0 - step);
				return true;
			}
			if { plusRect:contains(px: pe:x, py: pe:y) } then {
				stepBy(delta: step);
				return true;
			}
			local Int is nowMs: clock:monotonicMs();
			if { lastClickMs > 0 && (nowMs - lastClickMs) <= 450 } then {
				clickStreak: clickStreak + 1;
				if { clickStreak > 3 } then { clickStreak: 1; }
			} else {
				clickStreak: 1;
			}
			lastClickMs: nowMs;
			if { !editing } then {
				editing: true;
				local Int is iv: roundFloat(v: value);
				editBuffer: if({ decimals <= 0 }, { iv as String }, { formatValue(v: value) });
			}
			allSelected: clickStreak >= 2;
			caret:resetBlink();
			caretVisible: caret:visibleBlink;
			return true;
		}

		if { !focused } then { return false; }

		if { pe:kind == 5 && pe:codepoint >= 32 } then {
			local Boolean is inserted: insertCodePoint(codepoint: pe:codepoint, mods: pe:mods);
			if { inserted } then {
				keyRepeat:onCharDown(codepoint: pe:codepoint, mods: pe:mods, nowMs: clock:monotonicMs());
			}
			return inserted;
		}

		if { pe:kind == 4 } then {
			if { pe:pressed } then {
				local Boolean is handled: handleKeyDown(key: pe:key, mods: pe:mods);
				if { handled && !KeyCode:isEnter(key: pe:key) && pe:key != KeyCode:TAB && pe:key != KeyCode:ESC } then {
					keyRepeat:onKeyDown(key: pe:key, mods: pe:mods, nowMs: clock:monotonicMs());
				}
				return handled;
			} else {
				keyRepeat:onKeyUp(key: pe:key);
				return false;
			}
		}
		return false;
	}

	local Function of Boolean is insertCodePoint(Int is codepoint, Int is mods){
		if { !focused || codepoint < 32 } then { return false; }
		if { KeyMod:hasCtrl(mods: mods) || KeyMod:hasAlt(mods: mods) } then { return false; }
		local Boolean is ok: (codepoint >= 48 && codepoint <= 57) || codepoint == 46 || codepoint == 45;
		if { ok } then {
			local String is ch: '':fromCharCode(code: codepoint);
			if { !editing } then {
				editing: true;
				editBuffer: ch;
			} else {
				if { allSelected } then {
					editBuffer: ch;
					allSelected: false;
				} else {
					editBuffer: editBuffer . ch;
				}
			}
			caret:resetBlink();
			caretVisible: caret:visibleBlink;
			return true;
		}
		return false;
	}

	local Function of Boolean is handleKeyDown(Int is key, Int is mods){
		if { !focused } then { return false; }
		if { KeyMod:hasCtrl(mods: mods) } then {
			return handleCtrlKey(key: key);
		}
		if { key == KeyCode:UP || key == KeyCode:RIGHT } then {
			stepBy(delta: step);
			return true;
		}
		if { key == KeyCode:DOWN || key == KeyCode:LEFT } then {
			stepBy(delta: 0.0 - step);
			return true;
		}
		if { KeyCode:isEnter(key: key) } then {
			commitEdit();
			return true;
		}
		if { key == KeyCode:ESC || key == KeyCode:TAB } then {
			editing: false;
			allSelected: false;
			return true;
		}
		if { (key == KeyCode:BACKSPACE || key == KeyCode:DELETE) && editing } then {
			if { allSelected } then {
				editBuffer: '';
				allSelected: false;
			} else {
				local Int is n: editBuffer:length();
				if { n > 0 } then {
					local Int is prev: TextEditUtil:shared:prevRuneBytePos(text: editBuffer, bytePos: n);
					editBuffer: editBuffer:substring(start: 0, end: prev);
				}
			}
			caret:resetBlink();
			caretVisible: caret:visibleBlink;
			return true;
		}
		return false;
	}
}
