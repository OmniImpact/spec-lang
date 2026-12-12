#! specunit: suite

Class of SpecUnitTest is TestSuitLayout{
	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'sys', as Mem()],
		['base', 'struct', Array],
		['base', 'signal', BoolEmitter],
		['base', 'suit', [SuitCanvas, InputEvent]],
		['base', 'fabric', [ThemePreset, DrawContext]],
		['base', 'suit', Theme],
		['base', 'suit', 'layout', [Node, Size, Rect, Constraints, Row, Column, Center, Padding, Grid, FlowH, NavRoute, NavStack, GridFlexPanel, GridFlexH]]
	];

	replace [Str] is testGroup: ['stdlib', 'suit', 'layout'];
	replace TestScope is testScope: TestScope:STRUCTURE;

	Function is testRowAndColumnFlex(){
		local FixedBox is a: (prefW: 40, prefH: 20);
		local FixedBox is b: (prefW: 10, prefH: 20);
		local Row is row: (gapPt: 10.0);
		row:addChildFlex(child: a, expand: false);
		row:addChildFlex(child: b, expand: true);

		local Size is sz: row:measure(c: Constraints(minW: 0, maxW: 200, minH: 0, maxH: 100));
		Assert:areEqualInt(200, sz:width);
		Assert:areEqualInt(20, sz:height);

		row:arrange(bounds: Rect(x: 10, y: 5, width: 200, height: 40));
		Assert:areEqualInt(10, a:bounds:x);
		Assert:areEqualInt(40, a:bounds:width);
		Assert:areEqualInt(60, b:bounds:x);
		Assert:areEqualInt(150, b:bounds:width);
		# Row default crossAlign is CENTER -> y = 5 + (40 - 20)/2 = 15
		Assert:areEqualInt(15, a:bounds:y);

		local FixedBox is c1: (prefW: 30, prefH: 25);
		local FixedBox is c2: (prefW: 30, prefH: 10);
		local Column is col: (gapPt: 5.0);
		col:addChildFlex(child: c1, expand: false);
		col:addChildFlex(child: c2, expand: true);
		col:measure(c: Constraints(minW: 0, maxW: 100, minH: 0, maxH: 100));
		col:arrange(bounds: Rect(x: 0, y: 0, width: 100, height: 100));
		Assert:areEqualInt(25, c1:bounds:height);
		Assert:areEqualInt(30, c2:bounds:y);
		Assert:areEqualInt(70, c2:bounds:height);
	}

	Function is testMeasureCacheAndDirtyBubbling(){
		local FixedBox is leaf: (prefW: 50, prefH: 20);
		local Padding is pad: (child: leaf, all: 10.0);
		local Constraints is c: (minW: 0, maxW: 300, minH: 0, maxH: 300);

		local Size is s1: pad:measure(c: c);
		Assert:areEqualInt(70, s1:width);
		Assert:areEqualInt(40, s1:height);
		Assert:areEqualInt(1, leaf:measureCalls);

		# Second measure with identical constraints must hit cache
		local Size is s2: pad:measure(c: c);
		Assert:areEqualInt(70, s2:width);
		Assert:areEqualInt(1, leaf:measureCalls);

		# Dirtying leaf bubbles up to pad
		leaf:markLayoutDirty();
		Assert:isTrue(pad:layoutDirty);
		pad:measure(c: c);
		Assert:areEqualInt(2, leaf:measureCalls);
	}

	Function is testCenterZStackGridFlowAndThemePropagation(){
		local FixedBox is inner: (prefW: 20, prefH: 10);
		local Center is ctr: (child: inner);
		ctr:measure(c: Constraints(minW: 0, maxW: 100, minH: 0, maxH: 100));
		ctr:arrange(bounds: Rect(x: 0, y: 0, width: 100, height: 50));
		Assert:areEqualInt(40, inner:bounds:x);
		Assert:areEqualInt(20, inner:bounds:y);

		local FixedBox is f1: (prefW: 60, prefH: 20);
		local FixedBox is f2: (prefW: 60, prefH: 20);
		local FlowH is flow: (children: Array([f1, f2]), mainGapPt: 10.0, crossGapPt: 5.0);
		local Size is fsz: flow:measure(c: Constraints(minW: 0, maxW: 100, minH: 0, maxH: 200));
		# 60 + 10 + 60 > 100 -> wraps to 2 lines: width=60, height=20 + 5 + 20 = 45
		Assert:areEqualInt(60, fsz:width);
		Assert:areEqualInt(45, fsz:height);
		flow:arrange(bounds: Rect(x: 0, y: 0, width: 100, height: 45));
		Assert:areEqualInt(0, f1:bounds:y);
		Assert:areEqualInt(25, f2:bounds:y);

		local Grid is grid: (
			children: Array([FixedBox(prefW: 20, prefH: 15), FixedBox(prefW: 20, prefH: 30), FixedBox(prefW: 20, prefH: 10)]),
			columns: 2,
			colGapPt: 10.0,
			rowGapPt: 10.0
		);
		local Size is gsz: grid:measure(c: Constraints(minW: 0, maxW: 110, minH: 0, maxH: 200));
		Assert:areEqualInt(110, gsz:width);
		Assert:areEqualInt(50, gsz:height);

		local FixedBox is fc0: (prefW: 50, prefH: 16);
		local FixedBox is fc1: (prefW: 80, prefH: 24);
		local Grid is fitGrid: (children: Array([fc0, fc1]), columns: 2, colGapPt: 10.0, rowGapPt: 6.0, fitColumns: true);
		local Size is fgsz: fitGrid:measure(c: Constraints(minW: 0, maxW: 400, minH: 0, maxH: 200));
		Assert:areEqualInt(140, fgsz:width);
		Assert:areEqualInt(24, fgsz:height);
		fitGrid:arrange(bounds: Rect(x: 0, y: 0, width: 400, height: 24));
		Assert:areEqualInt(0, fc0:bounds:x);
		Assert:areEqualInt(50, fc0:bounds:width);
		Assert:areEqualInt(60, fc1:bounds:x);
		Assert:areEqualInt(80, fc1:bounds:width);

		local Theme is dark: Theme:forPreset(preset: ThemePreset:DARK);
		flow:applyTheme(theme: dark);
		Assert:isTrue(f1:activeTheme:sizes:baseTextPt == dark:sizes:baseTextPt);
	}

	Function is testNavStackPushReplacePop(){
		local FixedBox is p1: (prefW: 80, prefH: 40);
		local FixedBox is p2: (prefW: 120, prefH: 60);
		local NavStack is nav: (routes: Array([
			NavRoute(name: 'first', child: p1),
			NavRoute(name: 'second', child: p2)
		]));
		Assert:areEqualString('first', nav:currentRoute());
		Assert:isTrue(p1:visible);
		Assert:isFalse(p2:visible);

		local Size is s1: nav:measure(c: Constraints(minW: 0, maxW: 300, minH: 0, maxH: 300));
		Assert:areEqualInt(80, s1:width);

		nav:push(name: 'second');
		Assert:areEqualString('second', nav:currentRoute());
		Assert:isFalse(p1:visible);
		Assert:isTrue(p2:visible);
		Assert:isTrue(nav:canPop());

		local Size is s2: nav:measure(c: Constraints(minW: 0, maxW: 300, minH: 0, maxH: 300));
		Assert:areEqualInt(120, s2:width);

		Assert:isTrue(nav:pop());
		Assert:areEqualString('first', nav:currentRoute());
		Assert:isFalse(nav:canPop());
	}

	Function is testNavStackLazyUnmountAndDispose(){
		local Array of Int is stats: Array([0, 0, 0, 0]);
		# stats[0] = buildsA, stats[1] = buildsB, stats[2] = disposedA, stats[3] = destroyedA
		local NavStack is nav: (routes: Array([
			NavRoute(name: 'a', builder: local Function of Node(){
				stats:set(index: 0, item: stats:get(index: 0) + 1);
				local LazyTrackedNode is n: (stats: stats);
				# Create a self-capturing closure cycle on the page to verify Mem:prune() reclaims it
				n:selfCb: local Function(){
					local Int is _s: n:prefW;
				};
				return n;
			}),
			NavRoute(name: 'b', builder: local Function of Node(){
				stats:set(index: 1, item: stats:get(index: 1) + 1);
				return FixedBox(prefW: 120, prefH: 60);
			})
		]));
		Assert:areEqualString('a', nav:currentRoute());
		Assert:areEqualInt(1, stats:get(index: 0));
		Assert:areEqualInt(0, stats:get(index: 1));
		Assert:areEqualInt(0, stats:get(index: 2));
		Assert:areEqualInt(1, nav:children:length());

		# Navigating to 'b' should unmount + dispose page 'a' and reclaim its cyclic closure via Mem:prune()
		nav:push(name: 'b');
		Assert:areEqualString('b', nav:currentRoute());
		Assert:areEqualInt(1, stats:get(index: 1));
		Assert:areEqualInt(1, stats:get(index: 2));
		Assert:areEqualInt(1, stats:get(index: 3));
		Assert:areEqualInt(1, nav:children:length());

		# Navigating back to 'a' rebuilds it lazily
		Assert:isTrue(nav:pop());
		Assert:areEqualString('a', nav:currentRoute());
		Assert:areEqualInt(2, stats:get(index: 0));
		Assert:areEqualInt(1, nav:children:length());
		nav:dispose();
		Mem:prune();
	}

	Function is testDefaultClippingPreventsOverflow(){
		local OverflowBox is child: ();
		local Row is container: (children: Array([child]));
		Assert:isTrue(container:clipChildren);
		container:arrange(bounds: Rect(x: 10, y: 10, width: 20, height: 20));
		child:arrange(bounds: Rect(x: 10, y: 10, width: 50, height: 20));

		local SuitCanvas is canvas: (width: 80, height: 40);
		canvas:clear(color: 0);
		local DrawContext is ctx: (canvas: canvas);
		container:paint(ctx: ctx);

		local Int is px: canvas:pixelsAddr();
		# Inside container (15, 15) is painted
		Assert:areEqualInt((255 << 24) | (255 << 16), Mem:loadI32(ptr: px, byteOffset: (15 * 80 + 15) * 4));
		# Outside container at (40, 15) must be clipped (0)
		Assert:areEqualInt(0, Mem:loadI32(ptr: px, byteOffset: (15 * 80 + 40) * 4));

		# Explicit opt-in to overflow (clipChildren: false) allows painting past bounds
		container:clipChildren: false;
		child:clipChildren: false;
		container:paint(ctx: ctx);
		Assert:areEqualInt((255 << 24) | (255 << 16), Mem:loadI32(ptr: px, byteOffset: (15 * 80 + 40) * 4));
		canvas:dispose();
	}

	Function is testGridFlexHResizeDrag(){
		local FixedBox is left: (prefW: 100, prefH: 100);
		local FixedBox is right: (prefW: 200, prefH: 100);
		local GridFlexH is gf: (
			panels: Array([
				GridFlexPanel(child: left, sizePt: 100.0, minSizePt: 50.0, maxSizePt: 250.0, flex: false),
				GridFlexPanel(child: right, minSizePt: 50.0, flex: true)
			]),
			spacingPt: 4.0,
			movable: true
		);
		gf:measure(c: Constraints(minW: 400, maxW: 400, minH: 200, maxH: 200));
		gf:arrange(bounds: Rect(x: 0, y: 0, width: 400, height: 200));
		Assert:areEqualInt(100, left:bounds:width);
		Assert:areEqualInt(296, right:bounds:width);

		# Drag divider at x=102 to x=152 (+50px)
		Assert:isTrue(gf:onEvent(ev: InputEvent:PointerButton(button: 1, pressed: true, x: 102, y: 50)));
		Assert:isTrue(gf:onEvent(ev: InputEvent:PointerMotion(x: 152, y: 50)));
		Assert:isTrue(gf:onEvent(ev: InputEvent:PointerButton(button: 1, pressed: false, x: 152, y: 50)));
		gf:measure(c: Constraints(minW: 400, maxW: 400, minH: 200, maxH: 200));
		gf:arrange(bounds: Rect(x: 0, y: 0, width: 400, height: 200));
		Assert:areEqualInt(150, left:bounds:width);
		Assert:areEqualInt(246, right:bounds:width);
	}

	Function is testFlexHiddenChildrenAndRemoveChildSync(){
		local FixedBox is a: (prefW: 40, prefH: 20);
		local FixedBox is hidden: (prefW: 30, prefH: 20);
		hidden:visible: false;
		local FixedBox is b: (prefW: 10, prefH: 20);
		local Row is row: (gapPt: 10.0);
		row:addChildFlex(child: a, expand: false);
		row:addChildFlex(child: hidden, expand: true);
		row:addChildFlex(child: b, expand: true);

		# Hidden flex child must not add a ghost gap or steal remaining space
		local Size is sz: row:measure(c: Constraints(minW: 0, maxW: 200, minH: 0, maxH: 100));
		Assert:areEqualInt(200, sz:width);
		row:arrange(bounds: Rect(x: 0, y: 0, width: 200, height: 40));
		Assert:areEqualInt(40, a:bounds:width);
		Assert:areEqualInt(50, b:bounds:x);
		Assert:areEqualInt(150, b:bounds:width);

		# Removing middle child must keep flexFlags synchronized with remaining children
		Assert:isTrue(row:removeChild(child: hidden));
		row:measure(c: Constraints(minW: 0, maxW: 200, minH: 0, maxH: 100));
		row:arrange(bounds: Rect(x: 0, y: 0, width: 200, height: 40));
		Assert:areEqualInt(40, a:bounds:width);
		Assert:areEqualInt(50, b:bounds:x);
		Assert:areEqualInt(150, b:bounds:width);
	}

	Function is testGridAndFlowSkipHiddenChildren(){
		local FixedBox is g0: (prefW: 20, prefH: 10);
		local FixedBox is gHidden: (prefW: 90, prefH: 90);
		gHidden:visible: false;
		local FixedBox is g1: (prefW: 20, prefH: 10);
		local Grid is grid: (children: Array([g0, gHidden, g1]), columns: 2, colGapPt: 10.0, rowGapPt: 10.0);
		local Size is gsz: grid:measure(c: Constraints(minW: 0, maxW: 110, minH: 0, maxH: 200));
		# Only 2 visible children -> 1 row of height 10 (not 2 rows or height 90)
		Assert:areEqualInt(10, gsz:height);
		grid:arrange(bounds: Rect(x: 0, y: 0, width: 110, height: 10));
		Assert:areEqualInt(0, g0:bounds:x);
		Assert:areEqualInt(60, g1:bounds:x);

		local FixedBox is f0: (prefW: 40, prefH: 15);
		local FixedBox is fHidden: (prefW: 80, prefH: 15);
		fHidden:visible: false;
		local FixedBox is f1: (prefW: 40, prefH: 15);
		local FlowH is flow: (children: Array([f0, fHidden, f1]), mainGapPt: 10.0, crossGapPt: 5.0);
		local Size is fsz: flow:measure(c: Constraints(minW: 0, maxW: 100, minH: 0, maxH: 200));
		# 40 + 10 + 40 = 90 <= 100 -> single line (not wrapped by hidden 80px child)
		Assert:areEqualInt(90, fsz:width);
		Assert:areEqualInt(15, fsz:height);
	}

	Function is testGridFlexDisposesOldPanelSubscriptions(){
		local BoolEmitter is oldVis: (initial: true);
		local FixedBox is p0: (prefW: 50, prefH: 40);
		local GridFlexH is gf: (panels: Array([
			GridFlexPanel(child: p0, visible: oldVis, flex: true)
		]));
		Assert:isTrue(p0:visible);

		local FixedBox is p1: (prefW: 50, prefH: 40);
		gf:setPanels(newPanels: Array([
			GridFlexPanel(child: p1, visible: true, flex: true)
		]));
		# Emitting on oldVis after setPanels must NOT toggle the new panel at index 0
		oldVis:emit(value: false);
		Assert:isTrue(p1:visible);

		gf:dispose();
	}

	Function is testGridFitColumnsAvoidsRedundantRemeasure(){
		local FixedBox is c0: (prefW: 50, prefH: 16);
		local FixedBox is c1: (prefW: 80, prefH: 24);
		local Grid is g: (children: Array([c0, c1]), columns: 2, colGapPt: 10.0, rowGapPt: 6.0, fitColumns: true);
		g:measure(c: Constraints(minW: 0, maxW: 400, minH: 0, maxH: 200));
		g:arrange(bounds: Rect(x: 0, y: 0, width: 400, height: 24));
		# Each child must be measured only once across measure + arrange (not 4x)
		Assert:areEqualInt(1, c0:measureCalls);
		Assert:areEqualInt(1, c1:measureCalls);
		Assert:areEqualInt(0, c0:bounds:x);
		Assert:areEqualInt(60, c1:bounds:x);
	}

	Function is testNodeMarginsExplicitSizeAndContainerPadding(){
		# Outer margins apply universally in Node:measure and Node:arrange
		local FixedBox is box: (prefW: 40, prefH: 20);
		box:setMarginPt(top: 5.0, right: 10.0, bottom: 5.0, left: 10.0);
		local Size is msz: box:measure(c: Constraints(minW: 0, maxW: 200, minH: 0, maxH: 200));
		Assert:areEqualInt(60, msz:width);
		Assert:areEqualInt(30, msz:height);
		box:arrange(bounds: Rect(x: 0, y: 0, width: 60, height: 30));
		Assert:areEqualInt(10, box:bounds:x);
		Assert:areEqualInt(5, box:bounds:y);
		Assert:areEqualInt(40, box:bounds:width);
		Assert:areEqualInt(20, box:bounds:height);

		# Explicit size constraints apply universally in Node:measure
		local FixedBox is sized: (prefW: 20, prefH: 10);
		sized:setSizePt(minWidth: 50.0, height: 30.0);
		local Size is ssz: sized:measure(c: Constraints(minW: 0, maxW: 200, minH: 0, maxH: 200));
		Assert:areEqualInt(50, ssz:width);
		Assert:areEqualInt(30, ssz:height);

		# Container padding honored on Center, Grid, Flow
		local FixedBox is inner: (prefW: 20, prefH: 10);
		local Center is ctr: (child: inner);
		ctr:setPaddingPt(all: 10.0);
		local Size is csz: ctr:measure(c: Constraints(minW: 0, maxW: 200, minH: 0, maxH: 200));
		Assert:areEqualInt(40, csz:width);
		Assert:areEqualInt(30, csz:height);

		local FixedBox is g0: (prefW: 20, prefH: 10);
		local Grid is gr: (children: Array([g0]), columns: 1, colGapPt: 0.0, rowGapPt: 0.0, fitColumns: true);
		gr:setPaddingPt(all: 8.0);
		local Size is grsz: gr:measure(c: Constraints(minW: 0, maxW: 200, minH: 0, maxH: 200));
		Assert:areEqualInt(36, grsz:width);
		Assert:areEqualInt(26, grsz:height);
		gr:arrange(bounds: Rect(x: 0, y: 0, width: 36, height: 26));
		Assert:areEqualInt(8, g0:bounds:x);
		Assert:areEqualInt(8, g0:bounds:y);
	}
}

