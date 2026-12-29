#! Package base:scrap
#! Collapsible accordion section ([Node]) with a clickable/focusable header and expandable body content.

Class of Node is Accordion{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'suit', [AccessibleRole, InputEvent, KeyCode]],
		['base', 'fabric', [Color, DrawContext]],
		['base', 'suit', EffectConfig],
		['base', 'suit', 'layout', [Node, Size, Rect, Constraints]],
		['base', 'scrap', [Icon, ParsedEvent, Triangle]]
	];

	String is title: 'Section';
	Boolean is expanded: false;

	## Returns the semantic accessibility role (`CONTAINER`).
	replace Function of AccessibleRole is accessibleRole(){ return AccessibleRole:CONTAINER; }

	## Returns the accordion's title (falling back to [tooltip]).
	replace Function of String is accessibleLabel(){ return if({ title != '' }, { title }, { tooltip }); }
	Float is padPt: -1.0;
	String is collapsedIconSvg: '';
	String is expandedIconSvg: '';
	Int is headerTintKind: 0;
	Function is onToggle: local Function(Boolean is _expanded){};

	Boolean is hovered: false;
	Boolean is focused: false;
	Rect is headerBounds: ();
	Rect is bodyBounds: ();

	## Initializes a new [Accordion] instance with [title], [expanded], [child].
	replace Function is init(
		String is title: 'Section',
		Boolean is expanded: false,
		Node is child: (),
		Float is padPt: -1.0,
		String is collapsedIconSvg: '',
		String is expandedIconSvg: '',
		Function is onToggle: local Function(Boolean is _expanded){},
		String is tooltip: ''
	){
		:title: title;
		:expanded: expanded;
		:padPt: padPt;
		:collapsedIconSvg: collapsedIconSvg;
		:expandedIconSvg: expandedIconSvg;
		:onToggle: onToggle;
		:tooltip: tooltip;
		addChild(child: child);
		if { !expanded } then { child:visible: false; }
	}

	## Returns `true` if this node can accept keyboard focus.
	replace Function of Boolean is canFocus(){
		return true;
	}

	## Returns `true` if this node currently holds keyboard focus.
	replace Function of Boolean is isFocused(){
		return focused;
	}

	## Updates keyboard focus state to [next].
	replace Function is setFocused(Boolean is next){
		focused: next;
	}

	## Sets the expanded state programmatically.
	Function is setExpanded(Boolean is next){
		if { expanded != next } then {
			expanded: next;
			if { children:length() > 0 } then {
				children:get(index: 0):visible: next;
			}
			markLayoutDirty();
		}
	}

	local Function is toggleExpanded(){
		expanded: !expanded;
		if { children:length() > 0 } then {
			children:get(index: 0):visible: expanded;
		}
		local Function is cb: onToggle;
		cb(expanded);
		markLayoutDirty();
	}

	local Function of Int is headerHeightPx(){
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Int is px: :px(pt: (activeTheme:sizes:baseTextPt + activeTheme:sizes:controlPaddingPt * 2.5) * uiSf);
		return if({ px < 22 }, { 22 }, { px });
	}

	local Function of Int is bodyPadPx(){
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Float is pt: if({ padPt >= 0.0 }, { padPt }, { activeTheme:sizes:containerPaddingPt });
		return px(pt: pt * uiSf);
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Int is hh: headerHeightPx();
		local Int is fpx: px(pt: activeTheme:sizes:baseTextPt * uiSf);
		local Int is padX: px(pt: activeTheme:sizes:controlPaddingPt * 2.0 * uiSf);
		local Int is minHeaderW: padX * 3 + DrawContext:measureWidth(text: title, pixelHeight: fpx);
		if { !expanded || children:length() == 0 } then {
			local Int is w: if({ c:isBoundedW() }, { c:maxW }, { minHeaderW });
			if { w < minHeaderW } then { w: minHeaderW; }
			return Size(width: c:clampW(w: w), height: c:clampH(h: hh));
		}
		local Int is pad: bodyPadPx();
		local Int is availW: if({ c:isBoundedW() }, {
			if({ c:maxW > pad * 2 }, { c:maxW - pad * 2 }, { 0 })
		}, { Constraints:UNBOUNDED });
		local Int is availH: if({ c:isBoundedH() }, {
			if({ c:maxH > hh + pad * 2 }, { c:maxH - hh - pad * 2 }, { 0 })
		}, { Constraints:UNBOUNDED });
		local Size is cs: children:get(index: 0):measure(c: Constraints(minW: 0, maxW: availW, minH: 0, maxH: availH));
		local Int is contentW: cs:width + pad * 2;
		local Int is totalW: if({ contentW > minHeaderW }, { contentW }, { minHeaderW });
		if { c:isBoundedW() && c:maxW > totalW } then { totalW: c:maxW; }
		local Int is totalH: hh + cs:height + pad * 2;
		return Size(width: c:clampW(w: totalW), height: c:clampH(h: totalH));
	}

	## Arranges this node and its children inside [bounds].
	replace Function is onArrange(Rect is bounds){
		local Int is hh: headerHeightPx();
		if { hh > bounds:height } then { hh: bounds:height; }
		headerBounds: Rect(x: bounds:x, y: bounds:y, width: bounds:width, height: hh);
		if { expanded && children:length() > 0 } then {
			local Node is ch: children:get(index: 0);
			ch:visible: true;
			local Int is pad: bodyPadPx();
			local Int is bh: if({ bounds:height > hh }, { bounds:height - hh }, { 0 });
			bodyBounds: Rect(x: bounds:x, y: bounds:y + hh, width: bounds:width, height: bh);
			local Int is cw: if({ bodyBounds:width > pad * 2 }, { bodyBounds:width - pad * 2 }, { 0 });
			local Int is chH: if({ bodyBounds:height > pad * 2 }, { bodyBounds:height - pad * 2 }, { 0 });
			ch:arrange(bounds: Rect(x: bodyBounds:x + pad, y: bodyBounds:y + pad, width: cw, height: chH));
		} else {
			bodyBounds: Rect();
			if { children:length() > 0 } then {
				children:get(index: 0):visible: false;
			}
		}
	}

	## Executes paint with [ctx].
	replace Function is paint(DrawContext is ctx){
		if { !visible } then { return; }
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Float is sf: activeScale:factor * uiSf;
		local EffectConfig is fx: if({ hovered }, { activeTheme:effects:hover }, { EffectConfig() });
		if { focused && !hovered } then { fx: fx:combine(other: activeTheme:effects:focus); }
		activeTheme:button:render(
			ctx: ctx,
			x: headerBounds:x,
			y: headerBounds:y,
			w: headerBounds:width,
			h: headerBounds:height,
			scaleFactor: sf,
			effect: fx
		);
		if { headerTintKind != 0 } then {
			local Color is tc: if({ headerTintKind > 0 }, {
				activeTheme:tints:positive:baseColorA()
			}, {
				activeTheme:tints:negative:baseColorA()
			});
			ctx:fillRect(x: headerBounds:x, y: headerBounds:y, w: headerBounds:width, h: headerBounds:height, color: tc:withAlphaByte(a: 72):toArgb());
		}

		local Int is padX: px(pt: activeTheme:sizes:controlPaddingPt * 2.0 * uiSf);
		local Int is fpx: px(pt: activeTheme:sizes:baseTextPt * uiSf);
		local Int is iconSz: px(pt: (activeTheme:sizes:baseTextPt * 0.85) * uiSf);
		if { iconSz < 6 } then { iconSz: 6; }
		local Int is iconX: headerBounds:x + padX;
		local Int is iconY: headerBounds:y + ((headerBounds:height - iconSz) / 2);
		local String is customSvg: if({ expanded }, { expandedIconSvg }, { collapsedIconSvg });
		if { customSvg != '' } then {
			Icon:draw(ctx: ctx, svg: customSvg, x: iconX, y: iconY, w: iconSz, h: iconSz, tint: activeTheme:foreground);
		} else {
			local Int is fg: activeTheme:foreground:background:fill:baseColorA():toArgb();
			local Int is dir: if({ expanded }, { Triangle:DOWN }, { Triangle:RIGHT });
			Triangle:draw(ctx: ctx, x: iconX, y: iconY, w: iconSz, h: iconSz, color: fg, direction: dir);
		}

		local Int is th: DrawContext:measureHeight(pixelHeight: fpx);
		local Int is textX: iconX + iconSz + padX;
		local Int is textY: headerBounds:y + ((headerBounds:height - th) / 2);
		ctx:drawText(
			x: textX,
			y: textY,
			text: title,
			color: activeTheme:foreground:background:fill:baseColorA():toArgb(),
			pixelHeight: fpx,
			bold: true
		);

		if { expanded && bodyBounds:height > 0 && children:length() > 0 } then {
			activeTheme:panel:render(
				ctx: ctx,
				x: bodyBounds:x,
				y: bodyBounds:y,
				w: bodyBounds:width,
				h: bodyBounds:height,
				scaleFactor: sf
			);
			ctx:setClip(x: bodyBounds:x, y: bodyBounds:y, w: bodyBounds:width, h: bodyBounds:height);
			children:get(index: 0):paint(ctx: ctx);
			ctx:clearClip();
		}
	}

	## Processes input [ev] and returns `true` if handled.
	replace Function of Boolean is onEvent(InputEvent is ev){
		if { !visible } then { return false; }
		local ParsedEvent is pe: ParsedEvent:from(ev: ev);
		if { pe:kind == 1 } then {
			hovered: headerBounds:contains(px: pe:x, py: pe:y);
		}
		if { pe:kind == 2 && pe:isLeftButton() && headerBounds:contains(px: pe:x, py: pe:y) } then {
			if { !pe:pressed } then {
				toggleExpanded();
			}
			return true;
		}
		if { expanded && children:length() > 0 } then {
			if { children:get(index: 0):onEvent(ev: ev) } then { return true; }
		}
		return onHandleEvent(ev: ev);
	}

	## Handles the handle event callback with [ev].
	replace Function of Boolean is onHandleEvent(InputEvent is ev){
		local ParsedEvent is pe: ParsedEvent:from(ev: ev);
		if { pe:kind == 4 && pe:pressed && focused && (pe:key == KeyCode:ENTER || pe:key == KeyCode:SPACE) } then {
			toggleExpanded();
			return true;
		}
		return false;
	}
}
