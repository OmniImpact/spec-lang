#! Package base:scrap
#! Option-list dropdown built on [DropdownBase].

Class of DropdownBase is SelectDropdown{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', InputEvent],
		['base', 'fabric', DrawContext],
		['base', 'suit', EffectConfig],
		['base', 'suit', 'layout', [Size, Rect, Constraints]],
		['base', 'scrap', [DropdownBase, ParsedEvent, Triangle, Icon]]
	];

	Array of String is options: Array();
	Int is selectedIndex: 0;
	Int is hoverIndex: -1;
	Float is itemHeightPt: -1.0;
	String is chevronIconSvg: '';
	Boolean is compact: false;
	Function is onSelect: local Function(Int is idx){};

	## Initializes a new [SelectDropdown] instance with [options].
	replace Function is init(
		Array of String is options: Array(),
		Int is selectedIndex: 0,
		Boolean is compact: false,
		Function is onSelect: local Function(Int is idx){}
	){
		:options: options;
		:selectedIndex: selectedIndex;
		:compact: compact;
		:onSelect: onSelect;
		:popupWidthPt: 100.0;
		:updatePopupHeight();
	}

	local Function of Float is effItemHeightPt(){
		if({ :itemHeightPt >= 0.0 }, { return :itemHeightPt; });
		return :activeTheme:sizes:baseTextPt + (:activeTheme:sizes:compactControlPaddingPt * 2.0);
	}

	## Executes update popup height.
	Function is updatePopupHeight(){
		local Int is count: if({ :options:length() > 0 }, { :options:length() }, { 1 });
		local Float is padPt: :activeTheme:sizes:compactControlPaddingPt;
		:popupHeightPt: (count as Float) * :effItemHeightPt() + (padPt * 2.0) + 2.0;
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		:updatePopupHeight();
		local Float is uiSf: :activeTheme:sizes:uiScaleFactor;
		local Int is ph: :px(pt: :activeTheme:sizes:baseTextPt * uiSf);
		local Int is maxW: :px(pt: (:activeTheme:sizes:baseTextPt * 4.8) * uiSf);
		local Int is i: 0;
		while({ i < :options:length() }, {
			local Int is tw: DrawContext:measureWidth(text: :options:get(index: i, default: ''), pixelHeight: ph);
			if({ tw > maxW }, { maxW: tw; });
			i: i + 1;
		});
		local Float is extraPt: if({ :compact }, {
			(:activeTheme:sizes:compactControlPaddingPt * 3.0) + :activeTheme:sizes:baseTextPt
		}, {
			(:activeTheme:sizes:controlPaddingPt * 4.0) + :activeTheme:sizes:baseTextPt
		});
		local Float is popW: ((maxW as Float) / uiSf) + extraPt;
		local Float is minPopW: :activeTheme:sizes:baseTextPt * 10.0;
		:popupWidthPt: if({ popW < minPopW }, { minPopW }, { popW });
		local Int is w: maxW + :px(pt: extraPt * uiSf);
		local Float is vPadPt: if({ :compact }, { :activeTheme:sizes:compactControlPaddingPt * 0.5 }, { :activeTheme:sizes:controlPaddingPt });
		local Int is h: DrawContext:measureHeight(pixelHeight: ph) + :px(pt: vPadPt * 2.0 * uiSf);
		return Size(width: c:clampW(w: w), height: c:clampH(h: h));
	}

	## Handles the paint trigger callback with [ctx].
	replace Function is onPaintTrigger(DrawContext is ctx){
		local Float is uiSf: :activeTheme:sizes:uiScaleFactor;
		local Float is sf: :activeScale:factor * uiSf;
		local EffectConfig is fx: if({ :hovered || :isOpen }, { :activeTheme:effects:hover }, { EffectConfig() });
		:activeTheme:button:render(ctx: ctx, x: :bounds:x, y: :bounds:y, w: :bounds:width, h: :bounds:height, scaleFactor: sf, effect: fx);

		local Int is ph: :px(pt: :activeTheme:sizes:baseTextPt * uiSf);
		local Int is fg: :activeTheme:foreground:background:fill:baseColorA():toArgb();
		local String is label: if({ :selectedIndex >= 0 && :selectedIndex < :options:length() }, {
			:options:get(index: :selectedIndex, default: '')
		}, { '' });
		local Int is th: DrawContext:measureHeight(pixelHeight: ph);
		local Int is leftPad: if({ :compact }, { :px(pt: :activeTheme:sizes:compactControlPaddingPt * 1.5 * uiSf) }, { 8 });
		ctx:drawText(x: :bounds:x + leftPad, y: :bounds:y + ((:bounds:height - th) / 2), text: label, color: fg, pixelHeight: ph);

		# Down indicator on the right (built-in Triangle primitive or custom SVG Icon override)
		local Int is padX: :px(pt: (if({ :compact }, { :activeTheme:sizes:compactControlPaddingPt }, { :activeTheme:sizes:controlPaddingPt })) * uiSf);
		local Int is chevSz: :px(pt: (:activeTheme:sizes:baseTextPt * 0.7) * uiSf);
		if({ chevSz < 5 }, { chevSz: 5; });
		local Int is cx: :bounds:x + :bounds:width - padX - chevSz;
		local Int is cy: :bounds:y + ((:bounds:height - chevSz) / 2);
		if({ :chevronIconSvg != '' }, {
			Icon:draw(ctx: ctx, svg: :chevronIconSvg, x: cx, y: cy, w: chevSz, h: chevSz, tint: :activeTheme:foreground);
		}, {
			Triangle:draw(ctx: ctx, x: cx, y: cy, w: chevSz, h: chevSz, color: fg, direction: Triangle:DOWN);
		});
	}

	## Handles the paint popup callback with [ctx], [popupRect].
	replace Function is onPaintPopup(DrawContext is ctx, Rect is popupRect){
		:updatePopupHeight();
		local Float is sf: :activeScale:factor * :activeTheme:sizes:uiScaleFactor;
		local Int is itemH: :px(pt: :effItemHeightPt() * :activeTheme:sizes:uiScaleFactor);
		local Int is ph: :px(pt: :activeTheme:sizes:baseTextPt * :activeTheme:sizes:uiScaleFactor);
		local Int is th: DrawContext:measureHeight(pixelHeight: ph);
		local Int is fg: :activeTheme:foreground:background:fill:baseColorA():toArgb();
		local Int is pad: :px(pt: :activeTheme:sizes:compactControlPaddingPt * :activeTheme:sizes:uiScaleFactor);
		local Int is i: 0;
		while({ i < :options:length() }, {
			local Int is iy: popupRect:y + pad + (i * itemH);
			if({ i == :selectedIndex || i == :hoverIndex }, {
				local EffectConfig is fx: if({ i == :selectedIndex }, { :activeTheme:effects:active }, { :activeTheme:effects:hover });
				:activeTheme:button:render(ctx: ctx, x: popupRect:x + pad, y: iy, w: popupRect:width - (pad * 2), h: itemH, scaleFactor: sf, effect: fx);
			});
			ctx:drawText(
				x: popupRect:x + pad + 6,
				y: iy + ((itemH - th) / 2),
				text: :options:get(index: i, default: ''),
				color: fg,
				pixelHeight: ph
			);
			i: i + 1;
		});
	}

	## Handles the popup event callback with [ev], [popupRect].
	replace Function of Boolean is onPopupEvent(InputEvent is ev, Rect is popupRect){
		local ParsedEvent is pe: ParsedEvent:from(ev: ev);
		local Int is itemH: :px(pt: :effItemHeightPt() * :activeTheme:sizes:uiScaleFactor);
		local Int is pad: :px(pt: :activeTheme:sizes:compactControlPaddingPt * :activeTheme:sizes:uiScaleFactor);
		if({ pe:kind == 1 }, {
			if({ popupRect:contains(px: pe:x, py: pe:y) }, {
				local Int is idx: (pe:y - (popupRect:y + pad)) / itemH;
				:hoverIndex: if({ idx >= 0 && idx < :options:length() }, { idx }, { -1 });
			}, {
				:hoverIndex: -1;
			});
			return false;
		});
		if({ pe:kind == 2 && pe:isLeftButton() && !pe:pressed && popupRect:contains(px: pe:x, py: pe:y) }, {
			local Int is idx: (pe:y - (popupRect:y + pad)) / itemH;
			if({ idx >= 0 && idx < :options:length() }, {
				:selectedIndex: idx;
				:close();
				:onSelect(idx);
				return true;
			});
		});
		return false;
	}
}
