#! Package base:scrap
#! Tab container attaching a [TabBar] to any [TabEdge] (`TOP`, `BOTTOM`, `LEFT`, `RIGHT`)
#! of a `theme:surface` content area with seamless active-tab blending.

Class of Node is TabContainer{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'fabric', [DrawContext, StrokeStyle]],
		['base', 'suit', [AccessibleRole, Material, MaterialEdge]],
		['base', 'suit', 'layout', [Node, Size, Rect, Constraints, Axis]],
		['base', 'scrap', [TabEdge, TabBar]]
	];

	TabEdge is edge: TabEdge:TOP;

	## Returns the semantic accessibility role (`CONTAINER`).
	replace Function of AccessibleRole is accessibleRole(){ return AccessibleRole:CONTAINER; }
	TabBar is tabBar: ();
	Array of Node is pages: Array();
	Int is selectedIndex: 0;
	Boolean is draggable: false;
	Boolean is closable: false;
	Boolean is useBackgroundSurface: false;
	Float is contentPaddingPt: -1.0;
	Function is onTabChange: local Function(Int is idx){};
	Function is onTabLifecycle: local Function(Int is _idx, Boolean is _active){};
	Function is onReorder: local Function(Int is fromIdx, Int is toIdx){};
	Function is onCloseTab: local Function(Int is idx){};
	Function is onRightClickTab: local Function(Int is idx, Int is x, Int is y){};

	local Rect is contentBounds: ();

	## Initializes a new [TabContainer] instance with [titles].
	replace Function is init(
		Array of String is titles: Array(),
		Array of Node is pages: Array(),
		TabEdge is edge: TabEdge:TOP,
		Int is selectedIndex: 0,
		Boolean is draggable: false,
		Boolean is closable: false,
		Boolean is useBackgroundSurface: false,
		Float is contentPaddingPt: -1.0,
		Function is onTabChange: local Function(Int is idx){},
		Function is onTabLifecycle: local Function(Int is _idx, Boolean is _active){},
		Function is onReorder: local Function(Int is fromIdx, Int is toIdx){},
		Function is onCloseTab: local Function(Int is idx){},
		Function is onRightClickTab: local Function(Int is idx, Int is x, Int is y){}
	){
		:edge: edge;
		:pages: pages;
		:selectedIndex: selectedIndex;
		:draggable: draggable;
		:closable: closable;
		:useBackgroundSurface: useBackgroundSurface;
		:contentPaddingPt: contentPaddingPt;
		:onTabChange: onTabChange;
		:onTabLifecycle: onTabLifecycle;
		:onReorder: onReorder;
		:onCloseTab: onCloseTab;
		:onRightClickTab: onRightClickTab;
		local Axis is barAxis: if({ edge == TabEdge:LEFT || edge == TabEdge:RIGHT }, { Axis:VERTICAL }, { Axis:HORIZONTAL });
		tabBar: TabBar(
			tabs: titles,
			selectedIndex: selectedIndex,
			axis: barAxis,
			draggable: draggable,
			closable: closable,
			useBackgroundSurface: useBackgroundSurface,
			onSelect: local Function(Int is idx){
				selectTab(idx: idx);
			},
			onReorder: local Function(Int is fromIdx, Int is toIdx){
				reorderPages(fromIdx: fromIdx, toIdx: toIdx);
				:onReorder(fromIdx, toIdx);
			},
			onCloseTab: onCloseTab,
			onRightClickTab: onRightClickTab
		);
		syncBarEdge();
		addChild(child: tabBar);
		local Int is i: 0;
		while { i < :pages:length() } {
			local Node is p: :pages:get(index: i);
			p:visible: i == :selectedIndex;
			addChild(child: p);
			i: i + 1;
		}
	}

	local Function is syncBarEdge(){
		tabBar:attachedToSurface: true;
		tabBar:useBackgroundSurface: useBackgroundSurface;
		tabBar:attachedEdge: edge;
		tabBar:axis: if({ edge == TabEdge:LEFT || edge == TabEdge:RIGHT }, { Axis:VERTICAL }, { Axis:HORIZONTAL });
	}

	local Function is reorderPages(Int is fromIdx, Int is toIdx){
		if { pages:length() == 1 } then {
			selectedIndex: tabBar:selectedIndex;
			pages:get(index: 0):visible: true;
			return;
		}
		if { fromIdx < 0 || fromIdx >= pages:length() || toIdx < 0 || toIdx >= pages:length() || fromIdx == toIdx } then { return; }
		local Node is mvPage: pages:get(index: fromIdx);
		if { fromIdx < toIdx } then {
			local Int is k: fromIdx;
			while { k < toIdx } {
				pages:set(index: k, item: pages:get(index: k + 1));
				k: k + 1;
			}
		} else {
			local Int is k: fromIdx;
			while { k > toIdx } {
				pages:set(index: k, item: pages:get(index: k - 1));
				k: k - 1;
			}
		}
		pages:set(index: toIdx, item: mvPage);
		selectedIndex: tabBar:selectedIndex;
		local Int is pi: 0;
		while { pi < pages:length() } {
			pages:get(index: pi):visible: pi == selectedIndex;
			pi: pi + 1;
		}
	}

	## Sets edge using [edge].
	Function is setEdge(TabEdge is edge){
		:edge: edge;
		syncBarEdge();
		markLayoutDirty();
	}

	## Returns `true` when is tab enabled ([idx]).
	Function of Boolean is isTabEnabled(Int is idx){
		return tabBar:isTabEnabled(idx: idx);
	}

	## Sets an optional status dot ARGB color for tab [idx] (`0` clears the dot).
	Function is setTabDot(Int is idx, Int is argbColor){
		tabBar:setTabDot(idx: idx, argbColor: argbColor);
	}

	## Sets tab enabled using [idx], [enabled].
	Function is setTabEnabled(Int is idx, Boolean is enabled){
		tabBar:setTabEnabled(idx: idx, enabled: enabled);
		if { !enabled && selectedIndex == idx } then {
			local Int is i: 0;
			while { i < pages:length() } {
				if { tabBar:isTabEnabled(idx: i) } then {
					selectTab(idx: i);
					return;
				}
				i: i + 1;
			}
		}
	}

	## Sets tabs using [titles], [selectedIndex].
	Function is setTabs(Array of String is titles, Int is selectedIndex: -1){
		tabBar:tabs: titles;
		if { selectedIndex >= 0 && selectedIndex < titles:length() } then {
			:selectedIndex: selectedIndex;
			tabBar:setSelectedIndex(idx: selectedIndex);
		}
		if { pages:length() == 1 } then {
			pages:get(index: 0):visible: true;
		}
		tabBar:markLayoutDirty();
		markLayoutDirty();
	}

	## Replaces all tab titles and page nodes, updating visibility for [selectedIndex].
	Function is setPages(Array of String is titles, Array of Node is pages, Int is selectedIndex: -1){
		children:clear();
		addChild(child: tabBar);
		:pages: Array();
		local Int is sel: selectedIndex;
		if { sel >= pages:length() } then { sel: pages:length() - 1; }
		if { sel < 0 && pages:length() > 0 } then { sel: 0; }
		local Int is i: 0;
		while { i < pages:length() } {
			local Node is p: pages:get(index: i);
			p:visible: i == sel;
			:pages:add(item: p);
			addChild(child: p);
			i: i + 1;
		}
		setTabs(titles: titles, selectedIndex: sel);
	}

	## Programmatically updates the selected tab index without firing [onTabChange].
	Function is setSelectedIndex(Int is idx){
		local Int is maxCount: if({ pages:length() == 1 }, { tabBar:tabs:length() }, { pages:length() });
		if { idx < 0 || idx >= maxCount || !tabBar:isTabEnabled(idx: idx) } then { return; }
		local Int is prevIdx: selectedIndex;
		selectedIndex: idx;
		tabBar:setSelectedIndex(idx: idx);
		if { pages:length() == 1 } then {
			pages:get(index: 0):visible: true;
		} else {
			local Int is i: 0;
			while { i < pages:length() } {
				pages:get(index: i):visible: i == idx;
				i: i + 1;
			}
		}
		if { prevIdx != idx } then {
			onTabLifecycle(prevIdx, false);
			onTabLifecycle(idx, true);
		}
		markLayoutDirty();
	}

	## Executes select tab with [idx].
	Function is selectTab(Int is idx){
		local Int is maxCount: if({ pages:length() == 1 }, { tabBar:tabs:length() }, { pages:length() });
		if { idx < 0 || idx >= maxCount || !tabBar:isTabEnabled(idx: idx) } then { return; }
		setSelectedIndex(idx: idx);
		onTabChange(idx);
	}

	local Function of Int is contentPadPx(){
		local Float is pt: if({ contentPaddingPt >= 0.0 }, { contentPaddingPt }, { activeTheme:sizes:containerPaddingPt });
		return px(pt: pt * activeTheme:sizes:uiScaleFactor);
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		syncBarEdge();
		local Size is bsz: tabBar:measure(c: Constraints(minW: 0, maxW: c:maxW, minH: 0, maxH: c:maxH));
		local Int is pad: contentPadPx();
		local Boolean is horizBar: edge == TabEdge:TOP || edge == TabEdge:BOTTOM;
		local Int is remW: if({ c:isBoundedW() }, {
			if({ horizBar }, { c:maxW }, { c:maxW - bsz:width })
		}, { c:maxW });
		local Int is remH: if({ c:isBoundedH() }, {
			if({ horizBar }, { c:maxH - bsz:height }, { c:maxH })
		}, { c:maxH });
		if { remW < 0 } then { remW: 0; }
		if { remH < 0 } then { remH: 0; }

		local Size is psz: ();
		if { pages:length() == 1 } then {
			local Constraints is pageC1: Constraints(minW: 0, maxW: remW, minH: 0, maxH: remH):deflate(dw: pad * 2, dh: pad * 2);
			psz: pages:get(index: 0):measure(c: pageC1);
		} else {
			if { selectedIndex >= 0 && selectedIndex < pages:length() } then {
				local Constraints is pageC: Constraints(minW: 0, maxW: remW, minH: 0, maxH: remH):deflate(dw: pad * 2, dh: pad * 2);
				psz: pages:get(index: selectedIndex):measure(c: pageC);
			}
		}
		local Int is totalW: if({ horizBar }, {
			if({ bsz:width > psz:width + pad * 2 }, { bsz:width }, { psz:width + pad * 2 })
		}, { bsz:width + psz:width + pad * 2 });
		local Int is totalH: if({ horizBar }, {
			bsz:height + psz:height + pad * 2
		}, {
			if({ bsz:height > psz:height + pad * 2 }, { bsz:height }, { psz:height + pad * 2 })
		});
		return Size(width: c:clampW(w: totalW), height: c:clampH(h: totalH));
	}

	## Arranges this node and its children inside [bounds].
	replace Function is onArrange(Rect is bounds){
		syncBarEdge();
		local Size is bsz: tabBar:measure(c: Constraints(minW: 0, maxW: bounds:width, minH: 0, maxH: bounds:height));
		local Rect is barR: ();
		local Rect is contR: ();
		if { edge == TabEdge:TOP } then {
			barR: Rect(x: bounds:x, y: bounds:y, width: bounds:width, height: bsz:height);
			contR: Rect(x: bounds:x, y: bounds:y + bsz:height, width: bounds:width, height: bounds:height - bsz:height);
		} else {
			if { edge == TabEdge:BOTTOM } then {
				barR: Rect(x: bounds:x, y: bounds:y + bounds:height - bsz:height, width: bounds:width, height: bsz:height);
				contR: Rect(x: bounds:x, y: bounds:y, width: bounds:width, height: bounds:height - bsz:height);
			} else {
				if { edge == TabEdge:LEFT } then {
					barR: Rect(x: bounds:x, y: bounds:y, width: bsz:width, height: bounds:height);
					contR: Rect(x: bounds:x + bsz:width, y: bounds:y, width: bounds:width - bsz:width, height: bounds:height);
				} else {
					barR: Rect(x: bounds:x + bounds:width - bsz:width, y: bounds:y, width: bsz:width, height: bounds:height);
					contR: Rect(x: bounds:x, y: bounds:y, width: bounds:width - bsz:width, height: bounds:height);
				}
			}
		}
		if { contR:width < 0 } then { contR:width: 0; }
		if { contR:height < 0 } then { contR:height: 0; }
		contentBounds: contR;
		tabBar:arrange(bounds: barR);

		local Int is pad: contentPadPx();
		local Int is pageIdx: if({ pages:length() == 1 }, { 0 }, { selectedIndex });
		if { pageIdx >= 0 && pageIdx < pages:length() } then {
			local Node is page: pages:get(index: pageIdx);
			local Int is pw: contR:width - (pad * 2);
			local Int is ph: contR:height - (pad * 2);
			if { pw < 0 } then { pw: 0; }
			if { ph < 0 } then { ph: 0; }
			page:measure(c: Constraints(minW: pw, maxW: pw, minH: 0, maxH: ph));
			page:arrange(bounds: Rect(x: contR:x + pad, y: contR:y + pad, width: pw, height: ph));
		}
	}

	## Paints this node onto [ctx].
	replace Function is onPaint(DrawContext is ctx){
		local Float is sf: activeScale:factor * activeTheme:sizes:uiScaleFactor;
		local Material is surf: if({ useBackgroundSurface }, { activeTheme:background }, { activeTheme:surface });
		local MaterialEdge is ed: activeTheme:surface:resolvedEdge();

		# Render surface fill/shadow without its edge, then draw edges omitting the inner seam under the active tab
		local Material is fillOnly: (
			name: 'surfaceFillOnly',
			background: surf:resolvedBackground(),
			edge: MaterialEdge(style: StrokeStyle:NONE, thicknessPt: 0.0, cornerRadiusPt: 0.0),
			layer: surf:resolvedLayer()
		);
		if { surf:hasAnchor() } then { fillOnly:setAnchor(anchor: surf:anchorMaterial()); }
		fillOnly:render(
			ctx: ctx,
			x: contentBounds:x,
			y: contentBounds:y,
			w: contentBounds:width,
			h: contentBounds:height,
			scaleFactor: sf,
			useCache: false
		);

		if { ed:style != StrokeStyle:NONE && ed:thicknessPt > 0.0 } then {
			local Int is thPx: px(pt: ed:thicknessPt * activeTheme:sizes:uiScaleFactor);
			if { thPx < 1 } then { thPx: 1; }
			local Int is ec: ed:color:toArgb();
			local Int is cx: contentBounds:x;
			local Int is cy: contentBounds:y;
			local Int is cw: contentBounds:width;
			local Int is ch: contentBounds:height;
			local Rect is selR: tabBar:selectedTabRect();

			# Top edge
			if { edge == TabEdge:TOP && selR:width > 0 } then {
				if { selR:x > cx } then { ctx:fillRect(x: cx, y: cy, w: selR:x - cx, h: thPx, color: ec); }
				local Int is rightStart: selR:x + selR:width;
				if { rightStart < cx + cw } then { ctx:fillRect(x: rightStart, y: cy, w: (cx + cw) - rightStart, h: thPx, color: ec); }
			} else {
				ctx:fillRect(x: cx, y: cy, w: cw, h: thPx, color: ec);
			}

			# Bottom edge
			if { edge == TabEdge:BOTTOM && selR:width > 0 } then {
				if { selR:x > cx } then { ctx:fillRect(x: cx, y: cy + ch - thPx, w: selR:x - cx, h: thPx, color: ec); }
				local Int is rightStart: selR:x + selR:width;
				if { rightStart < cx + cw } then { ctx:fillRect(x: rightStart, y: cy + ch - thPx, w: (cx + cw) - rightStart, h: thPx, color: ec); }
			} else {
				ctx:fillRect(x: cx, y: cy + ch - thPx, w: cw, h: thPx, color: ec);
			}

			# Left edge
			if { edge == TabEdge:LEFT && selR:height > 0 } then {
				if { selR:y > cy } then { ctx:fillRect(x: cx, y: cy, w: thPx, h: selR:y - cy, color: ec); }
				local Int is botStart: selR:y + selR:height;
				if { botStart < cy + ch } then { ctx:fillRect(x: cx, y: botStart, w: thPx, h: (cy + ch) - botStart, color: ec); }
			} else {
				ctx:fillRect(x: cx, y: cy, w: thPx, h: ch, color: ec);
			}

			# Right edge
			if { edge == TabEdge:RIGHT && selR:height > 0 } then {
				if { selR:y > cy } then { ctx:fillRect(x: cx + cw - thPx, y: cy, w: thPx, h: selR:y - cy, color: ec); }
				local Int is botStart: selR:y + selR:height;
				if { botStart < cy + ch } then { ctx:fillRect(x: cx + cw - thPx, y: botStart, w: thPx, h: (cy + ch) - botStart, color: ec); }
			} else {
				ctx:fillRect(x: cx + cw - thPx, y: cy, w: thPx, h: ch, color: ec);
			}
		}
	}
}
