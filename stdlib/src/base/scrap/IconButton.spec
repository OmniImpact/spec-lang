#! Package base:scrap
#! Compact theme-aware SVG icon button widget with synchronous chrome and async [Patch]-backed [ImageSvg] icon.

## Square icon button rendering [Theme:button] synchronously and its centered icon via [ImageSvg] ([Patch]).
Class of Node is IconButton{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, SignalBag]],
		['base', 'suit', [EffectConfig, InputEvent, Theme]],
		['base', 'fabric', DrawContext],
		['base', 'suit', 'layout', [Constraints, Node, Rect, Scale, Size]],
		['base', 'scrap', [ImageSvg, ParsedEvent]]
	];

	String is svg: '';
	String is label: '';
	Float is sizePt: 22.0;
	Float is iconSizePt: 10.0;
	Float is padPt: 5.0;
	Boolean is tintForeground: true;
	Boolean is selectedState: false;
	Function() is onClick: local Function(){};
	local SignalBag is bag: ();
	local ImageSvg is iconImg: ();
	local String is lastSvg: '';
	local Boolean is hovered: false;
	local Boolean is pressed: false;

	## Initializes a compact SVG icon button with optional [label], [svg], [sizePt], [iconSizePt], [padPt], [selected], [tooltip], and [onClick].
	replace Function is init(
		String is svg: '',
		String is label: '',
		Float is sizePt: 22.0,
		Float is iconSizePt: 10.0,
		Float is padPt: 5.0,
		Boolean is tintForeground: true,
		Boolean | BoolEmitter is selected: false,
		String is tooltip: '',
		Function() is onClick: local Function(){}
	){
		:svg: svg;
		:label: label;
		:sizePt: sizePt;
		:iconSizePt: iconSizePt;
		:padPt: padPt;
		:tintForeground: tintForeground;
		iconImg: ImageSvg(svg: svg, widthPt: iconSizePt, heightPt: iconSizePt, useTint: tintForeground);
		lastSvg: svg;
		match selected when [
			BoolEmitter: { (BoolEmitter is em)
				selectedState: em:current();
				bag:track(slot: 'sel', emitter: em, collector: em:collect(onEmit: local Function(Boolean is v){
					selectedState: v;
					invalidate();
				}));
			},
			Boolean: { (Boolean is v)
				selectedState: v;
			}
		]
		:tooltip: tooltip;
		:onClick: onClick;
	}

	replace Function is applyTheme(Theme is theme){
		activeTheme: theme;
		iconImg:applyTheme(theme: theme);
	}

	replace Function is setScale(Scale is scale){
		activeScale: scale;
		layoutDirty: true;
		iconImg:setScale(scale: scale);
	}

	replace Function is onDispose(){
		bag:clear();
		iconImg:onDispose();
	}

	replace Function of Boolean is stepAnimations(Int is nowMs){
		return iconImg:stepAnimations(nowMs: nowMs);
	}

	replace Function of Size is onMeasure(Constraints is c){
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Int is sz: px(pt: sizePt * uiSf);
		if { sz < 18 } then { sz: 18; }
		if { label:length() == 0 } then {
			return Size(width: c:clampW(w: sz), height: c:clampH(h: sz));
		}
		local Int is padPx: px(pt: padPt * uiSf);
		if { padPx < 4 } then { padPx: 4; }
		local Int is iconSz: px(pt: iconSizePt * uiSf);
		if { iconSz < 10 } then { iconSz: 10; }
		local Int is gapPx: px(pt: 5.0 * uiSf);
		local Int is txtPx: px(pt: activeTheme:sizes:baseTextPt * uiSf);
		local Int is txtW: (label:runeCount() * txtPx * 6) / 10;
		local Int is totalW: padPx * 2 + iconSz + gapPx + txtW + 4;
		return Size(width: c:clampW(w: totalW), height: c:clampH(h: sz));
	}

	replace Function is onPaint(DrawContext is ctx){
		if { bounds:width <= 0 || bounds:height <= 0 } then { return; }
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Float is sf: activeScale:factor * uiSf;
		local EffectConfig is fx: blendInteractiveEffect(effects: activeTheme:effects, active: selectedState);
		if { pressed } then { fx: activeTheme:effects:press; }
		else if { hovered && !selectedState } then { fx: activeTheme:effects:hover; }
		activeTheme:button:render(ctx: ctx, x: bounds:x, y: bounds:y, w: bounds:width, h: bounds:height, scaleFactor: sf, effect: fx);
		local Int is padPx: px(pt: padPt * uiSf);
		if { padPx < 4 } then { padPx: 4; }
		local Int is iconSz: px(pt: iconSizePt * uiSf);
		if { iconSz < 10 } then { iconSz: 10; }
		if { label:length() > 0 } then {
			local Int is iconX: bounds:x + padPx;
			if { svg:length() > 0 } then {
				if { svg != lastSvg } then {
					lastSvg: svg;
					iconImg:setSvg(next: svg);
				}
				iconImg:useTint: tintForeground;
				iconImg:bounds: Rect(
					x: iconX,
					y: bounds:y + (bounds:height - iconSz) / 2,
					width: iconSz,
					height: iconSz
				);
				iconImg:paint(ctx: ctx);
			}
			local Int is gapPx: px(pt: 5.0 * uiSf);
			local Int is txtPx: px(pt: activeTheme:sizes:baseTextPt * uiSf);
			local Int is txtX: iconX + iconSz + gapPx;
			local Int is txtY: bounds:y + (bounds:height - txtPx) / 2;
			local Int is fgCol: activeTheme:foreground:background:fill:baseColorA():toArgb();
			ctx:drawText(x: txtX, y: txtY, text: label, color: fgCol, pixelHeight: txtPx);
		} else if { svg:length() > 0 } then {
			if { svg != lastSvg } then {
				lastSvg: svg;
				iconImg:setSvg(next: svg);
			}
			iconImg:useTint: tintForeground;
			local Int is maxIcon: bounds:width - padPx * 2;
			if { maxIcon < 8 } then { maxIcon: 8; }
			if { iconSz > maxIcon } then { iconSz: maxIcon; }
			iconImg:bounds: Rect(
				x: bounds:x + (bounds:width - iconSz) / 2,
				y: bounds:y + (bounds:height - iconSz) / 2,
				width: iconSz,
				height: iconSz
			);
			iconImg:paint(ctx: ctx);
		}
	}

	replace Function of Boolean is onHandleEvent(InputEvent is ev){
		local ParsedEvent is pe: ParsedEvent:from(ev: ev);
		if { pe:kind == 1 } then {
			local Boolean is nextHov: containsPoint(x: pe:x, y: pe:y);
			if { nextHov != hovered } then {
				hovered: nextHov;
				invalidate();
			}
			return nextHov;
		}
		if { pe:kind == 2 && pe:isLeftButton() } then {
			if { pe:pressed && containsPoint(x: pe:x, y: pe:y) } then {
				pressed: true;
				invalidate();
				return true;
			}
			if { !pe:pressed && pressed } then {
				pressed: false;
				invalidate();
				if { containsPoint(x: pe:x, y: pe:y) } then {
					local Function() is cb: onClick;
					cb();
				}
				return true;
			}
		}
		return false;
	}
}
