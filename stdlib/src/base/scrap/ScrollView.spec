#! Package base:scrap
#! Scrollable viewport using [Theme:groove] for the track, [Theme:button] for the thumb,
#! up/down end-cap step buttons, and optional inner jump-to-start / jump-to-end buttons.

Class of Node is ScrollView{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'sys', Time],
		['base', 'suit', [AccessibleRole, InputEvent]],
		['base', 'fabric', [AnimEasing, DrawContext]],
		['base', 'suit', EffectConfig],
		['base', 'suit', 'layout', [Node, Size, Rect, Constraints]],
		['base', 'scrap', [Icon, Line, ParsedEvent, ScrollPhysics, Triangle]]
	];

	Int is scrollX: 0;
	Int is scrollY: 0;
	Int is contentW: 0;
	Int is contentH: 0;
	Float is stepPt: -1.0;
	Int is stepPx: -1;
	Float is barWidthPt: 0.0;
	Boolean is compact: false;
	Boolean is horizontal: false;
	Boolean is smoothScroll: true;
	Boolean is showEndCaps: true;
	Boolean is showJumpButtons: true;
	String is upIconSvg: '';
	String is downIconSvg: '';
	String is jumpUpIconSvg: '';
	String is jumpDownIconSvg: '';
	String is leftIconSvg: '';
	String is rightIconSvg: '';
	String is jumpLeftIconSvg: '';
	String is jumpRightIconSvg: '';
	Boolean is thumbHovered: false;
	Boolean is thumbDragging: false;
	Boolean is hThumbHovered: false;
	Boolean is hThumbDragging: false;
	local Int is dragStartX: 0;
	local Int is dragStartY: 0;
	local Int is dragStartScrollX: 0;
	local Int is dragStartScrollY: 0;
	local Int is targetScrollX: 0;
	local Int is targetScrollY: 0;
	local ScrollPhysics is physX: ();
	local ScrollPhysics is physY: ();
	local Time is clock: ();
	local Int is stickyEndMs: 0;
	Int is stickyNowMsOverride: -1;
	local Int is lastPtrX: -1;
	local Int is lastPtrY: -1;
	local Boolean is childHovered: false;
	local Boolean is childPressed: false;

	Function is onStartAction: local Function(){};
	Function is onEndAction: local Function(){};
	Function is onScroll: local Function(Int is _sx, Int is _sy){};
	local Int is lastNotifiedX: 0;
	local Int is lastNotifiedY: 0;
	Boolean is hasCustomStartAction: false;
	Boolean is hasCustomEndAction: false;

	## Initializes a new [ScrollView] instance with [child].
	replace Function is init(
		Node is child: (),
		Boolean is horizontal: false,
		Boolean is compact: false,
		Boolean is smoothScroll: true,
		Boolean is showEndCaps: true,
		Boolean is showJumpButtons: true,
		Float is stepPt: -1.0,
		Int is stepPx: -1
	){
		:horizontal: horizontal;
		:compact: compact;
		:smoothScroll: smoothScroll;
		:showEndCaps: showEndCaps;
		:showJumpButtons: showJumpButtons;
		:stepPt: stepPt;
		:stepPx: stepPx;
		clipChildren: true;
		addChild(child: child);
	}

	## Computes/returns eff step px (`Int`).
	Function of Int is effStepPx(){
		if { stepPx > 0 } then { return stepPx; }
		local Float is pt: if({ stepPt > 0.0 }, { stepPt }, { activeTheme:sizes:baseTextPt * 3.6 });
		local Int is px: :px(pt: pt * activeTheme:sizes:uiScaleFactor);
		return if({ px < 4 }, { 4 }, { px });
	}

	## Updates whether horizontal scrolling is enabled and resets scrollX when disabled.
	Function is setHorizontal(Boolean is next){
		if { horizontal != next } then {
			horizontal: next;
			if { !next } then { scrollX: 0; }
			markLayoutDirty();
		}
	}

	## Overrides the default scroll-to-start button action.
	Function is setStartAction(Function is action){
		onStartAction: action;
		hasCustomStartAction: true;
	}

	## Overrides the default scroll-to-end button action.
	Function is setEndAction(Function is action){
		onEndAction: action;
		hasCustomEndAction: true;
	}

	## Sets the callback invoked when [scrollX] or [scrollY] changes.
	Function is setOnScroll(Function is action){
		onScroll: action;
	}

	local Function of Int is currentMs(){
		if { stickyNowMsOverride >= 0 } then { return stickyNowMsOverride; }
		return clock:monotonicMs();
	}

	local Function of Boolean is isStickyHold(Int is nowMs){
		local Int is delayMs: activeTheme:sizes:scrollStickyDelayMs;
		if { delayMs <= 0 || stickyEndMs <= 0 } then { return false; }
		return (nowMs - stickyEndMs) < delayMs;
	}

	local Function of Int is clampX(Int is x){
		local Int is mx: maxScrollX();
		if { x < 0 } then { return 0; }
		if { x > mx } then { return mx; }
		return x;
	}

	local Function of Int is clampY(Int is y){
		local Int is my: maxScrollY();
		if { y < 0 } then { return 0; }
		if { y > my } then { return my; }
		return y;
	}

	## Scrolls to ([x], [y]), using smooth scrolling and smart-jump when [animate] and [smoothScroll] are true.
	Function is scrollTo(Int is x: -1, Int is y: -1, Boolean is animate: true){
		if { x >= 0 } then { scrollToX(x: x, animate: animate); }
		if { y >= 0 } then { scrollToY(y: y, animate: animate); }
	}

	local Function is repositionChild(){
		if { children:length() > 0 } then {
			if { contentW <= 0 && contentH <= 0 } then {
				onArrange(bounds: bounds);
				return;
			}
			local Node is ch: children:get(index: 0);
			clampScroll();
			if { horizontal } then {
				local Int is vw: viewW();
				local Int is arrW: if({ contentW > vw }, { contentW }, { vw });
				local Int is vh: viewH();
				local Int is arrH: if({ contentH > vh }, { contentH }, { vh });
				ch:arrange(bounds: Rect(x: bounds:x - scrollX, y: bounds:y - scrollY, width: arrW, height: arrH));
			} else {
				local Int is bw: if({ needsScrollbar() }, { barW() }, { 0 });
				local Int is cw: bounds:width - bw;
				if { cw < 0 } then { cw: 0; }
				local Int is vh: viewH();
				local Int is arrH: if({ contentH > vh }, { contentH }, { vh });
				ch:arrange(bounds: Rect(x: bounds:x, y: bounds:y - scrollY, width: cw, height: arrH));
			}
			if { scrollX != lastNotifiedX || scrollY != lastNotifiedY } then {
				lastNotifiedX: scrollX;
				lastNotifiedY: scrollY;
				onScroll(sx: scrollX, sy: scrollY);
			}
		}
	}

	## Shifts [scrollX] and [scrollY] immediately by ([dx], [dy]) without animation.
	Function is shiftScrollOffset(Int is dx, Int is dy){
		if { dx != 0 } then {
			scrollX: scrollX + dx;
			if { scrollX < 0 } then { scrollX: 0; }
			targetScrollX: scrollX;
			physX:sync(pos: scrollX);
			anim:offsetX:stop(snapVal: :scrollX as Float);
		}
		if { dy != 0 } then {
			scrollY: scrollY + dy;
			if { scrollY < 0 } then { scrollY: 0; }
			targetScrollY: scrollY;
			physY:sync(pos: scrollY);
			anim:offsetY:stop(snapVal: :scrollY as Float);
		}
	}

	local Function is scrollToX(Int is x, Boolean is animate: true){
		local Int is target: clampX(x: x);
		targetScrollX: target;
		physX:sync(pos: target);
		if { !animate || !smoothScroll } then {
			anim:offsetX:stop(snapVal: target as Float);
			scrollX: target;
			repositionChild();
			return;
		}
		local Int is page: viewW();
		if { page < 1 } then { page: bounds:width; }
		local Int is diff: target - scrollX;
		if { page > 0 } then {
			if { diff > page } then {
				scrollX: clampX(x: target - page);
			} else {
				if { diff < -page } then { scrollX: clampX(x: target + page); }
			}
		}
		if { scrollX == target } then {
			anim:offsetX:stop(snapVal: target as Float);
			repositionChild();
			return;
		}
		anim:offsetX:animate(
			startVal: :scrollX as Float,
			endVal: target as Float,
			durationMs: 140,
			easing: AnimEasing:EASE_OUT,
			onComplete: Function(){
				scrollX: clampX(x: targetScrollX);
				repositionChild();
			}
		);
		repositionChild();
	}

	local Function is scrollToY(Int is y, Boolean is animate: true){
		local Int is target: clampY(y: y);
		targetScrollY: target;
		physY:sync(pos: target);
		if { !animate || !smoothScroll } then {
			anim:offsetY:stop(snapVal: target as Float);
			scrollY: target;
			repositionChild();
			return;
		}
		local Int is page: viewH();
		if { page < 1 } then { page: bounds:height; }
		local Int is diff: target - scrollY;
		if { page > 0 } then {
			if { diff > page } then {
				scrollY: clampY(y: target - page);
			} else {
				if { diff < -page } then { scrollY: clampY(y: target + page); }
			}
		}
		if { scrollY == target } then {
			anim:offsetY:stop(snapVal: target as Float);
			repositionChild();
			return;
		}
		anim:offsetY:animate(
			startVal: :scrollY as Float,
			endVal: target as Float,
			durationMs: 140,
			easing: AnimEasing:EASE_OUT,
			onComplete: Function(){
				scrollY: clampY(y: targetScrollY);
				repositionChild();
			}
		);
		repositionChild();
	}

	## Advances active animations to [nowMs], returning `true` while still animating.
	replace Function of Boolean is stepAnimations(Int is nowMs){
		if { !visible } then { return false; }
		local Boolean is xWas: anim:offsetX:active;
		local Boolean is yWas: anim:offsetY:active;
		local Boolean is busy: anim:step(nowMs: nowMs);
		local Boolean is pxWas: physX:isMoving();
		local Boolean is pyWas: physY:isMoving();
		if { physX:step(nowMs: nowMs, cfg: activeTheme:scroll) } then { busy: true; }
		if { physY:step(nowMs: nowMs, cfg: activeTheme:scroll) } then { busy: true; }
		local Int is i: 0;
		while { i < children:length() } {
			if { children:get(index: i):stepAnimations(nowMs: nowMs) } then {
				busy: true;
			}
			i: i + 1;
		}
		if { xWas || yWas || pxWas || pyWas } then {
			if { xWas && anim:offsetX:active } then { scrollX: (anim:offsetX:current + 0.5) as Int; }
			if { yWas && anim:offsetY:active } then { scrollY: (anim:offsetY:current + 0.5) as Int; }
			if { pxWas } then { scrollX: physX:currentInt(); targetScrollX: scrollX; }
			if { pyWas } then { scrollY: physY:currentInt(); targetScrollY: scrollY; }
			clampScroll();
			repositionChild();
		}
		return busy;
	}

	## Executes ensure child visible with [targetBounds].
	## Returns the semantic accessibility role (`SCROLL_AREA`).
	replace Function of AccessibleRole is accessibleRole(){ return AccessibleRole:SCROLL_AREA; }

	replace Function is ensureChildVisible(Rect is targetBounds){
		local Int is vw: viewW();
		local Int is vh: viewH();
		if { needsHScrollbar() && vw > 0 } then {
			local Int is relL: targetBounds:x - bounds:x;
			local Int is relR: relL + targetBounds:width;
			if { relL < 0 } then {
				scrollToX(x: scrollX + relL, animate: smoothScroll);
			} else { if { relR > vw } then {
				scrollToX(x: scrollX + (relR - vw), animate: smoothScroll);
			} }
		}
		if { needsScrollbar() && vh > 0 } then {
			local Int is relT: targetBounds:y - bounds:y;
			local Int is relB: relT + targetBounds:height;
			if { relT < 0 } then {
				scrollToY(y: scrollY + relT, animate: smoothScroll);
			} else { if { relB > vh } then {
				scrollToY(y: scrollY + (relB - vh), animate: smoothScroll);
			} }
		}
		notifyParentEnsureVisible(targetBounds: bounds);
	}

	## Scrolls to the top of the content.
	Function is scrollToStart(){
		scrollToY(y: 0, animate: smoothScroll);
	}

	## Scrolls to the bottom of the content.
	Function is scrollToEnd(){
		scrollToY(y: maxScrollY(), animate: smoothScroll);
	}

	local Function of Int is viewH(){
		local Int is h: bounds:height - (if({ needsHScrollbarRaw() }, { barW() }, { 0 }));
		return if({ h > 0 }, { h }, { 0 });
	}

	local Function of Int is viewW(){
		local Int is w: bounds:width - (if({ needsScrollbar() }, { barW() }, { 0 }));
		return if({ w > 0 }, { w }, { 0 });
	}

	local Function of Boolean is needsHScrollbarRaw(){
		if { !horizontal || bounds:width <= 0 } then { return false; }
		local Int is bw: barW();
		local Int is vBar: if({ contentH > bounds:height && bounds:height > 0 }, { bw }, { 0 });
		return contentW > (bounds:width - vBar);
	}

	local Function of Boolean is needsHScrollbar(){
		return needsHScrollbarRaw() && bounds:height > 0;
	}

	Function of Int is maxScrollX(){
		local Int is m: contentW - viewW();
		return if({ m > 0 }, { m }, { 0 });
	}

	Function of Int is maxScrollY(){
		local Int is m: contentH - viewH();
		return if({ m > 0 }, { m }, { 0 });
	}

	local Function is clampScroll(){
		local Int is mx: maxScrollX();
		local Int is prevX: scrollX;
		if { scrollX < 0 } then { scrollX: 0; }
		if { scrollX > mx } then { scrollX: mx; }
		if { targetScrollX < 0 } then { targetScrollX: 0; }
		if { targetScrollX > mx } then { targetScrollX: mx; }
		if { scrollX != prevX } then {
			physX:sync(pos: scrollX);
			anim:offsetX:stop(snapVal: :scrollX as Float);
		}
		local Int is my: maxScrollY();
		local Int is prevY: scrollY;
		if { scrollY < 0 } then { scrollY: 0; }
		if { scrollY > my } then { scrollY: my; }
		if { targetScrollY < 0 } then { targetScrollY: 0; }
		if { targetScrollY > my } then { targetScrollY: my; }
		if { scrollY != prevY } then {
			physY:sync(pos: scrollY);
			anim:offsetY:stop(snapVal: :scrollY as Float);
		}
	}

	local Function of Int is barW(){
		local Float is pt: if({ barWidthPt > 0.0 }, { barWidthPt }, {
			if({ compact }, { activeTheme:sizes:compactScrollbarSizePt }, { activeTheme:sizes:scrollbarSizePt })
		});
		local Int is w: px(pt: pt * activeTheme:sizes:uiScaleFactor);
		return if({ w < 6 }, { 6 }, { w });
	}

	## Returns the scrollbar track thickness in physical pixels.
	Function of Int is scrollbarSizePx(){
		return barW();
	}

	local Function of Boolean is needsScrollbar(){
		if { bounds:height <= 0 } then { return false; }
		local Int is hBar: if({ horizontal && contentW > bounds:width }, { barW() }, { 0 });
		return contentH > (bounds:height - hBar);
	}

	local Function of Int is btnSize(){
		return barW();
	}

	local Function of Rect is trackRect(){
		local Int is bw: barW();
		local Int is bx: bounds:x + bounds:width - bw;
		local Int is vh: viewH();
		local Int is topBtns: (if({ showEndCaps }, { 1 }, { 0 }) + if({ showJumpButtons }, { 1 }, { 0 })) * btnSize();
		local Int is botBtns: topBtns;
		local Int is ty: bounds:y + topBtns;
		local Int is th: vh - topBtns - botBtns;
		if { th < 8 } then { th: 8; }
		return Rect(x: bx, y: ty, width: bw, height: th);
	}

	local Function of Rect is thumbRect(){
		local Rect is tr: trackRect();
		local Int is maxS: maxScrollY();
		local Int is vh: viewH();
		if { maxS <= 0 || contentH <= 0 } then { return tr; }
		local Int is th: (tr:height * vh) / contentH;
		if { th < 18 } then { th: 18; }
		if { th > tr:height } then { th: tr:height; }
		local Int is travel: tr:height - th;
		local Int is ty: tr:y + ((travel * scrollY) / maxS);
		return Rect(x: tr:x + 1, y: ty, width: tr:width - 2, height: th);
	}

	local Function of Rect is hTrackRect(){
		local Int is bw: barW();
		local Int is by: bounds:y + bounds:height - bw;
		local Int is vw: viewW();
		local Int is leftBtns: (if({ showEndCaps }, { 1 }, { 0 }) + if({ showJumpButtons }, { 1 }, { 0 })) * btnSize();
		local Int is rightBtns: leftBtns;
		local Int is tx: bounds:x + leftBtns;
		local Int is tw: vw - leftBtns - rightBtns;
		if { tw < 8 } then { tw: 8; }
		return Rect(x: tx, y: by, width: tw, height: bw);
	}

	local Function of Rect is hThumbRect(){
		local Rect is tr: hTrackRect();
		local Int is maxS: maxScrollX();
		local Int is vw: viewW();
		if { maxS <= 0 || contentW <= 0 } then { return tr; }
		local Int is tw: (tr:width * vw) / contentW;
		if { tw < 18 } then { tw: 18; }
		if { tw > tr:width } then { tw: tr:width; }
		local Int is travel: tr:width - tw;
		local Int is tx: tr:x + ((travel * scrollX) / maxS);
		return Rect(x: tx, y: tr:y + 1, width: tw, height: tr:height - 2);
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		local Int is bw: barW();
		local Int is availW: if({ horizontal }, {
			Constraints:UNBOUNDED
		}, {
			if({ c:isBoundedW() && c:maxW > bw }, { c:maxW - bw }, { c:maxW })
		});
		if { children:length() > 0 } then {
			local Constraints is cc: (minW: 0, maxW: availW, minH: 0, maxH: Constraints:UNBOUNDED);
			local Size is csz: children:get(index: 0):measure(c: cc);
			contentW: csz:width;
			contentH: csz:height;
			local Int is extraH: if({ horizontal }, { bw }, { 0 });
			return Size(width: c:clampW(w: csz:width + bw), height: c:clampH(h: csz:height + extraH));
		}
		contentW: 0;
		contentH: 0;
		return Size(width: c:clampW(w: 0), height: c:clampH(h: 0));
	}

	## Arranges this node and its children inside [bounds].
	replace Function is onArrange(Rect is bounds){
		if { children:length() > 0 } then {
			local Node is ch: children:get(index: 0);
			local Boolean is chDirty: ch:layoutDirty;
			if { horizontal } then {
				local Size is csz: ch:measure(c: Constraints(minW: 0, maxW: Constraints:UNBOUNDED, minH: 0, maxH: Constraints:UNBOUNDED));
				contentW: csz:width;
				contentH: csz:height;
				local Int is vw: viewW();
				local Int is arrW: if({ csz:width > vw }, { csz:width }, { vw });
				local Int is vh: viewH();
				local Int is arrH: if({ csz:height > vh }, { csz:height }, { vh });
				clampScroll();
				if { chDirty } then { ch:layoutDirty: true; }
				ch:arrange(bounds: Rect(x: bounds:x - scrollX, y: bounds:y - scrollY, width: arrW, height: arrH));
			} else {
				local Int is bw: if({ needsScrollbar() }, { barW() }, { 0 });
				local Int is cw: bounds:width - bw;
				if { cw < 0 } then { cw: 0; }
				local Size is csz: ch:measure(c: Constraints(minW: cw, maxW: cw, minH: 0, maxH: Constraints:UNBOUNDED));
				contentW: csz:width;
				contentH: csz:height;
				local Int is vh: viewH();
				local Int is arrH: if({ csz:height > vh }, { csz:height }, { vh });
				clampScroll();
				if { chDirty } then { ch:layoutDirty: true; }
				ch:arrange(bounds: Rect(x: bounds:x, y: bounds:y - scrollY, width: cw, height: arrH));
			}
		}
	}

	local Function is drawArrowIcon(DrawContext is ctx, Rect is r, Boolean is up, Boolean is barCap){
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Int is ins: px(pt: activeTheme:sizes:compactControlPaddingPt * uiSf);
		if { ins < 1 } then { ins: 1; }
		local Int is sz: if({ r:width < r:height }, { r:width }, { r:height }) - (ins * 2);
		if { sz < 4 } then { sz: 4; }
		local Int is ix: r:x + ((r:width - sz) / 2);
		local Int is iy: r:y + ((r:height - sz) / 2);
		local String is customSvg: if({ barCap }, {
			if({ up }, { jumpUpIconSvg }, { jumpDownIconSvg })
		}, {
			if({ up }, { upIconSvg }, { downIconSvg })
		});
		if { customSvg != '' } then {
			Icon:draw(ctx: ctx, svg: customSvg, x: ix, y: iy, w: sz, h: sz, tint: activeTheme:foreground);
			return;
		}
		local Int is fg: activeTheme:foreground:background:fill:baseColorA():toArgb();
		local Int is dir: if({ up }, { Triangle:UP }, { Triangle:DOWN });
		if { barCap } then {
			local Int is lineTh: px(pt: (activeTheme:sizes:baseTextPt * 0.1) * uiSf);
			if { lineTh < 1 } then { lineTh: 1; }
			local Int is lineGap: lineTh + 1;
			local Int is triH: sz - lineGap;
			if { triH < 3 } then { triH: 3; }
			if { up } then {
				Line:draw(ctx: ctx, x: ix, y: iy, length: sz, thickness: lineTh, color: fg, orientation: Line:HORIZONTAL);
				Triangle:draw(ctx: ctx, x: ix, y: iy + lineGap, w: sz, h: triH, color: fg, direction: dir);
			} else {
				Triangle:draw(ctx: ctx, x: ix, y: iy, w: sz, h: triH, color: fg, direction: dir);
				Line:draw(ctx: ctx, x: ix, y: iy + sz - lineTh, length: sz, thickness: lineTh, color: fg, orientation: Line:HORIZONTAL);
			}
		} else {
			Triangle:draw(ctx: ctx, x: ix, y: iy, w: sz, h: sz, color: fg, direction: dir);
		}
	}

	local Function is drawHArrowIcon(DrawContext is ctx, Rect is r, Boolean is left, Boolean is barCap){
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Int is ins: px(pt: activeTheme:sizes:compactControlPaddingPt * uiSf);
		if { ins < 1 } then { ins: 1; }
		local Int is sz: if({ r:width < r:height }, { r:width }, { r:height }) - (ins * 2);
		if { sz < 4 } then { sz: 4; }
		local Int is ix: r:x + ((r:width - sz) / 2);
		local Int is iy: r:y + ((r:height - sz) / 2);
		local String is customSvg: if({ barCap }, {
			if({ left }, { jumpLeftIconSvg }, { jumpRightIconSvg })
		}, {
			if({ left }, { leftIconSvg }, { rightIconSvg })
		});
		if { customSvg != '' } then {
			Icon:draw(ctx: ctx, svg: customSvg, x: ix, y: iy, w: sz, h: sz, tint: activeTheme:foreground);
			return;
		}
		local Int is fg: activeTheme:foreground:background:fill:baseColorA():toArgb();
		local Int is dir: if({ left }, { Triangle:LEFT }, { Triangle:RIGHT });
		if { barCap } then {
			local Int is lineTh: px(pt: (activeTheme:sizes:baseTextPt * 0.1) * uiSf);
			if { lineTh < 1 } then { lineTh: 1; }
			local Int is lineGap: lineTh + 1;
			local Int is triW: sz - lineGap;
			if { triW < 3 } then { triW: 3; }
			if { left } then {
				Line:draw(ctx: ctx, x: ix, y: iy, length: sz, thickness: lineTh, color: fg, orientation: Line:VERTICAL);
				Triangle:draw(ctx: ctx, x: ix + lineGap, y: iy, w: triW, h: sz, color: fg, direction: dir);
			} else {
				Triangle:draw(ctx: ctx, x: ix, y: iy, w: triW, h: sz, color: fg, direction: dir);
				Line:draw(ctx: ctx, x: ix + sz - lineTh, y: iy, length: sz, thickness: lineTh, color: fg, orientation: Line:VERTICAL);
			}
		} else {
			Triangle:draw(ctx: ctx, x: ix, y: iy, w: sz, h: sz, color: fg, direction: dir);
		}
	}

	## Executes paint with [ctx].
	replace Function is paint(DrawContext is ctx){
		if { !visible } then { return; }
		local Int is cw: viewW();
		local Int is ch: viewH();
		if { cw > 0 && ch > 0 } then {
			ctx:setClip(x: bounds:x, y: bounds:y, w: cw, h: ch);
			local Int is i: 0;
			while { i < children:length() } {
				children:get(index: i):paint(ctx: ctx);
				i: i + 1;
			}
			ctx:clearClip();
		}
		local Float is sf: activeScale:factor * activeTheme:sizes:uiScaleFactor;
		local Int is bw: barW();
		local Int is bs: btnSize();
		if { needsScrollbar() } then {
			local Int is bx: bounds:x + bounds:width - bw;
			local Rect is tr: trackRect();

			# Track (groove) + thumb (button)
			activeTheme:groove:render(ctx: ctx, x: tr:x, y: tr:y, w: tr:width, h: tr:height, scaleFactor: sf);
			local Rect is th: thumbRect();
			local EffectConfig is fx: if({ thumbDragging }, { activeTheme:effects:press }, {
				if({ thumbHovered }, { activeTheme:effects:hover }, { EffectConfig() })
			});
			activeTheme:button:render(ctx: ctx, x: th:x, y: th:y, w: th:width, h: th:height, scaleFactor: sf, effect: fx);

			local Int is topY: bounds:y;
			if { showEndCaps } then {
				local Rect is upR: (x: bx, y: topY, width: bw, height: bs);
				activeTheme:button:render(ctx: ctx, x: upR:x, y: upR:y, w: upR:width, h: upR:height, scaleFactor: sf);
				drawArrowIcon(ctx: ctx, r: upR, up: true, barCap: false);
				topY: topY + bs;
			}
			if { showJumpButtons } then {
				local Rect is startR: (x: bx, y: topY, width: bw, height: bs);
				activeTheme:button:render(ctx: ctx, x: startR:x, y: startR:y, w: startR:width, h: startR:height, scaleFactor: sf);
				drawArrowIcon(ctx: ctx, r: startR, up: true, barCap: true);
			}

			local Int is botY: bounds:y + ch - bs;
			if { showEndCaps } then {
				local Rect is dnR: (x: bx, y: botY, width: bw, height: bs);
				activeTheme:button:render(ctx: ctx, x: dnR:x, y: dnR:y, w: dnR:width, h: dnR:height, scaleFactor: sf);
				drawArrowIcon(ctx: ctx, r: dnR, up: false, barCap: false);
				botY: botY - bs;
			}
			if { showJumpButtons } then {
				local Rect is endR: (x: bx, y: botY, width: bw, height: bs);
				activeTheme:button:render(ctx: ctx, x: endR:x, y: endR:y, w: endR:width, h: endR:height, scaleFactor: sf);
				drawArrowIcon(ctx: ctx, r: endR, up: false, barCap: true);
			}
		}
		if { needsHScrollbar() } then {
			local Int is by: bounds:y + bounds:height - bw;
			local Rect is htr: hTrackRect();

			activeTheme:groove:render(ctx: ctx, x: htr:x, y: htr:y, w: htr:width, h: htr:height, scaleFactor: sf);
			local Rect is hth: hThumbRect();
			local EffectConfig is hfx: if({ hThumbDragging }, { activeTheme:effects:press }, {
				if({ hThumbHovered }, { activeTheme:effects:hover }, { EffectConfig() })
			});
			activeTheme:button:render(ctx: ctx, x: hth:x, y: hth:y, w: hth:width, h: hth:height, scaleFactor: sf, effect: hfx);

			local Int is leftX: bounds:x;
			if { showEndCaps } then {
				local Rect is lR: (x: leftX, y: by, width: bs, height: bw);
				activeTheme:button:render(ctx: ctx, x: lR:x, y: lR:y, w: lR:width, h: lR:height, scaleFactor: sf);
				drawHArrowIcon(ctx: ctx, r: lR, left: true, barCap: false);
				leftX: leftX + bs;
			}
			if { showJumpButtons } then {
				local Rect is hsR: (x: leftX, y: by, width: bs, height: bw);
				activeTheme:button:render(ctx: ctx, x: hsR:x, y: hsR:y, w: hsR:width, h: hsR:height, scaleFactor: sf);
				drawHArrowIcon(ctx: ctx, r: hsR, left: true, barCap: true);
			}

			local Int is rightX: bounds:x + cw - bs;
			if { showEndCaps } then {
				local Rect is rR: (x: rightX, y: by, width: bs, height: bw);
				activeTheme:button:render(ctx: ctx, x: rR:x, y: rR:y, w: rR:width, h: rR:height, scaleFactor: sf);
				drawHArrowIcon(ctx: ctx, r: rR, left: false, barCap: false);
				rightX: rightX - bs;
			}
			if { showJumpButtons } then {
				local Rect is heR: (x: rightX, y: by, width: bs, height: bw);
				activeTheme:button:render(ctx: ctx, x: heR:x, y: heR:y, w: heR:width, h: heR:height, scaleFactor: sf);
				drawHArrowIcon(ctx: ctx, r: heR, left: false, barCap: true);
			}
		}
	}

	## Processes input [ev] and returns `true` if handled.
	local Function of Boolean is handleWheelEvent(ParsedEvent is pe){
		if { !containsPoint(x: lastPtrX, y: lastPtrY) } then { return false; }
		local Int is wheelStep: effStepPx() / 2;
		if { wheelStep < 1 } then { wheelStep: 1; }
		local Int is nowMs: currentMs();
		if { needsHScrollbar() && (pe:axis == 1 || !needsScrollbar()) } then {
			if { pe:precise } then {
				local Int is stepDelta: physX:applyPrecise(delta: pe:delta, nowMs: nowMs, cfg: activeTheme:scroll);
				local Int is nextX: clampX(x: scrollX + stepDelta);
				if { nextX != scrollX } then {
					stickyEndMs: nowMs;
					anim:offsetX:stop(snapVal: nextX as Float);
					scrollX: nextX;
					targetScrollX: nextX;
					physX:trackPrecise(pos: nextX, maxScroll: maxScrollX(), nowMs: nowMs, cfg: activeTheme:scroll);
					repositionChild();
					return true;
				} else {
					physX:sync(pos: scrollX);
				}
			} else {
				local Int is prevTargetX: if({ physX:active }, { targetScrollX }, { scrollX });
				anim:offsetX:stop(snapVal: :scrollX as Float);
				local Int is nextX: physX:applyWheel(
					currentPos: scrollX,
					rawDelta: pe:delta * wheelStep,
					maxScroll: maxScrollX(),
					nowMs: nowMs,
					smooth: smoothScroll,
					cfg: activeTheme:scroll
				);
				targetScrollX: nextX;
				if { nextX != prevTargetX || nextX != scrollX } then {
					stickyEndMs: nowMs;
					if { !smoothScroll } then {
						scrollX: nextX;
						repositionChild();
					}
					return true;
				}
			}
			if { pe:delta != 0 && isStickyHold(nowMs: nowMs) } then { return true; }
		}
		if { needsScrollbar() && pe:axis == 0 } then {
			if { pe:precise } then {
				local Int is stepDelta: physY:applyPrecise(delta: pe:delta, nowMs: nowMs, cfg: activeTheme:scroll);
				local Int is nextY: clampY(y: scrollY + stepDelta);
				if { nextY != scrollY } then {
					stickyEndMs: nowMs;
					anim:offsetY:stop(snapVal: nextY as Float);
					scrollY: nextY;
					targetScrollY: nextY;
					physY:trackPrecise(pos: nextY, maxScroll: maxScrollY(), nowMs: nowMs, cfg: activeTheme:scroll);
					repositionChild();
					return true;
				} else {
					physY:sync(pos: scrollY);
				}
			} else {
				local Int is prevTargetY: if({ physY:active }, { targetScrollY }, { scrollY });
				anim:offsetY:stop(snapVal: :scrollY as Float);
				local Int is nextY: physY:applyWheel(
					currentPos: scrollY,
					rawDelta: pe:delta * wheelStep,
					maxScroll: maxScrollY(),
					nowMs: nowMs,
					smooth: smoothScroll,
					cfg: activeTheme:scroll
				);
				targetScrollY: nextY;
				if { nextY != prevTargetY || nextY != scrollY } then {
					stickyEndMs: nowMs;
					if { !smoothScroll } then {
						scrollY: nextY;
						repositionChild();
					}
					return true;
				}
			}
			if { pe:delta != 0 && isStickyHold(nowMs: nowMs) } then { return true; }
		}
		return false;
	}

	local Function of Boolean is handleVScrollbarEvent(ParsedEvent is pe){
		local Rect is th: thumbRect();
		local Rect is tr: trackRect();
		local Int is bw: barW();
		local Int is bx: bounds:x + bounds:width - bw;
		local Int is bs: btnSize();

		if { pe:kind == 1 } then {
			lastPtrX: pe:x;
			lastPtrY: pe:y;
			thumbHovered: th:contains(px: pe:x, py: pe:y);
			if { thumbDragging } then {
				local Int is travel: tr:height - th:height;
				if { travel > 0 } then {
					local Int is dy: pe:y - dragStartY;
					scrollY: dragStartScrollY + ((dy * maxScrollY()) / travel);
					clampScroll();
					targetScrollY: scrollY;
					anim:offsetY:stop(snapVal: :scrollY as Float);
					repositionChild();
				}
				return true;
			}
		}

		if { pe:kind == 2 && pe:isLeftButton() } then {
			if { pe:pressed } then {
				if { th:contains(px: pe:x, py: pe:y) } then {
					thumbDragging: true;
					physY:sync(pos: scrollY);
					dragStartY: pe:y;
					dragStartScrollY: scrollY;
					return true;
				}
				local Int is topY: bounds:y;
				if { showEndCaps } then {
					if { Rect(x: bx, y: topY, width: bw, height: bs):contains(px: pe:x, py: pe:y) } then {
						local Int is baseY: if({ smoothScroll }, { targetScrollY }, { scrollY });
						scrollToY(y: baseY - effStepPx(), animate: smoothScroll);
						return true;
					}
					topY: topY + bs;
				}
				if { showJumpButtons } then {
					if { Rect(x: bx, y: topY, width: bw, height: bs):contains(px: pe:x, py: pe:y) } then {
						if { hasCustomStartAction } then { onStartAction(); onArrange(bounds: bounds); } else { scrollToStart(); }
						return true;
					}
				}
				local Int is ch: viewH();
				local Int is botY: bounds:y + ch - bs;
				if { showEndCaps } then {
					if { Rect(x: bx, y: botY, width: bw, height: bs):contains(px: pe:x, py: pe:y) } then {
						local Int is baseY: if({ smoothScroll }, { targetScrollY }, { scrollY });
						scrollToY(y: baseY + effStepPx(), animate: smoothScroll);
						return true;
					}
					botY: botY - bs;
				}
				if { showJumpButtons } then {
					if { Rect(x: bx, y: botY, width: bw, height: bs):contains(px: pe:x, py: pe:y) } then {
						if { hasCustomEndAction } then { onEndAction(); onArrange(bounds: bounds); } else { scrollToEnd(); }
						return true;
					}
				}
				if { tr:contains(px: pe:x, py: pe:y) } then {
					local Int is baseY: if({ smoothScroll }, { targetScrollY }, { scrollY });
					if { pe:y < th:y } then {
						scrollToY(y: baseY - bounds:height, animate: smoothScroll);
					} else {
						scrollToY(y: baseY + bounds:height, animate: smoothScroll);
					}
					return true;
				}
			} else {
				if { thumbDragging } then {
					thumbDragging: false;
					return true;
				}
			}
		}
		return false;
	}

	local Function of Boolean is handleHScrollbarEvent(ParsedEvent is pe){
		local Rect is hth: hThumbRect();
		local Rect is htr: hTrackRect();
		local Int is bw: barW();
		local Int is by: bounds:y + bounds:height - bw;
		local Int is bs: btnSize();
		local Int is cw: viewW();

		if { pe:kind == 1 } then {
			lastPtrX: pe:x;
			lastPtrY: pe:y;
			hThumbHovered: hth:contains(px: pe:x, py: pe:y);
			if { hThumbDragging } then {
				local Int is travel: htr:width - hth:width;
				if { travel > 0 } then {
					local Int is dx: pe:x - dragStartX;
					scrollX: dragStartScrollX + ((dx * maxScrollX()) / travel);
					clampScroll();
					targetScrollX: scrollX;
					anim:offsetX:stop(snapVal: :scrollX as Float);
					onArrange(bounds: bounds);
				}
				return true;
			}
		}

		if { pe:kind == 2 && pe:isLeftButton() } then {
			if { pe:pressed } then {
				if { hth:contains(px: pe:x, py: pe:y) } then {
					hThumbDragging: true;
					physX:sync(pos: scrollX);
					dragStartX: pe:x;
					dragStartScrollX: scrollX;
					return true;
				}
				local Int is leftX: bounds:x;
				if { showEndCaps } then {
					if { Rect(x: leftX, y: by, width: bs, height: bw):contains(px: pe:x, py: pe:y) } then {
						local Int is baseX: if({ smoothScroll }, { targetScrollX }, { scrollX });
						scrollToX(x: baseX - effStepPx(), animate: smoothScroll);
						return true;
					}
					leftX: leftX + bs;
				}
				if { showJumpButtons } then {
					if { Rect(x: leftX, y: by, width: bs, height: bw):contains(px: pe:x, py: pe:y) } then {
						scrollToX(x: 0, animate: smoothScroll);
						return true;
					}
				}
				local Int is rightX: bounds:x + cw - bs;
				if { showEndCaps } then {
					if { Rect(x: rightX, y: by, width: bs, height: bw):contains(px: pe:x, py: pe:y) } then {
						local Int is baseX: if({ smoothScroll }, { targetScrollX }, { scrollX });
						scrollToX(x: baseX + effStepPx(), animate: smoothScroll);
						return true;
					}
					rightX: rightX - bs;
				}
				if { showJumpButtons } then {
					if { Rect(x: rightX, y: by, width: bs, height: bw):contains(px: pe:x, py: pe:y) } then {
						scrollToX(x: maxScrollX(), animate: smoothScroll);
						return true;
					}
				}
				if { htr:contains(px: pe:x, py: pe:y) } then {
					local Int is baseX: if({ smoothScroll }, { targetScrollX }, { scrollX });
					if { pe:x < hth:x } then { scrollToX(x: baseX - cw, animate: smoothScroll); } else { scrollToX(x: baseX + cw, animate: smoothScroll); }
					return true;
				}
			} else {
				if { hThumbDragging } then {
					hThumbDragging: false;
					return true;
				}
			}
		}
		return false;
	}

	replace Function of Boolean is onEvent(InputEvent is ev){
		if { !visible } then { return false; }
		local ParsedEvent is pe: ParsedEvent:from(ev: ev);
		if { pe:kind == 1 } then {
			lastPtrX: pe:x;
			lastPtrY: pe:y;
		}

		if { pe:kind == 3 } then {
			if { !containsPoint(x: lastPtrX, y: lastPtrY) } then { return false; }
			if { children:length() > 0 && children:get(index: 0):onEvent(ev: ev) } then {
				return true;
			}
			if { handleWheelEvent(pe: pe) } then { return true; }
			return false;
		}

		if { needsScrollbar() } then {
			if { handleVScrollbarEvent(pe: pe) } then { return true; }
		}

		if { needsHScrollbar() } then {
			if { handleHScrollbarEvent(pe: pe) } then { return true; }
		}

		# Forward to child (clipping pointer motion/press/release to the visible viewport)
		if { children:length() > 0 } then {
			local Node is ch: children:get(index: 0);
			local Rect is vpRect: (x: bounds:x, y: bounds:y, width: viewW(), height: viewH());
			if { pe:kind == 1 } then {
				local Boolean is inVp: vpRect:contains(px: pe:x, py: pe:y);
				if { inVp || childPressed } then {
					childHovered: inVp;
					return ch:onEvent(ev: ev);
				}
				if { childHovered } then {
					childHovered: false;
					ch:onEvent(ev: InputEvent:PointerMotion(x: -100000, y: -100000));
				}
				return false;
			}
			if { pe:kind == 2 } then {
				local Boolean is inVp: vpRect:contains(px: pe:x, py: pe:y);
				if { pe:pressed } then {
					if { !inVp } then { return false; }
					childPressed: true;
					return ch:onEvent(ev: ev);
				} else {
					if { !childPressed && !inVp } then { return false; }
					childPressed: false;
					return ch:onEvent(ev: ev);
				}
			}
			if { pe:kind == 10 } then {
				if { childHovered } then {
					childHovered: false;
					ch:onEvent(ev: InputEvent:PointerMotion(x: -100000, y: -100000));
				}
				childPressed: false;
				return false;
			}
			if { ch:onEvent(ev: ev) } then { return true; }
		}
		return consumePointerOrGesture(ev: ev, includeAxis: true);
	}
}
