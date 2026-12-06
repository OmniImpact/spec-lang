#! Package specterm:model
#! Stateful VT100/ANSI escape sequence parser feeding a [TerminalBuffer].

Class is AnsiParser{
	replace [String] is namespace: ['specterm', 'model'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['specterm', 'model', [AnsiParseState, TerminalBuffer, TerminalPalette]]
	];

	AnsiParseState is state: AnsiParseState:NORMAL;
	TerminalPalette is palette: TerminalPalette();
	String is csiBuf: '';
	String is oscBuf: '';
	String is utf8Pending: '';

	## Feeds a UTF-8 output [chunk] from the PTY into [buf], buffering incomplete trailing UTF-8 bytes across calls.
	Function is feed(String is chunk, TerminalBuffer is buf){
		local String is data: if({ utf8Pending != '' }, { "{{utf8Pending}}{{chunk}}" }, { chunk });
		utf8Pending: '';
		local Int is i: 0;
		local Int is n: data:length();
		while({ i < n }, {
			local Int is cp: data:codePointAt(byteIndex: i);
			local Int is step: utf8ByteLen(cp: cp);
			if({ i + step > n }, {
				utf8Pending: data:substring(start: i, end: n);
				return;
			});
			if({ state == AnsiParseState:NORMAL }, {
				if({ cp == 27 }, {
					state: AnsiParseState:ESC;
					i: i + 1;
				}, {
					if({ cp == 13 }, {
						buf:carriageReturn();
						i: i + 1;
					}, {
						if({ cp == 10 }, {
							buf:newline();
							i: i + 1;
						}, {
							if({ cp == 8 }, {
								buf:backspace();
								i: i + 1;
							}, {
								if({ cp == 9 }, {
									buf:tab();
									i: i + 1;
								}, {
									if({ cp < 32 || cp == 127 }, {
										i: i + 1;
									}, {
										buf:putChar(ch: data:substring(start: i, end: i + step));
										i: i + step;
									});
								});
							});
						});
					});
				});
			}, {
				if({ state == AnsiParseState:ESC }, {
					if({ cp == 91 }, {
						state: AnsiParseState:CSI;
						csiBuf: '';
					}, {
						if({ cp == 93 }, {
							state: AnsiParseState:OSC;
							oscBuf: '';
						}, {
							if({ cp == 40 || cp == 41 || cp == 42 || cp == 43 || cp == 35 }, {
								state: AnsiParseState:ESC_INTERMEDIATE;
							}, {
								if({ cp == 55 }, { buf:saveCursor(); });
								if({ cp == 56 }, { buf:restoreCursor(); });
								state: AnsiParseState:NORMAL;
							});
						});
					});
					i: i + step;
				}, {
					if({ state == AnsiParseState:ESC_INTERMEDIATE }, {
						state: AnsiParseState:NORMAL;
						i: i + step;
					}, {
						if({ state == AnsiParseState:CSI }, {
							if({ cp >= 64 && cp <= 126 }, {
								dispatchCsi(paramsRaw: csiBuf, finalByte: cp, buf: buf);
								state: AnsiParseState:NORMAL;
								csiBuf: '';
							}, {
								csiBuf: "{{csiBuf}}{{data:substring(start: i, end: i + step)}}";
							});
							i: i + step;
						}, {
							if({ state == AnsiParseState:OSC }, {
								if({ cp == 7 }, {
									dispatchOsc(raw: oscBuf, buf: buf);
									state: AnsiParseState:NORMAL;
									oscBuf: '';
								}, {
									if({ cp == 27 }, {
										state: AnsiParseState:OSC_ESC;
									}, {
										oscBuf: "{{oscBuf}}{{data:substring(start: i, end: i + step)}}";
									});
								});
								i: i + step;
							}, {
								# OSC_ESC: expect '\' (92) as ST
								if({ cp == 92 }, {
									dispatchOsc(raw: oscBuf, buf: buf);
								});
								state: AnsiParseState:NORMAL;
								oscBuf: '';
								i: i + step;
							});
						});
					});
				});
			});
		});
	}

	local Function of Int is utf8ByteLen(Int is cp){
		if({ cp < 0x80 }, { return 1; });
		if({ cp < 0x800 }, { return 2; });
		if({ cp < 0x10000 }, { return 3; });
		return 4;
	}

	local Function is dispatchOsc(String is raw, TerminalBuffer is buf){
		local Int is semi: raw:indexOf(search: ';');
		if({ semi <= 0 }, { return; });
		local String is code: raw:substring(start: 0, end: semi);
		if({ code == '0' || code == '2' }, {
			buf:title: raw:substring(start: semi + 1, end: raw:length());
		});
	}

	local Function of Array of Int is parseCsiInts(String is s){
		local Array of Int is nums: Array();
		if({ s == '' }, { return nums; });
		local Array of String is parts: s:split(delimiter: ';');
		local Int is i: 0;
		while({ i < parts:length() }, {
			nums:add(item: parts:get(index: i):parseInt(default: 0));
			i: i + 1;
		});
		return nums;
	}

	local Function is dispatchCsi(String is paramsRaw, Int is finalByte, TerminalBuffer is buf){
		# Kitty keyboard protocol: CSI > flags u (push/enable), CSI < u (pop/disable)
		if({ finalByte == 117 && paramsRaw:startsWith(prefix: '>') }, {
			local String is flagStr: paramsRaw:substring(start: 1, end: paramsRaw:length());
			local Int is flags: flagStr:parseInt(default: 1);
			buf:kittyKeyboardFlags: if({ flags > 0 }, { flags }, { 1 });
			return;
		});
		if({ finalByte == 117 && paramsRaw:startsWith(prefix: '<') }, {
			buf:kittyKeyboardFlags: 0;
			return;
		});

		local Boolean is priv: paramsRaw:startsWith(prefix: '?');
		local String is clean: if({ priv }, { paramsRaw:substring(start: 1, end: paramsRaw:length()) }, { paramsRaw });
		local Array of Int is nums: parseCsiInts(s: clean);
		local Int is p0: if({ nums:length() > 0 }, { nums:get(index: 0) }, { 0 });
		local Int is p1: if({ nums:length() > 1 }, { nums:get(index: 1) }, { 0 });

		# Private modes (?25h/?25l cursor, ?1049h/?1049l & ?47h/?47l alt screen, ?1000/?1002/?1003/?1006 mouse)
		if({ priv }, {
			local Boolean is enable: finalByte == 104;
			local Boolean is disable: finalByte == 108;
			if({ !enable && !disable }, { return; });
			if({ p0 == 25 }, { buf:cursorVisible: enable; });
			if({ p0 == 1049 || p0 == 47 }, {
				if({ enable }, { buf:enterAltScreen(); }, { buf:leaveAltScreen(); });
			});
			if({ p0 == 1000 || p0 == 1002 }, { buf:mouseTracking: enable; });
			if({ p0 == 1003 }, {
				buf:mouseTracking: enable;
				buf:mouseAnyEvent: enable;
			});
			if({ p0 == 1006 }, { buf:mouseSgr: enable; });
			return;
		});

		# Standard modes (4h / 4l insert/replace mode)
		if({ finalByte == 104 && p0 == 4 }, {
			buf:insertMode: true;
			return;
		});
		if({ finalByte == 108 && p0 == 4 }, {
			buf:insertMode: false;
			return;
		});

		# 'm' (109): SGR graphics rendition
		if({ finalByte == 109 }, {
			applySgr(nums: nums, buf: buf);
			return;
		});
		# '@' (64): Insert Characters (ICH)
		if({ finalByte == 64 }, {
			buf:insertChars(count: if({ p0 > 0 }, { p0 }, { 1 }));
			return;
		});
		# 'P' (80): Delete Characters (DCH)
		if({ finalByte == 80 }, {
			buf:deleteChars(count: if({ p0 > 0 }, { p0 }, { 1 }));
			return;
		});
		# 'X' (88): Erase Characters (ECH)
		if({ finalByte == 88 }, {
			buf:eraseChars(count: if({ p0 > 0 }, { p0 }, { 1 }));
			return;
		});
		# 'L' (76): Insert Lines (IL)
		if({ finalByte == 76 }, {
			buf:insertLines(count: if({ p0 > 0 }, { p0 }, { 1 }));
			return;
		});
		# 'M' (77): Delete Lines (DL)
		if({ finalByte == 77 }, {
			buf:deleteLines(count: if({ p0 > 0 }, { p0 }, { 1 }));
			return;
		});
		# 'A' (65): Cursor Up
		if({ finalByte == 65 }, {
			local Int is nUp: if({ p0 > 0 }, { p0 }, { 1 });
			buf:moveCursorRel(dRow: -nUp, dCol: 0);
			return;
		});
		# 'B' (66): Cursor Down
		if({ finalByte == 66 }, {
			local Int is nDn: if({ p0 > 0 }, { p0 }, { 1 });
			buf:moveCursorRel(dRow: nDn, dCol: 0);
			return;
		});
		# 'C' (67): Cursor Forward
		if({ finalByte == 67 }, {
			local Int is nFwd: if({ p0 > 0 }, { p0 }, { 1 });
			buf:moveCursorRel(dRow: 0, dCol: nFwd);
			return;
		});
		# 'D' (68): Cursor Back
		if({ finalByte == 68 }, {
			local Int is nBack: if({ p0 > 0 }, { p0 }, { 1 });
			buf:moveCursorRel(dRow: 0, dCol: -nBack);
			return;
		});
		# 'G' (71): Cursor Horizontal Absolute (1-based)
		if({ finalByte == 71 }, {
			local Int is targetCol: if({ p0 > 0 }, { p0 - 1 }, { 0 });
			buf:moveCursor(row: buf:cursorRow, col: targetCol);
			return;
		});
		# 'd' (100): Line Position Absolute (VPA, 1-based)
		if({ finalByte == 100 }, {
			local Int is targetRow: if({ p0 > 0 }, { p0 - 1 }, { 0 });
			buf:moveCursor(row: targetRow, col: buf:cursorCol);
			return;
		});
		# 'H' (72) or 'f' (102): Cursor Position (1-based row;col)
		if({ finalByte == 72 || finalByte == 102 }, {
			local Int is targetRow: if({ p0 > 0 }, { p0 - 1 }, { 0 });
			local Int is targetCol: if({ p1 > 0 }, { p1 - 1 }, { 0 });
			buf:moveCursor(row: targetRow, col: targetCol);
			return;
		});
		# 'J' (74): Erase in Display
		if({ finalByte == 74 }, {
			buf:eraseDisplay(mode: p0);
			return;
		});
		# 'K' (75): Erase in Line
		if({ finalByte == 75 }, {
			buf:eraseLine(mode: p0);
			return;
		});
		# 's' (115): Save cursor; 'u' (117): Restore cursor
		if({ finalByte == 115 }, {
			buf:saveCursor();
			return;
		});
		if({ finalByte == 117 }, {
			buf:restoreCursor();
			return;
		});
		# 'S' (83): Scroll Up
		if({ finalByte == 83 }, {
			local Int is count: if({ p0 > 0 }, { p0 }, { 1 });
			local Int is si: 0;
			while({ si < count }, {
				buf:scrollUp();
				si: si + 1;
			});
		});
	}

	local Function of Int is applyOneSgr(Array of Int is nums, Int is idx, TerminalBuffer is buf){
		local Int is code: nums:get(index: idx);
		if({ code == 0 }, { buf:resetAttributes(); return 1; });
		if({ code == 1 }, { buf:curBold: true; return 1; });
		if({ code == 2 }, { buf:curDim: true; return 1; });
		if({ code == 22 }, { buf:curBold: false; buf:curDim: false; return 1; });
		if({ code == 7 }, { buf:curInverse: true; return 1; });
		if({ code == 27 }, { buf:curInverse: false; return 1; });
		if({ code >= 30 && code <= 37 }, { buf:curHasFg: true; buf:curFg: palette:ansi16(idx: code - 30); return 1; });
		if({ code == 39 }, { buf:curHasFg: false; return 1; });
		if({ code >= 40 && code <= 47 }, { buf:curHasBg: true; buf:curBg: palette:ansi16(idx: code - 40); return 1; });
		if({ code == 49 }, { buf:curHasBg: false; return 1; });
		if({ code >= 90 && code <= 97 }, { buf:curHasFg: true; buf:curFg: palette:ansi16(idx: code - 90 + 8); return 1; });
		if({ code >= 100 && code <= 107 }, { buf:curHasBg: true; buf:curBg: palette:ansi16(idx: code - 100 + 8); return 1; });
		if({ (code == 38 || code == 48) && idx + 1 < nums:length() }, {
			local Int is mode: nums:get(index: idx + 1);
			if({ mode == 5 && idx + 2 < nums:length() }, {
				local Int is c256: palette:color256(code: nums:get(index: idx + 2));
				if({ code == 38 }, { buf:curHasFg: true; buf:curFg: c256; }, { buf:curHasBg: true; buf:curBg: c256; });
				return 3;
			});
			if({ mode == 2 && idx + 4 < nums:length() }, {
				local Int is crgb: palette:packRgb(
					r: nums:get(index: idx + 2),
					g: nums:get(index: idx + 3),
					b: nums:get(index: idx + 4)
				);
				if({ code == 38 }, { buf:curHasFg: true; buf:curFg: crgb; }, { buf:curHasBg: true; buf:curBg: crgb; });
				return 5;
			});
		});
		return 1;
	}

	local Function is applySgr(Array of Int is nums, TerminalBuffer is buf){
		if({ nums:length() == 0 }, {
			buf:resetAttributes();
			return;
		});
		local Int is i: 0;
		while({ i < nums:length() }, {
			i: i + applyOneSgr(nums: nums, idx: i, buf: buf);
		});
	}
}
