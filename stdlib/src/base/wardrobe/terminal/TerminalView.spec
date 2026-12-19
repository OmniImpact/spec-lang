#! Package base:wardrobe:terminal
#! Interactive monospace terminal emulator widget hosted inside a standard [ScrollView],
#! rendering [TerminalBuffer] lines and forwarding keyboard + SGR mouse input to [ITerminalSession].

Class of Node is TerminalView{
	replace [String] is namespace: ['base', 'wardrobe', 'terminal'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'fabric', DrawContext],
		['base', 'suit', [AccessibleRole, InputEvent, KeyCode, KeyMod]],
		['base', 'suit', 'layout', [Constraints, Node, Rect, Size]],
		['base', 'scrap', ParsedEvent],
		['base', 'wardrobe', 'terminal', [ITerminalSession, TerminalBuffer, TerminalCell, TerminalPalette]]
	];

	held Int is PAD_PX: 8;

	ITerminalSession is session;
	Boolean is focused: true;
	Boolean is overwriteMode: false;
	Int is cellW: 8;
	Int is cellH: 18;
	Int is fontPx: 14;
	Int is viewportH: 0;
	Int is viewportTopY: 0;
	Boolean is mouseBtnDown: false;
	Int is lastMouseBtn: 0;
	String is lastSentInput: '';
	Function is onFontDelta: local Function(Float is _delta){};
	Function is onFontReset: local Function(){};
	Function is onUserInput: local Function(){};

	## Initializes a [TerminalView] bound to [session].
	replace Function is init(
		ITerminalSession is session,
		Function is onFontDelta: local Function(Float is _delta){},
		Function is onFontReset: local Function(){},
		Function is onUserInput: local Function(){}
	){
		:session: session;
		:onFontDelta: onFontDelta;
		:onFontReset: onFontReset;
		:onUserInput: onUserInput;
		focused: true;
	}

	## Returns the semantic accessibility role (`TEXT_AREA`).
	replace Function of AccessibleRole is accessibleRole(){ return AccessibleRole:TEXT_AREA; }

	## Returns `true` so this widget receives keyboard focus.
	replace Function of Boolean is canFocus(){
		return true;
	}

	## Returns whether this terminal currently holds keyboard focus.
	replace Function of Boolean is isFocused(){
		return focused;
	}

	## Updates keyboard focus state.
	replace Function is setFocused(Boolean is next){
		focused: next;
	}

	local Function is updateMetrics(){
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Int is fpx: px(pt: session:getFontPt() * uiSf);
		if { fpx < 8 } then { fpx: 8; }
		fontPx: fpx;
		local Int is w10: DrawContext:measureWidth(text: 'MMMMMMMMMM', pixelHeight: fpx, mono: true);
		local Int is cw: (w10 + 9) / 10;
		cellW: if({ cw > 4 }, { cw }, { 8 });
		local Int is ch: DrawContext:measureHeight(pixelHeight: fpx, mono: true);
		cellH: if({ ch > fpx }, { ch }, { fpx });
	}

	local Function of Rect is effectiveViewport(){
		local Rect is pb: parentBounds();
		if { pb:height > 0 } then { return pb; }
		if { viewportH > 0 } then { return Rect(x: bounds:x, y: viewportTopY, width: bounds:width, height: viewportH); }
		return bounds;
	}

	## Measures full scrollable content height (`totalLines * cellH + padding`) for the hosting [ScrollView].
	replace Function of Size is onMeasure(Constraints is c){
		updateMetrics();
		local Rect is vp: effectiveViewport();
		local Int is w: if({ c:isBoundedW() }, { c:maxW }, { (cellW * 80) + (TerminalView:PAD_PX * 2) });
		local Int is totalH: (session:getBuffer():totalLines() * cellH) + (TerminalView:PAD_PX * 2);
		local Int is minH: if({ vp:height > 0 }, { vp:height }, { (cellH * 24) + (TerminalView:PAD_PX * 2) });
		local Int is h: if({ totalH > minH }, { totalH }, { minH });
		return Size(width: c:clampW(w: w), height: c:clampH(h: h));
	}

	## Syncs PTY dimensions from the visible viewport width/height.
	replace Function is onArrange(Rect is bounds){
		updateMetrics();
		local Rect is vp: effectiveViewport();
		local Int is effH: if({ vp:height > 0 }, { vp:height }, { bounds:height });
		if { bounds:width <= (TerminalView:PAD_PX * 2) || effH <= (TerminalView:PAD_PX * 2) } then { return; }
		local Int is innerW: bounds:width - (TerminalView:PAD_PX * 2);
		local Int is innerH: effH - (TerminalView:PAD_PX * 2);
		local Int is newCols: if({ innerW > cellW }, { innerW / cellW }, { 2 });
		local Int is newRows: if({ innerH > cellH }, { innerH / cellH }, { 2 });
		session:resize(cols: newCols, rows: newRows);
	}

	local Function of Int is blendDim(Int is fg, Int is bg){
		local Int is fr: (fg >> 16) & 0xFF;
		local Int is fgG: (fg >> 8) & 0xFF;
		local Int is fb: fg & 0xFF;
		local Int is br: (bg >> 16) & 0xFF;
		local Int is bgG: (bg >> 8) & 0xFF;
		local Int is bb: bg & 0xFF;
		local Int is r: (fr * 55 + br * 45) / 100;
		local Int is g: (fgG * 55 + bgG * 45) / 100;
		local Int is b: (fb * 55 + bb * 45) / 100;
		return (0xFF << 24) | (r << 16) | (g << 8) | b;
	}

	local Function is sendAndNotify(String is seq){
		lastSentInput: seq;
		session:sendInput(text: seq);
		local Function is cb: onUserInput;
		cb();
	}

	local Function is sendSgrMouse(Int is btnCode, Int is px, Int is py, Boolean is release){
		local TerminalBuffer is buf: session:getBuffer();
		local Int is originX: bounds:x + TerminalView:PAD_PX;
		local Int is originY: bounds:y + TerminalView:PAD_PX;
		local Int is sbLen: if({ buf:inAltScreen }, { 0 }, { buf:scrollback:length() });
		local Int is screenOriginY: originY + (sbLen * cellH);
		local Int is col: ((px - originX) / cellW) + 1;
		local Int is row: ((py - screenOriginY) / cellH) + 1;
		if { col < 1 } then { col: 1; }
		if { col > buf:cols } then { col: buf:cols; }
		if { row < 1 } then { row: 1; }
		if { row > buf:rows } then { row: buf:rows; }
		local String is esc: String:fromCodePoint(code: 27);
		local String is suffix: if({ release }, { 'm' }, { 'M' });
		local String is seq: "{{esc}}[<{{btnCode}};{{col}};{{row}}{{suffix}}";
		lastSentInput: seq;
		session:sendInput(text: seq);
	}

	local Function of Int is boxArmMask(Int is cp){
		# Bitmask: 1=up, 2=down, 4=left, 8=right
		return match(when: [
			{ cp == 0x2500 }: { 12 },
			{ cp == 0x2502 }: { 3 },
			{ cp == 0x250C || cp == 0x256D || cp == 0x2554 }: { 10 },
			{ cp == 0x2510 || cp == 0x256E || cp == 0x2557 }: { 6 },
			{ cp == 0x2514 || cp == 0x2570 || cp == 0x255A }: { 9 },
			{ cp == 0x2518 || cp == 0x256F || cp == 0x255D }: { 5 },
			{ cp == 0x251C || cp == 0x2560 }: { 11 },
			{ cp == 0x2524 || cp == 0x2563 }: { 7 },
			{ cp == 0x252C || cp == 0x2566 }: { 14 },
			{ cp == 0x2534 || cp == 0x2569 }: { 13 },
			{ cp == 0x253C || cp == 0x256C }: { 15 },
			else: { 0 }
		]);
	}

	local Function of Boolean is drawBoxOrBlock(DrawContext is ctx, Int is cp, Int is x, Int is y, Int is w, Int is h, Int is fg){
		if { cp < 0x2500 || cp > 0x259F } then { return false; }
		local Int is th: if({ fontPx >= 20 }, { 2 }, { 1 });
		local Int is hth: if({ th < 2 }, { 2 }, { th + 1 });
		local Int is mx: x + ((w - th) / 2);
		local Int is my: y + ((h - th) / 2);
		local Int is hmx: x + ((w - hth) / 2);
		local Int is hmy: y + ((h - hth) / 2);

		local Boolean is handled: match(when: [
			{ cp == 0x2588 }: { ctx:fillRect(x: x, y: y, w: w, h: h, color: fg); true },
			{ cp == 0x2580 }: { ctx:fillRect(x: x, y: y, w: w, h: (h + 1) / 2, color: fg); true },
			{ cp == 0x2584 }: {
				local Int is bh: (h + 1) / 2;
				ctx:fillRect(x: x, y: y + h - bh, w: w, h: bh, color: fg);
				true
			},
			{ cp == 0x258C }: { ctx:fillRect(x: x, y: y, w: (w + 1) / 2, h: h, color: fg); true },
			{ cp == 0x2590 }: {
				local Int is bw: (w + 1) / 2;
				ctx:fillRect(x: x + w - bw, y: y, w: bw, h: h, color: fg);
				true
			},
			{ cp >= 0x2581 && cp <= 0x2587 }: {
				local Int is bh: ((h * (cp - 0x2580)) + 4) / 8;
				ctx:fillRect(x: x, y: y + h - if({ bh < 1 }, { 1 }, { bh }), w: w, h: if({ bh < 1 }, { 1 }, { bh }), color: fg);
				true
			},
			{ cp >= 0x2589 && cp <= 0x258F }: {
				local Int is bw: ((w * (0x2590 - cp)) + 4) / 8;
				ctx:fillRect(x: x, y: y, w: if({ bw < 1 }, { 1 }, { bw }), h: h, color: fg);
				true
			},
			{ cp == 0x2591 || cp == 0x2592 || cp == 0x2593 }: {
				local Int is alphaPct: if({ cp == 0x2591 }, { 25 }, { if({ cp == 0x2592 }, { 50 }, { 75 }) });
				local Int is shadeCol: (((255 * alphaPct) / 100) << 24) | (fg & 0x00FFFFFF);
				ctx:fillRect(x: x, y: y, w: w, h: h, color: shadeCol);
				true
			},
			{ cp == 0x2501 }: { ctx:fillRect(x: x, y: hmy, w: w, h: hth, color: fg); true },
			{ cp == 0x2503 }: { ctx:fillRect(x: hmx, y: y, w: hth, h: h, color: fg); true },
			{ cp == 0x2550 }: {
				ctx:fillRect(x: x, y: my - th, w: w, h: th, color: fg);
				ctx:fillRect(x: x, y: my + th, w: w, h: th, color: fg);
				true
			},
			{ cp == 0x2551 }: {
				ctx:fillRect(x: mx - th, y: y, w: th, h: h, color: fg);
				ctx:fillRect(x: mx + th, y: y, w: th, h: h, color: fg);
				true
			},
			else: { false }
		]);
		if { handled } then { return true; }

		local Int is mask: boxArmMask(cp: cp);
		if { mask == 0 } then { return false; }
		if { (mask & 1) != 0 } then { ctx:fillRect(x: mx, y: y, w: th, h: (my - y) + th, color: fg); }
		if { (mask & 2) != 0 } then { ctx:fillRect(x: mx, y: my, w: th, h: (y + h) - my, color: fg); }
		if { (mask & 4) != 0 } then { ctx:fillRect(x: x, y: my, w: (mx - x) + th, h: th, color: fg); }
		if { (mask & 8) != 0 } then { ctx:fillRect(x: mx, y: my, w: (x + w) - mx, h: th, color: fg); }
		return true;
	}

	## Paints the visible slice of terminal lines and the cursor block onto [ctx].
	replace Function is onPaint(DrawContext is ctx){
		updateMetrics();
		local TerminalPalette is pal: session:getPalette();
		local Int is defBg: pal:defaultBg();
		local Int is defFg: pal:defaultFg();
		ctx:fillRect(x: bounds:x, y: bounds:y, w: bounds:width, h: bounds:height, color: defBg);

		local TerminalBuffer is buf: session:getBuffer();
		local Int is total: buf:totalLines();
		local Int is originX: bounds:x + TerminalView:PAD_PX;
		local Int is originY: bounds:y + TerminalView:PAD_PX;

		local Rect is vp: effectiveViewport();
		local Int is visTop: if({ vp:height > 0 }, { vp:y }, { bounds:y });
		local Int is visBot: visTop + if({ vp:height > 0 }, { vp:height }, { bounds:height });
		local Int is firstRow: (visTop - originY) / cellH;
		if { firstRow < 0 } then { firstRow: 0; }
		local Int is lastRow: ((visBot - originY) / cellH) + 1;
		if { lastRow >= total } then { lastRow: total - 1; }

		range firstRow (lastRow + 1) { (Int is r)
			local Array of TerminalCell is rowCells: buf:lineAt(globalRow: r);
			local Int is rowY: originY + (r * cellH);
			times rowCells:length() { (Int is c)
				local TerminalCell is cell: rowCells:get(index: c);
				local Int is rawFg: if({ cell:hasCustomFg }, { cell:fgArgb }, { defFg });
				local Int is rawBg: if({ cell:hasCustomBg }, { cell:bgArgb }, { defBg });
				local Int is fg: if({ cell:inverse }, { rawBg }, { rawFg });
				local Int is bg: if({ cell:inverse }, { rawFg }, { rawBg });
				if { cell:dim } then { fg: blendDim(fg: fg, bg: bg); }
				local Int is cx: originX + (c * cellW);
				if { bg != defBg } then {
					ctx:fillRect(x: cx, y: rowY, w: cellW, h: cellH, color: bg);
				}
				if { cell:ch != ' ' && cell:ch != '' } then {
					local Int is chCp: cell:ch:codePointAt(byteIndex: 0);
					if { !drawBoxOrBlock(ctx: ctx, cp: chCp, x: cx, y: rowY, w: cellW, h: cellH, fg: fg) } then {
						ctx:drawText(x: cx, y: rowY, text: cell:ch, color: fg, pixelHeight: fontPx, bold: cell:bold, mono: true);
					}
				}
			}
		}

		# Draw cursor block at the active screen position
		if { buf:cursorVisible && buf:rows > 0 && buf:cols > 0 } then {
			local Int is sbLen: if({ buf:inAltScreen }, { 0 }, { buf:scrollback:length() });
			local Int is cr: buf:cursorRow;
			if { cr < 0 } then { cr: 0; }
			if { cr >= buf:rows } then { cr: buf:rows - 1; }
			local Int is cc: buf:cursorCol;
			if { cc < 0 } then { cc: 0; }
			if { cc >= buf:cols } then { cc: buf:cols - 1; }
			local Int is curGlobalRow: sbLen + cr;
			local Int is curX: originX + (cc * cellW);
			local Int is curY: originY + (curGlobalRow * cellH);
			local Int is curBg: pal:cursorBg();
			if { focused } then {
				if { !overwriteMode } then {
					# Insert mode (default): hollow box with left quarter filled in
					local Int is qW: if({ (cellW / 4) > 2 }, { cellW / 4 }, { 2 });
					ctx:fillRect(x: curX, y: curY, w: qW, h: cellH, color: curBg);
					ctx:fillRect(x: curX, y: curY, w: cellW, h: 1, color: curBg);
					ctx:fillRect(x: curX, y: curY + cellH - 1, w: cellW, h: 1, color: curBg);
					ctx:fillRect(x: curX + cellW - 1, y: curY, w: 1, h: cellH, color: curBg);
				} else {
					# Overwrite mode: solid filled block
					ctx:fillRect(x: curX, y: curY, w: cellW, h: cellH, color: curBg);
					local Array of TerminalCell is curRow: buf:lineAt(globalRow: curGlobalRow);
					if { cc < curRow:length() } then {
						local TerminalCell is curCell: curRow:get(index: cc);
						if { curCell:ch != ' ' && curCell:ch != '' } then {
							ctx:drawText(x: curX, y: curY, text: curCell:ch, color: pal:cursorFg(), pixelHeight: fontPx, bold: curCell:bold, mono: true);
						}
					}
				}
			} else {
				ctx:fillRect(x: curX, y: curY, w: cellW, h: 1, color: curBg);
				ctx:fillRect(x: curX, y: curY + cellH - 1, w: cellW, h: 1, color: curBg);
				ctx:fillRect(x: curX, y: curY, w: 1, h: cellH, color: curBg);
				ctx:fillRect(x: curX + cellW - 1, y: curY, w: 1, h: cellH, color: curBg);
			}
		}
	}

	local Function of Boolean is handleMouseEvent(ParsedEvent is pe, TerminalBuffer is buf){
		# Pointer motion -> SGR mouse move/drag when requested by child TUI
		if { pe:kind == 1 && buf:mouseTracking && (buf:mouseAnyEvent || mouseBtnDown) && containsPoint(x: pe:x, y: pe:y) } then {
			local Int is moveCode: if({ mouseBtnDown }, { 32 + lastMouseBtn }, { 35 });
			sendSgrMouse(btnCode: moveCode, px: pe:x, py: pe:y, release: false);
			return true;
		}

		# Pointer button press/release -> focus + SGR mouse reporting when enabled
		if { pe:kind == 2 && containsPoint(x: pe:x, y: pe:y) } then {
			if { pe:pressed } then { focused: true; }
			if { buf:mouseTracking } then {
				local Int is bCode: if({ pe:isLeftButton() }, { 0 }, { if({ pe:isRightButton() }, { 2 }, { 1 }) });
				if { pe:pressed } then {
					mouseBtnDown: true;
					lastMouseBtn: bCode;
					sendSgrMouse(btnCode: bCode, px: pe:x, py: pe:y, release: false);
				} else {
					mouseBtnDown: false;
					sendSgrMouse(btnCode: bCode, px: pe:x, py: pe:y, release: true);
				}
				return true;
			}
			if { pe:pressed } then { return true; }
		}

		# Mouse wheel / touchpad -> forward to child TUI when mouseTracking is active (otherwise ScrollView handles it)
		if { pe:kind == 3 && buf:mouseTracking && containsPoint(x: pe:x, y: pe:y) } then {
			if { pe:delta < 0 } then {
				sendSgrMouse(btnCode: 64, px: pe:x, py: pe:y, release: false);
				return true;
			}
			if { pe:delta > 0 } then {
				sendSgrMouse(btnCode: 65, px: pe:x, py: pe:y, release: false);
				return true;
			}
		}

		return false;
	}

	local Function of Boolean is handleTextInput(ParsedEvent is pe, TerminalBuffer is buf){
		if { !focused } then { return false; }
		if { KeyMod:hasCtrl(mods: pe:mods) || KeyMod:hasAlt(mods: pe:mods) } then { return false; }
		local String is ch: String:fromCodePoint(code: pe:codepoint);
		if { overwriteMode && !buf:inAltScreen } then {
			local Boolean is hasCharAhead: false;
			if { buf:cursorRow >= 0 && buf:cursorRow < buf:screen:length() } then {
				local Array of TerminalCell is rowArr: buf:screen:get(index: buf:cursorRow);
				local Int is ci: buf:cursorCol;
				while { ci < rowArr:length() && !hasCharAhead } {
					local String is cch: rowArr:get(index: ci):ch;
					if { cch != ' ' && cch != '' } then { hasCharAhead: true; }
					ci: ci + 1;
				}
			}
			if { hasCharAhead } then {
				local String is esc: String:fromCodePoint(code: 27);
				sendAndNotify(seq: "{{esc}}[3~{{ch}}");
				return true;
			}
		}
		sendAndNotify(seq: ch);
		return true;
	}

	local Function of Boolean is handleKeyPress(ParsedEvent is pe, TerminalBuffer is buf){
		if { !focused } then { return false; }
		local Boolean is ctrl: KeyMod:hasCtrl(mods: pe:mods);
		local Boolean is shift: KeyMod:hasShift(mods: pe:mods);
		local Boolean is alt: KeyMod:hasAlt(mods: pe:mods);
		local Int is kittyMod: 1 + (if({ shift }, { 1 }, { 0 })) + (if({ alt }, { 2 }, { 0 })) + (if({ ctrl }, { 4 }, { 0 }));
		local Boolean is kitty: buf:kittyKeyboardFlags > 0;
		local String is esc: String:fromCodePoint(code: 27);

		if { ctrl } then {
			if { pe:key == 61 || pe:key == 43 } then {
				local Function is fd: onFontDelta;
				fd(1.0);
				return true;
			}
			if { pe:key == 45 && !shift } then {
				local Function is fd: onFontDelta;
				fd(-1.0);
				return true;
			}
			if { pe:key == 48 } then {
				local Function is fr: onFontReset;
				fr();
				return true;
			}
			if { pe:key >= 1 && pe:key <= 26 } then {
				if { kitty } then {
					local Int is lc: 96 + pe:key;
					sendAndNotify(seq: "{{esc}}[{{lc}};{{kittyMod}}u");
				} else {
					sendAndNotify(seq: String:fromCodePoint(code: pe:key));
				}
				return true;
			}
			if { pe:key >= 97 && pe:key <= 122 } then {
				if { kitty } then {
					sendAndNotify(seq: "{{esc}}[{{pe:key}};{{kittyMod}}u");
				} else {
					sendAndNotify(seq: String:fromCodePoint(code: pe:key - 96));
				}
				return true;
			}
			if { pe:key >= 65 && pe:key <= 90 } then {
				local Int is lc: pe:key + 32;
				if { kitty } then {
					sendAndNotify(seq: "{{esc}}[{{lc}};{{kittyMod}}u");
				} else {
					sendAndNotify(seq: String:fromCodePoint(code: pe:key - 64));
				}
				return true;
			}
			if { pe:key >= 91 && pe:key <= 95 } then {
				if { kitty } then {
					sendAndNotify(seq: "{{esc}}[{{pe:key}};{{kittyMod}}u");
				} else {
					sendAndNotify(seq: String:fromCodePoint(code: pe:key - 64));
				}
				return true;
			}
		}

		if { alt && !ctrl && pe:key >= 32 && pe:key < 127 } then {
			if { kitty } then {
				sendAndNotify(seq: "{{esc}}[{{pe:key}};{{kittyMod}}u");
			} else {
				sendAndNotify(seq: "{{esc}}{{String:fromCodePoint(code: pe:key)}}");
			}
			return true;
		}

		local String is modPfx: if({ kittyMod > 1 }, { "1;{{kittyMod}}" }, { '' });
		local String is tildeMod: if({ kittyMod > 1 }, { ";{{kittyMod}}" }, { '' });
		local String is specialSeq: match(when: [
			{ KeyCode:isEnter(key: pe:key) }: { "\r" },
			{ pe:key == KeyCode:BACKSPACE }: {
				if({ kitty && kittyMod > 1 }, { "{{esc}}[127;{{kittyMod}}u" }, { String:fromCodePoint(code: if({ ctrl }, { 8 }, { 127 })) })
			},
			{ pe:key == KeyCode:TAB }: { if({ shift }, { "{{esc}}[Z" }, { "\t" }) },
			{ pe:key == KeyCode:ESC }: { esc },
			{ pe:key == KeyCode:UP }: { "{{esc}}[{{modPfx}}A" },
			{ pe:key == KeyCode:DOWN }: { "{{esc}}[{{modPfx}}B" },
			{ pe:key == KeyCode:RIGHT }: { "{{esc}}[{{modPfx}}C" },
			{ pe:key == KeyCode:LEFT }: { "{{esc}}[{{modPfx}}D" },
			{ pe:key == KeyCode:HOME }: { "{{esc}}[{{modPfx}}H" },
			{ pe:key == KeyCode:END }: { "{{esc}}[{{modPfx}}F" },
			{ pe:key == KeyCode:DELETE }: { "{{esc}}[3{{tildeMod}}~" },
			{ pe:key == KeyCode:PAGE_UP }: { "{{esc}}[5{{tildeMod}}~" },
			{ pe:key == KeyCode:PAGE_DOWN }: { "{{esc}}[6{{tildeMod}}~" },
			else: { '' }
		]);
		if { specialSeq != '' } then {
			sendAndNotify(seq: specialSeq);
			return true;
		}
		return false;
	}

	## Handles SGR mouse reporting (for TUI apps like theoedit) and keyboard forwarding to the PTY.
	replace Function of Boolean is onEvent(InputEvent is ev){
		local ParsedEvent is pe: ParsedEvent:from(ev: ev);
		local TerminalBuffer is buf: session:getBuffer();

		if { handleMouseEvent(pe: pe, buf: buf) } then { return true; }
		if { pe:kind == 5 && pe:codepoint >= 32 } then {
			return handleTextInput(pe: pe, buf: buf);
		}
		if { pe:kind == 4 && pe:pressed } then {
			return handleKeyPress(pe: pe, buf: buf);
		}
		return false;
	}
}
