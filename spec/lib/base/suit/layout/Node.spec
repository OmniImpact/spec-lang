#! Package base:suit:layout
#! Unified base layout and UI node for `base:suit`, replacing separate single/multi-child base classes.

Class is Node{
	replace [String] is namespace: ['base', 'suit', 'layout'];

	merge [[String]] is using: [
		['base', 'sys', as Mem()],
		['base', 'struct', Array],
		['base', 'suit', InputEvent],
		['base', 'fabric', [DrawContext, AnimEasing, AnimKind, AnimState]],
		['base', 'suit', [Theme, ThemeEffects, EffectConfig]],
		['base', 'suit', 'layout', [Size, Rect, Constraints, Scale]]
	];

	held Theme is defaultTheme: Theme();

	Rect is bounds: Rect();
	Size is desiredSize: Size();
	Array of Node is children: Array();
	local Int is parentAddr: 0;

	Boolean is visible: true;
	Boolean is clipChildren: true;
	Boolean is pointerTransparent: false;
	Boolean is layoutDirty: true;
	local Boolean is hasMeasured: false;
	local Boolean is lastMeasuredVisible: true;
	local Constraints is lastConstraints: Constraints();

	Float is padTopPt: 0.0;
	Float is padRightPt: 0.0;
	Float is padBottomPt: 0.0;
	Float is padLeftPt: 0.0;

	Theme is activeTheme: Node:defaultTheme;
	Scale is activeScale: Scale();
	String is tooltip: '';
	Int is focusPriority: 0;
	AnimState is anim: AnimState();
	local Function is onInvalidate: local Function(){};
	local Boolean is hasOnInvalidate: false;

	## Initializes a new [Node] instance.
	replace Function is init(){
		:bounds: Rect();
		:desiredSize: Size();
		:children: Array();
		:parentAddr: 0;
		:layoutDirty: true;
		:hasMeasured: false;
	}

	## Non-owning parent link used for upward layout invalidation.
	Function is setParent(Node is parent){
		:parentAddr: Mem:objToAddr(obj: parent);
	}

	## Clears the parent link.
	Function is clearParent(){
		:parentAddr: 0;
	}

	## Appends [child] and marks layout dirty up the ancestor chain.
	Function is addChild(Node is child){
		child:setParent(parent: :);
		child:applyTheme(theme: :activeTheme);
		child:setScale(scale: :activeScale);
		:children:add(item: child);
		:markLayoutDirty();
	}

	## Removes all children and marks layout dirty.
	Function is clearChildren(){
		local Int is i: 0;
		while({ i < :children:length() }, {
			:children:get(index: i):clearParent();
			i: i + 1;
		});
		:children:clear();
		:markLayoutDirty();
	}

	## Detaches [child] by identity and marks layout dirty. Returns `true` if removed.
	Function of Boolean is removeChild(Node is child){
		local Int is targetAddr: Mem:objToAddr(obj: child);
		local Int is i: 0;
		while({ i < :children:length() }, {
			if({ Mem:objToAddr(obj: :children:get(index: i)) == targetAddr }, {
				:children:get(index: i):clearParent();
				:children:removeAt(index: i);
				:markLayoutDirty();
				return true;
			});
			i: i + 1;
		});
		return false;
	}

	## Subclass hook called during [dispose] before detaching children.
	Function is onDispose(){
		local Int is _noop: 0;
	}

	## Recursively disposes this node and its descendants, clearing parent links and children.
	Function is dispose(){
		:onDispose();
		local Int is i: 0;
		while({ i < :children:length() }, {
			local Node is ch: :children:get(index: i);
			ch:clearParent();
			ch:dispose();
			i: i + 1;
		});
		:children:clear();
	}

	## Sets uniform or per-side padding in points.
	Function is setPaddingPt(Float is all: -1.0, Float is top: 0.0, Float is right: 0.0, Float is bottom: 0.0, Float is left: 0.0){
		if({ all >= 0.0 }, {
			:padTopPt: all;
			:padRightPt: all;
			:padBottomPt: all;
			:padLeftPt: all;
		}, {
			:padTopPt: top;
			:padRightPt: right;
			:padBottomPt: bottom;
			:padLeftPt: left;
		});
		:markLayoutDirty();
	}

	## Marks this node and its ancestors as needing re-measurement.
	Function is markLayoutDirty(){
		local Node is cur: :;
		local Array of Int is visited: Array();
		while({ Mem:objToAddr(obj: cur) >= 4096 }, {
			local Int is addr: Mem:objToAddr(obj: cur);
			local Int is i: 0;
			local Boolean is seen: false;
			while({ i < visited:length() }, {
				if({ visited:get(index: i, default: 0) == addr }, { seen: true; });
				i: i + 1;
			});
			if({ seen }, { return; });
			visited:add(item: addr);
			cur:layoutDirty: true;
			if({ cur:parentAddr < 4096 }, { return; });
			cur: Mem:addrToObj(addr: cur:parentAddr, default: :) as Node;
		});
	}

	## Sets a host invalidation callback (wired on the root [Node] by [SuitApp]).
	Function is setOnInvalidate(Function is fn){
		:onInvalidate: fn;
		:hasOnInvalidate: true;
	}

	## Marks layout dirty and notifies the root invalidation callback if attached.
	Function is invalidate(){
		:markLayoutDirty();
		local Node is cur: :;
		local Array of Int is visited: Array();
		while({ Mem:objToAddr(obj: cur) >= 4096 }, {
			local Int is addr: Mem:objToAddr(obj: cur);
			local Int is i: 0;
			local Boolean is seen: false;
			while({ i < visited:length() }, {
				if({ visited:get(index: i, default: 0) == addr }, { seen: true; });
				i: i + 1;
			});
			if({ seen }, { return; });
			visited:add(item: addr);
			if({ cur:parentAddr < 4096 }, {
				if({ cur:hasOnInvalidate }, {
					cur:onInvalidate();
				});
				return;
			});
			cur: Mem:addrToObj(addr: cur:parentAddr, default: :) as Node;
		});
	}

	## Returns `true` if ([x], [y]) lies within [bounds] and this node is visible.
	Function of Boolean is containsPoint(Int is x, Int is y){
		return :visible && :bounds:contains(px: x, py: y);
	}

	## Returns `true` if ([x], [y]) is inside [bounds] and inside every clipping ancestor's bounds.
	Function of Boolean is isPointClippedVisible(Int is x, Int is y){
		if({ !:containsPoint(x: x, y: y) }, { return false; });
		local Node is cur: :;
		local Array of Int is visited: Array();
		while({ cur:parentAddr >= 4096 }, {
			local Int is pAddr: cur:parentAddr;
			local Int is vi: 0;
			while({ vi < visited:length() }, {
				if({ visited:get(index: vi, default: 0) == pAddr }, { return true; });
				vi: vi + 1;
			});
			visited:add(item: pAddr);
			local Node is parent: Mem:addrToObj(addr: pAddr, default: :) as Node;
			if({ parent:clipChildren && !parent:containsPoint(x: x, y: y) }, { return false; });
			cur: parent;
		});
		return true;
	}

	## Converts [pt] to physical pixels using [activeScale].
	Function of Int is px(Float is pt){
		return :activeScale:px(pt: pt);
	}

	## Propagates [theme] down the subtree.
	Function is applyTheme(Theme is theme){
		:activeTheme: theme;
		local Int is i: 0;
		while({ i < :children:length() }, {
			:children:get(index: i):applyTheme(theme: theme);
			i: i + 1;
		});
	}

	## Propagates [scale] down the subtree and invalidates layout.
	Function is setScale(Scale is scale){
		:activeScale: scale;
		:layoutDirty: true;
		local Int is i: 0;
		while({ i < :children:length() }, {
			:children:get(index: i):setScale(scale: scale);
			i: i + 1;
		});
	}

	## Sets visibility and marks layout dirty when it changes.
	Function is setVisible(Boolean is next){
		if({ :visible != next }, {
			:visible: next;
			:markLayoutDirty();
		});
	}

	## Measures this node under [c], returning cached [desiredSize] when clean and constraints match.
	Function of Size is measure(Constraints is c){
		if({ !:visible }, {
			:desiredSize: Size();
			:lastConstraints: c;
			:lastMeasuredVisible: false;
			:layoutDirty: false;
			:hasMeasured: true;
			return :desiredSize;
		});
		if({ !:layoutDirty && :hasMeasured && :lastMeasuredVisible && :lastConstraints:equals(other: c) }, {
			return :desiredSize;
		});
		:desiredSize: :onMeasure(c: c);
		:lastConstraints: c;
		:lastMeasuredVisible: true;
		:layoutDirty: false;
		:hasMeasured: true;
		return :desiredSize;
	}

	## Subclasses override to compute desired size under [c]. Default measures first child with padding.
	Function of Size is onMeasure(Constraints is c){
		local Int is padX: :px(pt: :padLeftPt) + :px(pt: :padRightPt);
		local Int is padY: :px(pt: :padTopPt) + :px(pt: :padBottomPt);
		if({ :children:length() > 0 }, {
			local Constraints is inner: c:deflate(dw: padX, dh: padY);
			local Size is csz: :children:get(index: 0):measure(c: inner);
			return Size(width: c:clampW(w: csz:width + padX), height: c:clampH(h: csz:height + padY));
		});
		return Size(width: c:clampW(w: padX), height: c:clampH(h: padY));
	}

	## Assigns [bounds] and arranges descendants.
	Function is arrange(Rect is bounds){
		:bounds: bounds;
		if({ !:visible }, { return; });
		:onArrange(bounds: bounds);
	}

	## Subclasses override to position children inside [bounds]. Default arranges first child inside padding.
	Function is onArrange(Rect is bounds){
		if({ :children:length() > 0 }, {
			local Int is pl: :px(pt: :padLeftPt);
			local Int is pt: :px(pt: :padTopPt);
			local Int is pr: :px(pt: :padRightPt);
			local Int is pb: :px(pt: :padBottomPt);
			local Int is cw: bounds:width - pl - pr;
			local Int is ch: bounds:height - pt - pb;
			if({ cw < 0 }, { cw: 0; });
			if({ ch < 0 }, { ch: 0; });
			:children:get(index: 0):arrange(bounds: Rect(x: bounds:x + pl, y: bounds:y + pt, width: cw, height: ch));
		});
	}

	## Paints this node and its visible children into [ctx].
	Function is paint(DrawContext is ctx){
		if({ !:visible || :bounds:width <= 0 || :bounds:height <= 0 }, { return; });
		if({ :clipChildren }, {
			ctx:setClip(x: :bounds:x, y: :bounds:y, w: :bounds:width, h: :bounds:height);
		});
		:onPaint(ctx: ctx);
		local Int is i: 0;
		while({ i < :children:length() }, {
			:children:get(index: i):paint(ctx: ctx);
			i: i + 1;
		});
		if({ :clipChildren }, {
			ctx:clearClip();
		});
	}

	## Leaf/container custom painting hook before children paint.
	Function is onPaint(DrawContext is ctx){
		local Int is _noop: 0;
	}

	## Steps animations on this node and its subtree at [nowMs]; returns `true` if any channel remains active.
	Function of Boolean is stepAnimations(Int is nowMs){
		if({ !:visible }, { return false; });
		local Boolean is active: :anim:step(nowMs: nowMs);
		local Int is i: 0;
		while({ i < :children:length() }, {
			if({ :children:get(index: i):stepAnimations(nowMs: nowMs) }, {
				active: true;
			});
			i: i + 1;
		});
		return active;
	}

	## Starts or retargets an animation channel on this node.
	Function is animateChannel(
		AnimKind is kind,
		Float is target,
		Int is durationMs: 150,
		AnimEasing is easing: AnimEasing:EASE_OUT
	){
		if({ kind == AnimKind:OPACITY }, { :anim:opacity:animateTo(target: target, durationMs: durationMs, easing: easing); return; });
		if({ kind == AnimKind:BRIGHTNESS }, { :anim:brightness:animateTo(target: target, durationMs: durationMs, easing: easing); return; });
		if({ kind == AnimKind:SATURATION }, { :anim:saturation:animateTo(target: target, durationMs: durationMs, easing: easing); return; });
		if({ kind == AnimKind:SCALE }, {
			:anim:scaleX:animateTo(target: target, durationMs: durationMs, easing: easing);
			:anim:scaleY:animateTo(target: target, durationMs: durationMs, easing: easing);
			return;
		});
		if({ kind == AnimKind:SCALE_H }, { :anim:scaleX:animateTo(target: target, durationMs: durationMs, easing: easing); return; });
		if({ kind == AnimKind:SCALE_V }, { :anim:scaleY:animateTo(target: target, durationMs: durationMs, easing: easing); return; });
		:anim:offsetY:animateTo(target: target, durationMs: durationMs, easing: easing);
	}

	## Blends [ThemeEffects] using this node's animated `hoverT` and `pressT` channels plus `active`.
	Function of EffectConfig is blendInteractiveEffect(
		ThemeEffects is effects,
		Boolean is active: false
	){
		local Float is ht: :anim:hoverT:current;
		local Float is pt: :anim:pressT:current;
		local Float is b: :anim:brightness:current + (effects:hover:brightness * ht) + (effects:press:brightness * pt);
		local Float is s: :anim:saturation:current + (effects:hover:saturationShift * ht) + (effects:press:saturationShift * pt);
		local Float is t: (effects:hover:tintShiftDeg * ht) + (effects:press:tintShiftDeg * pt);
		local Float is g: (effects:hover:glowBoostPt * ht) + (effects:press:glowBoostPt * pt);
		if({ active }, {
			b: b + effects:active:brightness;
			s: s + effects:active:saturationShift;
			t: t + effects:active:tintShiftDeg;
			g: g + effects:active:glowBoostPt;
		});
		return EffectConfig(brightness: b, saturationShift: s, tintShiftDeg: t, glowBoostPt: g);
	}

	## Paints floating overlays above sibling/parent clips.
	Function is paintOverlay(DrawContext is ctx){
		if({ !:visible }, { return; });
		local Int is i: 0;
		while({ i < :children:length() }, {
			:children:get(index: i):paintOverlay(ctx: ctx);
			i: i + 1;
		});
	}

	## Hit-tests ([x], [y]) against this node or its children.
	Function of Boolean is hitTest(Int is x, Int is y){
		if({ !:visible || :pointerTransparent }, { return false; });
		if({ :clipChildren && !:containsPoint(x: x, y: y) }, { return false; });
		if({ :containsPoint(x: x, y: y) }, { return true; });
		local Int is i: :children:length() - 1;
		while({ i >= 0 }, {
			if({ :children:get(index: i):hitTest(x: x, y: y) }, { return true; });
			i: i - 1;
		});
		return false;
	}

	## Routes an [InputEvent] to active floating overlays (e.g. open dropdowns) before normal children.
	Function of Boolean is onOverlayEvent(InputEvent is ev){
		if({ !:visible }, { return false; });
		local Int is i: :children:length() - 1;
		while({ i >= 0 }, {
			if({ :children:get(index: i):onOverlayEvent(ev: ev) }, { return true; });
			i: i - 1;
		});
		return false;
	}

	## Returns `true` if this node or any visible descendant currently has an open floating overlay.
	Function of Boolean is hasOpenOverlay(){
		if({ !:visible }, { return false; });
		local Int is i: 0;
		while({ i < :children:length() }, {
			if({ :children:get(index: i):hasOpenOverlay() }, { return true; });
			i: i + 1;
		});
		return false;
	}

	## Routes a unified [InputEvent] to children in reverse z-order, then [onHandleEvent].
	Function of Boolean is onEvent(InputEvent is ev){
		if({ !:visible }, { return false; });
		local Int is i: :children:length() - 1;
		while({ i >= 0 }, {
			if({ :children:get(index: i):onEvent(ev: ev) }, { return true; });
			i: i - 1;
		});
		return :onHandleEvent(ev: ev);
	}

	## Subclass hook for handling an [InputEvent] not consumed by children.
	Function of Boolean is onHandleEvent(InputEvent is ev){
		return false;
	}

	## Keyboard focus hints.
	Function of Boolean is canFocus(){ return false; }
	## Returns `true` if this node currently holds keyboard focus.
	Function of Boolean is isFocused(){ return false; }
	## Updates keyboard focus state to [next].
	Function is setFocused(Boolean is next){
		local Int is _noop: 0;
	}

	## Appends focusable descendants in tab order to [out].
	Function is collectFocusables(Array of Node is out){
		if({ !:visible }, { return; });
		if({ :canFocus() }, { out:add(item: :); });
		local Int is i: 0;
		while({ i < :children:length() }, {
			:children:get(index: i):collectFocusables(out: out);
			i: i + 1;
		});
	}

	## Hook called when a descendant gains keyboard focus; [ScrollView] overrides to scroll into view.
	Function is ensureChildVisible(Rect is targetBounds){
		:notifyParentEnsureVisible(targetBounds: targetBounds);
	}

	## Bubbles [ensureChildVisible] to this node's parent if attached.
	Function is notifyParentEnsureVisible(Rect is targetBounds){
		if({ :parentAddr >= 4096 }, {
			local Node is p: Mem:addrToObj(addr: :parentAddr, default: :) as Node;
			p:ensureChildVisible(targetBounds: targetBounds);
		});
	}

	## Returns tooltip text at ([x], [y]), checking children top-to-bottom first.
	Function of String is tooltipAt(Int is x, Int is y){
		if({ !:visible || !:containsPoint(x: x, y: y) }, { return ''; });
		local Int is i: :children:length() - 1;
		while({ i >= 0 }, {
			local String is t: :children:get(index: i):tooltipAt(x: x, y: y);
			if({ t != '' }, { return t; });
			i: i - 1;
		});
		return :tooltip;
	}

	## Returns native cursor shape id at ([x], [y]) (`0=DEFAULT`, `3=EW_RESIZE`, etc.), checking children top-to-bottom first.
	Function of Int is cursorAt(Int is x, Int is y){
		if({ !:visible || !:containsPoint(x: x, y: y) }, { return 0; });
		local Int is i: :children:length() - 1;
		while({ i >= 0 }, {
			local Int is c: :children:get(index: i):cursorAt(x: x, y: y);
			if({ c != 0 }, { return c; });
			i: i - 1;
		});
		return 0;
	}

	## Returns native cursor shape id at ([x], [y]) for open overlays (`0=DEFAULT`, `3=EW_RESIZE`, `4=NS_RESIZE`, `5=NWSE_RESIZE`), checking children top-to-bottom without clipping to parent bounds.
	Function of Int is cursorOverlayAt(Int is x, Int is y){
		if({ !:visible }, { return 0; });
		local Int is i: :children:length() - 1;
		while({ i >= 0 }, {
			local Int is c: :children:get(index: i):cursorOverlayAt(x: x, y: y);
			if({ c != 0 }, { return c; });
			i: i - 1;
		});
		return 0;
	}
}
