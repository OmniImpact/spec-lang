#! Package base:scrap
#! Text display widget styled from the active [Theme]'s `foreground` material and `sizes`.

Class of Node is Label{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'fabric', [DrawContext, TextStyle]],
		['base', 'suit', [AccessibleRole, TextStyleSpec]],
		['base', 'suit', 'layout', [Node, Size, Constraints]]
	];

	String is text: '';
	Float is sizeMultiplier: 1.0;
	Boolean is bold: false;

	## Returns the semantic accessibility role (`LABEL`).
	replace Function of AccessibleRole is accessibleRole(){ return AccessibleRole:LABEL; }

	## Returns the label's text (falling back to [tooltip]).
	replace Function of String is accessibleLabel(){ return if({ text != '' }, { text }, { tooltip }); }
	Boolean is muted: false;
	TextStyle is style: TextStyle:BODY;
	Boolean is useTextStyle: false;
	Boolean is wrap: false;
	Float is maxWidthPt: 0.0;
	Boolean is underline: false;

	## Initializes a new [Label] instance with [text], [sizeMultiplier], [bold], [muted], ....
	replace Function is init(
		String is text: '',
		Float is sizeMultiplier: 1.0,
		Boolean is bold: false,
		Boolean is muted: false,
		TextStyle is style: TextStyle:BODY,
		Boolean is useTextStyle: false,
		Boolean is wrap: false,
		Float is maxWidthPt: 0.0,
		Boolean is underline: false
	){
		:text: text;
		:sizeMultiplier: sizeMultiplier;
		:bold: bold;
		:muted: muted;
		:style: style;
		:useTextStyle: useTextStyle;
		:wrap: wrap;
		:maxWidthPt: maxWidthPt;
		:underline: underline;
		pointerTransparent: true;
	}

	## Sets text using [next].
	Function is setText(String is next){
		if { text != next } then {
			text: next;
			markLayoutDirty();
		}
	}

	local Function of Int is pixelHeight(){
		if { useTextStyle } then {
			local TextStyleSpec is sp: activeTheme:textStyles:forStyle(style: style);
			return sp:resolvedPx(sizes: activeTheme:sizes, windowScale: activeScale:factor);
		}
		local Int is ph: px(pt: activeTheme:sizes:baseTextPt * activeTheme:sizes:uiScaleFactor * sizeMultiplier);
		return if({ ph < 8 }, { 8 }, { ph });
	}

	local Function of Boolean is effectiveBold(){
		if { useTextStyle } then { return activeTheme:textStyles:forStyle(style: style):bold; }
		return bold;
	}

	local Function of Boolean is effectiveItalic(){
		if { useTextStyle } then { return activeTheme:textStyles:forStyle(style: style):italic; }
		return false;
	}

	local Function of Boolean is effectiveMono(){
		if { useTextStyle } then { return activeTheme:textStyles:forStyle(style: style):mono; }
		return false;
	}

	local Function of Boolean is effectiveMuted(){
		return muted;
	}

	local Function of Int is wrapCapPx(){
		if { maxWidthPt <= 0.0 } then { return 0; }
		return px(pt: maxWidthPt * activeTheme:sizes:uiScaleFactor);
	}

	local Function of Array of String is wrapLines(Int is maxPx, Int is ph){
		local Array of String is lines: Array();
		if { text == '' } then { return lines; }
		local String is lf: String:fromCodePoint(code: 10);
		local String is crlf: String:fromCodePoint(code: 13) . lf;
		local Array of String is paras: text:sReplaceAll(search: crlf, replacement: lf):split(delimiter: lf);
		if { maxPx <= 0 } then {
			local Int is pi: 0;
			while { pi < paras:length() } {
				lines:add(item: paras:get(index: pi));
				pi: pi + 1;
			}
			return lines;
		}
		local Boolean is b: effectiveBold();
		local Boolean is it: effectiveItalic();
		local Boolean is mo: effectiveMono();
		local Int is pi: 0;
		while { pi < paras:length() } {
			local String is para: paras:get(index: pi);
			if { para == '' } then {
				lines:add(item: '');
			} else {
				local Array of String is words: para:split(delimiter: ' ');
				local String is cur: '';
				local Int is i: 0;
				while { i < words:length() } {
					local String is w: words:get(index: i);
					if { cur == '' } then {
						cur: w;
					} else {
						local String is cand: cur . ' ' . w;
						local Int is cw: DrawContext:measureWidth(text: cand, pixelHeight: ph, bold: b, italic: it, mono: mo);
						if { cw <= maxPx } then {
							cur: cand;
						} else {
							lines:add(item: cur);
							cur: w;
						}
					}
					i: i + 1;
				}
				if { cur != '' } then { lines:add(item: cur); }
			}
			pi: pi + 1;
		}
		if { lines:length() == 0 } then { lines:add(item: text); }
		return lines;
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		local Int is ph: pixelHeight();
		local Int is lineH: DrawContext:measureHeight(pixelHeight: ph);
		if { wrap || maxWidthPt > 0.0 } then {
			local Int is capW: wrapCapPx();
			local Int is availW: capW;
			if { c:isBoundedW() && (availW <= 0 || c:maxW < availW) } then {
				availW: c:maxW;
			}
			local Array of String is lines: wrapLines(maxPx: availW, ph: ph);
			local Int is maxW: 0;
			local Int is i: 0;
			while { i < lines:length() } {
				local Int is lw: DrawContext:measureWidth(
					text: lines:get(index: i),
					pixelHeight: ph,
					bold: effectiveBold(),
					italic: effectiveItalic(),
					mono: effectiveMono()
				);
				if { lw > maxW } then { maxW: lw; }
				i: i + 1;
			}
			local Int is totalH: lineH * lines:length();
			return Size(width: c:clampW(w: maxW), height: c:clampH(h: totalH));
		}
		local Int is w: DrawContext:measureWidth(text: text, pixelHeight: ph, bold: effectiveBold(), italic: effectiveItalic(), mono: effectiveMono());
		return Size(width: c:clampW(w: w), height: c:clampH(h: lineH));
	}

	## Paints this node onto [ctx].
	replace Function is onPaint(DrawContext is ctx){
		if { text == '' } then { return; }
		if { useTextStyle && !muted } then {
			activeTheme:textStyles:forStyle(style: style):draw(
				ctx: ctx, x: bounds:x, y: bounds:y, text: text,
				sizes: activeTheme:sizes, windowScale: activeScale:factor,
				foreground: activeTheme:foreground
			);
			return;
		}
		local Int is ph: pixelHeight();
		local Int is fgArgb: if({ effectiveMuted() }, {
			activeTheme:foreground:edge:color:toArgb()
		}, {
			activeTheme:foreground:background:fill:baseColorA():toArgb()
		});
		if { wrap || maxWidthPt > 0.0 } then {
			local Int is capW: wrapCapPx();
			local Int is availW: bounds:width;
			if { capW > 0 && (availW <= 0 || capW < availW) } then { availW: capW; }
			local Array of String is lines: wrapLines(maxPx: availW, ph: ph);
			local Int is lineH: DrawContext:measureHeight(pixelHeight: ph);
			local Int is i: 0;
			while { i < lines:length() } {
				ctx:drawText(
					x: bounds:x,
					y: bounds:y + i * lineH,
					text: lines:get(index: i),
					color: fgArgb,
					pixelHeight: ph,
					bold: effectiveBold(),
					italic: effectiveItalic(),
					mono: effectiveMono()
				);
				i: i + 1;
			}
			return;
		}
		ctx:drawText(x: bounds:x, y: bounds:y, text: text, color: fgArgb, pixelHeight: ph, bold: effectiveBold(), italic: effectiveItalic(), mono: effectiveMono());
		if { underline } then {
			local Int is tw: DrawContext:measureWidth(text: text, pixelHeight: ph, bold: effectiveBold(), italic: effectiveItalic(), mono: effectiveMono());
			local Int is lineY: bounds:y + DrawContext:measureHeight(pixelHeight: ph) - 1;
			if { tw > 0 } then { ctx:fillRect(x: bounds:x, y: lineY, w: tw, h: 1, color: fgArgb); }
		}
	}
}