Class of Node is OverflowBox{
	merge [[String]] is using: [
		['base', 'fabric', DrawContext],
		['base', 'suit', 'layout', [Node, Size, Constraints]]
	];

	replace Function of Size is onMeasure(Constraints is c){
		return Size(width: 50, height: 20);
	}

	replace Function is onPaint(DrawContext is ctx){
		ctx:fillRect(x: bounds:x, y: bounds:y, w: 50, h: 20, color: (255 << 24) | (255 << 16));
	}
}

Class of Node is FixedBox{
	merge [[String]] is using: [
		['base', 'suit', 'layout', [Node, Size, Constraints]]
	];

	Int is prefW: 10;
	Int is prefH: 10;
	Int is measureCalls: 0;

	replace Function is init(Int is prefW: 10, Int is prefH: 10){
		:prefW: prefW;
		:prefH: prefH;
		measureCalls: 0;
	}

	replace Function of Size is onMeasure(Constraints is c){
		measureCalls: measureCalls + 1;
		return Size(width: c:clampW(w: prefW), height: c:clampH(h: prefH));
	}
}

Class of Node is LazyTrackedNode{
	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', 'layout', [Node, Size, Constraints]]
	];

	Int is prefW: 80;
	Array of Int is stats: Array();
	Function is selfCb: local Function(){};

	replace Function is init(Array of Int is stats){
		:stats: stats;
	}

	replace Function is onDispose(){
		stats:set(index: 2, item: stats:get(index: 2) + 1);
	}

	Function is destroy(){
		stats:set(index: 3, item: stats:get(index: 3) + 1);
	}

	replace Function of Size is onMeasure(Constraints is c){
		return Size(width: c:clampW(w: prefW), height: c:clampH(h: 40));
	}
}
