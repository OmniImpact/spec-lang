#! Package base:scrap
#! Color picker dropdown built on [DropdownBase] with RGBA sliders in a `theme:layer` popover.

Class of DropdownBase is ColorDropdown{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'suit', InputEvent],
		['base', 'fabric', [Color, DrawContext, StrokeStyle]],
		['base', 'suit', [EffectConfig, MaterialEdge]],
		['base', 'suit', 'layout', [Size, Rect, Constraints]],
		['base', 'scrap', [DropdownBase, Slider]]
	];

	Color is color: Color(r: 95, g: 118, b: 141, a: 255);
	Function is onChange: local Function(Color is next){};

	local Slider is rSlider: Slider(minVal: 0.0, maxVal: 255.0, step: 1.0);
	local Slider is gSlider: Slider(minVal: 0.0, maxVal: 255.0, step: 1.0);
	local Slider is bSlider: Slider(minVal: 0.0, maxVal: 255.0, step: 1.0);
	local Slider is aSlider: Slider(minVal: 0.0, maxVal: 255.0, step: 1.0);

	## Initializes a new [ColorDropdown] instance with [color].
	replace Function is init(
		Color is color: Color(r: 95, g: 118, b: 141, a: 255),
		Function is onChange: local Function(Color is next){}
	){
		:color: color;
		:onChange: onChange;
		:popupWidthPt: 210.0;
		:popupHeightPt: 132.0;
		:syncSlidersFromColor();
		:rSlider:onChange: local Function(Float is v){ :updateFromSliders(); };
		:gSlider:onChange: local Function(Float is v){ :updateFromSliders(); };
		:bSlider:onChange: local Function(Float is v){ :updateFromSliders(); };
		:aSlider:onChange: local Function(Float is v){ :updateFromSliders(); };
	}

	local Function is syncSlidersFromColor(){
		:rSlider:setValue(next: :color:red() as Float);
		:gSlider:setValue(next: :color:green() as Float);
		:bSlider:setValue(next: :color:blue() as Float);
		:aSlider:setValue(next: :color:alpha() as Float);
	}

	local Function is updateFromSliders(){
		:color: Color(
			r: :rSlider:value as Int,
			g: :gSlider:value as Int,
			b: :bSlider:value as Int,
			a: :aSlider:value as Int
		);
		:onChange(:color);
	}

	## Sets color using [next].
	Function is setColor(Color is next){
		:color: next;
		:syncSlidersFromColor();
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		local Float is uiSf: :activeTheme:sizes:uiScaleFactor;
		local Int is ph: :px(pt: :activeTheme:sizes:baseTextPt * uiSf);
		local Int is w: :px(pt: (:activeTheme:sizes:baseTextPt * 11.0) * uiSf);
		local Int is h: DrawContext:measureHeight(pixelHeight: ph) + :px(pt: :activeTheme:sizes:controlPaddingPt * 2.0 * uiSf);
		return Size(width: c:clampW(w: w), height: c:clampH(h: h));
	}

	## Handles the paint trigger callback with [ctx].
	replace Function is onPaintTrigger(DrawContext is ctx){
		local Float is uiSf: :activeTheme:sizes:uiScaleFactor;
		local Float is sf: :activeScale:factor * uiSf;
		local EffectConfig is fx: if({ :hovered || :isOpen }, { :activeTheme:effects:hover }, { EffectConfig() });
		:activeTheme:button:render(ctx: ctx, x: :bounds:x, y: :bounds:y, w: :bounds:width, h: :bounds:height, scaleFactor: sf, effect: fx);

		local MaterialEdge is ed: :activeTheme:button:resolvedEdge();
		local Int is btnPx: if({ ed:style != StrokeStyle:NONE && ed:thicknessPt > 0.0 }, {
			local Int is t: :px(pt: ed:thicknessPt * uiSf);
			if({ t < 1 }, { 1 }, { t })
		}, { 1 });
		local Int is radPx: :px(pt: ed:cornerRadiusPt * uiSf);
		local Int is padX: :px(pt: :activeTheme:sizes:controlPaddingPt * uiSf);
		local Int is padY: :px(pt: :activeTheme:sizes:compactControlPaddingPt * uiSf);
		if({ padY < btnPx + 1 }, { padY: btnPx + 1; });
		local Int is sw: :bounds:height - (padY * 2);
		if({ sw < 8 }, { sw: 8; });
		local Int is swRad: if({ radPx > sw / 2 }, { sw / 2 }, { radPx });
		ctx:fillRoundRect(x: :bounds:x + padX, y: :bounds:y + padY, w: sw, h: sw, radius: swRad, color: :color:toArgb());
		ctx:strokeRoundRect(x: :bounds:x + padX, y: :bounds:y + padY, w: sw, h: sw, radius: swRad, color: :activeTheme:foreground:edge:color:toArgb(), thickness: btnPx);

		local Int is ph: :px(pt: :activeTheme:sizes:baseTextPt * uiSf);
		local Int is th: DrawContext:measureHeight(pixelHeight: ph);
		local Int is fg: :activeTheme:foreground:background:fill:baseColorA():toArgb();
		ctx:drawText(x: :bounds:x + padX + sw + padX, y: :bounds:y + ((:bounds:height - th) / 2), text: :color:toHex(), color: fg, pixelHeight: ph);
	}

	local Function is layoutPopupSliders(Rect is popupRect){
		local Int is sx: popupRect:x + 30;
		local Int is sw: popupRect:width - 42;
		if({ sw < 40 }, { sw: 40; });
		local Int is rowH: 26;
		local Int is y0: popupRect:y + 10;
		:rSlider:applyTheme(theme: :activeTheme);
		:gSlider:applyTheme(theme: :activeTheme);
		:bSlider:applyTheme(theme: :activeTheme);
		:aSlider:applyTheme(theme: :activeTheme);
		:rSlider:arrange(bounds: Rect(x: sx, y: y0, width: sw, height: 20));
		:gSlider:arrange(bounds: Rect(x: sx, y: y0 + rowH, width: sw, height: 20));
		:bSlider:arrange(bounds: Rect(x: sx, y: y0 + rowH * 2, width: sw, height: 20));
		:aSlider:arrange(bounds: Rect(x: sx, y: y0 + rowH * 3, width: sw, height: 20));
	}

	## Handles the paint popup callback with [ctx], [popupRect].
	replace Function is onPaintPopup(DrawContext is ctx, Rect is popupRect){
		:layoutPopupSliders(popupRect: popupRect);
		local Int is ph: :px(pt: :activeTheme:sizes:baseTextPt * :activeTheme:sizes:uiScaleFactor);
		local Int is fg: :activeTheme:foreground:background:fill:baseColorA():toArgb();
		local Int is y0: popupRect:y + 12;
		local Int is rowH: 26;
		ctx:drawText(x: popupRect:x + 10, y: y0, text: 'R', color: fg, pixelHeight: ph);
		ctx:drawText(x: popupRect:x + 10, y: y0 + rowH, text: 'G', color: fg, pixelHeight: ph);
		ctx:drawText(x: popupRect:x + 10, y: y0 + rowH * 2, text: 'B', color: fg, pixelHeight: ph);
		ctx:drawText(x: popupRect:x + 10, y: y0 + rowH * 3, text: 'A', color: fg, pixelHeight: ph);
		:rSlider:paint(ctx: ctx);
		:gSlider:paint(ctx: ctx);
		:bSlider:paint(ctx: ctx);
		:aSlider:paint(ctx: ctx);
	}

	## Handles the popup event callback with [ev], [popupRect].
	replace Function of Boolean is onPopupEvent(InputEvent is ev, Rect is popupRect){
		:layoutPopupSliders(popupRect: popupRect);
		if({ :rSlider:onEvent(ev: ev) }, { return true; });
		if({ :gSlider:onEvent(ev: ev) }, { return true; });
		if({ :bSlider:onEvent(ev: ev) }, { return true; });
		if({ :aSlider:onEvent(ev: ev) }, { return true; });
		return false;
	}
}
