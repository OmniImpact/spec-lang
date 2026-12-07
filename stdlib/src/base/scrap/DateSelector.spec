#! Package base:scrap
#! Interactive calendar month grid for picking a date, backed by [DateTime].
#! Supports optional month (4x3 grid) and year ([ScrollView]) selection,
#! min/max date limits, and highlighted dates with a custom [FillStyle].

Class of Node is DateSelector{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'sys', DateTime],
		['base', 'sys', as DateTime()],
		['base', 'struct', Array],
		['base', 'suit', InputEvent],
		['base', 'fabric', [Color, DrawContext, FillStyle, SolidFill]],
		['base', 'fabric', 'svg', SvgRenderer],
		['base', 'suit', [EffectConfig]],
		['base', 'suit', 'layout', [Node, Size, Rect, Constraints, Column]],
		['base', 'scrap', [Button, ScrollView, ParsedEvent, Triangle]]
	];

	DateTime is value: DateTime:now();
	DateTime is minDate: DateTime:of(year: 1, month: 1, day: 1);
	DateTime is maxDate: DateTime:of(year: 9999, month: 12, day: 31);
	Array of DateTime is highlightedDates: Array();
	FillStyle is highlightFill: SolidFill(colorA: Color(r: 255, g: 193, b: 7, a: 110));
	Boolean is allowMonthSelect: true;
	Boolean is allowYearSelect: true;
	Int is minYear: DateTime:now():getYear() - 100;
	Int is maxYear: DateTime:now():getYear() + 100;
	Int is viewYear: 2026;
	Int is viewMonth: 1;
	String is prevIconSvg: '';
	String is nextIconSvg: '';
	Function is onChange: local Function(DateTime is _dt){};
	local Int is hoveredZone: 0;
	local Int is viewMode: 0;
	local ScrollView is yearScroll: ScrollView();
	local Column is yearListCol: Column(gapPt: 2.0);
	local Boolean is yearListBuilt: false;

	## Initializes a new [DateSelector] instance with [value].
	replace Function is init(
		DateTime is value: DateTime:now(),
		DateTime is minDate: DateTime:of(year: 1, month: 1, day: 1),
		DateTime is maxDate: DateTime:of(year: 9999, month: 12, day: 31),
		Array of DateTime is highlightedDates: Array(),
		FillStyle is highlightFill: SolidFill(colorA: Color(r: 255, g: 193, b: 7, a: 110)),
		Boolean is allowMonthSelect: true,
		Boolean is allowYearSelect: true,
		Int is minYear: DateTime:now():getYear() - 100,
		Int is maxYear: DateTime:now():getYear() + 100,
		String is prevIconSvg: '',
		String is nextIconSvg: '',
		Function is onChange: local Function(DateTime is _dt){},
		String is tooltip: ''
	){
		:minDate: minDate;
		:maxDate: maxDate;
		:highlightedDates: highlightedDates;
		:highlightFill: highlightFill;
		:allowMonthSelect: allowMonthSelect;
		:allowYearSelect: allowYearSelect;
		:minYear: minYear;
		:maxYear: maxYear;
		local DateTime is clamped: clampToLimits(dt: value);
		:value: clamped;
		viewYear: clamped:getYear();
		viewMonth: clamped:getMonth();
		:prevIconSvg: prevIconSvg;
		:nextIconSvg: nextIconSvg;
		:onChange: onChange;
		:tooltip: tooltip;
		yearListCol: Column(gapPt: 2.0);
		yearScroll: ScrollView(child: yearListCol);
		yearScroll:setVisible(next: false);
		addChild(child: yearScroll);
	}

	local Function of Int is dateKey(Int is y, Int is m, Int is d){
		return y * 10000 + m * 100 + d;
	}

	local Function of Boolean is isInRange(Int is y, Int is m, Int is d){
		local Int is k: dateKey(y: y, m: m, d: d);
		local Int is minK: dateKey(y: minDate:getYear(), m: minDate:getMonth(), d: minDate:getDay());
		local Int is maxK: dateKey(y: maxDate:getYear(), m: maxDate:getMonth(), d: maxDate:getDay());
		return k >= minK && k <= maxK;
	}

	local Function of DateTime is clampToLimits(DateTime is dt){
		local Int is k: dateKey(y: dt:getYear(), m: dt:getMonth(), d: dt:getDay());
		local Int is minK: dateKey(y: minDate:getYear(), m: minDate:getMonth(), d: minDate:getDay());
		local Int is maxK: dateKey(y: maxDate:getYear(), m: maxDate:getMonth(), d: maxDate:getDay());
		if { k < minK } then {
			return dt:withDate(year: minDate:getYear(), month: minDate:getMonth(), day: minDate:getDay());
		}
		if { k > maxK } then {
			return dt:withDate(year: maxDate:getYear(), month: maxDate:getMonth(), day: maxDate:getDay());
		}
		return dt;
	}

	local Function of Boolean is isHighlighted(Int is y, Int is m, Int is d){
		local Int is i: 0;
		while { i < highlightedDates:length() } {
			local DateTime is h: highlightedDates:get(index: i);
			if { h:getYear() == y && h:getMonth() == m && h:getDay() == d } then { return true; }
			i: i + 1;
		}
		return false;
	}

	local Function is arrangeYearScroll(){
		if { viewMode == 2 && bounds:width > 0 && bounds:height > 0 } then {
			local Int is pad: padPx();
			local Int is x0: bounds:x + pad;
			local Int is bodyY: bounds:y + pad + hdrH() + 2;
			local Int is innerW: bounds:width - pad * 2;
			local Int is bodyH: dowH() + cellH() * 6;
			yearScroll:measure(c: Constraints(minW: innerW, maxW: innerW, minH: bodyH, maxH: bodyH));
			yearScroll:arrange(bounds: Rect(x: x0, y: bodyY, width: innerW, height: bodyH));
		}
	}

	local Function is setViewMode(Int is mode){
		viewMode: mode;
		if { mode == 2 } then {
			ensureYearList();
			yearScroll:setVisible(next: true);
			arrangeYearScroll();
			layoutDirty: true;
		} else {
			yearScroll:setVisible(next: false);
		}
	}

	local Function is ensureYearList(){
		if { yearListBuilt } then { return; }
		yearListBuilt: true;
		yearListCol:clearChildren();
		local Int is lo: minYear;
		if { minDate:getYear() > 1 && minDate:getYear() > lo } then { lo: minDate:getYear(); }
		local Int is hi: maxYear;
		if { maxDate:getYear() < 9999 && maxDate:getYear() < hi } then { hi: maxDate:getYear(); }
		if { viewYear < lo } then { lo: viewYear; }
		if { viewYear > hi } then { hi: viewYear; }
		local Int is y: lo;
		while { y <= hi } {
			local Int is yr: y;
			local Button is btn: Button(
				label: '' . yr,
				onClick: local Function(){
					viewYear: yr;
					setViewMode(mode: 0);
				}
			);
			yearListCol:addChild(child: btn);
			y: y + 1;
		}
		yearScroll:applyTheme(theme: activeTheme);
		yearScroll:setScale(scale: activeScale);
	}

	## Updates the selected date and navigates the calendar view to its month.
	Function is setValue(DateTime is next){
		local DateTime is clamped: clampToLimits(dt: next);
		value: clamped;
		viewYear: clamped:getYear();
		viewMonth: clamped:getMonth();
		setViewMode(mode: 0);
	}

	local Function of Int is cellW(){
		local Int is w: px(pt: 20.0 * activeTheme:sizes:uiScaleFactor);
		return if({ w < 16 }, { 16 }, { w });
	}

	local Function of Int is cellH(){
		local Int is h: px(pt: 18.0 * activeTheme:sizes:uiScaleFactor);
		return if({ h < 14 }, { 14 }, { h });
	}

	local Function of Int is hdrH(){
		local Int is h: px(pt: 20.0 * activeTheme:sizes:uiScaleFactor);
		return if({ h < 16 }, { 16 }, { h });
	}

	local Function of Int is dowH(){
		local Int is h: px(pt: 13.0 * activeTheme:sizes:uiScaleFactor);
		return if({ h < 11 }, { 11 }, { h });
	}

	local Function of Int is padPx(){
		local Int is p: px(pt: 2.0 * activeTheme:sizes:uiScaleFactor);
		return if({ p < 2 }, { 2 }, { p });
	}

	local Function of Int is todayBtnW(Int is hdrH){
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Int is ph: px(pt: activeTheme:sizes:baseTextPt * 0.85 * uiSf);
		local Int is tw: DrawContext:measureWidth(text: 'Today', pixelHeight: ph) + px(pt: 6.0 * uiSf);
		local Int is minW: hdrH + 8;
		return if({ tw < minW }, { minW }, { tw });
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		local Int is pad: padPx();
		local Int is w: pad * 2 + cellW() * 7;
		local Int is h: pad * 2 + hdrH() + dowH() + cellH() * 6;
		return Size(width: c:clampW(w: w), height: c:clampH(h: h));
	}

	## Arranges this node and its children inside [bounds].
	replace Function is onArrange(Rect is bounds){
		arrangeYearScroll();
	}

	local Function is drawNavBtn(DrawContext is ctx, Int is bx, Int is by, Int is bw, Int is bh, Boolean is hov, String is svg, Int is direction, Int is fg){
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Float is sf: activeScale:factor * uiSf;
		local EffectConfig is fx: if({ hov }, { activeTheme:effects:hover }, { EffectConfig() });
		activeTheme:button:render(ctx: ctx, x: bx, y: by, w: bw, h: bh, scaleFactor: sf, effect: fx);
		if { svg:length() > 0 } then {
			local Int is isz: bh - 6;
			if { isz < 8 } then { isz: 8; }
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
		} else {
			local Int is triW: px(pt: 5.0 * uiSf);
			if { triW < 5 } then { triW: 5; }
			local Int is triH: px(pt: 7.0 * uiSf);
			if { triH < 7 } then { triH: 7; }
			Triangle:draw(
				ctx: ctx,
				x: bx + (bw - triW) / 2,
				y: by + (bh - triH) / 2,
				w: triW,
				h: triH,
				color: fg,
				direction: direction
			);
		}
	}

	## Paints this node onto [ctx].
	local Function is paintCalendarHeader(
		DrawContext is ctx,
		Int is x0,
		Int is y0,
		Int is innerW,
		Int is hdrH,
		Int is fg,
		Int is ph,
		Int is sph,
		Int is th,
		Int is sth,
		Float is sf
	){
		local Int is navW: hdrH;
		local Int is todayW: todayBtnW(hdrH: hdrH);
		local Int is todayX: x0 + innerW - todayW;
		local Int is nextX: todayX - navW - 4;
		drawNavBtn(ctx: ctx, bx: x0, by: y0, bw: navW, bh: hdrH, hov: hoveredZone == 1, svg: prevIconSvg, direction: Triangle:LEFT, fg: fg);
		drawNavBtn(ctx: ctx, bx: nextX, by: y0, bw: navW, bh: hdrH, hov: hoveredZone == 2, svg: nextIconSvg, direction: Triangle:RIGHT, fg: fg);

		local EffectConfig is todayFx: if({ hoveredZone == 3 }, { activeTheme:effects:hover }, { EffectConfig() });
		activeTheme:button:render(ctx: ctx, x: todayX, y: y0, w: todayW, h: hdrH, scaleFactor: sf, effect: todayFx);
		local Int is ttw: DrawContext:measureWidth(text: 'Today', pixelHeight: sph);
		ctx:drawText(x: todayX + (todayW - ttw) / 2, y: y0 + (hdrH - sth) / 2, text: 'Today', color: fg, pixelHeight: sph);

		local String is mStr: DateTime:monthShortName(month: viewMonth);
		local String is yStr: '' . viewYear;
		local Int is mw: DrawContext:measureWidth(text: mStr, pixelHeight: ph);
		local Int is yw: DrawContext:measureWidth(text: yStr, pixelHeight: ph);
		local Int is spW: DrawContext:measureWidth(text: ' ', pixelHeight: ph);
		local Int is totalTW: mw + spW + yw;
		local Int is midLeft: x0 + navW;
		local Int is midW: nextX - midLeft;
		local Int is mTextX: midLeft + (midW - totalTW) / 2;
		local Int is yTextX: mTextX + mw + spW;

		if { allowMonthSelect && (hoveredZone == 4 || viewMode == 1) } then {
			local EffectConfig is mFx: if({ viewMode == 1 }, { activeTheme:effects:active }, { activeTheme:effects:hover });
			activeTheme:button:render(ctx: ctx, x: mTextX - 3, y: y0, w: mw + 6, h: hdrH, scaleFactor: sf, effect: mFx);
		}
		ctx:drawText(x: mTextX, y: y0 + (hdrH - th) / 2, text: mStr, color: fg, pixelHeight: ph);

		if { allowYearSelect && (hoveredZone == 5 || viewMode == 2) } then {
			local EffectConfig is yFx: if({ viewMode == 2 }, { activeTheme:effects:active }, { activeTheme:effects:hover });
			activeTheme:button:render(ctx: ctx, x: yTextX - 3, y: y0, w: yw + 6, h: hdrH, scaleFactor: sf, effect: yFx);
		}
		ctx:drawText(x: yTextX, y: y0 + (hdrH - th) / 2, text: yStr, color: fg, pixelHeight: ph);
	}

	local Function is paintMonthGrid(
		DrawContext is ctx,
		Int is x0,
		Int is bodyY,
		Int is innerW,
		Int is bodyH,
		Int is rad,
		Int is accentArgb,
		Int is accTextCol,
		Int is fg,
		Int is ph,
		Int is th,
		Float is sf
	){
		local Int is mcw: innerW / 4;
		local Int is mch: bodyH / 3;
		local Int is m: 1;
		while { m <= 12 } {
			local Int is row: (m - 1) / 4;
			local Int is col: (m - 1) - row * 4;
			local Int is mx: x0 + col * mcw + 2;
			local Int is my: bodyY + row * mch + 2;
			local Int is mbw: mcw - 4;
			local Int is mbh: mch - 4;
			local Boolean is isCurM: m == viewMonth;
			local Boolean is isHovM: hoveredZone == 200 + m;
			if { isCurM } then {
				ctx:fillRoundRect(x: mx, y: my, w: mbw, h: mbh, radius: rad, color: accentArgb);
			} else {
				if { isHovM } then {
					activeTheme:button:render(ctx: ctx, x: mx, y: my, w: mbw, h: mbh, scaleFactor: sf, effect: activeTheme:effects:hover);
				}
			}
			local String is mName: DateTime:monthShortName(month: m);
			local Int is mnw: DrawContext:measureWidth(text: mName, pixelHeight: ph);
			local Int is mCol: if({ isCurM }, { accTextCol }, { fg });
			ctx:drawText(x: mx + (mbw - mnw) / 2, y: my + (mbh - th) / 2, text: mName, color: mCol, pixelHeight: ph);
			m: m + 1;
		}
	}

	replace Function is onPaint(DrawContext is ctx){
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Float is sf: activeScale:factor * uiSf;
		local Int is fg: activeTheme:foreground:background:fill:baseColorA():toArgb();
		local Int is muted: activeTheme:foreground:background:fill:baseColorA():withAlphaByte(a: 165):toArgb();
		local Int is disabledCol: activeTheme:foreground:background:fill:baseColorA():withAlphaByte(a: 75):toArgb();
		local Int is accentArgb: activeTheme:accent:background:fill:baseColorA():toArgb();
		local Color is accCol: activeTheme:accent:background:fill:baseColorA();
		local Int is accTextCol: if({ accCol:luminance() > 0.55 }, { Color(r: 20, g: 22, b: 26):toArgb() }, { Color(r: 255, g: 255, b: 255):toArgb() });
		local Int is ph: px(pt: activeTheme:sizes:baseTextPt * uiSf);
		local Int is sph: px(pt: activeTheme:sizes:baseTextPt * 0.85 * uiSf);
		local Int is th: DrawContext:measureHeight(pixelHeight: ph);
		local Int is sth: DrawContext:measureHeight(pixelHeight: sph);
		local Int is rad: px(pt: 4.0 * uiSf);
		if { rad < 2 } then { rad: 2; }

		local Int is pad: padPx();
		local Int is x0: bounds:x + pad;
		local Int is y0: bounds:y + pad;
		local Int is innerW: bounds:width - pad * 2;
		local Int is hdrH: :hdrH();
		local Int is dowH: :dowH();
		local Int is cw: cellW();
		local Int is ch: cellH();
		if { cw * 7 < innerW } then { cw: innerW / 7; }

		## Header: prev arrow, Month + YYYY, next arrow, Today
		paintCalendarHeader(ctx: ctx, x0: x0, y0: y0, innerW: innerW, hdrH: hdrH, fg: fg, ph: ph, sph: sph, th: th, sth: sth, sf: sf);

		## Body: 0 = days, 1 = 4x3 month grid, 2 = year ScrollView (painted as child)
		local Int is bodyY: y0 + hdrH + 2;
		local Int is bodyH: dowH + ch * 6;
		if { viewMode == 1 } then {
			paintMonthGrid(
				ctx: ctx,
				x0: x0,
				bodyY: bodyY,
				innerW: innerW,
				bodyH: bodyH,
				rad: rad,
				accentArgb: accentArgb,
				accTextCol: accTextCol,
				fg: fg,
				ph: ph,
				th: th,
				sf: sf
			);
			return;
		}

		if { viewMode == 2 } then {
			return;
		}

		## Weekday header row
		local Int is d: 0;
		while { d < 7 } {
			local String is wd: DateTime:weekdayShortName(dow: d);
			local Int is wdw: DrawContext:measureWidth(text: wd, pixelHeight: sph);
			ctx:drawText(x: x0 + d * cw + (cw - wdw) / 2, y: bodyY + (dowH - sth) / 2, text: wd, color: muted, pixelHeight: sph);
			d: d + 1;
		}

		## Day grid (up to 6 rows)
		local Int is gridY: bodyY + dowH;
		local Int is firstDow: DateTime:firstDayOfMonthDow(year: viewYear, month: viewMonth);
		local Int is dim: DateTime:daysInMonth(y: viewYear, m: viewMonth);
		local DateTime is today: DateTime:now();

		local Int is day: 1;
		while { day <= dim } {
			local Int is slot: firstDow + (day - 1);
			local Int is row: slot / 7;
			local Int is col: slot - row * 7;
			local Int is cx: x0 + col * cw + 1;
			local Int is cy: gridY + row * ch + 1;
			local Int is cellInnerW: cw - 2;
			local Int is cellInnerH: ch - 2;

			local Boolean is inRange: isInRange(y: viewYear, m: viewMonth, d: day);
			local Boolean is isSel: viewYear == value:getYear() && viewMonth == value:getMonth() && day == value:getDay();
			local Boolean is isToday: viewYear == today:getYear() && viewMonth == today:getMonth() && day == today:getDay();
			local Boolean is isHl: isHighlighted(y: viewYear, m: viewMonth, d: day);
			local Boolean is isHov: inRange && hoveredZone == 100 + day;

			if { isSel } then {
				ctx:fillRoundRect(x: cx, y: cy, w: cellInnerW, h: cellInnerH, radius: rad, color: accentArgb);
			} else {
				if { isHl } then {
					ctx:fillRoundRectStyled(x: cx, y: cy, w: cellInnerW, h: cellInnerH, radius: rad, fill: highlightFill);
				}
				if { isHov } then {
					activeTheme:button:render(ctx: ctx, x: cx, y: cy, w: cellInnerW, h: cellInnerH, scaleFactor: sf, effect: activeTheme:effects:hover);
				}
				if { isToday } then {
					ctx:strokeRoundRect(x: cx, y: cy, w: cellInnerW, h: cellInnerH, radius: rad, color: accentArgb, thickness: 1);
				}
			}

			local String is ds: '' . day;
			local Int is dsw: DrawContext:measureWidth(text: ds, pixelHeight: ph);
			local Int is textCol: if({ isSel }, { accTextCol }, { if({ inRange }, { fg }, { disabledCol }) });
			ctx:drawText(x: cx + (cellInnerW - dsw) / 2, y: cy + (cellInnerH - th) / 2, text: ds, color: textCol, pixelHeight: ph);

			day: day + 1;
		}
	}

	local Function of Int is hitZone(Int is mx, Int is my){
		if { !bounds:contains(px: mx, py: my) } then { return 0; }
		local Int is pad: padPx();
		local Int is x0: bounds:x + pad;
		local Int is y0: bounds:y + pad;
		local Int is innerW: bounds:width - pad * 2;
		local Int is hdrH: :hdrH();
		local Int is dowH: :dowH();
		local Int is cw: cellW();
		local Int is ch: cellH();
		if { cw * 7 < innerW } then { cw: innerW / 7; }
		local Int is navW: hdrH;
		local Int is todayW: todayBtnW(hdrH: hdrH);
		local Int is todayX: x0 + innerW - todayW;
		local Int is nextX: todayX - navW - 4;

		if { my >= y0 && my < y0 + hdrH } then {
			if { mx >= x0 && mx < x0 + navW } then { return 1; }
			if { mx >= nextX && mx < nextX + navW } then { return 2; }
			if { mx >= todayX && mx < todayX + todayW } then { return 3; }

			local Float is uiSf: activeTheme:sizes:uiScaleFactor;
			local Int is ph: px(pt: activeTheme:sizes:baseTextPt * uiSf);
			local String is mStr: DateTime:monthShortName(month: viewMonth);
			local String is yStr: '' . viewYear;
			local Int is mw: DrawContext:measureWidth(text: mStr, pixelHeight: ph);
			local Int is yw: DrawContext:measureWidth(text: yStr, pixelHeight: ph);
			local Int is spW: DrawContext:measureWidth(text: ' ', pixelHeight: ph);
			local Int is totalTW: mw + spW + yw;
			local Int is midLeft: x0 + navW;
			local Int is midW: nextX - midLeft;
			local Int is mTextX: midLeft + (midW - totalTW) / 2;
			local Int is yTextX: mTextX + mw + spW;
			if { allowMonthSelect && mx >= mTextX - 3 && mx < mTextX + mw + 3 } then { return 4; }
			if { allowYearSelect && mx >= yTextX - 3 && mx < yTextX + yw + 3 } then { return 5; }
			return 0;
		}

		local Int is bodyY: y0 + hdrH + 2;
		local Int is bodyH: dowH + ch * 6;
		if { viewMode == 1 } then {
			if { my >= bodyY && my < bodyY + bodyH && mx >= x0 && mx < x0 + innerW } then {
				local Int is mcw: innerW / 4;
				local Int is mch: bodyH / 3;
				local Int is col: (mx - x0) / mcw;
				local Int is row: (my - bodyY) / mch;
				if { col >= 0 && col < 4 && row >= 0 && row < 3 } then {
					return 201 + row * 4 + col;
				}
			}
			return 0;
		}

		if { viewMode == 2 } then { return 0; }

		local Int is gridY: bodyY + dowH;
		if { my >= gridY && mx >= x0 } then {
			local Int is col: (mx - x0) / cw;
			local Int is row: (my - gridY) / ch;
			if { col >= 0 && col < 7 && row >= 0 && row < 6 } then {
				local Int is firstDow: DateTime:firstDayOfMonthDow(year: viewYear, month: viewMonth);
				local Int is dim: DateTime:daysInMonth(y: viewYear, m: viewMonth);
				local Int is day: row * 7 + col - firstDow + 1;
				if { day >= 1 && day <= dim } then {
					return 100 + day;
				}
			}
		}
		return 0;
	}

	## Handles the handle event callback with [ev].
	replace Function of Boolean is onHandleEvent(InputEvent is ev){
		local ParsedEvent is pe: ParsedEvent:from(ev: ev);
		if { pe:kind == 1 } then {
			local Int is z: hitZone(mx: pe:x, my: pe:y);
			local Boolean is changed: z != hoveredZone;
			hoveredZone: z;
			return changed;
		}
		if { pe:kind == 2 && pe:isLeftButton() && !pe:pressed } then {
			local Int is z: hitZone(mx: pe:x, my: pe:y);
			if { z == 1 } then {
				if { viewMode == 1 } then {
					viewYear: viewYear - 1;
				} else {
					local DateTime is prev: DateTime:of(year: viewYear, month: viewMonth, day: 1):addMonths(months: -1);
					viewYear: prev:getYear();
					viewMonth: prev:getMonth();
				}
				return true;
			}
			if { z == 2 } then {
				if { viewMode == 1 } then {
					viewYear: viewYear + 1;
				} else {
					local DateTime is nxt: DateTime:of(year: viewYear, month: viewMonth, day: 1):addMonths(months: 1);
					viewYear: nxt:getYear();
					viewMonth: nxt:getMonth();
				}
				return true;
			}
			if { z == 3 } then {
				local DateTime is t: DateTime:now();
				local DateTime is next: clampToLimits(dt: value:withDate(year: t:getYear(), month: t:getMonth(), day: t:getDay()));
				value: next;
				viewYear: next:getYear();
				viewMonth: next:getMonth();
				setViewMode(mode: 0);
				local Function is cb: onChange;
				cb(next);
				return true;
			}
			if { z == 4 && allowMonthSelect } then {
				setViewMode(mode: if({ viewMode == 1 }, { 0 }, { 1 }));
				return true;
			}
			if { z == 5 && allowYearSelect } then {
				setViewMode(mode: if({ viewMode == 2 }, { 0 }, { 2 }));
				return true;
			}
			if { z >= 201 && z <= 212 } then {
				viewMonth: z - 200;
				setViewMode(mode: 0);
				return true;
			}
			if { z >= 101 } then {
				local Int is day: z - 100;
				if { !isInRange(y: viewYear, m: viewMonth, d: day) } then { return false; }
				local DateTime is next: value:withDate(year: viewYear, month: viewMonth, day: day);
				value: next;
				local Function is cb: onChange;
				cb(next);
				return true;
			}
		}
		return false;
	}
}
