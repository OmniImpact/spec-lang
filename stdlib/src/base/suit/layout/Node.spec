#! Package base:suit:layout
#! Unified base layout and UI node for `base:suit`, replacing separate single/multi-child base classes.

Class of IVisible, ILayoutable, IThemeable, IAnimatable, IInteractive, IAccessible is Node{
	replace [String] is namespace: ['base', 'suit', 'layout'];

	merge [[String]] is using: [
		['base', 'sys', SpinLock],
		['base', 'sys', as Mem()],
		['base', 'sys', as Defer()],
		['base', 'sys', as Thread()],
		['base', 'struct', [Array, Map]],
		['base', 'signal', [BoolEmitter, FloatEmitter, SignalBag, TextEmitter]],
		['base', 'suit', [
			AccessibleRole, IVisible, ILayoutable, IThemeable, IAnimatable, IInteractive, IAccessible,
			InputEvent, Theme, ThemeEffects, EffectConfig
		]],
		['base', 'fabric', [DrawContext, AnimEasing, AnimKind, AnimState]],
		['base', 'suit', 'layout', [Size, Rect, Constraints, Scale]]
	];

	held Theme is defaultTheme: ();
	held |Int| is displayRefreshFps: 60;
	held SpinLock is dispatchLock: ();
	held Map[Int, Node] is dispatchRootByTid: Map();
	local held Array of Int is ptrState: Array([0, 0, 0]);

	## Returns `true` when a recent pointer position has been recorded.
	held Function of Boolean is hasPointerPos(){
		Node:dispatchLock:lock();
		Defer:push(action: { Node:dispatchLock:unlock(); });
		return Node:ptrState:get(index: 2, default: 0) != 0;
	}

	## Returns the most recently tracked root-relative pointer X coordinate.
	held Function of Int is lastPointerX(){
		Node:dispatchLock:lock();
		Defer:push(action: { Node:dispatchLock:unlock(); });
		return Node:ptrState:get(index: 0, default: 0);
	}

	## Returns the most recently tracked root-relative pointer Y coordinate.
	held Function of Int is lastPointerY(){
		Node:dispatchLock:lock();
		Defer:push(action: { Node:dispatchLock:unlock(); });
		return Node:ptrState:get(index: 1, default: 0);
	}

	local held Function is setPointerPos(Int is x, Int is y, Boolean is active){
		Node:dispatchLock:lock();
		Defer:push(action: { Node:dispatchLock:unlock(); });
		if { active } then {
			Node:ptrState:set(index: 0, item: x);
			Node:ptrState:set(index: 1, item: y);
			Node:ptrState:set(index: 2, item: 1);
		} else {
			Node:ptrState:set(index: 2, item: 0);
		}
	}

	local held Function is trackPointer(InputEvent is ev){
		match ev when [
			InputEvent:PointerEnter: { (Boolean is entered, Int is x, Int is y)
				Node:setPointerPos(x: x, y: y, active: entered);
			},
			InputEvent:PointerMotion: { (Int is x, Int is y)
				if { x > -50000 && y > -50000 } then {
					Node:setPointerPos(x: x, y: y, active: true);
				}
			},
			InputEvent:PointerButton: { (Int is _b, Boolean is _p, Int is x, Int is y)
				Node:setPointerPos(x: x, y: y, active: true);
			},
			else: {}
		]
	}

	## Pushes [root] as the active event-dispatching window root for the current thread.
	held Function is pushDispatchRoot(Node is root){
		local Int is tid: Thread:currentId();
		Node:dispatchLock:lock();
		Defer:push(action: { Node:dispatchLock:unlock(); });
		Node:dispatchRootByTid:set(key: tid, value: root);
	}

	## Clears the active event-dispatching window root for the current thread.
	held Function is popDispatchRoot(){
		local Int is tid: Thread:currentId();
		Node:dispatchLock:lock();
		Defer:push(action: { Node:dispatchLock:unlock(); });
		if { Node:dispatchRootByTid:has(key: tid) } then {
			Node:dispatchRootByTid:remove(key: tid);
		}
	}

	## Returns `true` when the current thread is actively dispatching an event for a window root.
	held Function of Boolean is hasDispatchRoot(){
		local Int is tid: Thread:currentId();
		Node:dispatchLock:lock();
		Defer:push(action: { Node:dispatchLock:unlock(); });
		return Node:dispatchRootByTid:has(key: tid);
	}

	## Returns the active event-dispatching window root for the current thread.
	held Function of Node is currentDispatchRoot(){
		local Int is tid: Thread:currentId();
		Node:dispatchLock:lock();
		Defer:push(action: { Node:dispatchLock:unlock(); });
		return Node:dispatchRootByTid:get(key: tid, default: Node());
	}

	Rect is bounds: ();
	Size is desiredSize: ();
	Array of Node is children: Array();
	local Int is parentAddr: 0;

	Boolean is visible: true;
	Boolean is enabled: true;
	Boolean is clipChildren: true;
	Boolean is pointerTransparent: false;
	Boolean is layoutDirty: true;
	local Boolean is hasMeasured: false;
	local Boolean is lastMeasuredVisible: true;
	local Constraints is lastConstraints: ();

	Float is padTopPt: 0.0;
	Float is padRightPt: 0.0;
	Float is padBottomPt: 0.0;
	Float is padLeftPt: 0.0;
	Float is marginTopPt: 0.0;
	Float is marginRightPt: 0.0;
	Float is marginBottomPt: 0.0;
	Float is marginLeftPt: 0.0;
	local Float is layoutWidthPt: 0.0;
	local Float is layoutHeightPt: 0.0;
	local Float is layoutMinWidthPt: 0.0;
	local Float is layoutMinHeightPt: 0.0;
	local Float is layoutMaxWidthPt: 0.0;
	local Float is layoutMaxHeightPt: 0.0;

	Theme is activeTheme: Node:defaultTheme;
	Scale is activeScale: ();
	String is tooltip: '';
	Int is focusPriority: 0;
	AnimState is anim: ();
	local Function is onInvalidate: local Function(){};
	local Boolean is hasOnInvalidate: false;
	local Boolean is inEnsureVisible: false;
	local SignalBag is nodeSignals: ();

	## Initializes a new [Node] instance.
	replace Function is init(){
		bounds: Rect();
		desiredSize: Size();
		children: Array();
		parentAddr: 0;
		layoutDirty: true;
		hasMeasured: false;
	}

	## Non-owning parent link used for upward layout invalidation.
	Function is setParent(Node is parent){
		parentAddr: Mem:objToAddr(obj: parent);
	}

	## Clears the parent link.
	Function is clearParent(){
		parentAddr: 0;
	}

	## Walks parent links to return the topmost ancestor [Node] (or self when unparented).
	Function of Node is rootAncestor(){
		local Node is cur: :;
		while { cur:parentAddr != 0 } {
			cur: Mem:addrToObj(addr: cur:parentAddr, default: :) as Node;
			if { Mem:objToAddr(obj: cur) == 0 } then { return :; }
		}
		return cur;
	}

	## Returns the bounding [Rect] of the immediate parent [Node], or an empty [Rect] when unparented.
	Function of Rect is parentBounds(){
		if { parentAddr == 0 } then { return Rect(); }
		local Node is p: Mem:addrToObj(addr: parentAddr, default: :) as Node;
		return p:bounds;
	}

	## Appends [child] and marks layout dirty up the ancestor chain.
	Function is addChild(Node is child){
		child:setParent(parent: :);
		child:applyTheme(theme: activeTheme);
		child:setScale(scale: activeScale);
		children:add(item: child);
		markLayoutDirty();
	}

	## Removes all children and marks layout dirty.
	Function is clearChildren(){
		local Int is i: 0;
		while { i < children:length() } {
			children:get(index: i):clearParent();
			i: i + 1;
		}
		children:clear();
		markLayoutDirty();
	}

	## Detaches [child] by identity and marks layout dirty. Returns `true` if removed.
	Function of Boolean is removeChild(Node is child){
		local Int is targetAddr: Mem:objToAddr(obj: child);
		local Int is i: 0;
		while { i < children:length() } {
			if { Mem:objToAddr(obj: children:get(index: i)) == targetAddr } then {
				children:get(index: i):clearParent();
				children:removeAt(index: i);
				markLayoutDirty();
				return true;
			}
			i: i + 1;
		}
		return false;
	}

	## Subclass hook called during [dispose] before detaching children.
	Function is onDispose(){
		local Int is _noop: 0;
	}

	## Recursively disposes this node and its descendants, clearing parent links, reactive bindings, and children.
	Function is dispose(){
		onDispose();
		nodeSignals:clear();
		local Int is i: 0;
		while { i < children:length() } {
			local Node is ch: children:get(index: i);
			ch:clearParent();
			ch:dispose();
			i: i + 1;
		}
		children:clear();
	}

	## Sets uniform or per-side padding in points.
	replace Function is setPaddingPt(Float is all: -1.0, Float is top: 0.0, Float is right: 0.0, Float is bottom: 0.0, Float is left: 0.0){
		if { all >= 0.0 } then {
			padTopPt: all;
			padRightPt: all;
			padBottomPt: all;
			padLeftPt: all;
		} else {
			padTopPt: top;
			padRightPt: right;
			padBottomPt: bottom;
			padLeftPt: left;
		}
		markLayoutDirty();
	}

	## Tracks a reactive emitter subscription in this node's [SignalBag] so [dispose] disconnects it.
	Function is trackSignal(String is slot, Any is emitter, Any is collector){
		nodeSignals:track(slot: slot, emitter: emitter, collector: collector);
	}

	## Returns this node's [SignalBag] for automatic subscription cleanup on [dispose].
	Function of SignalBag is signals(){
		return nodeSignals;
	}

	## Binds static or reactive [prop] to [setVisible], tracking any subscription in this node's [SignalBag].
	Function is bindVisible(Boolean | BoolEmitter is prop){
		local Node is selfRef: :;
		match prop when [
			Boolean: local Function(Boolean is b){
				visible: b;
			},
			BoolEmitter: local Function(BoolEmitter is em){
				visible: em:current();
				nodeSignals:track(
					slot: 'visible',
					emitter: em,
					collector: em:collect(onEmit: local Function(Boolean is next){
						selfRef:setVisible(next: next);
						selfRef:invalidate();
					})
				);
			}
		]
	}

	## Binds static or reactive [prop] to [tooltip], tracking any subscription in this node's [SignalBag].
	Function is bindTooltip(String | TextEmitter is prop){
		local Node is selfRef: :;
		match prop when [
			String: local Function(String is s){
				tooltip: s;
			},
			TextEmitter: local Function(TextEmitter is em){
				tooltip: em:current();
				nodeSignals:track(
					slot: 'tooltip',
					emitter: em,
					collector: em:collect(onEmit: local Function(String is next){
						selfRef:tooltip: next;
						selfRef:invalidate();
					})
				);
			}
		]
	}

	## Binds common [visible] and [tooltip] properties on this node.
	Function is bindCommon(Boolean | BoolEmitter is visible: true, String | TextEmitter is tooltip: ''){
		bindVisible(prop: visible);
		bindTooltip(prop: tooltip);
	}

	## Binds static or reactive [prop] to [setEnabled], tracking any subscription in this node's [SignalBag].
	Function is bindEnabled(Boolean | BoolEmitter is prop){
		local Node is selfRef: :;
		match prop when [
			Boolean: local Function(Boolean is b){
				enabled: b;
			},
			BoolEmitter: local Function(BoolEmitter is em){
				enabled: em:current();
				nodeSignals:track(
					slot: 'enabled',
					emitter: em,
					collector: em:collect(onEmit: local Function(Boolean is next){
						selfRef:setEnabled(next: next);
					})
				);
			}
		]
	}

	## Binds static or reactive [prop] to uniform outer margin via [setMarginPt].
	Function is bindMarginPt(Float | FloatEmitter is prop){
		local Node is selfRef: :;
		match prop when [
			Float: local Function(Float is v){
				if { v > 0.0 } then { setMarginPt(all: v); }
			},
			FloatEmitter: local Function(FloatEmitter is em){
				local Float is initV: em:current();
				if { initV > 0.0 } then { setMarginPt(all: initV); }
				nodeSignals:track(
					slot: 'marginPt',
					emitter: em,
					collector: em:collect(onEmit: local Function(Float is next){
						selfRef:setMarginPt(all: if({ next > 0.0 }, { next }, { 0.0 }));
						selfRef:invalidate();
					})
				);
			}
		]
	}

	## Sets uniform or per-side outer margin in points.
	replace Function is setMarginPt(Float is all: -1.0, Float is top: 0.0, Float is right: 0.0, Float is bottom: 0.0, Float is left: 0.0){
		if { all >= 0.0 } then {
			marginTopPt: all;
			marginRightPt: all;
			marginBottomPt: all;
			marginLeftPt: all;
		} else {
			marginTopPt: top;
			marginRightPt: right;
			marginBottomPt: bottom;
			marginLeftPt: left;
		}
		markLayoutDirty();
	}

	## Sets optional explicit size constraints in points (`0.0` = automatic).
	replace Function is setSizePt(
		Float is width: 0.0,
		Float is height: 0.0,
		Float is minWidth: 0.0,
		Float is minHeight: 0.0,
		Float is maxWidth: 0.0,
		Float is maxHeight: 0.0
	){
		layoutWidthPt: width;
		layoutHeightPt: height;
		layoutMinWidthPt: minWidth;
		layoutMinHeightPt: minHeight;
		layoutMaxWidthPt: maxWidth;
		layoutMaxHeightPt: maxHeight;
		markLayoutDirty();
	}

	## Returns [bounds] inset by this node's inner padding in pixels.
	Function of Rect is contentRect(Rect is bounds){
		local Int is pl: px(pt: padLeftPt);
		local Int is pt: px(pt: padTopPt);
		local Int is pr: px(pt: padRightPt);
		local Int is pb: px(pt: padBottomPt);
		local Int is cw: bounds:width - pl - pr;
		local Int is ch: bounds:height - pt - pb;
		if { cw < 0 } then { cw: 0; }
		if { ch < 0 } then { ch: 0; }
		return Rect(x: bounds:x + pl, y: bounds:y + pt, width: cw, height: ch);
	}

	## Walks this node and/or its ancestor chain with zero heap allocations and a hop cap for cycle safety.
	local Function is walkAncestors(Boolean is includeSelf, Function of Boolean(Node) is visit){
		local Node is cur: :;
		if { !includeSelf } then {
			local Int is selfAddr: Mem:objToAddr(obj: cur);
			if { cur:parentAddr < 4096 || cur:parentAddr == selfAddr } then { return; }
			cur: Mem:addrToObj(addr: cur:parentAddr, default: :) as Node;
		}
		local Int is hops: 0;
		while { hops < 128 && Mem:objToAddr(obj: cur) >= 4096 } {
			if { !visit(cur) } then { return; }
			local Int is addr: Mem:objToAddr(obj: cur);
			if { cur:parentAddr < 4096 || cur:parentAddr == addr } then { return; }
			cur: Mem:addrToObj(addr: cur:parentAddr, default: :) as Node;
			hops: hops + 1;
		}
	}

	## Marks this node and its ancestors as needing re-measurement.
	replace Function is markLayoutDirty(){
		walkAncestors(includeSelf: true, visit: local Function of Boolean(Node is cur){
			cur:layoutDirty: true;
			return true;
		});
	}

	## Sets a host invalidation callback (wired on the root [Node] by [SuitApp]).
	Function is setOnInvalidate(Function is fn){
		onInvalidate: fn;
		hasOnInvalidate: true;
	}

	## Marks layout dirty and notifies the root invalidation callback in a single ancestor walk.
	replace Function is invalidate(){
		walkAncestors(includeSelf: true, visit: local Function of Boolean(Node is cur){
			cur:layoutDirty: true;
			if { cur:parentAddr < 4096 && cur:hasOnInvalidate } then {
				cur:onInvalidate();
			}
			return true;
		});
	}

	## Returns `true` if ([x], [y]) lies within [bounds] and this node is visible.
	Function of Boolean is containsPoint(Int is x, Int is y){
		return visible && bounds:contains(px: x, py: y);
	}

	## Returns `true` if this node and every ancestor up to the root are visible.
	Function of Boolean is isVisibleInTree(){
		local Boolean is vis: true;
		walkAncestors(includeSelf: true, visit: local Function of Boolean(Node is cur){
			if { !cur:visible } then {
				vis: false;
				return false;
			}
			return true;
		});
		return vis;
	}

	## Returns `true` if ([x], [y]) is inside [bounds] and inside every clipping ancestor's bounds.
	Function of Boolean is isPointClippedVisible(Int is x, Int is y){
		if { !containsPoint(x: x, y: y) } then { return false; }
		local Boolean is ok: true;
		walkAncestors(includeSelf: false, visit: local Function of Boolean(Node is parent){
			if { parent:clipChildren && !parent:containsPoint(x: x, y: y) } then {
				ok: false;
				return false;
			}
			return true;
		});
		return ok;
	}

	## Converts [pt] to physical pixels using [activeScale].
	Function of Int is px(Float is pt){
		return activeScale:px(pt: pt);
	}

	## Propagates [theme] down the subtree.
	replace Function is applyTheme(Theme is theme){
		activeTheme: theme;
		local Int is i: 0;
		while { i < children:length() } {
			children:get(index: i):applyTheme(theme: theme);
			i: i + 1;
		}
	}

	## Propagates [scale] down the subtree and invalidates layout.
	replace Function is setScale(Scale is scale){
		activeScale: scale;
		layoutDirty: true;
		local Int is i: 0;
		while { i < children:length() } {
			children:get(index: i):setScale(scale: scale);
			i: i + 1;
		}
	}

	## Returns `true` when this node is currently visible.
	replace Function of Boolean is isVisible(){
		return visible;
	}

	## Sets visibility and marks layout dirty when it changes.
	replace Function is setVisible(Boolean is next){
		if { visible != next } then {
			visible: next;
			markLayoutDirty();
		}
	}

	## Returns the last arranged [Rect] bounds in pixels.
	replace Function of Rect is getBounds(){
		return bounds;
	}

	## Returns the last measured desired [Size] in pixels.
	replace Function of Size is getDesiredSize(){
		return desiredSize;
	}

	local Function of Constraints is applyExplicitSizeConstraints(Constraints is c){
		local Boolean is hasExplicit: layoutWidthPt > 0.0 || layoutHeightPt > 0.0
			|| layoutMinWidthPt > 0.0 || layoutMinHeightPt > 0.0
			|| layoutMaxWidthPt > 0.0 || layoutMaxHeightPt > 0.0;
		if { !hasExplicit } then { return c; }
		local Int is minW: c:minW;
		local Int is maxW: c:maxW;
		local Int is minH: c:minH;
		local Int is maxH: c:maxH;
		if { layoutMinWidthPt > 0.0 } then {
			local Int is mw: px(pt: layoutMinWidthPt);
			if { mw > minW } then { minW: mw; }
		}
		if { layoutMaxWidthPt > 0.0 } then {
			local Int is xw: px(pt: layoutMaxWidthPt);
			if { xw < maxW } then { maxW: xw; }
		}
		if { layoutWidthPt > 0.0 } then {
			local Int is fw: c:clampW(w: px(pt: layoutWidthPt));
			minW: fw;
			maxW: fw;
		}
		if { layoutMinHeightPt > 0.0 } then {
			local Int is mh: px(pt: layoutMinHeightPt);
			if { mh > minH } then { minH: mh; }
		}
		if { layoutMaxHeightPt > 0.0 } then {
			local Int is xh: px(pt: layoutMaxHeightPt);
			if { xh < maxH } then { maxH: xh; }
		}
		if { layoutHeightPt > 0.0 } then {
			local Int is fh: c:clampH(h: px(pt: layoutHeightPt));
			minH: fh;
			maxH: fh;
		}
		if { maxW < minW } then { maxW: minW; }
		if { maxH < minH } then { maxH: minH; }
		return Constraints(minW: minW, maxW: maxW, minH: minH, maxH: maxH);
	}

	## Measures this node under [c], returning cached [desiredSize] when clean and constraints match.
	replace Function of Size is measure(Constraints is c){
		if { !visible } then {
			desiredSize: Size();
			lastConstraints: c;
			lastMeasuredVisible: false;
			layoutDirty: false;
			hasMeasured: true;
			return desiredSize;
		}
		if { !layoutDirty && hasMeasured && lastMeasuredVisible && lastConstraints:equals(other: c) } then {
			return desiredSize;
		}
		local Int is mx: px(pt: marginLeftPt) + px(pt: marginRightPt);
		local Int is my: px(pt: marginTopPt) + px(pt: marginBottomPt);
		local Constraints is innerC: if({ mx > 0 || my > 0 }, { c:deflate(dw: mx, dh: my) }, { c });
		local Constraints is sizedC: applyExplicitSizeConstraints(c: innerC);
		local Size is bodySz: onMeasure(c: sizedC);
		local Int is bw: sizedC:clampW(w: bodySz:width);
		local Int is bh: sizedC:clampH(h: bodySz:height);
		desiredSize: if({ mx > 0 || my > 0 }, {
			Size(width: c:clampW(w: bw + mx), height: c:clampH(h: bh + my))
		}, {
			Size(width: bw, height: bh)
		});
		lastConstraints: c;
		lastMeasuredVisible: true;
		layoutDirty: false;
		hasMeasured: true;
		return desiredSize;
	}

	## Subclasses override to compute desired size under [c]. Default measures first child with padding.
	Function of Size is onMeasure(Constraints is c){
		local Int is padX: px(pt: padLeftPt) + px(pt: padRightPt);
		local Int is padY: px(pt: padTopPt) + px(pt: padBottomPt);
		if { children:length() > 0 } then {
			local Constraints is inner: c:deflate(dw: padX, dh: padY);
			local Size is csz: children:get(index: 0):measure(c: inner);
			return Size(width: c:clampW(w: csz:width + padX), height: c:clampH(h: csz:height + padY));
		}
		return Size(width: c:clampW(w: padX), height: c:clampH(h: padY));
	}

	## Assigns [bounds] (inset by outer margins when set) and arranges descendants.
	replace Function is arrange(Rect is bounds){
		local Int is ml: px(pt: marginLeftPt);
		local Int is mt: px(pt: marginTopPt);
		local Int is mr: px(pt: marginRightPt);
		local Int is mb: px(pt: marginBottomPt);
		local Rect is box: bounds;
		if { ml > 0 || mt > 0 || mr > 0 || mb > 0 } then {
			local Int is bw: bounds:width - ml - mr;
			local Int is bh: bounds:height - mt - mb;
			if { bw < 0 } then { bw: 0; }
			if { bh < 0 } then { bh: 0; }
			box: Rect(x: bounds:x + ml, y: bounds:y + mt, width: bw, height: bh);
		}
		:bounds: box;
		if { !visible } then { return; }
		onArrange(bounds: box);
	}

	## Subclasses override to position children inside [bounds]. Default arranges first child inside padding.
	Function is onArrange(Rect is bounds){
		if { children:length() > 0 } then {
			local Int is pl: px(pt: padLeftPt);
			local Int is pt: px(pt: padTopPt);
			local Int is pr: px(pt: padRightPt);
			local Int is pb: px(pt: padBottomPt);
			local Int is cw: bounds:width - pl - pr;
			local Int is ch: bounds:height - pt - pb;
			if { cw < 0 } then { cw: 0; }
			if { ch < 0 } then { ch: 0; }
			children:get(index: 0):arrange(bounds: Rect(x: bounds:x + pl, y: bounds:y + pt, width: cw, height: ch));
		}
	}

	## Paints this node and its visible children into [ctx].
	Function is paint(DrawContext is ctx){
		if { !visible || bounds:width <= 0 || bounds:height <= 0 } then { return; }
		if { clipChildren } then {
			ctx:setClip(x: bounds:x, y: bounds:y, w: bounds:width, h: bounds:height);
		}
		onPaint(ctx: ctx);
		local Int is i: 0;
		while { i < children:length() } {
			children:get(index: i):paint(ctx: ctx);
			i: i + 1;
		}
		if { clipChildren } then {
			ctx:clearClip();
		}
	}

	## Leaf/container custom painting hook before children paint.
	Function is onPaint(DrawContext is ctx){
		local Int is _noop: 0;
	}

	## Steps animations on this node and its subtree at [nowMs]; returns `true` if any channel remains active.
	replace Function of Boolean is stepAnimations(Int is nowMs){
		if { !visible } then { return false; }
		local Boolean is active: anim:step(nowMs: nowMs);
		local Int is i: 0;
		while { i < children:length() } {
			if { children:get(index: i):stepAnimations(nowMs: nowMs) } then {
				active: true;
			}
			i: i + 1;
		}
		return active;
	}

	## Starts or retargets an animation channel on this node.
	replace Function is animateChannel(
		AnimKind is kind,
		Float is target,
		Int is durationMs: 150,
		AnimEasing is easing: AnimEasing:EASE_OUT
	){
		if { kind == AnimKind:OPACITY } then { anim:opacity:animateTo(target: target, durationMs: durationMs, easing: easing); return; }
		if { kind == AnimKind:BRIGHTNESS } then { anim:brightness:animateTo(target: target, durationMs: durationMs, easing: easing); return; }
		if { kind == AnimKind:SATURATION } then { anim:saturation:animateTo(target: target, durationMs: durationMs, easing: easing); return; }
		if { kind == AnimKind:SCALE } then {
			anim:scaleX:animateTo(target: target, durationMs: durationMs, easing: easing);
			anim:scaleY:animateTo(target: target, durationMs: durationMs, easing: easing);
			return;
		}
		if { kind == AnimKind:SCALE_H } then { anim:scaleX:animateTo(target: target, durationMs: durationMs, easing: easing); return; }
		if { kind == AnimKind:SCALE_V } then { anim:scaleY:animateTo(target: target, durationMs: durationMs, easing: easing); return; }
		anim:offsetY:animateTo(target: target, durationMs: durationMs, easing: easing);
	}

	## Blends [ThemeEffects] using this node's animated `hoverT` and `pressT` channels plus `active`.
	Function of EffectConfig is blendInteractiveEffect(
		ThemeEffects is effects,
		Boolean is active: false
	){
		local Float is ht: anim:hoverT:current;
		local Float is pt: anim:pressT:current;
		local Float is b: anim:brightness:current + (effects:hover:brightness * ht) + (effects:press:brightness * pt);
		local Float is s: anim:saturation:current + (effects:hover:saturationShift * ht) + (effects:press:saturationShift * pt);
		local Float is t: (effects:hover:tintShiftDeg * ht) + (effects:press:tintShiftDeg * pt);
		local Float is g: (effects:hover:glowBoostPt * ht) + (effects:press:glowBoostPt * pt);
		if { active } then {
			b: b + effects:active:brightness;
			s: s + effects:active:saturationShift;
			t: t + effects:active:tintShiftDeg;
			g: g + effects:active:glowBoostPt;
		}
		return EffectConfig(brightness: b, saturationShift: s, tintShiftDeg: t, glowBoostPt: g);
	}

	## Paints floating overlays above sibling/parent clips.
	Function is paintOverlay(DrawContext is ctx){
		if { !visible } then { return; }
		local Int is i: 0;
		while { i < children:length() } {
			children:get(index: i):paintOverlay(ctx: ctx);
			i: i + 1;
		}
	}

	## Hit-tests ([x], [y]) against this node or its children.
	replace Function of Boolean is hitTest(Int is x, Int is y){
		if { !visible || pointerTransparent } then { return false; }
		if { clipChildren && !containsPoint(x: x, y: y) } then { return false; }
		if { containsPoint(x: x, y: y) } then { return true; }
		local Int is i: children:length() - 1;
		while { i >= 0 } {
			if { children:get(index: i):hitTest(x: x, y: y) } then { return true; }
			i: i - 1;
		}
		return false;
	}

	## Routes an [InputEvent] to active floating overlays (e.g. open dropdowns) before normal children.
	replace Function of Boolean is onOverlayEvent(InputEvent is ev){
		if { !visible } then { return false; }
		local Int is i: children:length() - 1;
		while { i >= 0 } {
			if { children:get(index: i):onOverlayEvent(ev: ev) } then { return true; }
			i: i - 1;
		}
		return false;
	}

	## Returns `true` if this node or any visible descendant currently has an open floating overlay.
	Function of Boolean is hasOpenOverlay(){
		if { !visible } then { return false; }
		local Int is i: 0;
		while { i < children:length() } {
			if { children:get(index: i):hasOpenOverlay() } then { return true; }
			i: i + 1;
		}
		return false;
	}

	local Function of Boolean is isClippedOutPress(InputEvent is ev){
		if { !clipChildren } then { return false; }
		return match(on: ev, when: [
			InputEvent:PointerButton: local Function of Boolean(Int is _b, Boolean is pressed, Int is x, Int is y){
				return pressed && !containsPoint(x: x, y: y);
			},
			InputEvent:TouchDown: local Function of Boolean(Int is _id, Int is x, Int is y){
				return !containsPoint(x: x, y: y);
			},
			InputEvent:PointerAxis: local Function of Boolean(Int is _a, Int is _d, Boolean is _p){
				return Node:hasPointerPos() && !containsPoint(x: Node:lastPointerX(), y: Node:lastPointerY());
			},
			InputEvent:PointerPinch: local Function of Boolean(Int is _ph, Int is _sc, Int is _dx, Int is _dy){
				return Node:hasPointerPos() && !containsPoint(x: Node:lastPointerX(), y: Node:lastPointerY());
			},
			InputEvent:FileDrop: local Function of Boolean(String is _p, Int is x, Int is y){
				return !containsPoint(x: x, y: y);
			},
			else: { false }
		]);
	}

	local Function of Boolean is isPointerPress(InputEvent is ev){
		return match(on: ev, when: [
			InputEvent:PointerButton: local Function of Boolean(Int is _b, Boolean is pressed, Int is _x, Int is _y){ pressed },
			InputEvent:TouchDown: local Function of Boolean(Int is _id, Int is _x, Int is _y){ true },
			InputEvent:PointerAxis: local Function of Boolean(Int is _a, Int is _d, Boolean is _p){ true },
			InputEvent:PointerPinch: local Function of Boolean(Int is _ph, Int is _sc, Int is _dx, Int is _dy){ true },
			InputEvent:FileDrop: local Function of Boolean(String is _p, Int is _x, Int is _y){ true },
			else: { false }
		]);
	}

	local Function of Boolean is isInteractiveInput(InputEvent is ev){
		return match(on: ev, when: [
			InputEvent:PointerButton: local Function of Boolean(Int is _b, Boolean is pressed, Int is _x, Int is _y){ pressed },
			InputEvent:TouchDown: local Function of Boolean(Int is _id, Int is _x, Int is _y){ true },
			InputEvent:PointerAxis: local Function of Boolean(Int is _a, Int is _d, Boolean is _p){ true },
			InputEvent:PointerPinch: local Function of Boolean(Int is _ph, Int is _sc, Int is _dx, Int is _dy){ true },
			InputEvent:Key: local Function of Boolean(Int is _k, Boolean is _p, Int is _m){ true },
			InputEvent:TextChar: local Function of Boolean(Int is _cp, Int is _m){ true },
			InputEvent:FileDrop: local Function of Boolean(String is _p, Int is _x, Int is _y){ true },
			else: { false }
		]);
	}

	## Routes a unified [InputEvent] to children in reverse z-order, then [onHandleEvent].
	## Pointer press events outside a clipping container's bounds are rejected while motion/release
	## events still propagate so active drags and hover states terminate cleanly.
	## Disabled containers reject interactive input (presses, keys, text) for their entire subtree.
	replace Function of Boolean is onEvent(InputEvent is ev){
		if { !visible } then { return false; }
		Node:trackPointer(ev: ev);
		if { !enabled && isInteractiveInput(ev: ev) } then { return false; }
		if { isClippedOutPress(ev: ev) } then { return false; }
		local Int is i: children:length() - 1;
		while { i >= 0 } {
			if { children:get(index: i):onEvent(ev: ev) } then { return true; }
			i: i - 1;
		}
		if { pointerTransparent && isPointerPress(ev: ev) } then { return false; }
		return onHandleEvent(ev: ev);
	}

	## Returns `true` when [ev] is a pointer press, touch-down, pinch, or (when [includeAxis]) scroll
	## inside [bounds] on a non-transparent node.
	Function of Boolean is consumePointerOrGesture(InputEvent is ev, Boolean is includeAxis: false){
		if { pointerTransparent } then { return false; }
		return match(on: ev, when: [
			InputEvent:PointerButton: local Function of Boolean(Int is _b, Boolean is pressed, Int is x, Int is y){
				return pressed && containsPoint(x: x, y: y);
			},
			InputEvent:TouchDown: local Function of Boolean(Int is _id, Int is x, Int is y){
				return containsPoint(x: x, y: y);
			},
			InputEvent:PointerAxis: local Function of Boolean(Int is _a, Int is _d, Boolean is _p){
				return includeAxis && Node:hasPointerPos() && containsPoint(x: Node:lastPointerX(), y: Node:lastPointerY());
			},
			InputEvent:PointerPinch: local Function of Boolean(Int is _ph, Int is _sc, Int is _dx, Int is _dy){
				return Node:hasPointerPos() && containsPoint(x: Node:lastPointerX(), y: Node:lastPointerY());
			},
			InputEvent:FileDrop: local Function of Boolean(String is _p, Int is x, Int is y){
				return containsPoint(x: x, y: y);
			},
			else: { false }
		]);
	}

	## Subclass hook for handling an [InputEvent] not consumed by children.
	Function of Boolean is onHandleEvent(InputEvent is ev){
		return false;
	}

	local Function is clearSubtreeFocus(){
		if { isFocused() } then { setFocused(next: false); }
		local Int is i: 0;
		while { i < children:length() } {
			children:get(index: i):clearSubtreeFocus();
			i: i + 1;
		}
	}

	## Returns `true` when this node accepts user interaction.
	replace Function of Boolean is isEnabled(){ return enabled; }

	## Enables or disables user interaction on this node and its subtree.
	replace Function is setEnabled(Boolean is next){
		if { enabled != next } then {
			enabled: next;
			if { !next } then { clearSubtreeFocus(); }
			invalidate();
		}
	}

	## Returns `true` when pointer hits pass through this node.
	replace Function of Boolean is isPointerTransparent(){ return pointerTransparent; }

	## Updates pointer transparency for hit-testing and click routing.
	replace Function is setPointerTransparent(Boolean is next){
		pointerTransparent: next;
	}

	## Keyboard focus hints.
	replace Function of Boolean is canFocus(){ return false; }
	## Returns `true` if this node currently holds keyboard focus.
	replace Function of Boolean is isFocused(){ return false; }
	## Updates keyboard focus state to [next].
	replace Function is setFocused(Boolean is next){
		local Int is _noop: 0;
	}
	## Returns the semantic [AccessibleRole] of this node.
	replace Function of AccessibleRole is accessibleRole(){ return AccessibleRole:NONE; }
	## Returns a human-readable accessibility label for this node (defaults to [tooltip]).
	replace Function of String is accessibleLabel(){ return tooltip; }
	## Returns this node's own tooltip text.
	replace Function of String is getTooltip(){ return tooltip; }
	## Updates this node's tooltip text.
	replace Function is setTooltip(String is text){ tooltip: text; }
	## Returns keyboard tab-order priority (higher values come first).
	replace Function of Int is getFocusPriority(){ return focusPriority; }
	## Updates keyboard tab-order priority.
	replace Function is setFocusPriority(Int is priority){ focusPriority: priority; }

	## Appends focusable descendants in tab order to [out] (skipping hidden or disabled subtrees).
	Function is collectFocusables(Array of Node is out){
		if { !visible || !enabled } then { return; }
		if { canFocus() } then { out:add(item: :); }
		local Int is i: 0;
		while { i < children:length() } {
			children:get(index: i):collectFocusables(out: out);
			i: i + 1;
		}
	}

	## Hook called when a descendant gains keyboard focus; [ScrollView] overrides to scroll into view.
	Function is ensureChildVisible(Rect is targetBounds){
		notifyParentEnsureVisible(targetBounds: targetBounds);
	}

	## Bubbles [ensureChildVisible] to this node's parent if attached (cycle-guarded).
	Function is notifyParentEnsureVisible(Rect is targetBounds){
		if { parentAddr < 4096 || parentAddr == Mem:objToAddr(obj: :) || inEnsureVisible } then { return; }
		inEnsureVisible: true;
		Defer:push(action: { inEnsureVisible: false; });
		local Node is p: Mem:addrToObj(addr: :parentAddr, default: :) as Node;
		if { !p:inEnsureVisible } then {
			p:ensureChildVisible(targetBounds: targetBounds);
		}
	}

	## Returns tooltip text at ([x], [y]), checking children top-to-bottom first.
	replace Function of String is tooltipAt(Int is x, Int is y){
		if { !visible || !containsPoint(x: x, y: y) } then { return ''; }
		local Int is i: children:length() - 1;
		while { i >= 0 } {
			local String is t: children:get(index: i):tooltipAt(x: x, y: y);
			if { t != '' } then { return t; }
			i: i - 1;
		}
		return tooltip;
	}

	## Returns native cursor shape id at ([x], [y]) (`0=DEFAULT`, `3=EW_RESIZE`, etc.), checking children top-to-bottom first.
	replace Function of Int is cursorAt(Int is x, Int is y){
		if { !visible || !containsPoint(x: x, y: y) } then { return 0; }
		local Int is i: children:length() - 1;
		while { i >= 0 } {
			local Int is c: children:get(index: i):cursorAt(x: x, y: y);
			if { c != 0 } then { return c; }
			i: i - 1;
		}
		return 0;
	}

	## Returns native cursor shape id at ([x], [y]) for open overlays (`0=DEFAULT`, `3=EW_RESIZE`, `4=NS_RESIZE`, `5=NWSE_RESIZE`), checking children top-to-bottom without clipping to parent bounds.
	Function of Int is cursorOverlayAt(Int is x, Int is y){
		if { !visible } then { return 0; }
		local Int is i: children:length() - 1;
		while { i >= 0 } {
			local Int is c: children:get(index: i):cursorOverlayAt(x: x, y: y);
			if { c != 0 } then { return c; }
			i: i - 1;
		}
		return 0;
	}
}
