#! Package specdraw:util
#! Shared text measurement, word-wrapping, and alignment helpers for [ShapeKind:TEXT] and [ShapeKind:TEXT_BOX].

## Computes wrapped lines, point-text bounds, and aligned coordinates for text shapes.
Class is TextLayoutUtil{
	replace [String] is namespace: ['specdraw', 'util'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'fabric', DrawContext],
		['specdraw', 'model', [DrawShape, DrawTextAlign, ShapeKind]]
	];

	## Returns line height in document pixels for [s].
	held Function of Int is lineHeightPx(DrawShape is s){
		local Int is fs: if({ s:fontSize > 4 }, { s:fontSize }, { 4 });
		local Int is lh: ((fs as Float) * 1.25 + 0.5) as Int;
		return if({ lh > fs }, { lh }, { fs });
	}

	## Measures [text] width using [ctx] when [hasCtx] is true, else a proportional fallback estimate.
	held Function of Int is measureWidth(DrawContext is ctx, Boolean is hasCtx, DrawShape is s, String is text){
		if { text:length() == 0 } then { return 0; }
		local Int is fs: if({ s:fontSize > 4 }, { s:fontSize }, { 4 });
		if { hasCtx } then {
			return ctx:measureTextWidth(
				text: text, pixelHeight: fs, bold: s:textBold, italic: s:textItalic, mono: s:textMono
			);
		}
		return ((text:length() as Float) * (fs as Float) * 0.58 + 0.5) as Int;
	}

	## Splits and (for `TEXT_BOX`) word-wraps [s:textContent] into display lines.
	held Function of Array of String is layoutLines(DrawContext is ctx, Boolean is hasCtx, DrawShape is s){
		local Array of String is paragraphs: s:textContent:split(delimiter: "\n");
		if { s:kind != ShapeKind:TEXT_BOX || s:w <= 8 } then {
			return paragraphs;
		}
		local Array of String is out: Array();
		local Int is maxW: s:w;
		paragraphs:each(action: local Function(String is para){
			if { para:length() == 0 } then {
				out:add(item: '');
				return;
			}
			local Array of String is words: para:split(delimiter: ' ');
			local String is cur: '';
			words:each(action: local Function(String is w){
				local String is cand: if({ cur:length() == 0 }, { w }, { "{{cur}} {{w}}" });
				if { cur:length() == 0 || TextLayoutUtil:measureWidth(ctx: ctx, hasCtx: hasCtx, s: s, text: cand) <= maxW } then {
					cur: cand;
				} else {
					out:add(item: cur);
					cur: w;
				}
			});
			out:add(item: cur);
		});
		return out;
	}

	## Updates [s:w] and [s:h] to tightly fit point-text content when [s:kind] is `TEXT`.
	held Function is syncPointTextBounds(DrawContext is ctx, Boolean is hasCtx, DrawShape is s){
		if { s:kind != ShapeKind:TEXT } then { return; }
		local Array of String is lines: s:textContent:split(delimiter: "\n");
		local Int is maxW: 16;
		lines:each(action: local Function(String is lineStr){
			local Int is lw: TextLayoutUtil:measureWidth(ctx: ctx, hasCtx: hasCtx, s: s, text: lineStr);
			if { lw > maxW } then { maxW: lw; }
		});
		local Int is lh: TextLayoutUtil:lineHeightPx(s: s);
		local Int is totalH: lines:length() * lh;
		s:w: maxW + 4;
		s:h: if({ totalH > lh }, { totalH }, { lh });
	}

	## Returns the left X coordinate for a line of width [lineW] inside [s] according to [s:textAlign].
	held Function of Int is alignedLineX(DrawShape is s, Int is lineW){
		if { s:textAlign == DrawTextAlign:CENTER } then {
			return s:x + (s:w - lineW) / 2;
		}
		if { s:textAlign == DrawTextAlign:RIGHT } then {
			return s:x + s:w - lineW;
		}
		return s:x;
	}

	## Returns the UTF-8 byte offset of the previous code point before [bytePos],
	## clamping to `0` and skipping UTF-8 continuation bytes (`0x80..0xBF`).
	held Function of Int is prevRuneBytePos(String is text, Int is bytePos){
		local Int is n: text:length();
		local Int is p: bytePos;
		if { p <= 0 } then { return 0; }
		if { p > n } then { p: n; }
		p: p - 1;
		while { p > 0 && (text:charCodeAt(index: p) & 192) == 128 } {
			p: p - 1;
		}
		return p;
	}

	## Returns the UTF-8 byte offset immediately after the code point starting at
	## [bytePos], clamping to `text:length()`.
	held Function of Int is nextRuneBytePos(String is text, Int is bytePos){
		local Int is n: text:length();
		local Int is p: bytePos;
		if { p < 0 } then { return 0; }
		if { p >= n } then { return n; }
		local Int is step: text:codePointByteLen(byteIndex: p);
		if { step <= 0 } then { step: 1; }
		local Int is next: p + step;
		return if({ next > n }, { n }, { next });
	}
}
