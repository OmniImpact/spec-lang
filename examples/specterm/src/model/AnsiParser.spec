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
			match(on: state, when: [
				AnsiParseState:NORMAL: {
					match(when: [
						{ cp == 27 }: { state: AnsiParseState:ESC; },
						{ cp == 13 }: { buf:carriageReturn(); },
						{ cp == 10 }: { buf:newline(); },
						{ cp == 8 }: { buf:backspace(); },
						{ cp == 9 }: { buf:tab(); },
						{ cp < 32 || cp == 127 }: {},
						else: { buf:putChar(ch: data:substring(start: i, end: i + step)); }
					]);
				},
				AnsiParseState:ESC: {
					match(when: [
						{ cp == 91 }: { state: AnsiParseState:CSI; csiBuf: ''; },
						{ cp == 93 }: { state: AnsiParseState:OSC; oscBuf: ''; },
						{ cp == 40 || cp == 41 || cp == 42 || cp == 43 || cp == 35 }: {
							state: AnsiParseState:ESC_INTERMEDIATE;
						},
						{ cp == 55 }: { buf:saveCursor(); state: AnsiParseState:NORMAL; },
						{ cp == 56 }: { buf:restoreCursor(); state: AnsiParseState:NORMAL; },
						else: { state: AnsiParseState:NORMAL; }
					]);
				},
				AnsiParseState:ESC_INTERMEDIATE: {
					state: AnsiParseState:NORMAL;
				},
				AnsiParseState:CSI: {
					if({ cp >= 64 && cp <= 126 }, {
						dispatchCsi(paramsRaw: csiBuf, finalByte: cp, buf: buf);
						state: AnsiParseState:NORMAL;
						csiBuf: '';
					}, {
						csiBuf: "{{csiBuf}}{{data:substring(start: i, end: i + step)}}";
					});
				},
				AnsiParseState:OSC: {
					match(when: [
						{ cp == 7 }: {
							dispatchOsc(raw: oscBuf, buf: buf);
							state: AnsiParseState:NORMAL;
							oscBuf: '';
						},
						{ cp == 27 }: { state: AnsiParseState:OSC_ESC; },
						else: { oscBuf: "{{oscBuf}}{{data:substring(start: i, end: i + step)}}"; }
					]);
				},
				AnsiParseState:OSC_ESC: {
					if({ cp == 92 }, { dispatchOsc(raw: oscBuf, buf: buf); });
					state: AnsiParseState:NORMAL;
					oscBuf: '';
				}
			]);
			i: i + step;
		});
	}

	local Function of Int is utf8ByteLen(Int is cp){
		return match(when: [
			{ cp < 0x80 }: { 1 },
			{ cp < 0x800 }: { 2 },
			{ cp < 0x10000 }: { 3 },
			else: { 4 }
		]);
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
		times(count: parts:length(), worker: local Function(Int is i){
			nums:add(item: parts:get(index: i):parseInt(default: 0));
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
			match(when: [
				{ p0 == 25 }: { buf:cursorVisible: enable; },
				{ p0 == 1049 || p0 == 47 }: {
					if({ enable }, { buf:enterAltScreen(); }, { buf:leaveAltScreen(); });
				},
				{ p0 == 1000 || p0 == 1002 }: { buf:mouseTracking: enable; },
				{ p0 == 1003 }: {
					buf:mouseTracking: enable;
					buf:mouseAnyEvent: enable;
				},
				{ p0 == 1006 }: { buf:mouseSgr: enable; },
				else: {}
			]);
			return;
		});

		local Int is count: if({ p0 > 0 }, { p0 }, { 1 });
		match(when: [
			{ finalByte == 104 && p0 == 4 }: { buf:insertMode: true; },
			{ finalByte == 108 && p0 == 4 }: { buf:insertMode: false; },
			{ finalByte == 109 }: { applySgr(nums: nums, buf: buf); },
			{ finalByte == 64 }: { buf:insertChars(count: count); },
			{ finalByte == 80 }: { buf:deleteChars(count: count); },
			{ finalByte == 88 }: { buf:eraseChars(count: count); },
			{ finalByte == 76 }: { buf:insertLines(count: count); },
			{ finalByte == 77 }: { buf:deleteLines(count: count); },
			{ finalByte == 65 }: { buf:moveCursorRel(dRow: -count, dCol: 0); },
			{ finalByte == 66 }: { buf:moveCursorRel(dRow: count, dCol: 0); },
			{ finalByte == 67 }: { buf:moveCursorRel(dRow: 0, dCol: count); },
			{ finalByte == 68 }: { buf:moveCursorRel(dRow: 0, dCol: -count); },
			{ finalByte == 71 }: { buf:moveCursor(row: buf:cursorRow, col: if({ p0 > 0 }, { p0 - 1 }, { 0 })); },
			{ finalByte == 100 }: { buf:moveCursor(row: if({ p0 > 0 }, { p0 - 1 }, { 0 }), col: buf:cursorCol); },
			{ finalByte == 72 || finalByte == 102 }: {
				buf:moveCursor(
					row: if({ p0 > 0 }, { p0 - 1 }, { 0 }),
					col: if({ p1 > 0 }, { p1 - 1 }, { 0 })
				);
			},
			{ finalByte == 74 }: { buf:eraseDisplay(mode: p0); },
			{ finalByte == 75 }: { buf:eraseLine(mode: p0); },
			{ finalByte == 115 }: { buf:saveCursor(); },
			{ finalByte == 117 }: { buf:restoreCursor(); },
			{ finalByte == 83 }: { repeat(count: count, worker: { buf:scrollUp(); }); },
			else: {}
		]);
	}

	local Function of Int is applyOneSgr(Array of Int is nums, Int is idx, TerminalBuffer is buf){
		local Int is code: nums:get(index: idx);
		return match(when: [
			{ code == 0 }: { buf:resetAttributes(); 1 },
			{ code == 1 }: { buf:curBold: true; 1 },
			{ code == 2 }: { buf:curDim: true; 1 },
			{ code == 22 }: { buf:curBold: false; buf:curDim: false; 1 },
			{ code == 7 }: { buf:curInverse: true; 1 },
			{ code == 27 }: { buf:curInverse: false; 1 },
			{ code >= 30 && code <= 37 }: { buf:curHasFg: true; buf:curFg: palette:ansi16(idx: code - 30); 1 },
			{ code == 39 }: { buf:curHasFg: false; 1 },
			{ code >= 40 && code <= 47 }: { buf:curHasBg: true; buf:curBg: palette:ansi16(idx: code - 40); 1 },
			{ code == 49 }: { buf:curHasBg: false; 1 },
			{ code >= 90 && code <= 97 }: { buf:curHasFg: true; buf:curFg: palette:ansi16(idx: code - 90 + 8); 1 },
			{ code >= 100 && code <= 107 }: { buf:curHasBg: true; buf:curBg: palette:ansi16(idx: code - 100 + 8); 1 },
			{ (code == 38 || code == 48) && idx + 2 < nums:length() && nums:get(index: idx + 1) == 5 }: {
				local Int is c256: palette:color256(code: nums:get(index: idx + 2));
				if({ code == 38 }, { buf:curHasFg: true; buf:curFg: c256; }, { buf:curHasBg: true; buf:curBg: c256; });
				3
			},
			{ (code == 38 || code == 48) && idx + 4 < nums:length() && nums:get(index: idx + 1) == 2 }: {
				local Int is crgb: palette:packRgb(
					r: nums:get(index: idx + 2),
					g: nums:get(index: idx + 3),
					b: nums:get(index: idx + 4)
				);
				if({ code == 38 }, { buf:curHasFg: true; buf:curFg: crgb; }, { buf:curHasBg: true; buf:curBg: crgb; });
				5
			},
			else: { 1 }
		]);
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
