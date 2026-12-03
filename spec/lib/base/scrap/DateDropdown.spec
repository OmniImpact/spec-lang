#! Package base:scrap
#! Date picker dropdown button that opens a floating [DateSelector] (or [LinearDateSelector]) popup.

Class of DropdownBase is DateDropdown{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'sys', DateTime],
		['base', 'sys', as DateTime()],
		['base', 'struct', Array],
		['base', 'suit', InputEvent],
		['base', 'fabric', [Color, DrawContext, FillStyle, SolidFill]],
		['base', 'fabric', 'svg', SvgRenderer],
		['base', 'suit', [Theme, EffectConfig]],
		['base', 'suit', 'layout', [Size, Rect, Constraints, Scale]],
		['base', 'scrap', [DropdownBase, DateSelector, LinearDateSelector, ParsedEvent, as Triangle()]]
	];

	DateTime is value: DateTime:now();
	Boolean is linear: false;
	String is iconSvg: '';
	DateSelector is selector: DateSelector();
	LinearDateSelector is linearSelector: LinearDateSelector();
	Function is onChange: local Function(DateTime is _dt){};

	## Initializes a new [DateDropdown] instance with [value].
	replace Function is init(
		DateTime is value: DateTime:now(),
		DateTime is minDate: DateTime:of(year: 1, month: 1, day: 1),
		DateTime is maxDate: DateTime:of(year: 9999, month: 12, day: 31),
		Array of DateTime is highlightedDates: Array(),
		FillStyle is highlightFill: SolidFill(colorA: Color(r: 255, g: 193, b: 7, a: 110)),
		Boolean is allowMonthSelect: true,
		Boolean is allowYearSelect: true,
		Boolean is linear: false,
		String is iconSvg: '',
		String is prevIconSvg: '',
		String is nextIconSvg: '',
		String is upIconSvg: '',
		String is downIconSvg: '',
		Function is onChange: local Function(DateTime is _dt){},
		String is tooltip: ''
	){
		:value: value;
		:linear: linear;
		:iconSvg: iconSvg;
		:onChange: onChange;
		:tooltip: tooltip;

		:selector: DateSelector(
			value: value,
			minDate: minDate,
			maxDate: maxDate,
			highlightedDates: highlightedDates,
			highlightFill: highlightFill,
			allowMonthSelect: allowMonthSelect,
			allowYearSelect: allowYearSelect,
			prevIconSvg: prevIconSvg,
			nextIconSvg: nextIconSvg,
			onChange: local Function(DateTime is next){
				:value: next;
				local Function is cb: :onChange;
				cb(next);
				:close();
			}
		);
		:linearSelector: LinearDateSelector(
			value: value,
			minDate: minDate,
			maxDate: maxDate,
			highlightedDates: highlightedDates,
			highlightFill: highlightFill,
			upIconSvg: upIconSvg,
			downIconSvg: downIconSvg,
			onChange: local Function(DateTime is next){
				:value: next;
				local Function is cb: :onChange;
				cb(next);
			}
		);
		:selector:applyTheme(theme: :activeTheme);
		:selector:setScale(scale: :activeScale);
		:linearSelector:applyTheme(theme: :activeTheme);
		:linearSelector:setScale(scale: :activeScale);
		:value: if({ linear }, { :linearSelector:value }, { :selector:value });
	}

	## Updates the selected date and syncs the embedded selector.
	Function is setValue(DateTime is next){
		:value: next;
		:selector:setValue(next: next);
		:linearSelector:setValue(next: next);
	}

	## Applies [theme] styling tokens to this node and its subtree.
	replace Function is applyTheme(Theme is theme){
		:activeTheme: theme;
		:selector:applyTheme(theme: theme);
		:linearSelector:applyTheme(theme: theme);
	}

	## Propagates display DPI [scale] to this node and its children.
	replace Function is setScale(Scale is scale){
		:activeScale: scale;
		:layoutDirty: true;
		:selector:setScale(scale: scale);
		:linearSelector:setScale(scale: scale);
	}

	## Handles the open callback.
	replace Function is onOpen(){
		if({ :linear }, {
			:linearSelector:setValue(next: :value);
		}, {
			:selector:setValue(next: :value);
		});
	}

	## Executes update popup bounds.
	replace Function is updatePopupBounds(){
		local Float is uiSf: :activeTheme:sizes:uiScaleFactor;
		local Int is pad: :px(pt: 3.0 * uiSf);
		if({ pad < 2 }, { pad: 2; });
		if({ :linear }, {
			local Size is ss: :linearSelector:measure(c: Constraints(minW: 0, maxW: :px(pt: 320.0 * uiSf), minH: 0, maxH: 1000));
			:placePopupRect(pw: ss:width + pad * 2, ph: ss:height + pad * 2);
			:linearSelector:arrange(bounds: Rect(x: :popupBounds:x + pad, y: :popupBounds:y + pad, width: ss:width, height: ss:height));
		}, {
			local Size is ss: :selector:measure(c: Constraints(minW: 0, maxW: :px(pt: 360.0 * uiSf), minH: 0, maxH: 1000));
			:placePopupRect(pw: ss:width + pad * 2, ph: ss:height + pad * 2);
			:selector:arrange(bounds: Rect(x: :popupBounds:x + pad, y: :popupBounds:y + pad, width: ss:width, height: ss:height));
		});
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		local Float is uiSf: :activeTheme:sizes:uiScaleFactor;
		local Int is ph: :px(pt: :activeTheme:sizes:baseTextPt * uiSf);
		local Int is tw: DrawContext:measureWidth(text: '2026-12-31', pixelHeight: ph);
		local Int is padX: :px(pt: :activeTheme:sizes:controlPaddingPt * uiSf);
		local Int is padY: :px(pt: :activeTheme:sizes:compactControlPaddingPt * uiSf);
		local Int is textH: DrawContext:measureHeight(pixelHeight: ph);
		local Int is h: textH + padY * 2;
		if({ h < 20 }, { h: 20; });
		local Int is iconSpace: if({ :iconSvg:length() > 0 }, { ph + padX / 2 }, { 0 });
		local Int is arrowW: :px(pt: 7.0 * uiSf);
		if({ arrowW < 7 }, { arrowW: 7; });
		local Int is w: padX + iconSpace + tw + padX + arrowW + padX;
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

		local Int is ph: :px(pt: :activeTheme:sizes:baseTextPt * uiSf);
		local Int is th: DrawContext:measureHeight(pixelHeight: ph);
		local Int is fg: :activeTheme:foreground:background:fill:baseColorA():toArgb();
		local Int is padX: :px(pt: :activeTheme:sizes:controlPaddingPt * uiSf);
		local Int is tx: :bounds:x + padX;
		local Int is ty: :bounds:y + ((:bounds:height - th) / 2);

		if({ :iconSvg:length() > 0 }, {
			local Int is isz: ph;
			SvgRenderer:shared:draw(
				ctx: ctx,
				svgSrc: :iconSvg,
				x: tx,
				y: :bounds:y + (:bounds:height - isz) / 2,
				widthPx: isz,
				heightPx: isz,
				tintColor: fg,
				useTint: true
			);
			tx: tx + isz + padX / 2;
		});

		ctx:drawText(x: tx, y: ty, text: :value:formatDate(), color: fg, pixelHeight: ph);
		local Int is aw: :px(pt: 7.0 * uiSf);
		if({ aw < 7 }, { aw: 7; });
		local Int is ah: :px(pt: 4.0 * uiSf);
		if({ ah < 4 }, { ah: 4; });
		Triangle:draw(
			ctx: ctx,
			x: :bounds:x + :bounds:width - padX - aw,
			y: :bounds:y + (:bounds:height - ah) / 2,
			w: aw,
			h: ah,
			color: fg,
			direction: Triangle:DOWN
		);
	}

	## Handles the paint popup callback with [ctx], [popupRect].
	replace Function is onPaintPopup(DrawContext is ctx, Rect is popupRect){
		if({ :linear }, {
			:linearSelector:paint(ctx: ctx);
		}, {
			:selector:paint(ctx: ctx);
		});
	}

	## Handles the popup event callback with [ev], [popupRect].
	replace Function of Boolean is onPopupEvent(InputEvent is ev, Rect is popupRect){
		if({ :linear }, {
			if({ :linearSelector:onEvent(ev: ev) }, { return true; });
		}, {
			if({ :selector:onEvent(ev: ev) }, { return true; });
		});
		local ParsedEvent is pe: ParsedEvent:from(ev: ev);
		if({ pe:kind == 2 && pe:isLeftButton() && pe:pressed && popupRect:contains(px: pe:x, py: pe:y) }, {
			return true;
		});
		return false;
	}

	## Computes/returns tooltip at (`String`) from [x], [y].
	replace Function of String is tooltipAt(Int is x, Int is y){
		if({ :isOpen && :popupBounds:contains(px: x, py: y) }, {
			if({ :linear }, { return :linearSelector:tooltipAt(x: x, y: y); });
			return :selector:tooltipAt(x: x, y: y);
		});
		return :tooltip;
	}
}
