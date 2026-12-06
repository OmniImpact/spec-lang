#! Package base:scrap
#! Unified base class for floating dropdowns, menus, color pickers, and popovers
#! rendered on the overlay pass using [Theme:layer].

Class of Node is DropdownBase{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'suit', [InputEvent, KeyCode]],
		['base', 'fabric', DrawContext],
		['base', 'suit', EffectConfig],
		['base', 'suit', 'layout', [Node, Size, Rect, Constraints]],
		['base', 'scrap', ParsedEvent]
	];

	Boolean is isOpen: false;
	Boolean is hovered: false;
	Boolean is focused: false;
	Float is popupWidthPt: 180.0;
	Float is popupHeightPt: 160.0;
	Int is viewportW: 1024;
	Int is viewportH: 680;
	Rect is popupBounds: Rect();
	local Boolean is suppressNextRelease: false;
	local Boolean is isClosing: false;
	local Boolean is openedAbove: false;

	## Initializes a new [DropdownBase] instance with [popupWidthPt], [popupHeightPt].
	replace Function is init(Float is popupWidthPt: 180.0, Float is popupHeightPt: 160.0){
		:popupWidthPt: popupWidthPt;
		:popupHeightPt: popupHeightPt;
	}

	## Returns `true` if this node can accept keyboard focus.
	replace Function of Boolean is canFocus(){ return :visible; }
	## Returns `true` if this node currently holds keyboard focus.
	replace Function of Boolean is isFocused(){ return :focused; }
	## Updates keyboard focus state to [next].
	replace Function is setFocused(Boolean is next){ :focused: next; }

	## Subclasses override to refresh popup state right before opening.
	Function is onOpen(){
		local Int is _noop: 0;
	}

	## Opens the floating popup and computes its clamped overlay bounds.
	Function is open(){
		:onOpen();
		:isClosing: false;
		:isOpen: true;
		:updatePopupBounds();
		:openedAbove: :popupBounds:y < :bounds:y;
		local Float is startOffY: if({ :openedAbove }, { 4.0 }, { -4.0 });
		:anim:opacity:animate(startVal: 0.0, endVal: 1.0, durationMs: 120);
		:anim:offsetY:animate(startVal: startOffY, endVal: 0.0, durationMs: 120);
	}

	## Closes the floating popup.
	Function is close(){
		if({ !:isOpen }, { return; });
		:isOpen: false;
		:isClosing: true;
		local Float is endOffY: if({ :openedAbove }, { 3.0 }, { -3.0 });
		:anim:opacity:animateTo(target: 0.0, durationMs: 100, onComplete: Function(){
			:isClosing: false;
		});
		:anim:offsetY:animateTo(target: endOffY, durationMs: 100);
	}

	## Toggles open/closed state.
	Function is toggle(){
		if({ :isOpen }, { :close(); }, { :open(); });
	}

	## Places [popupBounds] horizontally centered on [bounds] and clamped within the viewport,
	## opening below or above [bounds] and clamping height to the available space on that side.
	Function is placePopupRect(Int is pw, Int is ph){
		local Int is vw: :viewportW;
		local Int is vh: :viewportH;
		local Int is margin: 4;
		local Int is effW: pw;
		if({ vw > margin * 2 && effW > vw - margin * 2 }, { effW: vw - margin * 2; });
		local Int is px: :bounds:x + (:bounds:width - effW) / 2;
		if({ vw > 0 && px + effW > vw - margin }, { px: vw - effW - margin; });
		local Int is minLeft: if({ :bounds:x < margin }, { if({ :bounds:x < 0 }, { 0 }, { :bounds:x }) }, { margin });
		if({ px < minLeft }, { px: if({ vw > effW + minLeft * 2 }, { minLeft }, { 0 }); });

		local Int is effH: ph;
		local Int is py: :bounds:y + :bounds:height + 2;
		if({ vh > 0 }, {
			local Int is belowSpace: vh - (:bounds:y + :bounds:height + 2) - margin;
			local Int is aboveSpace: :bounds:y - 2 - margin;
			if({ belowSpace >= effH }, {
				py: :bounds:y + :bounds:height + 2;
			}, {
				if({ aboveSpace >= effH }, {
					py: :bounds:y - effH - 2;
				}, {
					if({ belowSpace >= aboveSpace }, {
						effH: if({ belowSpace > 24 }, { belowSpace }, { 24 });
						py: :bounds:y + :bounds:height + 2;
					}, {
						effH: if({ aboveSpace > 24 }, { aboveSpace }, { 24 });
						py: :bounds:y - effH - 2;
					});
				});
			});
		});
		if({ py < margin }, { py: margin; });
		:popupBounds: Rect(x: px, y: py, width: effW, height: effH);
	}

	## Computes [popupBounds] anchored centered on this widget's [bounds].
	Function is updatePopupBounds(){
		local Int is pw: :px(pt: :popupWidthPt * :activeTheme:sizes:uiScaleFactor);
		if({ pw < :bounds:width }, { pw: :bounds:width; });
		local Int is ph: :px(pt: :popupHeightPt * :activeTheme:sizes:uiScaleFactor);
		:placePopupRect(pw: pw, ph: ph);
	}

	## Subclasses override to paint the inline trigger button/control.
	Function is onPaintTrigger(DrawContext is ctx){
		local EffectConfig is fx: if({ :hovered || :isOpen }, { :activeTheme:effects:hover }, {
			if({ :focused }, { :activeTheme:effects:focus }, { EffectConfig() })
		});
		:activeTheme:button:render(
			ctx: ctx, x: :bounds:x, y: :bounds:y, w: :bounds:width, h: :bounds:height,
			scaleFactor: :activeScale:factor * :activeTheme:sizes:uiScaleFactor, effect: fx
		);
	}

	## Subclasses override to paint content inside [popupBounds] over `theme:layer`.
	Function is onPaintPopup(DrawContext is ctx, Rect is popupRect){
		local Int is _noop: 0;
	}

	## Subclasses override to handle [InputEvent] while open inside [popupBounds].
	Function of Boolean is onPopupEvent(InputEvent is ev, Rect is popupRect){
		return false;
	}

	## Paints this node onto [ctx].
	replace Function is onPaint(DrawContext is ctx){
		:onPaintTrigger(ctx: ctx);
	}

	## Executes paint overlay with [ctx].
	replace Function is paintOverlay(DrawContext is ctx){
		if({ !:visible }, { return; });
		if({ :isOpen || :isClosing }, {
			local Float is alpha: :anim:opacity:current;
			if({ alpha <= 0.001 }, { return; });
			if({ ctx:canvas:width > 0 }, { :viewportW: ctx:canvas:width; });
			if({ ctx:canvas:height > 0 }, { :viewportH: ctx:canvas:height; });
			:updatePopupBounds();
			local Float is sf: :activeScale:factor * :activeTheme:sizes:uiScaleFactor;
			ctx:pushVisual(opacity: alpha, offsetY: :anim:offsetY:current);
			:activeTheme:layer:render(
				ctx: ctx,
				x: :popupBounds:x,
				y: :popupBounds:y,
				w: :popupBounds:width,
				h: :popupBounds:height,
				scaleFactor: sf
			);
			ctx:setClip(x: :popupBounds:x, y: :popupBounds:y, w: :popupBounds:width, h: :popupBounds:height);
			:onPaintPopup(ctx: ctx, popupRect: :popupBounds);
			ctx:clearClip();
			ctx:popVisual();
		});
	}

	## Returns `true` when has open overlay.
	replace Function of Boolean is hasOpenOverlay(){
		return :visible && :isOpen;
	}

	## Processes overlay input [ev] and returns `true` if handled.
	replace Function of Boolean is onOverlayEvent(InputEvent is ev){
		local ParsedEvent is pe: ParsedEvent:from(ev: ev);
		if({ !:visible || !:isOpen }, {
			if({ :suppressNextRelease && pe:kind == 2 && pe:isLeftButton() && !pe:pressed }, {
				:suppressNextRelease: false;
				return true;
			});
			return false;
		});
		:updatePopupBounds();
		if({ pe:kind == 4 && pe:pressed && pe:key == KeyCode:ESC }, {
			:close();
			return true;
		});
		if({ :onPopupEvent(ev: ev, popupRect: :popupBounds) }, {
			return true;
		});
		if({ pe:kind == 1 }, {
			return true;
		});
		if({ pe:kind == 3 }, {
			return true;
		});
		if({ pe:kind == 2 && pe:isLeftButton() && pe:pressed }, {
			if({ !:popupBounds:contains(px: pe:x, py: pe:y) && !:containsPoint(x: pe:x, y: pe:y) }, {
				:close();
				:suppressNextRelease: true;
				return true;
			});
		});
		return :popupBounds:contains(px: pe:x, py: pe:y);
	}

	## Handles the handle event callback with [ev].
	replace Function of Boolean is onHandleEvent(InputEvent is ev){
		local ParsedEvent is pe: ParsedEvent:from(ev: ev);
		if({ pe:kind == 1 }, {
			local Boolean is inside: :containsPoint(x: pe:x, y: pe:y);
			if({ inside != :hovered }, {
				:hovered: inside;
				return true;
			});
			return false;
		});
		if({ pe:kind == 2 && pe:isLeftButton() && !pe:pressed && :containsPoint(x: pe:x, y: pe:y) }, {
			:toggle();
			return true;
		});
		if({ pe:kind == 4 && pe:pressed && :focused }, {
			if({ KeyCode:isEnter(key: pe:key) || pe:key == KeyCode:SPACE || pe:key == KeyCode:DOWN }, {
				if({ !:isOpen }, { :open(); });
				return true;
			});
			if({ pe:key == KeyCode:ESC && :isOpen }, {
				:close();
				return true;
			});
		});
		return false;
	}
}
