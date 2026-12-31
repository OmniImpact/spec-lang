#! Package base:wardrobe
#! Generic scrollable tree widget supporting expandable/collapsible nodes,
#! lazy loading, keyboard navigation, reveal animations, and compact [ScrollView] scrollbars.

Class of Node is TreeView{
	replace [String] is namespace: ['base', 'wardrobe'];

	merge [[String]] is using: [
		['base', 'sys', as Mem()],
		['base', 'signal', ListEmitter],
		['base', 'struct', [Array, TreeSet]],
		['base', 'suit', [CursorKind, InputEvent, KeyCode]],
		['base', 'fabric', DrawContext],
		['base', 'suit', [EffectConfig]],
		['base', 'suit', 'layout', [Node, Size, Rect, Constraints]],
		['base', 'scrap', [ScrollView, ParsedEvent]],
		['base', 'wardrobe', [TreeNode, TreeBody]]
	];

	Array of TreeNode is roots: Array();
	Array of String is columnHeaders: Array();
	Boolean is showColumnLeaders: true;
	Float is firstColWidthPt: 0.0;
	Boolean is resizableFirstCol: true;
	Boolean is autoFitOnResize: false;
	String is selectedId: '';
	Boolean is managedSelection: false;
	String is plusIconSvg: '';
	String is minusIconSvg: '';
	String is eyeOnIconSvg: '';
	String is eyeOffIconSvg: '';
	Boolean is reorderable: false;
	Boolean is underlineLeaves: false;
	Boolean is underlineActivatable: false;
	Float is minWidthPt: 180.0;
	Float is heightPt: 220.0;
	Boolean is showBorder: true;
	Boolean is showBackground: true;
	Function is onSelect: local Function(TreeNode is _node){};
	Function is onActivate: local Function(TreeNode is _node){};
	Function is onLeafClick: local Function(TreeNode is _node){};
	Function is onBadgeClick: local Function(TreeNode is _node){};
	Function is onToggle: local Function(TreeNode is _node){};
	Function is onAction: local Function(TreeNode is _node){};
	Function is onRightClick: local Function(TreeNode is _node, Int is _x, Int is _y){};
	Function is onReorder: local Function(TreeNode is _src, TreeNode is _dst, Int is _zone){};

	TreeBody is bodyNode: ();
	ScrollView is bodyScroll: ();
	local Boolean is focused: false;
	local Boolean is hoverFirstDivider: false;
	local Boolean is resizingFirstCol: false;
	local Int is resizeStartX: 0;
	local Float is resizeStartWPt: 0.0;

	## Initializes a new [TreeView] instance with [roots].
	replace Function is init(
		Array of TreeNode is roots: Array(),
		ListEmitter of TreeNode is rootsEmitter: (),
		Array of String is columnHeaders: Array(),
		Boolean is showColumnLeaders: true,
		Float is firstColWidthPt: 0.0,
		Boolean is resizableFirstCol: true,
		Boolean is autoFitOnResize: false,
		String is plusIconSvg: '',
		String is minusIconSvg: '',
		String is eyeOnIconSvg: '',
		String is eyeOffIconSvg: '',
		Boolean is reorderable: false,
		Boolean is underlineLeaves: false,
		Boolean is underlineActivatable: false,
		Float is minWidthPt: 180.0,
		Float is heightPt: 220.0,
		Boolean is showBorder: true,
		Boolean is showBackground: true,
		Boolean is managedSelection: false,
		Function is onSelect: local Function(TreeNode is _node){},
		Function is onActivate: local Function(TreeNode is _node){},
		Function is onLeafClick: local Function(TreeNode is _node){},
		Function is onBadgeClick: local Function(TreeNode is _node){},
		Function is onToggle: local Function(TreeNode is _node){},
		Function is onAction: local Function(TreeNode is _node){},
		Function is onRightClick: local Function(TreeNode is _node, Int is _x, Int is _y){},
		Function is onReorder: local Function(TreeNode is _src, TreeNode is _dst, Int is _zone){},
		String is tooltip: ''
	){
		:roots: roots;
		:columnHeaders: columnHeaders;
		:showColumnLeaders: showColumnLeaders;
		:firstColWidthPt: firstColWidthPt;
		:resizableFirstCol: resizableFirstCol;
		:autoFitOnResize: autoFitOnResize;
		:plusIconSvg: plusIconSvg;
		:minusIconSvg: minusIconSvg;
		:eyeOnIconSvg: eyeOnIconSvg;
		:eyeOffIconSvg: eyeOffIconSvg;
		:reorderable: reorderable;
		:underlineLeaves: underlineLeaves;
		:underlineActivatable: underlineActivatable;
		:minWidthPt: minWidthPt;
		:heightPt: heightPt;
		:showBorder: showBorder;
		:showBackground: showBackground;
		:managedSelection: managedSelection;
		:onSelect: onSelect;
		:onActivate: onActivate;
		:onLeafClick: onLeafClick;
		:onBadgeClick: onBadgeClick;
		:onToggle: onToggle;
		:onAction: onAction;
		:onRightClick: onRightClick;
		:onReorder: onReorder;
		:tooltip: tooltip;

		bodyNode: TreeBody(
			onNodeSelect: local Function(TreeNode is n){
				selectedId: n:id;
				local Function is cb: :onSelect;
				cb(n);
			},
			onNodeActivate: local Function(TreeNode is n){
				local Function is acb: :onActivate;
				acb(n);
			},
			onLeafClick: local Function(TreeNode is n){
				local Function is lcb: :onLeafClick;
				lcb(n);
			},
			onBadgeClick: local Function(TreeNode is n){
				local Function is bcb: :onBadgeClick;
				bcb(n);
			},
			onNodeToggle: local Function(TreeNode is n, Int is rowIdx){
				handleToggleNode(node: n, idx: rowIdx);
			},
			onNodeAction: local Function(TreeNode is n){
				local Function is actCb: :onAction;
				actCb(n);
			},
			onNodeRightClick: local Function(TreeNode is n, Int is rx, Int is ry){
				local Function is rccb: :onRightClick;
				rccb(n, rx, ry);
			},
			onNodeReorder: local Function(TreeNode is src, TreeNode is dst, Int is zone){
				local Function is rcb: :onReorder;
				rcb(src, dst, zone);
			}
		);
		bodyNode:plusIconSvg: plusIconSvg;
		bodyNode:managedSelection: managedSelection;
		bodyNode:minusIconSvg: minusIconSvg;
		bodyNode:eyeOnIconSvg: eyeOnIconSvg;
		bodyNode:eyeOffIconSvg: eyeOffIconSvg;
		bodyNode:columnHeaders: columnHeaders;
		bodyNode:showColumnLeaders: showColumnLeaders;
		bodyNode:firstColWidthPt: firstColWidthPt;
		bodyNode:reorderable: reorderable;
		bodyNode:underlineLeaves: underlineLeaves;
		bodyNode:underlineActivatable: underlineActivatable;
		bodyScroll: ScrollView(child: bodyNode, horizontal: true, compact: true, showEndCaps: true, showJumpButtons: true);
		addChild(child: bodyScroll);
		if { roots:length() == 0 } then {
			local [TreeNode] is initRoots: rootsEmitter:current();
			if { initRoots:length() > 0 } then {
				:roots: Array(initRoots);
			}
			trackSignal(slot: 'roots', emitter: rootsEmitter, collector: rootsEmitter:collect(onEmit: local Function([TreeNode] is next){
				setRoots(roots: Array(next));
				invalidate();
			}));
		}
		rebuildFlat();
	}

	## Returns `true` if this node can accept keyboard focus.
	replace Function of Boolean is canFocus(){ return visible; }
	## Returns `true` if this node currently holds keyboard focus.
	replace Function of Boolean is isFocused(){ return focused; }
	## Updates keyboard focus state to [next].
	replace Function is setFocused(Boolean is next){ focused: next; }

	local Function of Int is subtreeEndIndex(Int is parentIdx){
		if { parentIdx < 0 || parentIdx >= bodyNode:flatDepths:length() } then { return parentIdx + 1; }
		local Int is pDepth: bodyNode:flatDepths:get(index: parentIdx);
		local Int is j: parentIdx + 1;
		while { j < bodyNode:flatDepths:length() && bodyNode:flatDepths:get(index: j) > pDepth } {
			j: j + 1;
		}
		return j;
	}

	local Function is handleToggleNode(TreeNode is node, Int is idx){
		if { bodyNode:animCollapsing } then {
			bodyNode:animStartIdx: -1;
			bodyNode:animEndIdx: -1;
			bodyNode:animCollapsing: false;
			bodyNode:revealT:stop(snapVal: 1.0);
			rebuildFlat();
		}
		if { !node:expanded } then {
			node:expanded: true;
			local Function is togCb: onToggle;
			togCb(node);
			rebuildFlat();
			local Int is endIdx: subtreeEndIndex(parentIdx: idx);
			if { endIdx > idx + 1 } then {
				bodyNode:animStartIdx: idx + 1;
				bodyNode:animEndIdx: endIdx;
				bodyNode:animCollapsing: false;
				bodyNode:revealT:animate(startVal: 0.0, endVal: 1.0, durationMs: 140, onComplete: Function(){
					bodyNode:animStartIdx: -1;
					bodyNode:animEndIdx: -1;
					bodyNode:animCollapsing: false;
				});
			} else {
				bodyNode:animStartIdx: -1;
				bodyNode:animEndIdx: -1;
			}
		} else {
			local Int is endIdx: subtreeEndIndex(parentIdx: idx);
			node:expanded: false;
			local Function is togCb: onToggle;
			togCb(node);
			if { endIdx > idx + 1 } then {
				bodyNode:animStartIdx: idx + 1;
				bodyNode:animEndIdx: endIdx;
				bodyNode:animCollapsing: true;
				bodyNode:revealT:animate(startVal: 1.0, endVal: 0.0, durationMs: 120, onComplete: Function(){
					bodyNode:animStartIdx: -1;
					bodyNode:animEndIdx: -1;
					bodyNode:animCollapsing: false;
					rebuildFlat();
				});
			} else {
				rebuildFlat();
			}
		}
	}

	## Replaces the root nodes and rebuilds the flattened visible list.
	Function is setRoots(Array of TreeNode is roots){
		local Int is prevHov: bodyNode:hoverIdx;
		local String is prevHovId: '';
		if { prevHov >= 0 && prevHov < bodyNode:flatNodes:length() } then {
			prevHovId: bodyNode:flatNodes:get(index: prevHov):id;
		}
		:roots: roots;
		bodyNode:animStartIdx: -1;
		bodyNode:animEndIdx: -1;
		bodyNode:animCollapsing: false;
		bodyNode:revealT:stop(snapVal: 1.0);
		rebuildFlat();
		local Int is nextHov: -1;
		if { prevHovId != '' } then {
			times bodyNode:flatNodes:length() { (Int is i)
				if { nextHov < 0 && bodyNode:flatNodes:get(index: i):id == prevHovId } then {
					nextHov: i;
				}
			}
		} else if { prevHov >= 0 && prevHov < bodyNode:flatNodes:length() } then {
			nextHov: prevHov;
		}
		bodyNode:hoverIdx: nextHov;
	}

	## Selects a node by [id].
	Function is selectById(String is id){
		selectedId: id;
		bodyNode:selectedId: id;
	}

	local Function is appendFlat(
		TreeNode is node,
		Int is depth,
		Boolean is isLast,
		Array of Boolean is ancestors,
		TreeSet of Int is visited,
		Array of TreeNode is outNodes,
		Array of Int is outDepths,
		Array of Boolean is outIsLast,
		Array of Array of Boolean is outAncs
	){
		local Int is nodeAddr: Mem:objToAddr(obj: node);
		if { !visited:add(item: nodeAddr) } then { return; }
		outNodes:add(item: node);
		outDepths:add(item: depth);
		outIsLast:add(item: isLast);
		local Array of Boolean is ancCopy: Array();
		local Int is ai: 0;
		while { ai < ancestors:length() } {
			ancCopy:add(item: ancestors:get(index: ai));
			ai: ai + 1;
		}
		outAncs:add(item: ancCopy);
		if { node:expandable && node:expanded } then {
			local Array of Boolean is nextAnc: Array();
			ai: 0;
			while { ai < ancCopy:length() } {
				nextAnc:add(item: ancCopy:get(index: ai));
				ai: ai + 1;
			}
			nextAnc:add(item: !isLast);
			local Int is chLen: node:children:length();
			local Int is i: 0;
			while { i < chLen } {
				appendFlat(
					node: node:children:get(index: i),
					depth: depth + 1,
					isLast: i == chLen - 1,
					ancestors: nextAnc,
					visited: visited,
					outNodes: outNodes,
					outDepths: outDepths,
					outIsLast: outIsLast,
					outAncs: outAncs
				);
				i: i + 1;
			}
		}
	}

	## Rebuilds the flattened visible node list from [roots].
	Function is rebuildFlat(){
		local Array of TreeNode is outNodes: Array();
		local Array of Int is outDepths: Array();
		local Array of Boolean is outIsLast: Array();
		local Array of Array of Boolean is outAncs: Array();
		local TreeSet of Int is visited: ();
		local Int is rLen: roots:length();
		local Int is i: 0;
		while { i < rLen } {
			appendFlat(
				node: roots:get(index: i),
				depth: 0,
				isLast: i == rLen - 1,
				ancestors: Array(),
				visited: visited,
				outNodes: outNodes,
				outDepths: outDepths,
				outIsLast: outIsLast,
				outAncs: outAncs
			);
			i: i + 1;
		}
		bodyNode:flatNodes: outNodes;
		bodyNode:flatDepths: outDepths;
		bodyNode:flatIsLast: outIsLast;
		bodyNode:flatAncestors: outAncs;
		bodyNode:selectedId: selectedId;
		bodyNode:layoutDirty: true;
		layoutDirty: true;
	}

	local Function of Int is insetPx(){
		return if({ showBorder }, { 1 }, { 0 });
	}

	local Function of Int is headerHeightPx(){
		if { columnHeaders:length() == 0 } then { return 0; }
		return bodyNode:rowHeightPx();
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Int is ins: insetPx();
		local Int is hdrH: headerHeightPx();
		local Size is bsz: bodyNode:measure(c: Constraints(minW: 0, maxW: Constraints:UNBOUNDED, minH: 0, maxH: Constraints:UNBOUNDED));
		local Int is minW: px(pt: minWidthPt * uiSf);
		local Int is prefW: if({ bsz:width + ins * 2 > minW }, { bsz:width + ins * 2 }, { minW });
		local Int is prefH: if({ heightPt > 0.0 }, { px(pt: heightPt * uiSf) }, { bsz:height + hdrH + ins * 2 });
		return Size(width: c:clampW(w: prefW), height: c:clampH(h: prefH));
	}

	## Arranges this node and its children inside [bounds].
	replace Function is onArrange(Rect is bounds){
		local Int is ins: insetPx();
		local Int is hdrH: headerHeightPx();
		local Int is innerW: bounds:width - ins * 2;
		local Int is innerH: bounds:height - hdrH - ins * 2;
		if { innerW < 0 } then { innerW: 0; }
		if { innerH < 0 } then { innerH: 0; }
		applyAutoFitFirstCol(innerW: innerW, innerH: innerH);
		bodyScroll:measure(c: Constraints(minW: innerW, maxW: innerW, minH: innerH, maxH: innerH));
		bodyScroll:arrange(bounds: Rect(x: bounds:x + ins, y: bounds:y + ins + hdrH, width: innerW, height: innerH));
	}

	local Function is applyAutoFitFirstCol(Int is innerW, Int is innerH){
		if { !autoFitOnResize || firstColWidthPt > 0.0 } then { return; }
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Float is effSc: activeScale:factor * uiSf;
		if { effSc <= 0.0 } then { effSc: 1.0; }
		local Int is fpx: px(pt: activeTheme:sizes:baseTextPt * uiSf);
		local Int is ind: bodyNode:indentPx();
		local Int is padX: px(pt: activeTheme:sizes:compactControlPaddingPt * uiSf);
		if { padX < 2 } then { padX: 2; }
		local Int is gapPx: bodyNode:colGapPx();
		local Array of Int is widths: bodyNode:computeColWidthsPx(fpx: fpx);
		local Int is trailW: bodyNode:totalTrailingColsWidthPx(widths: widths, gapPx: gapPx);
		if { trailW <= 0 } then {
			bodyNode:firstColWidthPt: 0.0;
			return;
		}
		local Int is totalH: bodyNode:flatNodes:length() * bodyNode:rowHeightPx();
		local Int is sbW: if({ totalH > innerH }, { bodyScroll:scrollbarSizePx() }, { 0 });
		local Int is availW: innerW - sbW;
		local Int is natFirstW: bodyNode:naturalFirstColWidthPx(fpx: fpx, ind: ind, padX: padX);
		local Int is overhead: gapPx + trailW + padX * 2;
		local Float is prevPt: bodyNode:firstColWidthPt;
		local Float is nextPt: 0.0;
		if { natFirstW + overhead > availW } then {
			local Int is fitW: availW - overhead;
			local Int is minFirstW: (natFirstW * 30) / 100;
			local Int is chosenW: if({ fitW < minFirstW }, { minFirstW }, { fitW });
			if { chosenW < 0 } then { chosenW: 0; }
			nextPt: (chosenW as Float) / effSc;
		}
		if { nextPt != prevPt } then {
			bodyNode:firstColWidthPt: nextPt;
			bodyNode:markLayoutDirty();
			bodyScroll:markLayoutDirty();
		}
	}

	local Function of Int is firstColDividerX(){
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Int is padX: px(pt: activeTheme:sizes:compactControlPaddingPt * uiSf);
		if { padX < 2 } then { padX: 2; }
		local Int is gapPx: px(pt: 12.0 * uiSf);
		if { gapPx < 8 } then { gapPx: 8; }
		local Array of Int is colWs: bodyNode:colWidthsPx;
		if { colWs:length() == 0 } then { return -1; }
		local Int is trailW: bodyNode:totalTrailingColsWidthPx(widths: colWs, gapPx: gapPx);
		return bodyNode:bounds:x + bodyNode:bounds:width - padX - trailW - gapPx / 2;
	}

	local Function of Boolean is nearFirstDivider(Int is x, Int is y){
		if { !resizableFirstCol || columnHeaders:length() <= 1 || bodyNode:colWidthsPx:length() == 0 } then { return false; }
		local Int is ins: insetPx();
		local Int is hdrH: headerHeightPx();
		if { y < bounds:y + ins || y > bounds:y + ins + hdrH } then { return false; }
		local Int is dx: firstColDividerX();
		if { dx < 0 } then { return false; }
		local Int is diff: x - dx;
		if { diff < 0 } then { diff: -diff; }
		return diff <= 5 && x >= bounds:x + ins && x <= bounds:x + bounds:width - ins;
	}

	## Returns the column-resize cursor when hovering or dragging the first-column divider.
	replace Function of Int is cursorAt(Int is x, Int is y){
		if { resizingFirstCol || nearFirstDivider(x: x, y: y) } then {
			return CursorKind:EW_RESIZE:value();
		}
		return bodyScroll:cursorAt(x: x, y: y);
	}

	## Paints this node onto [ctx].
	replace Function is onPaint(DrawContext is ctx){
		if { bounds:width <= 0 || bounds:height <= 0 } then { return; }
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Float is sf: activeScale:factor * uiSf;
		local Int is ins: insetPx();
		if { showBackground && showBorder } then {
			local EffectConfig is fx: if({ focused }, { activeTheme:effects:containerFocus }, { EffectConfig() });
			activeTheme:surface:render(ctx: ctx, x: bounds:x, y: bounds:y, w: bounds:width, h: bounds:height, scaleFactor: sf, effect: fx);
		} else if { showBorder } then {
			local Int is edgeCol: activeTheme:surface:resolvedEdge():color:toArgb();
			ctx:fillRect(x: bounds:x, y: bounds:y, w: bounds:width, h: 1, color: edgeCol);
			ctx:fillRect(x: bounds:x, y: bounds:y + bounds:height - 1, w: bounds:width, h: 1, color: edgeCol);
			ctx:fillRect(x: bounds:x, y: bounds:y, w: 1, h: bounds:height, color: edgeCol);
			ctx:fillRect(x: bounds:x + bounds:width - 1, y: bounds:y, w: 1, h: bounds:height, color: edgeCol);
		} else if { showBackground } then {
			local Int is bgCol: activeTheme:surface:background:fill:baseColorA():toArgb();
			ctx:fillRect(x: bounds:x, y: bounds:y, w: bounds:width, h: bounds:height, color: bgCol);
		}
		if { columnHeaders:length() > 0 } then {
			local Int is hdrH: headerHeightPx();
			local Int is fpx: px(pt: activeTheme:sizes:baseTextPt * uiSf);
			local Int is th: DrawContext:measureHeight(pixelHeight: fpx);
			local Int is padX: px(pt: activeTheme:sizes:compactControlPaddingPt * uiSf);
			if { padX < 2 } then { padX: 2; }
			local Int is fg: activeTheme:foreground:background:fill:baseColorA():toArgb();
			local Int is sepCol: activeTheme:foreground:edge:color:withAlphaByte(a: 90):toArgb();
			local Int is hdrW: bounds:width - ins * 2;
			activeTheme:panel:render(ctx: ctx, x: bounds:x + ins, y: bounds:y + ins, w: hdrW, h: hdrH, scaleFactor: sf);
			ctx:fillRect(x: bounds:x + ins, y: bounds:y + ins + hdrH - 1, w: hdrW, h: 1, color: sepCol);
			ctx:setClip(x: bounds:x + ins, y: bounds:y + ins, w: hdrW, h: hdrH);
			local Int is ty: bounds:y + ins + (hdrH - th) / 2;
			local Array of Int is colWs: if({ bodyNode:colWidthsPx:length() > 0 }, { bodyNode:colWidthsPx }, { bodyNode:computeColWidthsPx(fpx: fpx) });
			local Int is gapPx: px(pt: 12.0 * uiSf);
			if { gapPx < 8 } then { gapPx: 8; }
			local String is firstHdr: columnHeaders:get(index: 0, default: '');
			if { firstHdr != '' } then {
				local Int is firstX: bodyNode:bounds:x + padX;
				local Int is dxClip: firstColDividerX();
				if { colWs:length() > 0 && dxClip > firstX + 4 } then {
					ctx:setClip(x: firstX, y: bounds:y + ins, w: dxClip - firstX - 4, h: hdrH);
					ctx:drawText(x: firstX, y: ty, text: firstHdr, color: fg, pixelHeight: fpx, bold: true);
					ctx:clearClip();
				} else if { colWs:length() == 0 } then {
					ctx:drawText(x: firstX, y: ty, text: firstHdr, color: fg, pixelHeight: fpx, bold: true);
				}
			}
			local Int is cursorRight: bodyNode:bounds:x + bodyNode:bounds:width - padX;
			local Int is c: colWs:length() - 1;
			while { c >= 0 } {
				local Int is cw: colWs:get(index: c, default: 0);
				if { c + 1 < columnHeaders:length() } then {
					local String is hTxt: columnHeaders:get(index: c + 1, default: '');
					if { hTxt != '' } then {
						local Int is hw: DrawContext:measureWidth(text: hTxt, pixelHeight: fpx, bold: true);
						ctx:drawText(x: cursorRight - hw, y: ty, text: hTxt, color: fg, pixelHeight: fpx, bold: true);
					}
				}
				cursorRight: cursorRight - cw - gapPx;
				c: c - 1;
			}
			if { resizableFirstCol && colWs:length() > 0 } then {
				local Int is dx: firstColDividerX();
				if { dx >= bounds:x + ins && dx < bounds:x + bounds:width - ins } then {
					local Int is divCol: if({ hoverFirstDivider || resizingFirstCol }, { fg }, { sepCol });
					ctx:fillRect(x: dx, y: bounds:y + ins + 2, w: 1, h: hdrH - 4, color: divCol);
				}
			}
			ctx:clearClip();
		}
	}

	local Function of Int is selectedFlatIndex(){
		local Int is i: 0;
		while { i < bodyNode:flatNodes:length() } {
			if { bodyNode:flatNodes:get(index: i):id == selectedId } then { return i; }
			i: i + 1;
		}
		return -1;
	}

	local Function is applyFirstColResizeDrag(Int is pointerX){
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Float is effSc: activeScale:factor * uiSf;
		if { effSc <= 0.0 } then { effSc: 1.0; }
		local Float is deltaPt: ((pointerX - resizeStartX) as Float) / effSc;
		local Float is nextPt: resizeStartWPt + deltaPt;
		if { nextPt < 80.0 } then { nextPt: 80.0; }
		firstColWidthPt: nextPt;
		bodyNode:firstColWidthPt: nextPt;
		bodyNode:markLayoutDirty();
		markLayoutDirty();
		invalidate();
	}

	## Intercepts active first-column divider drags before dispatching events to [bodyScroll].
	replace Function of Boolean is onEvent(InputEvent is ev){
		if { resizingFirstCol } then {
			local ParsedEvent is pe: ParsedEvent:from(ev: ev);
			if { pe:kind == 1 } then {
				applyFirstColResizeDrag(pointerX: pe:x);
				return true;
			}
			if { pe:kind == 2 && pe:isLeftButton() && !pe:pressed } then {
				resizingFirstCol: false;
				invalidate();
				return true;
			}
		}
		return onEventChildren(ev: ev);
	}

	local Function of Boolean is onEventChildren(InputEvent is ev){
		if { !visible || !enabled } then { return false; }
		local Int is ci: children:length() - 1;
		while { ci >= 0 } {
			if { children:get(index: ci):onEvent(ev: ev) } then {
				if { hoverFirstDivider } then {
					hoverFirstDivider: false;
					invalidate();
				}
				return true;
			}
			ci: ci - 1;
		}
		return onHandleEvent(ev: ev);
	}

	## Handles the handle event callback with [ev].
	replace Function of Boolean is onHandleEvent(InputEvent is ev){
		local ParsedEvent is pe: ParsedEvent:from(ev: ev);
		if { pe:kind == 1 } then {
			if { resizingFirstCol } then {
				applyFirstColResizeDrag(pointerX: pe:x);
				return true;
			}
			local Boolean is nextHov: nearFirstDivider(x: pe:x, y: pe:y);
			if { nextHov != hoverFirstDivider } then {
				hoverFirstDivider: nextHov;
				invalidate();
			}
		}
		if { pe:kind == 2 && pe:isLeftButton() } then {
			if { pe:pressed && nearFirstDivider(x: pe:x, y: pe:y) } then {
				local Float is uiSf: activeTheme:sizes:uiScaleFactor;
				local Float is effSc: activeScale:factor * uiSf;
				if { effSc <= 0.0 } then { effSc: 1.0; }
				local Int is padX: px(pt: activeTheme:sizes:compactControlPaddingPt * uiSf);
				if { padX < 2 } then { padX: 2; }
				local Int is gapPx: px(pt: 12.0 * uiSf);
				if { gapPx < 8 } then { gapPx: 8; }
				local Int is curFirstPx: if({ firstColWidthPt > 0.0 }, {
					px(pt: firstColWidthPt * uiSf)
				}, {
					firstColDividerX() - bodyNode:bounds:x - padX - gapPx / 2
				});
				local Float is startPt: (curFirstPx as Float) / effSc;
				if { startPt < 80.0 } then { startPt: 80.0; }
				resizingFirstCol: true;
				resizeStartX: pe:x;
				resizeStartWPt: startPt;
				return true;
			}
			if { !pe:pressed && resizingFirstCol } then {
				resizingFirstCol: false;
				invalidate();
				return true;
			}
		}
		if { pe:kind == 4 && pe:pressed && focused && bodyNode:flatNodes:length() > 0 } then {
			local Int is nLen: bodyNode:flatNodes:length();
			local Int is cur: selectedFlatIndex();
			if { pe:key == KeyCode:UP } then {
				local Int is next: if({ cur <= 0 }, { 0 }, { cur - 1 });
				local TreeNode is node: bodyNode:flatNodes:get(index: next);
				selectById(id: node:id);
				local Function is cb: onSelect;
				cb(node);
				return true;
			}
			if { pe:key == KeyCode:DOWN } then {
				local Int is next: if({ cur < 0 }, { 0 }, { if({ cur >= nLen - 1 }, { nLen - 1 }, { cur + 1 }) });
				local TreeNode is node: bodyNode:flatNodes:get(index: next);
				selectById(id: node:id);
				local Function is cb: onSelect;
				cb(node);
				return true;
			}
			if { pe:key == KeyCode:RIGHT && cur >= 0 } then {
				local TreeNode is node: bodyNode:flatNodes:get(index: cur);
				if { node:expandable && !node:expanded } then {
					handleToggleNode(node: node, idx: cur);
					return true;
				}
			}
			if { pe:key == KeyCode:LEFT && cur >= 0 } then {
				local TreeNode is node: bodyNode:flatNodes:get(index: cur);
				if { node:expandable && node:expanded } then {
					handleToggleNode(node: node, idx: cur);
					return true;
				}
			}
			if { KeyCode:isEnter(key: pe:key) && cur >= 0 } then {
				local TreeNode is node: bodyNode:flatNodes:get(index: cur);
				local Function is acb: onActivate;
				acb(node);
				return true;
			}
		}
		return consumePointerOrGesture(ev: ev, includeAxis: true);
	}
}
