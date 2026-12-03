#! Package base:scrap
#! Interactive linear date stepper (Year / Month / Day) backed by [DateTime],
#! supporting min/max date limits and highlighted dates.

Class of Node is LinearDateSelector{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'sys', DateTime],
		['base', 'sys', as DateTime()],
		['base', 'struct', Array],
		['base', 'suit', InputEvent],
		['base', 'fabric', [Color, DrawContext, FillStyle, SolidFill]],
		['base', 'fabric', 'svg', SvgRenderer],
		['base', 'suit', [Theme, EffectConfig]],
		['base', 'suit', 'layout', [Node, Size, Rect, Constraints, Scale]],
		['base', 'scrap', [ParsedEvent, as Triangle()]]
	];

	DateTime is value: DateTime:now();
	DateTime is minDate: DateTime:of(year: 1, month: 1, day: 1);
	DateTime is maxDate: DateTime:of(year: 9999, month: 12, day: 31);
	Array of DateTime is highlightedDates: Array();
	FillStyle is highlightFill: SolidFill(colorA: Color(r: 255, g: 193, b: 7, a: 110));
	String is upIconSvg: '';
	String is downIconSvg: '';
	Function is onChange: local Function(DateTime is _dt){};
	local Int is hoveredZone: 0;

	## Initializes a new [LinearDateSelector] instance with [value].
	replace Function is init(
		DateTime is value: DateTime:now(),
		DateTime is minDate: DateTime:of(year: 1, month: 1, day: 1),
		DateTime is maxDate: DateTime:of(year: 9999, month: 12, day: 31),
		Array of DateTime is highlightedDates: Array(),
		FillStyle is highlightFill: SolidFill(colorA: Color(r: 255, g: 193, b: 7, a: 110)),
		String is upIconSvg: '',
		String is downIconSvg: '',
		Function is onChange: local Function(DateTime is _dt){},
		String is tooltip: ''
	){
		:minDate: minDate;
		:maxDate: maxDate;
		:highlightedDates: highlightedDates;
		:highlightFill: highlightFill;
		:upIconSvg: upIconSvg;
		:downIconSvg: downIconSvg;
		:onChange: onChange;
		:tooltip: tooltip;
		:value: :clampToLimits(dt: value);
	}

	## Updates the selected date (clamped to [minDate]..[maxDate]).
	Function is setValue(DateTime is next){
		:value: :clampToLimits(dt: next);
	}

	local Function of Int is dateKey(Int is y, Int is m, Int is d){
		return y * 10000 + m * 100 + d;
	}

	local Function of DateTime is clampToLimits(DateTime is dt){
		local Int is k: :dateKey(y: dt:getYear(), m: dt:getMonth(), d: dt:getDay());
		local Int is minK: :dateKey(y: :minDate:getYear(), m: :minDate:getMonth(), d: :minDate:getDay());
		local Int is maxK: :dateKey(y: :maxDate:getYear(), m: :maxDate:getMonth(), d: :maxDate:getDay());
		if({ k < minK }, {
			return dt:withDate(year: :minDate:getYear(), month: :minDate:getMonth(), day: :minDate:getDay());
		});
		if({ k > maxK }, {
			return dt:withDate(year: :maxDate:getYear(), month: :maxDate:getMonth(), day: :maxDate:getDay());
		});
		return dt;
	}

	local Function of Boolean is isHighlighted(DateTime is dt){
		local Int is i: 0;
		while({ i < :highlightedDates:length() }, {
			if({ :highlightedDates:get(index: i):isSameDate(other: dt) }, { return true; });
			i: i + 1;
		});
		return false;
	}

	local Function of String is pad2(Int is n){
		if({ n < 10 }, { return '0' . n; });
		return '' . n;
	}

	local Function of String is pad4(Int is n){
		if({ n < 10 }, { return '000' . n; });
		if({ n < 100 }, { return '00' . n; });
		if({ n < 1000 }, { return '0' . n; });
		return '' . n;
	}

	local Function of Int is padPx(){
		local Int is p: :px(pt: 2.0 * :activeTheme:sizes:uiScaleFactor);
		return if({ p < 2 }, { 2 }, { p });
	}

	local Function of Int is yearColW(){
		local Int is w: :px(pt: 38.0 * :activeTheme:sizes:uiScaleFactor);
		return if({ w < 32 }, { 32 }, { w });
	}

	local Function of Int is colW(){
		local Int is w: :px(pt: 24.0 * :activeTheme:sizes:uiScaleFactor);
		return if({ w < 20 }, { 20 }, { w });
	}

	local Function of Int is sepW(){
		local Int is w: :px(pt: 6.0 * :activeTheme:sizes:uiScaleFactor);
		return if({ w < 4 }, { 4 }, { w });
	}

	local Function of Int is btnH(){
		local Int is h: :px(pt: 16.0 * :activeTheme:sizes:uiScaleFactor);
		return if({ h < 14 }, { 14 }, { h });
	}

	local Function of Int is valH(){
		local Int is h: :px(pt: 20.0 * :activeTheme:sizes:uiScaleFactor);
		return if({ h < 16 }, { 16 }, { h });
	}

	local Function of Int is todayH(){
		local Int is h: :px(pt: 16.0 * :activeTheme:sizes:uiScaleFactor);
		return if({ h < 14 }, { 14 }, { h });
	}

	local Function of Int is gapPx(){
		local Int is g: :px(pt: 2.0 * :activeTheme:sizes:uiScaleFactor);
		return if({ g < 2 }, { 2 }, { g });
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		local Int is pad: :padPx();
		local Int is w: pad * 2 + :yearColW() + :colW() * 2 + :sepW() * 2;
		local Int is h: pad * 2 + :btnH() * 2 + :valH() + :gapPx() * 3 + :todayH();
		return Size(width: c:clampW(w: w), height: c:clampH(h: h));
	}

	local Function is drawStepBtn(DrawContext is ctx, Int is bx, Int is by, Int is bw, Int is bh, String is svg, Int is direction, Boolean is hov, Int is fg){
		local Float is uiSf: :activeTheme:sizes:uiScaleFactor;
		local Float is sf: :activeScale:factor * uiSf;
		local EffectConfig is fx: if({ hov }, { :activeTheme:effects:hover }, { EffectConfig() });
		:activeTheme:button:render(ctx: ctx, x: bx, y: by, w: bw, h: bh, scaleFactor: sf, effect: fx);
		if({ svg:length() > 0 }, {
			local Int is isz: bh - 6;
			if({ isz < 8 }, { isz: 8; });
			SvgRenderer:shared:draw(
				ctx: ctx,
				svgSrc: svg,
				x: bx + (bw - isz) / 2,
				y: by + (bh - isz) / 2,
				widthPx: isz,
				heightPx: isz,
				tintColor: fg,
				useTint: true
			);
		}, {
			local Int is triW: :px(pt: 7.0 * uiSf);
			if({ triW < 7 }, { triW: 7; });
			local Int is triH: :px(pt: 4.0 * uiSf);
			if({ triH < 4 }, { triH: 4; });
			Triangle:draw(
				ctx: ctx,
				x: bx + (bw - triW) / 2,
				y: by + (bh - triH) / 2,
				w: triW,
				h: triH,
				color: fg,
				direction: direction
			);
		});
	}

	local Function is drawValueBox(DrawContext is ctx, Int is bx, Int is by, Int is bw, Int is bh, String is txt, Boolean is hl, Int is fg, Int is ph, Int is th, Int is rad, Float is sf){
		:activeTheme:surface:render(ctx: ctx, x: bx, y: by, w: bw, h: bh, scaleFactor: sf, effect: EffectConfig());
		if({ hl }, {
			ctx:fillRoundRectStyled(x: bx + 1, y: by + 1, w: bw - 2, h: bh - 2, radius: rad, fill: :highlightFill);
		});
		local Int is tw: DrawContext:measureWidth(text: txt, pixelHeight: ph);
		ctx:drawText(x: bx + (bw - tw) / 2, y: by + (bh - th) / 2, text: txt, color: fg, pixelHeight: ph);
	}

	## Paints this node onto [ctx].
	replace Function is onPaint(DrawContext is ctx){
		local Float is uiSf: :activeTheme:sizes:uiScaleFactor;
		local Float is sf: :activeScale:factor * uiSf;
		local Int is fg: :activeTheme:foreground:background:fill:baseColorA():toArgb();
		local Int is ph: :px(pt: :activeTheme:sizes:baseTextPt * uiSf);
		local Int is sph: :px(pt: :activeTheme:sizes:baseTextPt * 0.85 * uiSf);
		local Int is th: DrawContext:measureHeight(pixelHeight: ph);
		local Int is sth: DrawContext:measureHeight(pixelHeight: sph);
		local Int is rad: :px(pt: 3.0 * uiSf);
		if({ rad < 2 }, { rad: 2; });

		local Int is pad: :padPx();
		local Int is yw: :yearColW();
		local Int is cw: :colW();
		local Int is sw: :sepW();
		local Int is bh: :btnH();
		local Int is vh: :valH();
		local Int is thH: :todayH();
		local Int is gap: :gapPx();

		local Int is x0: :bounds:x + pad;
		local Int is y0: :bounds:y + pad;
		local Int is valY: y0 + bh + gap;
		local Int is dnY: valY + vh + gap;

		local Int is yrX: x0;
		local Int is mX: yrX + yw + sw;
		local Int is dX: mX + cw + sw;

		local Boolean is hl: :isHighlighted(dt: :value);
		local String is yStr: :pad4(n: :value:getYear());
		local String is mStr: :pad2(n: :value:getMonth());
		local String is dStr: :pad2(n: :value:getDay());

		## Year column
		:drawStepBtn(ctx: ctx, bx: yrX, by: y0, bw: yw, bh: bh, svg: :upIconSvg, direction: Triangle:UP, hov: :hoveredZone == 1, fg: fg);
		:drawValueBox(ctx: ctx, bx: yrX, by: valY, bw: yw, bh: vh, txt: yStr, hl: hl, fg: fg, ph: ph, th: th, rad: rad, sf: sf);
		:drawStepBtn(ctx: ctx, bx: yrX, by: dnY, bw: yw, bh: bh, svg: :downIconSvg, direction: Triangle:DOWN, hov: :hoveredZone == 2, fg: fg);

		## Dash 1
		local Int is s1w: DrawContext:measureWidth(text: '-', pixelHeight: ph);
		ctx:drawText(x: yrX + yw + (sw - s1w) / 2, y: valY + (vh - th) / 2, text: '-', color: fg, pixelHeight: ph);

		## Month column
		:drawStepBtn(ctx: ctx, bx: mX, by: y0, bw: cw, bh: bh, svg: :upIconSvg, direction: Triangle:UP, hov: :hoveredZone == 3, fg: fg);
		:drawValueBox(ctx: ctx, bx: mX, by: valY, bw: cw, bh: vh, txt: mStr, hl: hl, fg: fg, ph: ph, th: th, rad: rad, sf: sf);
		:drawStepBtn(ctx: ctx, bx: mX, by: dnY, bw: cw, bh: bh, svg: :downIconSvg, direction: Triangle:DOWN, hov: :hoveredZone == 4, fg: fg);

		## Dash 2
		local Int is s2w: DrawContext:measureWidth(text: '-', pixelHeight: ph);
		ctx:drawText(x: mX + cw + (sw - s2w) / 2, y: valY + (vh - th) / 2, text: '-', color: fg, pixelHeight: ph);

		## Day column
		:drawStepBtn(ctx: ctx, bx: dX, by: y0, bw: cw, bh: bh, svg: :upIconSvg, direction: Triangle:UP, hov: :hoveredZone == 5, fg: fg);
		:drawValueBox(ctx: ctx, bx: dX, by: valY, bw: cw, bh: vh, txt: dStr, hl: hl, fg: fg, ph: ph, th: th, rad: rad, sf: sf);
		:drawStepBtn(ctx: ctx, bx: dX, by: dnY, bw: cw, bh: bh, svg: :downIconSvg, direction: Triangle:DOWN, hov: :hoveredZone == 6, fg: fg);

		## Today button across the bottom
		local Int is todayY: dnY + bh + gap;
		local Int is innerW: :bounds:width - pad * 2;
		local EffectConfig is todayFx: if({ :hoveredZone == 7 }, { :activeTheme:effects:hover }, { EffectConfig() });
		:activeTheme:button:render(ctx: ctx, x: x0, y: todayY, w: innerW, h: thH, scaleFactor: sf, effect: todayFx);
		local Int is tw: DrawContext:measureWidth(text: 'Today', pixelHeight: sph);
		ctx:drawText(x: x0 + (innerW - tw) / 2, y: todayY + (thH - sth) / 2, text: 'Today', color: fg, pixelHeight: sph);
	}

	local Function of Int is hitZone(Int is mx, Int is my){
		if({ !:bounds:contains(px: mx, py: my) }, { return 0; });
		local Int is pad: :padPx();
		local Int is yw: :yearColW();
		local Int is cw: :colW();
		local Int is sw: :sepW();
		local Int is bh: :btnH();
		local Int is vh: :valH();
		local Int is thH: :todayH();
		local Int is gap: :gapPx();

		local Int is x0: :bounds:x + pad;
		local Int is y0: :bounds:y + pad;
		local Int is valY: y0 + bh + gap;
		local Int is dnY: valY + vh + gap;
		local Int is todayY: dnY + bh + gap;
		local Int is innerW: :bounds:width - pad * 2;

		local Int is yrX: x0;
		local Int is mX: yrX + yw + sw;
		local Int is dX: mX + cw + sw;

		if({ my >= y0 && my < y0 + bh }, {
			if({ mx >= yrX && mx < yrX + yw }, { return 1; });
			if({ mx >= mX && mx < mX + cw }, { return 3; });
			if({ mx >= dX && mx < dX + cw }, { return 5; });
		});
		if({ my >= dnY && my < dnY + bh }, {
			if({ mx >= yrX && mx < yrX + yw }, { return 2; });
			if({ mx >= mX && mx < mX + cw }, { return 4; });
			if({ mx >= dX && mx < dX + cw }, { return 6; });
		});
		if({ my >= todayY && my < todayY + thH && mx >= x0 && mx < x0 + innerW }, {
			return 7;
		});
		return 0;
	}

	## Handles the handle event callback with [ev].
	replace Function of Boolean is onHandleEvent(InputEvent is ev){
		local ParsedEvent is pe: ParsedEvent:from(ev: ev);
		if({ pe:kind == 1 }, {
			local Int is z: :hitZone(mx: pe:x, my: pe:y);
			local Boolean is changed: z != :hoveredZone;
			:hoveredZone: z;
			return changed;
		});
		if({ pe:kind == 2 && pe:isLeftButton() && !pe:pressed }, {
			local Int is z: :hitZone(mx: pe:x, my: pe:y);
			if({ z == 0 }, { return false; });
			local DateTime is candidate: :value;
			if({ z == 1 }, { candidate: :value:addYears(years: 1); });
			if({ z == 2 }, { candidate: :value:addYears(years: -1); });
			if({ z == 3 }, { candidate: :value:addMonths(months: 1); });
			if({ z == 4 }, { candidate: :value:addMonths(months: -1); });
			if({ z == 5 }, { candidate: :value:addDays(days: 1); });
			if({ z == 6 }, { candidate: :value:addDays(days: -1); });
			if({ z == 7 }, {
				local DateTime is t: DateTime:now();
				candidate: :value:withDate(year: t:getYear(), month: t:getMonth(), day: t:getDay());
			});
			local DateTime is next: :clampToLimits(dt: candidate);
			:value: next;
			local Function is cb: :onChange;
			cb(next);
			return true;
		});
		return false;
	}
}
