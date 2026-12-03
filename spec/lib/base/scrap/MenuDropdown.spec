#! Package base:scrap
#! Action menu dropdown built on [DropdownBase] with [SelectDropdown]-style item selection.

Class of SelectDropdown is MenuDropdown{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'fabric', DrawContext],
		['base', 'suit', EffectConfig],
		['base', 'suit', 'layout', [Size, Constraints]],
		['base', 'scrap', SelectDropdown]
	];

	String is title: 'Menu';

	## Initializes a new [MenuDropdown] instance with [title], [items].
	replace Function is init(
		String is title: 'Menu',
		Array of String is items: Array(),
		Function is onSelect: local Function(Int is idx){}
	){
		:title: title;
		:options: items;
		:selectedIndex: -1;
		:onSelect: onSelect;
		:popupWidthPt: 110.0;
		:updatePopupHeight();
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		:updatePopupHeight();
		local Float is uiSf: :activeTheme:sizes:uiScaleFactor;
		local Int is ph: :px(pt: :activeTheme:sizes:baseTextPt * uiSf);
		local Int is tw: DrawContext:measureWidth(text: :title, pixelHeight: ph);
		local Int is th: DrawContext:measureHeight(pixelHeight: ph);
		local Int is padX: :px(pt: :activeTheme:sizes:controlPaddingPt * 2.0 * uiSf);
		local Int is padY: :px(pt: :activeTheme:sizes:controlPaddingPt * uiSf);
		local Int is maxOptW: tw;
		local Int is i: 0;
		while({ i < :options:length() }, {
			local Int is ow: DrawContext:measureWidth(text: :options:get(index: i, default: ''), pixelHeight: ph);
			if({ ow > maxOptW }, { maxOptW: ow; });
			i: i + 1;
		});
		local Float is popW: ((maxOptW as Float) / uiSf) + 18.0;
		:popupWidthPt: if({ popW < 96.0 }, { 96.0 }, { popW });
		return Size(width: c:clampW(w: tw + (padX * 2)), height: c:clampH(h: th + (padY * 2)));
	}

	## Handles the paint trigger callback with [ctx].
	replace Function is onPaintTrigger(DrawContext is ctx){
		local Float is uiSf: :activeTheme:sizes:uiScaleFactor;
		local Float is sf: :activeScale:factor * uiSf;
		local EffectConfig is fx: if({ :hovered || :isOpen }, { :activeTheme:effects:hover }, { EffectConfig() });
		:activeTheme:button:render(ctx: ctx, x: :bounds:x, y: :bounds:y, w: :bounds:width, h: :bounds:height, scaleFactor: sf, effect: fx);
		local Int is ph: :px(pt: :activeTheme:sizes:baseTextPt * uiSf);
		local Int is th: DrawContext:measureHeight(pixelHeight: ph);
		local Int is padX: :px(pt: :activeTheme:sizes:controlPaddingPt * 2.0 * uiSf);
		local Int is fg: :activeTheme:foreground:background:fill:baseColorA():toArgb();
		ctx:drawText(x: :bounds:x + padX, y: :bounds:y + ((:bounds:height - th) / 2), text: :title, color: fg, pixelHeight: ph);
	}
}
