#! Package base:scrap
#! Compact theme-aware SVG icon button widget.

## Square icon button rendering [Theme:button] with a centered [SvgRenderer] icon.
Class of Node is IconButton{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, SignalBag]],
		['base', 'suit', [EffectConfig, InputEvent]],
		['base', 'fabric', DrawContext],
		['base', 'fabric', 'svg', SvgRenderer],
		['base', 'suit', 'layout', [Constraints, Node, Size]],
		['base', 'scrap', ParsedEvent]
	];

	String is svg: '';
	Float is sizePt: 22.0;
	Float is iconSizePt: 10.0;
	Float is padPt: 5.0;
	Boolean is tintForeground: true;
	Boolean is selectedState: false;
	Function() is onClick: local Function(){};
	local SignalBag is bag: ();
	local Boolean is hovered: false;
	local Boolean is pressed: false;

	## Initializes a compact SVG icon button with [svg], [sizePt], [iconSizePt], [padPt], [tintForeground], [selected], [tooltip], and [onClick].
	replace Function is init(
		String is svg: '',
		Float is sizePt: 22.0,
		Float is iconSizePt: 10.0,
		Float is padPt: 5.0,
		Boolean is tintForeground: true,
		Boolean | BoolEmitter is selected: false,
		String is tooltip: '',
		Function() is onClick: local Function(){}
	){
		:svg: svg;
		:sizePt: sizePt;
		:iconSizePt: iconSizePt;
		:padPt: padPt;
		:tintForeground: tintForeground;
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

	replace Function is onDispose(){
		bag:clear();
	}

	replace Function of Size is onMeasure(Constraints is c){
		local Int is sz: px(pt: sizePt * activeTheme:sizes:uiScaleFactor);
		if { sz < 18 } then { sz: 18; }
		return Size(width: c:clampW(w: sz), height: c:clampH(h: sz));
	}

	replace Function is onPaint(DrawContext is ctx){
		if { bounds:width <= 0 || bounds:height <= 0 } then { return; }
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Float is sf: activeScale:factor * uiSf;
		local EffectConfig is fx: blendInteractiveEffect(effects: activeTheme:effects, active: selectedState);
		if { pressed } then { fx: activeTheme:effects:press; }
		else if { hovered && !selectedState } then { fx: activeTheme:effects:hover; }
		activeTheme:button:render(ctx: ctx, x: bounds:x, y: bounds:y, w: bounds:width, h: bounds:height, scaleFactor: sf, effect: fx);
		if { svg:length() > 0 } then {
			local Int is padPx: px(pt: padPt * uiSf);
			if { padPx < 4 } then { padPx: 4; }
			local Int is maxIcon: bounds:width - padPx * 2;
			if { maxIcon < 8 } then { maxIcon: 8; }
			local Int is iconSz: px(pt: iconSizePt * uiSf);
			if { iconSz < 10 } then { iconSz: 10; }
			if { iconSz > maxIcon } then { iconSz: maxIcon; }
			local Int is fg: activeTheme:foreground:background:fill:baseColorA():toArgb();
			SvgRenderer:shared:draw(
				ctx: ctx,
				svgSrc: svg,
				x: bounds:x + (bounds:width - iconSz) / 2,
				y: bounds:y + (bounds:height - iconSz) / 2,
				widthPx: iconSz,
				heightPx: iconSz,
				tintColor: fg,
				useTint: tintForeground
			);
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
