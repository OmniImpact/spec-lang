#! Package base:scrap
#! Reusable blinking text cursor widget styled by [Theme:cursor] ([LineStyle]).

Class of Node is TextCursor{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'math', as Math()],
		['base', 'fabric', [Color, DrawContext, StrokeStyle]],
		['base', 'suit', Theme],
		['base', 'suit', 'layout', [Node, Size, Constraints]]
	];

	Boolean is visibleBlink: true;
	Int is alphaByte: 255;
	Int is blinkIntervalMs: 530;
	local Int is blinkMs: 0;

	## Initializes a new [TextCursor] instance with [blinkIntervalMs].
	replace Function is init(Int is blinkIntervalMs: 530){
		:blinkIntervalMs: blinkIntervalMs;
		visibleBlink: true;
		alphaByte: 255;
		blinkMs: 0;
	}

	## Resets the blink phase to visible immediately after cursor movement or typing.
	Function is resetBlink(){
		visibleBlink: true;
		alphaByte: 255;
		blinkMs: 0;
	}

	## Hides the cursor and clears blink state when focus is lost.
	Function is clearFocus(){
		visibleBlink: false;
		alphaByte: 0;
		blinkMs: 0;
	}

	## Advances cursor blink state at [nowMs] while [active] is true.
	Function of Boolean is stepBlink(Int is nowMs, Boolean is active){
		if { !active } then {
			local Boolean is wasVis: alphaByte > 0;
			blinkMs: 0;
			visibleBlink: false;
			alphaByte: 0;
			return wasVis;
		}
		if { blinkMs == 0 } then {
			local Boolean is changed: alphaByte != 255;
			blinkMs: nowMs;
			visibleBlink: true;
			alphaByte: 255;
			return changed;
		}
		local Int is prevAlpha: alphaByte;
		local Int is cycleMs: if({ blinkIntervalMs > 0 }, { blinkIntervalMs * 2 }, { 1000 });
		local Int is fadeMs: (cycleMs * 12) / 100;
		if { fadeMs < 1 } then { fadeMs: 1; }
		local Int is onMs: (cycleMs / 2) - fadeMs;
		if { onMs < 0 } then { onMs: 0; }
		local Int is offEndMs: cycleMs - fadeMs;
		local Int is phase: (nowMs - blinkMs) % cycleMs;
		local Int is nextAlpha: 255;
		if { phase < onMs } then {
			nextAlpha: 255;
		} else { if { phase < onMs + fadeMs } then {
			nextAlpha: ((onMs + fadeMs - phase) * 255) / fadeMs;
		} else { if { phase < offEndMs } then {
			nextAlpha: 0;
		} else {
			nextAlpha: ((phase - offEndMs) * 255) / fadeMs;
		} } }
		if { nextAlpha < 0 } then { nextAlpha: 0; }
		if { nextAlpha > 255 } then { nextAlpha: 255; }
		alphaByte: nextAlpha;
		visibleBlink: nextAlpha > 0;
		return nextAlpha != prevAlpha;
	}

	## Pixel width of the cursor stroke from [theme:cursor] and [scaleFactor].
	Function of Int is widthPx(Theme is theme, Float is scaleFactor){
		local Float is pt: if({ theme:cursor:isWidthSet() }, { theme:cursor:getWidthPt() }, { 1.0 });
		local Int is px: ((pt * scaleFactor) + 0.5) as Int;
		local StrokeStyle is st: theme:cursor:style;
		local Int is minW: if({ st == StrokeStyle:DOUBLE }, { 3 }, {
			if({ st == StrokeStyle:SINGLE || st == StrokeStyle:NONE }, { 1 }, { 2 })
		});
		return if({ px < minW }, { minW }, { px });
	}

	## Paints the cursor bar at ([x], [y]) with height [h] if currently visible in its blink cycle.
	Function is paintAt(DrawContext is ctx, Int is x, Int is y, Int is h, Theme is theme, Float is scaleFactor){
		local StrokeStyle is st: theme:cursor:style;
		if { alphaByte <= 0 || h <= 0 || st == StrokeStyle:NONE } then { return; }
		local Float is pt: if({ theme:cursor:isWidthSet() }, { theme:cursor:getWidthPt() }, { 1.0 });
		local Float is tF: pt * scaleFactor;
		local Int is w: widthPx(theme: theme, scaleFactor: scaleFactor);
		if { tF > (w as Float) } then { w: toInt(value: tF) + 1; }
		local Color is baseCol: if({ theme:cursor:isColorSet() }, {
			theme:cursor:getLineColor()
		}, {
			theme:foreground:background:fill:baseColorA()
		});
		local Int is col: baseCol:withAlphaByte(a: (baseCol:alpha() * alphaByte) / 255):toArgb();
		local Int is secCol: if({ theme:cursor:isSecondaryColorSet() }, {
			local Color is sc: theme:cursor:getSecondaryColor();
			sc:withAlphaByte(a: (sc:alpha() * alphaByte) / 255):toArgb()
		}, { 0 });
		ctx:drawDivider(x: x, y: y, w: w, h: h, color: col, thickness: w, style: st, thicknessF: tF, secondaryColor: secCol);
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		local Int is w: widthPx(theme: activeTheme, scaleFactor: activeTheme:sizes:uiScaleFactor);
		local Int is h: px(pt: activeTheme:sizes:baseTextPt * activeTheme:sizes:uiScaleFactor);
		return Size(width: c:clampW(w: w), height: c:clampH(h: h));
	}

	## Paints this node onto [ctx].
	replace Function is onPaint(DrawContext is ctx){
		paintAt(ctx: ctx, x: bounds:x, y: bounds:y, h: bounds:height, theme: activeTheme, scaleFactor: activeTheme:sizes:uiScaleFactor);
	}
}
