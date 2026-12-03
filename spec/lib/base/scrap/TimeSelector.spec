#! Package base:scrap
#! Interactive wall-clock time stepper (12-hour or 24-hour, optional seconds)
#! backed by [DateTime].

Class of Node is TimeSelector{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'sys', DateTime],
		['base', 'sys', as DateTime()],
		['base', 'suit', InputEvent],
		['base', 'fabric', [Color, DrawContext]],
		['base', 'fabric', 'svg', SvgRenderer],
		['base', 'suit', [Theme, EffectConfig]],
		['base', 'suit', 'layout', [Node, Size, Rect, Constraints, Scale]],
		['base', 'scrap', [ParsedEvent, as Triangle()]]
	];

	DateTime is value: DateTime:now();
	DateTime is minTime: DateTime:of(year: 2000, month: 1, day: 1, hour: 0, minute: 0, second: 0);
	DateTime is maxTime: DateTime:of(year: 2000, month: 1, day: 1, hour: 23, minute: 59, second: 59);
	Boolean is use24Hour: false;
	Boolean is showSeconds: false;
	String is upIconSvg: '';
	String is downIconSvg: '';
	Function is onChange: local Function(DateTime is _dt){};
	local Int is hoveredZone: 0;

	## Initializes a new [TimeSelector] instance with [value].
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
		:minTime: minTime;
		:maxTime: maxTime;
		:use24Hour: use24Hour;
		:showSeconds: showSeconds;
		:upIconSvg: upIconSvg;
		:downIconSvg: downIconSvg;
		:onChange: onChange;
		:tooltip: tooltip;
		:value: :clampToLimits(dt: value);
	}

	local Function of Int is timeSec(DateTime is dt){
		return dt:getHour() * 3600 + dt:getMinute() * 60 + dt:getSecond();
	}

	local Function of DateTime is clampToLimits(DateTime is dt){
		local Int is s: :timeSec(dt: dt);
		local Int is minS: :timeSec(dt: :minTime);
		local Int is maxS: :timeSec(dt: :maxTime);
		if({ s < minS }, {
			return dt:withTime(hour: :minTime:getHour(), minute: :minTime:getMinute(), second: :minTime:getSecond());
		});
		if({ s > maxS }, {
			return dt:withTime(hour: :maxTime:getHour(), minute: :maxTime:getMinute(), second: :maxTime:getSecond());
		});
		return dt;
	}

	## Updates the selected time (clamped to [minTime]..[maxTime]).
	Function is setValue(DateTime is next){
		:value: :clampToLimits(dt: next);
	}

	local Function of String is pad2(Int is n){
		if({ n < 10 }, { return '0' . n; });
		return '' . n;
	}

	local Function of Int is padPx(){
		local Int is p: :px(pt: 2.0 * :activeTheme:sizes:uiScaleFactor);
		return if({ p < 2 }, { 2 }, { p });
	}

	local Function of Int is colW(){
		local Int is w: :px(pt: 24.0 * :activeTheme:sizes:uiScaleFactor);
		return if({ w < 20 }, { 20 }, { w });
	}

	local Function of Int is sepW(){
		local Int is w: :px(pt: 6.0 * :activeTheme:sizes:uiScaleFactor);
		return if({ w < 4 }, { 4 }, { w });
	}

	local Function of Int is ampmW(){
		local Int is w: :px(pt: 26.0 * :activeTheme:sizes:uiScaleFactor);
		return if({ w < 20 }, { 20 }, { w });
	}

	local Function of Int is btnH(){
		local Int is h: :px(pt: 16.0 * :activeTheme:sizes:uiScaleFactor);
		return if({ h < 14 }, { 14 }, { h });
	}

	local Function of Int is valH(){
		local Int is h: :px(pt: 20.0 * :activeTheme:sizes:uiScaleFactor);
		return if({ h < 16 }, { 16 }, { h });
	}

	local Function of Int is nowH(){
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
		local Int is cw: :colW();
		local Int is sw: :sepW();
		local Int is aw: :ampmW();
		local Int is gap: :gapPx();
		local Int is cols: if({ :showSeconds }, { 3 }, { 2 });
		local Int is w: pad * 2 + cw * cols + sw * (cols - 1);
		if({ !:use24Hour }, { w: w + gap + aw; });
		local Int is h: pad * 2 + :btnH() * 2 + :valH() + gap * 3 + :nowH();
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

	local Function is drawBtn(DrawContext is ctx, Int is bx, Int is by, Int is bw, Int is bh, String is label, Boolean is hov, Int is fg, Int is ph){
		local Float is sf: :activeScale:factor * :activeTheme:sizes:uiScaleFactor;
		local EffectConfig is fx: if({ hov }, { :activeTheme:effects:hover }, { EffectConfig() });
		:activeTheme:button:render(ctx: ctx, x: bx, y: by, w: bw, h: bh, scaleFactor: sf, effect: fx);
		local Int is tw: DrawContext:measureWidth(text: label, pixelHeight: ph);
		local Int is th: DrawContext:measureHeight(pixelHeight: ph);
		ctx:drawText(x: bx + (bw - tw) / 2, y: by + (bh - th) / 2, text: label, color: fg, pixelHeight: ph);
	}

	## Paints this node onto [ctx].
	replace Function is onPaint(DrawContext is ctx){
		local Float is uiSf: :activeTheme:sizes:uiScaleFactor;
		local Float is sf: :activeScale:factor * uiSf;
		local Int is fg: :activeTheme:foreground:background:fill:baseColorA():toArgb();
		local Int is ph: :px(pt: :activeTheme:sizes:baseTextPt * uiSf);
		local Int is sph: :px(pt: :activeTheme:sizes:baseTextPt * 0.85 * uiSf);
		local Int is th: DrawContext:measureHeight(pixelHeight: ph);

		local Int is pad: :padPx();
		local Int is cw: :colW();
		local Int is sw: :sepW();
		local Int is aw: :ampmW();
		local Int is bh: :btnH();
		local Int is vh: :valH();
		local Int is nh: :nowH();
		local Int is gap: :gapPx();

		local Int is x0: :bounds:x + pad;
		local Int is y0: :bounds:y + pad;
		local Int is valY: y0 + bh + gap;
		local Int is dnY: valY + vh + gap;

		local Int is hX: x0;
		local Int is mX: hX + cw + sw;
		local Int is sX: mX + cw + sw;
		local Int is ampmX: if({ :showSeconds }, { sX + cw + gap }, { mX + cw + gap });

		local Int is hDisp: if({ :use24Hour }, { :value:getHour() }, { :value:hour12() });
		local String is hStr: :pad2(n: hDisp);
		local String is mStr: :pad2(n: :value:getMinute());
		local String is sStr: :pad2(n: :value:getSecond());

		## Hour column
		:drawStepBtn(ctx: ctx, bx: hX, by: y0, bw: cw, bh: bh, svg: :upIconSvg, direction: Triangle:UP, hov: :hoveredZone == 1, fg: fg);
		:activeTheme:surface:render(ctx: ctx, x: hX, y: valY, w: cw, h: vh, scaleFactor: sf, effect: EffectConfig());
		local Int is hw: DrawContext:measureWidth(text: hStr, pixelHeight: ph);
		ctx:drawText(x: hX + (cw - hw) / 2, y: valY + (vh - th) / 2, text: hStr, color: fg, pixelHeight: ph);
		:drawStepBtn(ctx: ctx, bx: hX, by: dnY, bw: cw, bh: bh, svg: :downIconSvg, direction: Triangle:DOWN, hov: :hoveredZone == 2, fg: fg);

		## Colon 1
		local Int is c1w: DrawContext:measureWidth(text: ':', pixelHeight: ph);
		ctx:drawText(x: hX + cw + (sw - c1w) / 2, y: valY + (vh - th) / 2, text: ':', color: fg, pixelHeight: ph);

		## Minute column
		:drawStepBtn(ctx: ctx, bx: mX, by: y0, bw: cw, bh: bh, svg: :upIconSvg, direction: Triangle:UP, hov: :hoveredZone == 3, fg: fg);
		:activeTheme:surface:render(ctx: ctx, x: mX, y: valY, w: cw, h: vh, scaleFactor: sf, effect: EffectConfig());
		local Int is mw: DrawContext:measureWidth(text: mStr, pixelHeight: ph);
		ctx:drawText(x: mX + (cw - mw) / 2, y: valY + (vh - th) / 2, text: mStr, color: fg, pixelHeight: ph);
		:drawStepBtn(ctx: ctx, bx: mX, by: dnY, bw: cw, bh: bh, svg: :downIconSvg, direction: Triangle:DOWN, hov: :hoveredZone == 4, fg: fg);

		if({ :showSeconds }, {
			local Int is c2w: DrawContext:measureWidth(text: ':', pixelHeight: ph);
			ctx:drawText(x: mX + cw + (sw - c2w) / 2, y: valY + (vh - th) / 2, text: ':', color: fg, pixelHeight: ph);

			:drawStepBtn(ctx: ctx, bx: sX, by: y0, bw: cw, bh: bh, svg: :upIconSvg, direction: Triangle:UP, hov: :hoveredZone == 5, fg: fg);
			:activeTheme:surface:render(ctx: ctx, x: sX, y: valY, w: cw, h: vh, scaleFactor: sf, effect: EffectConfig());
			local Int is stw: DrawContext:measureWidth(text: sStr, pixelHeight: ph);
			ctx:drawText(x: sX + (cw - stw) / 2, y: valY + (vh - th) / 2, text: sStr, color: fg, pixelHeight: ph);
			:drawStepBtn(ctx: ctx, bx: sX, by: dnY, bw: cw, bh: bh, svg: :downIconSvg, direction: Triangle:DOWN, hov: :hoveredZone == 6, fg: fg);
		});

		if({ !:use24Hour }, {
			local String is ap: if({ :value:isPm() }, { 'PM' }, { 'AM' });
			:drawBtn(ctx: ctx, bx: ampmX, by: valY, bw: aw, bh: vh, label: ap, hov: :hoveredZone == 7, fg: fg, ph: sph);
		});

		## Now button across the bottom
		local Int is nowY: dnY + bh + gap;
		local Int is innerW: :bounds:width - pad * 2;
		:drawBtn(ctx: ctx, bx: x0, by: nowY, bw: innerW, bh: nh, label: 'Now', hov: :hoveredZone == 8, fg: fg, ph: sph);
	}

	local Function of Int is hitZone(Int is mx, Int is my){
		if({ !:bounds:contains(px: mx, py: my) }, { return 0; });
		local Int is pad: :padPx();
		local Int is cw: :colW();
		local Int is sw: :sepW();
		local Int is aw: :ampmW();
		local Int is bh: :btnH();
		local Int is vh: :valH();
		local Int is nh: :nowH();
		local Int is gap: :gapPx();

		local Int is x0: :bounds:x + pad;
		local Int is y0: :bounds:y + pad;
		local Int is valY: y0 + bh + gap;
		local Int is dnY: valY + vh + gap;
		local Int is nowY: dnY + bh + gap;
		local Int is innerW: :bounds:width - pad * 2;

		local Int is hX: x0;
		local Int is mX: hX + cw + sw;
		local Int is sX: mX + cw + sw;
		local Int is ampmX: if({ :showSeconds }, { sX + cw + gap }, { mX + cw + gap });

		if({ my >= y0 && my < y0 + bh }, {
			if({ mx >= hX && mx < hX + cw }, { return 1; });
			if({ mx >= mX && mx < mX + cw }, { return 3; });
			if({ :showSeconds && mx >= sX && mx < sX + cw }, { return 5; });
		});
		if({ my >= dnY && my < dnY + bh }, {
			if({ mx >= hX && mx < hX + cw }, { return 2; });
			if({ mx >= mX && mx < mX + cw }, { return 4; });
			if({ :showSeconds && mx >= sX && mx < sX + cw }, { return 6; });
		});
		if({ !:use24Hour && my >= valY && my < valY + vh && mx >= ampmX && mx < ampmX + aw }, {
			return 7;
		});
		if({ my >= nowY && my < nowY + nh && mx >= x0 && mx < x0 + innerW }, {
			return 8;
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
			local Int is hr: :value:getHour();
			local Int is mn: :value:getMinute();
			local Int is sc: :value:getSecond();
			if({ z == 1 }, { hr: (hr + 1) % 24; });
			if({ z == 2 }, { hr: (hr + 23) % 24; });
			if({ z == 3 }, { mn: (mn + 1) % 60; });
			if({ z == 4 }, { mn: (mn + 59) % 60; });
			if({ z == 5 }, { sc: (sc + 1) % 60; });
			if({ z == 6 }, { sc: (sc + 59) % 60; });
			if({ z == 7 }, { hr: (hr + 12) % 24; });
			local DateTime is candidate: if({ z == 8 }, {
				local DateTime is t: DateTime:now();
				:value:withTime(hour: t:getHour(), minute: t:getMinute(), second: t:getSecond())
			}, {
				:value:withTime(hour: hr, minute: mn, second: sc)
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
