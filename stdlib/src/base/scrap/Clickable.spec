#! Package base:scrap
#! Clickable container widget wrapping any child [Node] with optional [Theme:button] chrome
#! and pointer/keyboard activation (`onClick`).

## Wraps a child [Node] with hover, press, focus, selected, and disabled click behavior.
Class of Node is Clickable{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'fabric', [Color, DrawContext]],
		['base', 'suit', [AccessibleRole, EffectConfig, InputEvent, KeyCode, MouseButton]],
		['base', 'suit', 'layout', [Constraints, Node, Rect, Size]]
	];

	Boolean is selected: false;
	Boolean is hovered: false;
	Boolean is pressed: false;
	Boolean is focused: false;
	Boolean is compact: false;
	Boolean is expand: false;
	Boolean is showChrome: true;
	Boolean is circular: false;
	Boolean is alignStart: false;
	Float is diameterPt: -1.0;
	Float is padXPt: -1.0;
	Float is padYPt: -1.0;
	Function() is onClick: local Function(){};

	## Initializes a [Clickable] wrapping [child] with optional button chrome and [onClick].
	replace Function is init(
		Node is child: (),
		Boolean is enabled: true,
		Boolean is selected: false,
		Boolean is compact: false,
		Boolean is expand: false,
		Boolean is showChrome: true,
		Boolean is circular: false,
		Boolean is alignStart: false,
		Float is diameterPt: -1.0,
		Float is padXPt: -1.0,
		Float is padYPt: -1.0,
		Function() is onClick: local Function(){}
	){
		:enabled: enabled;
		:selected: selected;
		:compact: compact;
		:expand: expand;
		:showChrome: showChrome;
		:circular: circular;
		:alignStart: alignStart;
		:diameterPt: diameterPt;
		:padXPt: padXPt;
		:padYPt: padYPt;
		:onClick: onClick;
		addChild(child: child);
	}

	## Returns the semantic accessibility role (`BUTTON`).
	replace Function of AccessibleRole is accessibleRole(){ AccessibleRole:BUTTON }

	## Returns the accessibility label (defaults to [tooltip]).
	replace Function of String is accessibleLabel(){ tooltip }

	## Returns `true` when this widget can accept keyboard focus.
	replace Function of Boolean is canFocus(){ enabled }

	## Returns `true` when this widget holds keyboard focus.
	replace Function of Boolean is isFocused(){ focused }

	## Updates keyboard focus state to [next].
	replace Function is setFocused(Boolean is next){ focused: next; }

	local Function of Int is padXPx(){
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Float is pt: if({ padXPt >= 0.0 }, { padXPt }, {
			if({ compact }, { activeTheme:sizes:compactControlPaddingPt * 1.5 }, { activeTheme:sizes:controlPaddingPt * 2.0 })
		});
		return px(pt: pt * uiSf);
	}

	local Function of Int is padYPx(){
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Float is pt: if({ padYPt >= 0.0 }, { padYPt }, {
			if({ compact }, { activeTheme:sizes:compactControlPaddingPt * 0.75 }, { activeTheme:sizes:controlPaddingPt })
		});
		return px(pt: pt * uiSf);
	}

	local Function of EffectConfig is resolveEffect(){
		if { !enabled } then {
			return EffectConfig(brightness: -0.08, saturationShift: -0.5);
		}
		local EffectConfig is fx: blendInteractiveEffect(effects: activeTheme:effects, active: selected);
		if { focused && !hovered && !pressed } then {
			fx: EffectConfig(
				brightness: fx:brightness + activeTheme:effects:focus:brightness,
				saturationShift: fx:saturationShift + activeTheme:effects:focus:saturationShift,
				tintShiftDeg: fx:tintShiftDeg + activeTheme:effects:focus:tintShiftDeg,
				glowBoostPt: fx:glowBoostPt + activeTheme:effects:focus:glowBoostPt
			);
		}
		return fx;
	}

	## Measures the desired size of this node and its child within [c].
	replace Function of Size is onMeasure(Constraints is c){
		local Int is pxX: padXPx();
		local Int is pxY: padYPx();
		local Int is cw: 0;
		local Int is ch: 0;
		if { children:length() > 0 } then {
			local Constraints is inner: c:deflate(dw: pxX * 2, dh: pxY * 2);
			local Size is csz: children:get(index: 0):measure(c: inner);
			cw: csz:width;
			ch: csz:height;
		}
		local Int is w: cw + (pxX * 2);
		local Int is h: ch + (pxY * 2);
		if { circular } then {
			local Float is uiSf: activeTheme:sizes:uiScaleFactor;
			local Int is d: if({ diameterPt >= 0.0 }, { px(pt: diameterPt * uiSf) }, { if({ w > h }, { w }, { h }) });
			return Size(width: c:clampW(w: d), height: c:clampH(h: d));
		}
		if { expand && c:isBoundedW() && c:maxW > w } then { w: c:maxW; }
		return Size(width: c:clampW(w: w), height: c:clampH(h: h));
	}

	local Function of Boolean is hitPoint(Int is x, Int is y){
		if { !containsPoint(x: x, y: y) } then { return false; }
		if { !circular } then { return true; }
		local Int is cx: bounds:x + bounds:width / 2;
		local Int is cy: bounds:y + bounds:height / 2;
		local Int is r: if({ bounds:width < bounds:height }, { bounds:width }, { bounds:height }) / 2;
		local Int is dx: x - cx;
		local Int is dy: y - cy;
		return (dx * dx + dy * dy) <= (r * r);
	}

	## Centers the child inside the padded content rect of [bounds].
	replace Function is onArrange(Rect is bounds){
		if { children:length() == 0 } then { return; }
		local Int is pxX: padXPx();
		local Int is pxY: padYPx();
		local Node is child: children:get(index: 0);
		local Size is csz: child:desiredSize;
		local Int is availW: bounds:width - (pxX * 2);
		local Int is availH: bounds:height - (pxY * 2);
		if { availW < 0 } then { availW: 0; }
		if { availH < 0 } then { availH: 0; }
		local Int is cw: if({ csz:width > availW }, { availW }, { csz:width });
		local Int is ch: if({ csz:height > availH }, { availH }, { csz:height });
		local Int is cx: if({ alignStart }, { bounds:x + pxX }, { bounds:x + pxX + ((availW - cw) / 2) });
		local Int is cy: bounds:y + pxY + ((availH - ch) / 2);
		child:arrange(bounds: Rect(x: cx, y: cy, width: cw, height: ch));
	}

	## Paints optional [Theme:button] chrome behind the child onto [ctx].
	replace Function is onPaint(DrawContext is ctx){
		if { !showChrome || bounds:width <= 0 || bounds:height <= 0 } then { return; }
		local Float is sf: activeScale:factor * activeTheme:sizes:uiScaleFactor;
		if { circular } then {
			local EffectConfig is fx: resolveEffect();
			local Color is bg: fx:applyToColor(c: activeTheme:button:background:fill:baseColorA());
			local Color is edge: fx:applyToColor(c: activeTheme:button:edge:color);
			local Int is cx: bounds:x + bounds:width / 2;
			local Int is cy: bounds:y + bounds:height / 2;
			local Int is r: if({ bounds:width < bounds:height }, { bounds:width }, { bounds:height }) / 2;
			if { r > 1 } then {
				ctx:fillCircle(cx: cx, cy: cy, r: r - 1, color: bg:toArgb());
				ctx:strokeCircle(cx: cx, cy: cy, r: r - 1, color: edge:toArgb());
			}
			return;
		}
		activeTheme:button:render(
			ctx: ctx,
			x: bounds:x,
			y: bounds:y,
			w: bounds:width,
			h: bounds:height,
			scaleFactor: sf,
			effect: resolveEffect()
		);
	}

	## Handles hover, press, release, and keyboard activation for [ev].
	replace Function of Boolean is onHandleEvent(InputEvent is ev){
		if { !enabled } then { return false; }
		local Boolean is handled: false;
		match ev when [
			InputEvent:PointerEnter: local Function(Boolean is entered, Int is _x, Int is _y){
				if { !entered && hovered } then {
					hovered: false;
					anim:hoverT:animateTo(target: 0.0, durationMs: 110);
					invalidate();
				}
			},
			InputEvent:PointerMotion: local Function(Int is x, Int is y){
				local Boolean is inside: hitPoint(x: x, y: y);
				if { inside != hovered } then {
					hovered: inside;
					anim:hoverT:animateTo(target: if({ inside }, { 1.0 }, { 0.0 }), durationMs: 110);
					invalidate();
				}
				if { !inside && pressed } then {
					pressed: false;
					anim:pressT:animateTo(target: 0.0, durationMs: 70);
					invalidate();
				}
			},
			InputEvent:PointerButton: local Function(Int is button, Boolean is isPressed, Int is x, Int is y){
				if { button == 1 || button == MouseButton:LEFT:value() } then {
					local Boolean is inside: hitPoint(x: x, y: y);
					if { isPressed && inside } then {
						pressed: true;
						anim:pressT:animateTo(target: 1.0, durationMs: 70);
						invalidate();
						handled: true;
					} else if { !isPressed && pressed } then {
						pressed: false;
						anim:pressT:animateTo(target: 0.0, durationMs: 70);
						invalidate();
						if { inside } then {
							local Function() is cb: onClick;
							cb();
						}
						handled: true;
					}
				}
			},
			InputEvent:Key: local Function(Int is key, Boolean is isPressed, Int is _mods){
				if { focused && isPressed && (KeyCode:isEnter(key: key) || key == KeyCode:SPACE) } then {
					local Function() is cb: onClick;
					cb();
					handled: true;
				}
			},
			else: {}
		]
		return handled;
	}
}
