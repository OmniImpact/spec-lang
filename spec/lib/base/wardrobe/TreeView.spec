#! Package base:wardrobe
#! Generic scrollable tree widget supporting expandable/collapsible nodes,
#! lazy loading, keyboard navigation, reveal animations, and compact [ScrollView] scrollbars.

Class of Node is TreeView{
	replace [String] is namespace: ['base', 'wardrobe'];

	merge [[String]] is using: [
		['base', 'sys', as Mem()],
		['base', 'struct', [Array, TreeSet]],
		['base', 'suit', [InputEvent, KeyCode]],
		['base', 'fabric', DrawContext],
		['base', 'suit', [Theme, EffectConfig]],
		['base', 'suit', 'layout', [Node, Size, Rect, Constraints]],
		['base', 'scrap', [ScrollView, ParsedEvent]],
		['base', 'wardrobe', [TreeNode, TreeBody]]
	];

	Array of TreeNode is roots: Array();
	String is selectedId: '';
	String is plusIconSvg: '';
	String is minusIconSvg: '';
	Float is minWidthPt: 180.0;
	Float is heightPt: 220.0;
	Boolean is showBorder: true;
	Boolean is showBackground: true;
	Function is onSelect: local Function(TreeNode is _node){};
	Function is onActivate: local Function(TreeNode is _node){};
	Function is onToggle: local Function(TreeNode is _node){};

	TreeBody is bodyNode: TreeBody();
	ScrollView is bodyScroll: ScrollView();
	local Boolean is focused: false;

	## Initializes a new [TreeView] instance with [roots].
	replace Function is init(
		Array of TreeNode is roots: Array(),
		String is plusIconSvg: '',
		String is minusIconSvg: '',
		Float is minWidthPt: 180.0,
		Float is heightPt: 220.0,
		Boolean is showBorder: true,
		Boolean is showBackground: true,
		Function is onSelect: local Function(TreeNode is _node){},
		Function is onActivate: local Function(TreeNode is _node){},
		Function is onToggle: local Function(TreeNode is _node){},
		String is tooltip: ''
	){
		:roots: roots;
		:plusIconSvg: plusIconSvg;
		:minusIconSvg: minusIconSvg;
		:minWidthPt: minWidthPt;
		:heightPt: heightPt;
		:showBorder: showBorder;
		:showBackground: showBackground;
		:onSelect: onSelect;
		:onActivate: onActivate;
		:onToggle: onToggle;
		:tooltip: tooltip;

		:bodyNode: TreeBody(
			onNodeSelect: local Function(TreeNode is n){
				:selectedId: n:id;
				local Function is cb: :onSelect;
				cb(n);
			},
			onNodeActivate: local Function(TreeNode is n){
				local Function is acb: :onActivate;
				acb(n);
			},
			onNodeToggle: local Function(TreeNode is n, Int is rowIdx){
				:handleToggleNode(node: n, idx: rowIdx);
			}
		);
		:bodyNode:plusIconSvg: plusIconSvg;
		:bodyNode:minusIconSvg: minusIconSvg;
		:bodyScroll: ScrollView(child: :bodyNode, horizontal: true, compact: true, showEndCaps: true, showJumpButtons: true);
		:addChild(child: :bodyScroll);
		:rebuildFlat();
	}

	## Returns `true` if this node can accept keyboard focus.
	replace Function of Boolean is canFocus(){ return :visible; }
	## Returns `true` if this node currently holds keyboard focus.
	replace Function of Boolean is isFocused(){ return :focused; }
	## Updates keyboard focus state to [next].
	replace Function is setFocused(Boolean is next){ :focused: next; }

	local Function of Int is subtreeEndIndex(Int is parentIdx){
		if({ parentIdx < 0 || parentIdx >= :bodyNode:flatDepths:length() }, { return parentIdx + 1; });
		local Int is pDepth: :bodyNode:flatDepths:get(index: parentIdx);
		local Int is j: parentIdx + 1;
		while({ j < :bodyNode:flatDepths:length() && :bodyNode:flatDepths:get(index: j) > pDepth }, {
			j: j + 1;
		});
		return j;
	}

	local Function is handleToggleNode(TreeNode is node, Int is idx){
		if({ :bodyNode:animCollapsing }, {
			:bodyNode:animStartIdx: -1;
			:bodyNode:animEndIdx: -1;
			:bodyNode:animCollapsing: false;
			:bodyNode:revealT:stop(snapVal: 1.0);
			:rebuildFlat();
		});
		if({ !node:expanded }, {
			node:expanded: true;
			local Function is togCb: :onToggle;
			togCb(node);
			:rebuildFlat();
			local Int is endIdx: :subtreeEndIndex(parentIdx: idx);
			if({ endIdx > idx + 1 }, {
				:bodyNode:animStartIdx: idx + 1;
				:bodyNode:animEndIdx: endIdx;
				:bodyNode:animCollapsing: false;
				:bodyNode:revealT:animate(startVal: 0.0, endVal: 1.0, durationMs: 140, onComplete: Function(){
					:bodyNode:animStartIdx: -1;
					:bodyNode:animEndIdx: -1;
					:bodyNode:animCollapsing: false;
				});
			}, {
				:bodyNode:animStartIdx: -1;
				:bodyNode:animEndIdx: -1;
			});
		}, {
			local Int is endIdx: :subtreeEndIndex(parentIdx: idx);
			node:expanded: false;
			local Function is togCb: :onToggle;
			togCb(node);
			if({ endIdx > idx + 1 }, {
				:bodyNode:animStartIdx: idx + 1;
				:bodyNode:animEndIdx: endIdx;
				:bodyNode:animCollapsing: true;
				:bodyNode:revealT:animate(startVal: 1.0, endVal: 0.0, durationMs: 120, onComplete: Function(){
					:bodyNode:animStartIdx: -1;
					:bodyNode:animEndIdx: -1;
					:bodyNode:animCollapsing: false;
					:rebuildFlat();
				});
			}, {
				:rebuildFlat();
			});
		});
	}

	## Replaces the root nodes and rebuilds the flattened visible list.
	Function is setRoots(Array of TreeNode is roots){
		:roots: roots;
		:bodyNode:hoverIdx: -1;
		:bodyNode:animStartIdx: -1;
		:bodyNode:animEndIdx: -1;
		:bodyNode:animCollapsing: false;
		:bodyNode:revealT:stop(snapVal: 1.0);
		:rebuildFlat();
	}

	## Selects a node by [id].
	Function is selectById(String is id){
		:selectedId: id;
		:bodyNode:selectedId: id;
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
		if({ !visited:add(item: nodeAddr) }, { return; });
		outNodes:add(item: node);
		outDepths:add(item: depth);
		outIsLast:add(item: isLast);
		local Array of Boolean is ancCopy: Array();
		local Int is ai: 0;
		while({ ai < ancestors:length() }, {
			ancCopy:add(item: ancestors:get(index: ai));
			ai: ai + 1;
		});
		outAncs:add(item: ancCopy);
		if({ node:expandable && node:expanded }, {
			local Array of Boolean is nextAnc: Array();
			ai: 0;
			while({ ai < ancCopy:length() }, {
				nextAnc:add(item: ancCopy:get(index: ai));
				ai: ai + 1;
			});
			nextAnc:add(item: !isLast);
			local Int is chLen: node:children:length();
			local Int is i: 0;
			while({ i < chLen }, {
				:appendFlat(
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
			});
		});
	}

	## Rebuilds the flattened visible node list from [roots].
	Function is rebuildFlat(){
		local Array of TreeNode is outNodes: Array();
		local Array of Int is outDepths: Array();
		local Array of Boolean is outIsLast: Array();
		local Array of Array of Boolean is outAncs: Array();
		local TreeSet of Int is visited: TreeSet();
		local Int is rLen: :roots:length();
		local Int is i: 0;
		while({ i < rLen }, {
			:appendFlat(
				node: :roots:get(index: i),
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
		});
		:bodyNode:flatNodes: outNodes;
		:bodyNode:flatDepths: outDepths;
		:bodyNode:flatIsLast: outIsLast;
		:bodyNode:flatAncestors: outAncs;
		:bodyNode:selectedId: :selectedId;
		:bodyNode:layoutDirty: true;
		:layoutDirty: true;
	}

	local Function of Int is insetPx(){
		return if({ :showBorder }, { 1 }, { 0 });
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		local Float is uiSf: :activeTheme:sizes:uiScaleFactor;
		local Int is ins: :insetPx();
		local Size is bsz: :bodyNode:measure(c: Constraints(minW: 0, maxW: Constraints:UNBOUNDED, minH: 0, maxH: Constraints:UNBOUNDED));
		local Int is minW: :px(pt: :minWidthPt * uiSf);
		local Int is prefW: if({ bsz:width + ins * 2 > minW }, { bsz:width + ins * 2 }, { minW });
		local Int is prefH: if({ :heightPt > 0.0 }, { :px(pt: :heightPt * uiSf) }, { bsz:height + ins * 2 });
		return Size(width: c:clampW(w: prefW), height: c:clampH(h: prefH));
	}

	## Arranges this node and its children inside [bounds].
	replace Function is onArrange(Rect is bounds){
		local Int is ins: :insetPx();
		local Int is innerW: bounds:width - ins * 2;
		local Int is innerH: bounds:height - ins * 2;
		if({ innerW < 0 }, { innerW: 0; });
		if({ innerH < 0 }, { innerH: 0; });
		:bodyScroll:measure(c: Constraints(minW: innerW, maxW: innerW, minH: innerH, maxH: innerH));
		:bodyScroll:arrange(bounds: Rect(x: bounds:x + ins, y: bounds:y + ins, width: innerW, height: innerH));
	}

	## Paints this node onto [ctx].
	replace Function is onPaint(DrawContext is ctx){
		if({ :bounds:width <= 0 || :bounds:height <= 0 }, { return; });
		if({ :showBackground && :showBorder }, {
			local Float is sf: :activeScale:factor * :activeTheme:sizes:uiScaleFactor;
			local EffectConfig is fx: if({ :focused }, { :activeTheme:effects:focus }, { EffectConfig() });
			:activeTheme:surface:render(ctx: ctx, x: :bounds:x, y: :bounds:y, w: :bounds:width, h: :bounds:height, scaleFactor: sf, effect: fx);
		});
	}

	local Function of Int is selectedFlatIndex(){
		local Int is i: 0;
		while({ i < :bodyNode:flatNodes:length() }, {
			if({ :bodyNode:flatNodes:get(index: i):id == :selectedId }, { return i; });
			i: i + 1;
		});
		return -1;
	}

	## Handles the handle event callback with [ev].
	replace Function of Boolean is onHandleEvent(InputEvent is ev){
		local ParsedEvent is pe: ParsedEvent:from(ev: ev);
		if({ pe:kind == 4 && pe:pressed && :focused && :bodyNode:flatNodes:length() > 0 }, {
			local Int is nLen: :bodyNode:flatNodes:length();
			local Int is cur: :selectedFlatIndex();
			if({ pe:key == KeyCode:UP }, {
				local Int is next: if({ cur <= 0 }, { 0 }, { cur - 1 });
				local TreeNode is node: :bodyNode:flatNodes:get(index: next);
				:selectById(id: node:id);
				local Function is cb: :onSelect;
				cb(node);
				return true;
			});
			if({ pe:key == KeyCode:DOWN }, {
				local Int is next: if({ cur < 0 }, { 0 }, { if({ cur >= nLen - 1 }, { nLen - 1 }, { cur + 1 }) });
				local TreeNode is node: :bodyNode:flatNodes:get(index: next);
				:selectById(id: node:id);
				local Function is cb: :onSelect;
				cb(node);
				return true;
			});
			if({ pe:key == KeyCode:RIGHT && cur >= 0 }, {
				local TreeNode is node: :bodyNode:flatNodes:get(index: cur);
				if({ node:expandable && !node:expanded }, {
					:handleToggleNode(node: node, idx: cur);
					return true;
				});
			});
			if({ pe:key == KeyCode:LEFT && cur >= 0 }, {
				local TreeNode is node: :bodyNode:flatNodes:get(index: cur);
				if({ node:expandable && node:expanded }, {
					:handleToggleNode(node: node, idx: cur);
					return true;
				});
			});
			if({ KeyCode:isEnter(key: pe:key) && cur >= 0 }, {
				local TreeNode is node: :bodyNode:flatNodes:get(index: cur);
				local Function is acb: :onActivate;
				acb(node);
				return true;
			});
		});
		return false;
	}
}
