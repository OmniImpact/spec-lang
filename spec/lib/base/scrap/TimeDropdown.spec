#! Package base:scrap
#! Time picker dropdown button that opens a floating [TimeSelector] popup.

Class of DropdownBase is TimeDropdown{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'sys', DateTime],
		['base', 'sys', as DateTime()],
		['base', 'suit', InputEvent],
		['base', 'fabric', DrawContext],
		['base', 'suit', [Theme, EffectConfig]],
		['base', 'suit', 'layout', [Size, Rect, Constraints, Scale]],
		['base', 'scrap', [DropdownBase, TimeSelector, ParsedEvent, as Triangle()]]
	];

	DateTime is value: DateTime:now();
	Boolean is use24Hour: false;
	Boolean is showSeconds: false;
	TimeSelector is selector: TimeSelector();
	Function is onChange: local Function(DateTime is _dt){};

	## Initializes a new [TimeDropdown] instance with [value].
	replace Function is init(
		DateTime is value: DateTime:now(),
		DateTime is minTime: DateTime:of(year: 2000, month: 1, day: 1, hour: 0, minute: 0, second: 0),
		DateTime is maxTime: DateTime:of(year: 2000, month: 1, day: 1, hour: 23, minute: 59, second: 59),
		Boolean is use24Hour: false,
		Boolean is showSeconds: false,
		String is upIconSvg: '',
		String is downIconSvg: '',
		Function is onChange: local Function(DateTime is _dt){},
		String is tooltip: ''
	){
		:use24Hour: use24Hour;
		:showSeconds: showSeconds;
		:onChange: onChange;
		:tooltip: tooltip;

		:selector: TimeSelector(
			value: value,
			minTime: minTime,
			maxTime: maxTime,
			use24Hour: use24Hour,
			showSeconds: showSeconds,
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
		:value: :selector:value;
	}

	## Updates the selected time and syncs the embedded [TimeSelector].
	Function is setValue(DateTime is next){
		:value: next;
		:selector:setValue(next: next);
	}

	## Returns the formatted time string matching [use24Hour] and [showSeconds].
	Function of String is formattedText(){
		if({ :use24Hour }, {
			if({ :showSeconds }, { return :value:formatTime(); });
			return :value:formatTimeShort();
		});
		return :value:formatTime12(includeSeconds: :showSeconds);
	}

	## Applies [theme] styling tokens to this node and its subtree.
	replace Function is applyTheme(Theme is theme){
		:activeTheme: theme;
		:selector:applyTheme(theme: theme);
	}

	## Propagates display DPI [scale] to this node and its children.
	replace Function is setScale(Scale is scale){
		:activeScale: scale;
		:layoutDirty: true;
		:selector:setScale(scale: scale);
	}

	## Handles the open callback.
	replace Function is onOpen(){
		:selector:setValue(next: :value);
	}

	## Executes update popup bounds.
	replace Function is updatePopupBounds(){
		local Float is uiSf: :activeTheme:sizes:uiScaleFactor;
		local Int is pad: :px(pt: 3.0 * uiSf);
		if({ pad < 2 }, { pad: 2; });
		local Size is ss: :selector:measure(c: Constraints(minW: 0, maxW: :px(pt: 320.0 * uiSf), minH: 0, maxH: 1000));
		local Int is pw: ss:width + pad * 2;
		local Int is ph: ss:height + pad * 2;
		:placePopupRect(pw: pw, ph: ph);
		:selector:arrange(bounds: Rect(x: :popupBounds:x + pad, y: :popupBounds:y + pad, width: ss:width, height: ss:height));
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		local Float is uiSf: :activeTheme:sizes:uiScaleFactor;
		local Int is ph: :px(pt: :activeTheme:sizes:baseTextPt * uiSf);
		local String is sample: if({ :use24Hour }, {
			if({ :showSeconds }, { '23:59:59' }, { '23:59' })
		}, {
			if({ :showSeconds }, { '12:59:59 PM' }, { '12:59 PM' })
		});
		local Int is tw: DrawContext:measureWidth(text: sample, pixelHeight: ph);
		local Int is padX: :px(pt: :activeTheme:sizes:controlPaddingPt * uiSf);
		local Int is padY: :px(pt: :activeTheme:sizes:compactControlPaddingPt * uiSf);
		local Int is textH: DrawContext:measureHeight(pixelHeight: ph);
		local Int is h: textH + padY * 2;
		if({ h < 20 }, { h: 20; });
		local Int is arrowW: :px(pt: 7.0 * uiSf);
		if({ arrowW < 7 }, { arrowW: 7; });
		local Int is w: padX + tw + padX + arrowW + padX;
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
		local Int is ty: :bounds:y + ((:bounds:height - th) / 2);

		ctx:drawText(x: :bounds:x + padX, y: ty, text: :formattedText(), color: fg, pixelHeight: ph);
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
		:selector:paint(ctx: ctx);
	}

	## Handles the popup event callback with [ev], [popupRect].
	replace Function of Boolean is onPopupEvent(InputEvent is ev, Rect is popupRect){
		if({ :selector:onEvent(ev: ev) }, { return true; });
		local ParsedEvent is pe: ParsedEvent:from(ev: ev);
		if({ pe:kind == 2 && pe:isLeftButton() && pe:pressed && popupRect:contains(px: pe:x, py: pe:y) }, {
			return true;
		});
		return false;
	}

	## Computes/returns tooltip at (`String`) from [x], [y].
	replace Function of String is tooltipAt(Int is x, Int is y){
		if({ :isOpen && :popupBounds:contains(px: x, py: y) }, {
			return :selector:tooltipAt(x: x, y: y);
		});
		return :tooltip;
	}
}
