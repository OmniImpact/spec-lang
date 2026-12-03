#! Package base:scrap
#! Color swatch button with a floating dropdown containing an optional [ColorSelector] and/or [ColorSwatchHistory].

Class of DropdownBase is ColorSwatchDropdown{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', InputEvent],
		['base', 'fabric', [Color, DrawContext, StrokeStyle]],
		['base', 'suit', [Theme, EffectConfig, MaterialEdge]],
		['base', 'suit', 'layout', [Node, Size, Rect, Constraints, Scale, Column]],
		['base', 'scrap', [DropdownBase, ColorSelector, ColorSwatchHistory, ParsedEvent]]
	];

	Color is color: Color(r: 100, g: 180, b: 255);
	Boolean is showPicker: true;
	Boolean is showHistory: true;
	Boolean is linearPicker: false;
	Boolean is compactPicker: false;
	Boolean is showAlpha: false;
	ColorSelector is picker: ColorSelector();
	ColorSwatchHistory is history: ColorSwatchHistory();
	Column is popupCol: Column();
	Function is onChange: local Function(Color is _c){};

	## Initializes a new [ColorSwatchDropdown] instance with [color].
	replace Function is init(
		Color is color: Color(r: 100, g: 180, b: 255),
		Boolean is showPicker: true,
		Boolean is showHistory: true,
		Boolean is linearPicker: false,
		Boolean is compactPicker: false,
		Boolean is showAlpha: false,
		Array of Color is historyColors: Array(),
		Function is onChange: local Function(Color is _c){},
		String is tooltip: ''
	){
		:color: color;
		:showPicker: showPicker;
		:showHistory: showHistory;
		:linearPicker: linearPicker;
		:compactPicker: compactPicker;
		:showAlpha: showAlpha;
		:onChange: onChange;
		:tooltip: tooltip;

		:picker: ColorSelector(
			color: color,
			currentColor: color,
			hasCurrent: true,
			linear: linearPicker,
			compact: compactPicker,
			showAlpha: showAlpha,
			onChange: local Function(Color is next){
				:color: next;
				local Function is cb: :onChange;
				cb(next);
			},
			onCommit: local Function(Color is next){
				if({ :showHistory }, { :history:addColor(c: next); });
			}
		);

		local Array of Color is initHist: historyColors;
		if({ showHistory && initHist:length() == 0 }, {
			initHist: Array([
				Color(r: 20, g: 23, b: 33),
				Color(r: 242, g: 245, b: 250),
				Color(r: 66, g: 133, b: 244),
				Color(r: 76, g: 175, b: 80),
				Color(r: 239, g: 83, b: 80),
				Color(r: 255, g: 193, b: 7)
			]);
		});
		:history: ColorSwatchHistory(
			colors: initHist,
			maxColors: 10,
			compact: compactPicker,
			showEmptySlots: true,
			onSelect: local Function(Color is next){
				:setColor(next: next);
				local Function is cb: :onChange;
				cb(next);
				:close();
			}
		);

		:rebuildPopup();
	}

	local Function is rebuildPopup(){
		local Array of Node is items: Array();
		if({ :showPicker }, { items:add(item: :picker); });
		if({ :showHistory }, { items:add(item: :history); });
		:popupCol: Column(children: items, gapPt: if({ :compactPicker }, { 4.0 }, { 8.0 }));
		:popupCol:applyTheme(theme: :activeTheme);
		:popupCol:setScale(scale: :activeScale);
	}

	## Updates the selected color and syncs the embedded [ColorSelector].
	Function is setColor(Color is next){
		:color: next;
		:picker:setColor(next: next);
	}

	## Applies [theme] styling tokens to this node and its subtree.
	replace Function is applyTheme(Theme is theme){
		:activeTheme: theme;
		:popupCol:applyTheme(theme: theme);
	}

	## Propagates display DPI [scale] to this node and its children.
	replace Function is setScale(Scale is scale){
		:activeScale: scale;
		:layoutDirty: true;
		:popupCol:setScale(scale: scale);
	}

	## Handles the open callback.
	replace Function is onOpen(){
		:picker:setCurrentColor(next: :color, hasCurrent: true);
	}

	## Executes update popup bounds.
	replace Function is updatePopupBounds(){
		local Float is uiSf: :activeTheme:sizes:uiScaleFactor;
		local Int is pad: :px(pt: :activeTheme:sizes:containerPaddingPt * uiSf);
		if({ pad < 6 }, { pad: 6; });
		local Size is cs: :popupCol:measure(c: Constraints(minW: 0, maxW: :px(pt: 240.0 * uiSf), minH: 0, maxH: 1000));
		local Int is pw: cs:width + pad * 2;
		local Int is ph: cs:height + pad * 2;
		:placePopupRect(pw: pw, ph: ph);
		:popupCol:arrange(bounds: Rect(x: :popupBounds:x + pad, y: :popupBounds:y + pad, width: cs:width, height: cs:height));
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		local Float is uiSf: :activeTheme:sizes:uiScaleFactor;
		local Int is ph: :px(pt: :activeTheme:sizes:baseTextPt * uiSf);
		local String is sampleHex: if({ :showAlpha }, { '#RRGGBBAA' }, { '#RRGGBB' });
		local Int is tw: DrawContext:measureWidth(text: sampleHex, pixelHeight: ph);
		local Int is padX: :px(pt: :activeTheme:sizes:controlPaddingPt * uiSf);
		local Int is padY: :px(pt: :activeTheme:sizes:compactControlPaddingPt * uiSf);
		local Int is textH: DrawContext:measureHeight(pixelHeight: ph);
		local Int is h: textH + padY * 2;
		if({ h < 20 }, { h: 20; });
		local Int is sw: h - padY * 2;
		if({ sw < 10 }, { sw: 10; });
		local Int is w: padX + sw + padX + tw + padX;
		return Size(width: c:clampW(w: w), height: c:clampH(h: h));
	}

	## Handles the paint trigger callback with [ctx].
	replace Function is onPaintTrigger(DrawContext is ctx){
		local Float is uiSf: :activeTheme:sizes:uiScaleFactor;
		local Float is sf: :activeScale:factor * uiSf;
		local EffectConfig is fx: if({ :hovered || :isOpen }, { :activeTheme:effects:hover }, {
			if({ :focused }, { :activeTheme:effects:focus }, { EffectConfig() })
		});
		:activeTheme:button:render(ctx: ctx, x: :bounds:x, y: :bounds:y, w: :bounds:width, h: :bounds:height, scaleFactor: sf, effect: fx);

		local MaterialEdge is ed: :activeTheme:button:resolvedEdge();
		local Int is bw: if({ ed:style != StrokeStyle:NONE && ed:thicknessPt > 0.0 }, {
			local Int is t: :px(pt: ed:thicknessPt * uiSf);
			if({ t < 1 }, { 1 }, { t })
		}, { 1 });
		local Int is radPx: :px(pt: ed:cornerRadiusPt * uiSf);
		local Int is padX: :px(pt: :activeTheme:sizes:controlPaddingPt * uiSf);
		local Int is padY: :px(pt: :activeTheme:sizes:compactControlPaddingPt * uiSf);
		if({ padY < bw + 1 }, { padY: bw + 1; });
		local Int is sw: :bounds:height - padY * 2;
		if({ sw < 8 }, { sw: 8; });
		local Int is sx: :bounds:x + padX;
		local Int is sy: :bounds:y + (:bounds:height - sw) / 2;
		local Int is swRad: if({ radPx > sw / 2 }, { sw / 2 }, { radPx });

		:activeTheme:button:renderShadow(ctx: ctx, x: sx, y: sy, w: sw, h: sw, radiusPx: swRad, scaleFactor: sf);
		if({ :showAlpha || :color:alpha() < 255 }, {
			local Int is cy: 0;
			while({ cy < sw }, {
				local Int is ch: if({ cy + 4 <= sw }, { 4 }, { sw - cy });
				local Int is cx: 0;
				while({ cx < sw }, {
					local Int is cw: if({ cx + 4 <= sw }, { 4 }, { sw - cx });
					local Int is chk: ((cx / 4) + (cy / 4)) & 1;
					local Int is cc: if({ chk == 0 }, { -3618616 }, { -8224126 });
					ctx:fillRect(x: sx + cx, y: sy + cy, w: cw, h: ch, color: cc);
					cx: cx + 4;
				});
				cy: cy + 4;
			});
		});
		ctx:fillRoundRect(x: sx, y: sy, w: sw, h: sw, radius: swRad, color: :color:toArgb());
		:activeTheme:button:renderEdge(ctx: ctx, x: sx, y: sy, w: sw, h: sw, radiusPx: swRad, scaleFactor: sf);

		local Int is ph: :px(pt: :activeTheme:sizes:baseTextPt * uiSf);
		local Int is th: DrawContext:measureHeight(pixelHeight: ph);
		local Int is fg: :activeTheme:foreground:background:fill:baseColorA():toArgb();
		local String is hexTxt: if({ :showAlpha }, { :color:toHexAlpha() }, { :color:toHex() });
		ctx:drawText(x: sx + sw + padX, y: :bounds:y + ((:bounds:height - th) / 2), text: hexTxt, color: fg, pixelHeight: ph);
	}

	## Handles the paint popup callback with [ctx], [popupRect].
	replace Function is onPaintPopup(DrawContext is ctx, Rect is popupRect){
		:popupCol:paint(ctx: ctx);
	}

	## Handles the popup event callback with [ev], [popupRect].
	replace Function of Boolean is onPopupEvent(InputEvent is ev, Rect is popupRect){
		if({ :popupCol:onEvent(ev: ev) }, { return true; });
		local ParsedEvent is pe: ParsedEvent:from(ev: ev);
		if({ pe:kind == 2 && pe:isLeftButton() && pe:pressed && popupRect:contains(px: pe:x, py: pe:y) }, {
			return true;
		});
		return false;
	}

	## Computes/returns tooltip at (`String`) from [x], [y].
	replace Function of String is tooltipAt(Int is x, Int is y){
		if({ :isOpen && :popupBounds:contains(px: x, py: y) }, {
			return :popupCol:tooltipAt(x: x, y: y);
		});
		return :tooltip;
	}
}
