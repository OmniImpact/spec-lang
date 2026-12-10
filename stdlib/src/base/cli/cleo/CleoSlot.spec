#! Package base:cli:cleo
#! Typed row/block handle inside a CleoSection.

Class is CleoSlot{
	replace [String] is namespace: ['base', 'cli', 'cleo'];

	merge [[String]] is using: [
		['base', 'cli', 'cleo', [CleoColor, CleoImage, CleoSlotKind, CleoSurfaceState, CleoText, ThrobberShape, ThrobberEffect]],
		['base', 'cli', 'cleo', as CleoColor()],
		['base', 'cli', 'cleo', as CleoText()],
		['base', 'struct', Array],
		['base', 'math', as Math()],
		['base', 'sys', as Ansi()]
	];

	Int is id: 0;
	CleoSlotKind is kind: CleoSlotKind:LINE;
	CleoSurfaceState is state: ();
	Boolean is removed: false;

	String is text: '';
	String is rightText: '';
	CleoColor is fgColor: CleoColor:default();
	CleoColor is bgColor: CleoColor:default();
	Boolean is bold: false;
	# Wrap (never truncate) overlong text at render time for diagnostic output.
	Boolean is wrap: false;

	# Throbber state
	Array of String is frames: Array(['⠋', '⠙', '⠹', '⠸', '⠼', '⠴', '⠦', '⠧', '⠇', '⠏']);
	ThrobberShape is shape: ThrobberShape:DOT;
	ThrobberEffect is effect: ThrobberEffect:BLINK;
	Array of CleoColor is palette: Array();
	Boolean is queued: false;
	Boolean is resolved: false;
	String is badge: '';

	# Two-stage overlaid progress state
	Float is stage1: 0.0;
	Float is stage2: 0.0;
	CleoColor is stage1Color: CleoColor:ansi(code: 252);
	CleoColor is stage2Color: CleoColor:ansi(code: 243);
	CleoColor is trackColor: CleoColor:ansi(code: 236);
	Boolean is showTwoStagePercent: true;

	# Image / multi-line block state
	CleoImage is image: (pixelWidth: 0, pixelHeight: 0);
	Array of String is asciiLines: Array();

	## Initializes a [CleoSlot] with [id], [kind], and owning [state].
	replace Function is init(Int is id: 0, CleoSlotKind is kind: CleoSlotKind:LINE, CleoSurfaceState is state: ()){
		:id: id;
		:kind: kind;
		:state: state;
	}

	## Updates the primary and optional right-aligned text on this slot.
	## @param text: New primary text.
	## @param rightText: New right-aligned text (preserves existing [rightText] when empty).
	Function is update(String is text, String is rightText: ''){
		state:sync(action: {
			:text: text;
			if { rightText != '' } then { :rightText: rightText; }
			state:markDirty();
		});
	}

	## Sets the foreground color of this slot.
	Function is setColor(CleoColor is color){
		state:sync(action: {
			fgColor: color;
			state:markDirty();
		});
	}

	## Resolves a throbber slot with a static [badge], [text], and optional [color]/[rightText].
	## @param badge: Completion badge (e.g. `'✔'` or `'✘'`).
	## @param text: Final status text.
	## @param color: Optional foreground color override.
	## @param rightText: Optional right-aligned text (preserves existing when empty).
	Function is resolve(String is badge, String is text, CleoColor is color: CleoColor:default(), String is rightText: ''){
		state:sync(action: {
			queued: false;
			resolved: true;
			:badge: badge;
			:text: text;
			if { rightText != '' } then { :rightText: rightText; }
			if { color:isSet() } then { fgColor: color; }
			state:markDirty();
		});
	}

	## Reopens a resolved or queued throbber slot back into its active animation state.
	Function is reopen(String is text, CleoColor is color: CleoColor:default(), String is rightText: ''){
		state:sync(action: {
			queued: false;
			resolved: false;
			badge: '';
			:text: text;
			if { rightText != '' } then { :rightText: rightText; }
			if { color:isSet() } then { fgColor: color; }
			state:markDirty();
		});
	}

	## Updates the label and two-stage fractions (`0.0`..`1.0`) of a progress slot.
	## @param text: Updated progress label.
	## @param stage1: Primary progress fraction (`0.0`..`1.0`).
	## @param stage2: Secondary overlaid progress fraction (`0.0`..`1.0`).
	## @param rightText: Optional right-aligned text override.
	Function is updateProgress(String is text, Float is stage1, Float is stage2: 0.0, String is rightText: ''){
		state:sync(action: {
			:text: text;
			:stage1: stage1;
			:stage2: stage2;
			if { rightText != '' } then { :rightText: rightText; }
			state:markDirty();
		});
	}

	## Replaces the pixel canvas of an image slot.
	Function is updateImage(CleoImage is image){
		state:sync(action: {
			:image: image;
			state:markDirty();
		});
	}

	## Marks this slot for removal from its parent section.
	Function is remove(){
		state:sync(action: {
			removed: true;
			state:markDirty();
		});
	}

	## Returns the "on" glyph for a shape throbber.
	Function of String is shapeOnGlyph(ThrobberShape is sh){
		return match(on: sh, when: [
			CIRCLE_DOT: { '◉' },
			DIAMOND:    { '◆' },
			SQUARE:     { '■' },
			STAR:       { '★' },
			TRIANGLE:   { '▲' },
			ASCII_DOT:  { '*' },
			else:       { '●' }
		]);
	}

	## Returns the "off" / queued glyph for a shape throbber.
	Function of String is shapeOffGlyph(ThrobberShape is sh){
		return match(on: sh, when: [
			[CIRCLE, CIRCLE_DOT]: { '○' },
			DIAMOND:  { '◇' },
			SQUARE:   { '□' },
			STAR:     { '☆' },
			TRIANGLE: { '△' },
			else:     { ' ' }
		]);
	}

	## Computes the animated or resolved prefix glyph for throbber slots.
	Function of String is effectivePrefix(Int is tick, CleoColor is fallbackFg){
		if { kind != CleoSlotKind:THROBBER && kind != CleoSlotKind:SHAPE_THROBBER } then {
			return '';
		}
		if { resolved } then {
			local CleoColor is c: if({ fgColor:isSet() }, { fgColor }, { fallbackFg });
			return c:fgSeq() . badge . Ansi:reset() . ' ';
		}
		if { queued } then {
			local CleoColor is c: if({ fgColor:isSet() }, { fgColor }, { fallbackFg });
			return c:fgSeq() . shapeOffGlyph(sh: shape) . Ansi:reset() . ' ';
		}
		if { kind == CleoSlotKind:THROBBER } then {
			local Int is n: frames:length();
			local String is f: if({ n > 0 }, { frames:get(index: tick % n, default: '*') }, { '*' });
			local CleoColor is c: if({ fgColor:isSet() }, { fgColor }, { fallbackFg });
			return c:fgSeq() . f . Ansi:reset() . ' ';
		}
		local String is glyph: shapeOnGlyph(sh: shape);
		if { effect == ThrobberEffect:BLINK || effect == ThrobberEffect:BLINK_AND_COLOR } then {
			if { (tick % 2) == 1 } then {
				glyph: shapeOffGlyph(sh: shape);
			}
		}
		local CleoColor is activeColor: if({ fgColor:isSet() }, { fgColor }, { fallbackFg });
		if { (effect == ThrobberEffect:COLOR_CYCLE || effect == ThrobberEffect:BLINK_AND_COLOR) && palette:length() > 0 } then {
			activeColor: palette:get(index: tick % palette:length(), default: activeColor);
		}
		return activeColor:fgSeq() . glyph . Ansi:reset() . ' ';
	}

	## Pads and styles a single inner row to [innerW] columns.
	Function of String is styleLine(String is raw, Int is innerW, CleoColor is secFg, CleoColor is secBg){
		local CleoColor is effFg: if({ fgColor:isSet() }, { fgColor }, { secFg });
		local CleoColor is effBg: if({ bgColor:isSet() }, { bgColor }, { secBg });
		local String is padded: CleoText:padRight(text: raw, width: innerW);
		local String is prefix: '';
		if { effBg:isSet() } then { prefix: prefix . effBg:bgSeq(); }
		if { effFg:isSet() } then { prefix: prefix . effFg:fgSeq(); }
		if { bold } then { prefix: prefix . Ansi:bold(); }
		if { prefix == '' } then {
			return padded;
		}
		local String is patched: padded:replaceAll(search: Ansi:reset(), replacement: Ansi:reset() . prefix);
		return prefix . patched . Ansi:reset();
	}

	## Formats a single row with optional right-aligned text within [innerW].
	Function of String is formatRowWithRight(String is leftPart, String is rightPart, Int is innerW){
		if { rightPart == '' } then {
			return leftPart;
		}
		local Int is rw: CleoText:displayWidth(text: rightPart);
		local Int is lw: CleoText:displayWidth(text: leftPart);
		if { lw + 1 + rw <= innerW } then {
			return leftPart . CleoText:repeatStr(s: ' ', count: innerW - lw - rw) . rightPart;
		}
		local Int is avail: innerW - rw - 1;
		if { avail > 0 } then {
			return CleoText:padRight(text: leftPart, width: avail) . ' ' . rightPart;
		}
		return leftPart;
	}

	## Renders all inner rows for this slot at width [innerW] and animation [tick].
	Function of Array of String is renderInnerLines(Int is innerW, CleoColor is secFg, CleoColor is secBg, Int is tick){
		local Array of String is out: Array();
		return match(on: kind, when: [
			[CleoSlotKind:LINE, CleoSlotKind:THROBBER, CleoSlotKind:SHAPE_THROBBER]: {
				local String is pfx: effectivePrefix(tick: tick, fallbackFg: secFg);
				if { wrap && rightText == '' && pfx == '' } then {
					local Array of String is wrapped: CleoText:wrap(text: text, maxCols: innerW);
					times wrapped:length() { (Int is wi)
						out:add(item: styleLine(raw: wrapped:get(index: wi, default: ''), innerW: innerW, secFg: secFg, secBg: secBg));
					}
					return out;
				}
				local String is combined: formatRowWithRight(leftPart: pfx . text, rightPart: rightText, innerW: innerW);
				out:add(item: styleLine(raw: combined, innerW: innerW, secFg: secFg, secBg: secBg));
				return out;
			},
			CleoSlotKind:PROGRESS: {
				if { text != '' } then {
					local String is header: formatRowWithRight(leftPart: text, rightPart: rightText, innerW: innerW);
					out:add(item: styleLine(raw: header, innerW: innerW, secFg: secFg, secBg: secBg));
				}
				local Float is s1: Math:clamp01(val: stage1);
				local Float is s2: Math:clamp(val: stage2, minVal: s1, maxVal: 1.0);
				local Int is p1: ((s1 * 100.0) + 0.5) as Int;
				local Int is p2: ((s2 * 100.0) + 0.5) as Int;
				local String is pctLabel: if({ showTwoStagePercent }, { "  {{p1}}% ({{p2}}%)" }, { "  {{p1}}%" });
				local Int is labelW: CleoText:displayWidth(text: pctLabel);
				local Int is barW: Math:max(a: innerW - labelW, b: 4);
				local Int is c1: Math:min(a: ((s1 * (barW as Float)) + 0.5) as Int, b: barW);
				local Int is c2: Math:clamp(val: ((s2 * (barW as Float)) + 0.5) as Int, minVal: c1, maxVal: barW);
				local Int is c3: barW - c2;

				local String is bar: '';
				if { c1 > 0 } then { bar: bar . stage1Color:fgSeq() . CleoText:repeatStr(s: '█', count: c1) . Ansi:reset(); }
				if { (c2 - c1) > 0 } then { bar: bar . stage2Color:fgSeq() . CleoText:repeatStr(s: '▓', count: c2 - c1) . Ansi:reset(); }
				if { c3 > 0 } then { bar: bar . trackColor:fgSeq() . CleoText:repeatStr(s: '░', count: c3) . Ansi:reset(); }
				bar: bar . pctLabel;
				out:add(item: styleLine(raw: bar, innerW: innerW, secFg: secFg, secBg: secBg));
				return out;
			},
			CleoSlotKind:IMAGE: {
				image:renderLines():each(action: local Function(String is row){
					out:add(item: styleLine(raw: row, innerW: innerW, secFg: secFg, secBg: secBg));
				});
				return out;
			},
			CleoSlotKind:ASCII: {
				asciiLines:each(action: local Function(String is row){
					out:add(item: styleLine(raw: row, innerW: innerW, secFg: secFg, secBg: secBg));
				});
				return out;
			}
		]);
	}
}
