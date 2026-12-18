#! Package base:scrap
#! Dockable compact [TabContainer]-like host for [TabToolbar] panels.
#! Supports cross-container drag-and-drop via [DragDropState] and [TabToolbarGroup],
#! collapsing when empty and expanding a drop zone while a toolbar is being dragged.

Class of Node is TabToolbarContainer{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', BoolEmitter],
		['base', 'fabric', [DrawContext, StrokeStyle]],
		['base', 'suit', [AccessibleRole, InputEvent, Material, MaterialEdge]],
		['base', 'suit', 'layout', [Node, Size, Rect, Constraints, Axis]],
		['base', 'scrap', [DragDropState, ParsedEvent, TabBar, TabEdge, TabToolbar, TabToolbarGroup]]
	];

	String is containerId: '';
	TabEdge is edge: TabEdge:TOP;
	Boolean is useBackgroundSurface: false;
	Float is contentPaddingPt: 0.0;
	Boolean is hasGroup: false;
	TabToolbarGroup is group: ();
	TabBar is tabBar: ();
	Array of TabToolbar is toolbars: Array();
	Int is selectedIndex: 0;
	BoolEmitter is visibleSignal: (initial: false);
	BoolEmitter is emptyDragSlotSignal: (initial: false);

	local Rect is contentBounds: ();
	local Boolean is dragSlotActive: false;
	local Boolean is dropHovered: false;
	local Int is dropInsertIdx: -1;
	local Boolean is notifiedGroupDrag: false;

	## Returns the semantic accessibility role (`CONTAINER`).
	replace Function of AccessibleRole is accessibleRole(){ return AccessibleRole:CONTAINER; }

	## Initializes a new [TabToolbarContainer] with [containerId] and [edge].
	replace Function is init(
		String is containerId: '',
		TabEdge is edge: TabEdge:TOP,
		Boolean is useBackgroundSurface: false,
		Float is contentPaddingPt: 0.0
	){
		:containerId: containerId;
		:edge: edge;
		:useBackgroundSurface: useBackgroundSurface;
		:contentPaddingPt: contentPaddingPt;
		local Axis is barAxis: if({ edge == TabEdge:LEFT || edge == TabEdge:RIGHT }, { Axis:VERTICAL }, { Axis:HORIZONTAL });
		tabBar: TabBar(
			tabs: Array(),
			selectedIndex: 0,
			axis: barAxis,
			draggable: true,
			closable: false,
			useBackgroundSurface: useBackgroundSurface,
			onSelect: local Function(Int is idx){
				selectTab(idx: idx);
				if { hasGroup } then { group:notifyLayoutChanged(); }
			},
			onReorder: local Function(Int is fromIdx, Int is toIdx){
				reorderToolbars(fromIdx: fromIdx, toIdx: toIdx);
				if { hasGroup } then { group:notifyLayoutChanged(); }
			},
			compact: true,
			dragPayloadPrefix: "tabtoolbar:{{containerId}}:"
		);
		syncBarEdge();
		addChild(child: tabBar);
	}

	## Returns the number of docked [TabToolbar] panels in this container.
	Function of Int is toolbarCount(){
		return toolbars:length();
	}

	## Returns the [TabToolbar] at [index] (or an empty [TabToolbar] if out of range).
	Function of TabToolbar is toolbarAt(Int is index){
		if { index < 0 || index >= toolbars:length() } then { return TabToolbar(); }
		return toolbars:get(index: index);
	}

	## Returns the ID of the currently selected [TabToolbar], or `''` if empty.
	Function of String is selectedToolbarId(){
		if { selectedIndex < 0 || selectedIndex >= toolbars:length() } then { return ''; }
		return toolbars:get(index: selectedIndex):id;
	}

	## Selects the docked [TabToolbar] matching [id].
	Function is selectToolbarById(String is id){
		if { id == '' } then { return; }
		local Int is i: 0;
		while { i < toolbars:length() } {
			if { toolbars:get(index: i):id == id } then {
				selectTab(idx: i);
				return;
			}
			i: i + 1;
		}
	}

	## Selects the tab at [idx] and updates child visibility.
	Function is selectTab(Int is idx){
		if { idx < 0 || idx >= toolbars:length() } then { return; }
		selectedIndex: idx;
		tabBar:setSelectedIndex(idx: idx);
		syncPageVisibility();
		markLayoutDirty();
		invalidate();
	}

	local Function is insertToolbarAt(Int is idx, TabToolbar is tb){
		toolbars:add(item: tb);
		local Int is j: toolbars:length() - 1;
		while { j > idx } {
			toolbars:set(index: j, item: toolbars:get(index: j - 1));
			j: j - 1;
		}
		toolbars:set(index: idx, item: tb);
	}

	## Attaches [toolbar] at [index] (`-1` appends) and optionally selects it.
	Function is attachToolbar(TabToolbar is toolbar, Int is index: -1, Boolean is selectIt: true){
		local Int is insertAt: if({ index >= 0 && index <= toolbars:length() }, { index }, { toolbars:length() });
		insertToolbarAt(idx: insertAt, tb: toolbar);
		addChild(child: toolbar:content);
		rebuildTabTitles();
		if { selectIt || toolbars:length() == 1 } then {
			selectedIndex: insertAt;
		} else {
			if { insertAt <= selectedIndex && selectedIndex + 1 < toolbars:length() } then {
				selectedIndex: selectedIndex + 1;
			}
		}
		tabBar:setSelectedIndex(idx: selectedIndex);
		syncPageVisibility();
		syncVisibleSignal();
		markLayoutDirty();
		invalidate();
	}

	## Detaches the [TabToolbar] matching [id] from this container if present.
	Function of Boolean is detachToolbarById(String is id){
		local Int is idx: -1;
		local Int is i: 0;
		while { i < toolbars:length() } {
			if { toolbars:get(index: i):id == id } then {
				idx: i;
				i: toolbars:length();
			}
			i: i + 1;
		}
		if { idx < 0 } then { return false; }
		local TabToolbar is tb: toolbars:get(index: idx);
		toolbars:removeAt(index: idx);
		removeChild(child: tb:content);
		if { toolbars:length() == 0 } then {
			selectedIndex: 0;
		} else {
			if { selectedIndex >= toolbars:length() } then {
				selectedIndex: toolbars:length() - 1;
			}
		}
		rebuildTabTitles();
		tabBar:setSelectedIndex(idx: selectedIndex);
		syncPageVisibility();
		syncVisibleSignal();
		markLayoutDirty();
		invalidate();
		return true;
	}

	## Removes all [TabToolbar] panels from this container.
	Function is clearToolbars(){
		local Int is i: 0;
		while { i < toolbars:length() } {
			removeChild(child: toolbars:get(index: i):content);
			i: i + 1;
		}
		toolbars:clear();
		selectedIndex: 0;
		rebuildTabTitles();
		syncVisibleSignal();
		markLayoutDirty();
		invalidate();
	}

	## Updates whether an external toolbar drag is active so empty containers can show a drop zone.
	Function is setDragSlotActive(Boolean is active){
		if { dragSlotActive == active } then { return; }
		dragSlotActive: active;
		if { !active } then {
			dropHovered: false;
			dropInsertIdx: -1;
		}
		syncVisibleSignal();
		markLayoutDirty();
		invalidate();
	}

	local Function is syncVisibleSignal(){
		local Boolean is emptyDrag: toolbars:length() == 0 && dragSlotActive;
		if { emptyDragSlotSignal:current() != emptyDrag } then {
			emptyDragSlotSignal:emit(value: emptyDrag);
		}
		local Boolean is wantVisible: toolbars:length() > 0 || dragSlotActive;
		if { visibleSignal:current() != wantVisible } then {
			visibleSignal:emit(value: wantVisible);
		}
	}

	local Function is rebuildTabTitles(){
		local Array of String is titles: Array();
		local Int is i: 0;
		while { i < toolbars:length() } {
			titles:add(item: toolbars:get(index: i):title);
			i: i + 1;
		}
		tabBar:tabs: titles;
		tabBar:markLayoutDirty();
	}

	local Function is reorderToolbars(Int is fromIdx, Int is toIdx){
		if { fromIdx < 0 || fromIdx >= toolbars:length() || toIdx < 0 || toIdx >= toolbars:length() || fromIdx == toIdx } then {
			return;
		}
		local TabToolbar is moved: toolbars:get(index: fromIdx);
		toolbars:removeAt(index: fromIdx);
		insertToolbarAt(idx: toIdx, tb: moved);
		selectedIndex: toIdx;
		tabBar:setSelectedIndex(idx: selectedIndex);
		syncPageVisibility();
		markLayoutDirty();
		invalidate();
	}

	local Function is syncBarEdge(){
		local Axis is barAxis: if({ edge == TabEdge:LEFT || edge == TabEdge:RIGHT }, { Axis:VERTICAL }, { Axis:HORIZONTAL });
		tabBar:axis: barAxis;
		tabBar:attachedEdge: edge;
		tabBar:attachedToSurface: true;
	}

	local Function is syncPageVisibility(){
		local Int is i: 0;
		while { i < toolbars:length() } {
			local Node is pg: toolbars:get(index: i):content;
			pg:visible: i == selectedIndex;
			i: i + 1;
		}
	}

	local Function of Int is contentPadPx(){
		if { contentPaddingPt <= 0.0 } then { return 0; }
		return px(pt: contentPaddingPt * activeTheme:sizes:uiScaleFactor);
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		if { toolbars:length() == 0 } then {
			if { !dragSlotActive } then {
				return Size(width: c:clampW(w: 0), height: c:clampH(h: 0));
			}
			local Int is emPx: px(pt: activeTheme:sizes:baseTextPt * activeTheme:sizes:uiScaleFactor);
			if { emPx < 8 } then { emPx: 8; }
			local Int is dropW: if({ c:isBoundedW() }, { c:maxW }, { emPx });
			return Size(width: c:clampW(w: dropW), height: c:clampH(h: emPx));
		}
		syncBarEdge();
		syncPageVisibility();
		local Size is bsz: tabBar:measure(c: c);
		local Size is psz: (width: 0, height: 0);
		if { selectedIndex >= 0 && selectedIndex < toolbars:length() } then {
			psz: toolbars:get(index: selectedIndex):content:measure(c: c);
		}
		local Int is pad: contentPadPx();
		local Boolean is horizBar: edge == TabEdge:TOP || edge == TabEdge:BOTTOM;
		local Int is totalW: if({ horizBar }, {
			if({ bsz:width > psz:width + pad * 2 }, { bsz:width }, { psz:width + pad * 2 })
		}, {
			bsz:width + psz:width + pad * 2
		});
		local Int is totalH: if({ horizBar }, {
			bsz:height + psz:height + pad * 2
		}, {
			if({ bsz:height > psz:height + pad * 2 }, { bsz:height }, { psz:height + pad * 2 })
		});
		return Size(width: c:clampW(w: totalW), height: c:clampH(h: totalH));
	}

	## Arranges this node and its children inside [bounds].
	replace Function is onArrange(Rect is bounds){
		if { toolbars:length() == 0 } then {
			contentBounds: bounds;
			tabBar:visible: false;
			return;
		}
		tabBar:visible: true;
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
		if { selectedIndex >= 0 && selectedIndex < toolbars:length() } then {
			local Node is page: toolbars:get(index: selectedIndex):content;
			local Int is pw: contR:width - (pad * 2);
			local Int is ph: contR:height - (pad * 2);
			if { pw < 0 } then { pw: 0; }
			if { ph < 0 } then { ph: 0; }
			page:measure(c: Constraints(minW: pw, maxW: pw, minH: 0, maxH: ph));
			page:arrange(bounds: Rect(x: contR:x + pad, y: contR:y + pad, width: pw, height: ph));
		}
	}

	local Function of Int is parseSourceIndex(String is payload){
		local Array of String is parts: payload:split(delimiter: ':');
		if { parts:length() < 3 } then { return -1; }
		return parts:get(index: parts:length() - 1, default: ''):parseInt(default: -1);
	}

	local Function of String is parseSourceContainerId(String is payload){
		local Array of String is parts: payload:split(delimiter: ':');
		if { parts:length() < 3 || parts:get(index: 0, default: '') != 'tabtoolbar' } then { return ''; }
		return parts:get(index: 1, default: '');
	}

	## Evaluates whether [x],[y] is inside this container during a toolbar drag and registers the whole area as a drop target.
	Function is updateDropHover(Int is x, Int is y, String is payload){
		local String is srcCid: parseSourceContainerId(payload: payload);
		if { srcCid != '' && srcCid != containerId && bounds:contains(px: x, py: y) } then {
			local Int is slot: toolbars:length();
			dropHovered: true;
			dropInsertIdx: slot;
			local String is dstCid: containerId;
			local Int is dstSlot: slot;
			DragDropState:shared:setDropTarget(
				accepted: true,
				bounds: bounds,
				handler: local Function(String is dropPayload){
					if { !hasGroup } then { return; }
					local String is sCid: parseSourceContainerId(payload: dropPayload);
					local Int is sIdx: parseSourceIndex(payload: dropPayload);
					local Int is srcCIdx: group:findContainerIndex(containerId: sCid);
					if { srcCIdx < 0 } then { return; }
					local TabToolbarContainer is srcC: group:containers:get(index: srcCIdx);
					local TabToolbar is tb: srcC:toolbarAt(index: sIdx);
					if { tb:id == '' } then { return; }
					group:moveToolbar(toolbarId: tb:id, targetContainerId: dstCid, targetIndex: dstSlot);
				}
			);
			invalidate();
		} else {
			if { dropHovered } then {
				dropHovered: false;
				dropInsertIdx: -1;
				invalidate();
			}
		}
	}

	## Processes overlay input [ev] to coordinate cross-container [TabToolbar] drag-and-drop.
	replace Function of Boolean is onOverlayEvent(InputEvent is ev){
		local DragDropState is dds: DragDropState:shared;
		local Boolean is handled: false;
		if { tabBar:visible && tabBar:onOverlayEvent(ev: ev) } then {
			handled: true;
		} else {
			if { selectedIndex >= 0 && selectedIndex < toolbars:length() } then {
				handled: toolbars:get(index: selectedIndex):content:onOverlayEvent(ev: ev);
			}
		}

		local Boolean is isToolbarDrag: dds:active && dds:payload:startsWith(prefix: 'tabtoolbar:');
		if { hasGroup } then {
			if { isToolbarDrag && !notifiedGroupDrag && dds:payload:startsWith(prefix: "tabtoolbar:{{containerId}}:") } then {
				notifiedGroupDrag: true;
				group:beginToolbarDrag();
			} else {
				if { !dds:active && notifiedGroupDrag } then {
					notifiedGroupDrag: false;
					group:endToolbarDrag();
				}
			}
		}

		local ParsedEvent is pe: ParsedEvent:from(ev: ev);
		if { isToolbarDrag && pe:kind == 1 } then {
			if { hasGroup } then {
				group:updateDragPointer(x: pe:x, y: pe:y, payload: dds:payload);
			} else {
				updateDropHover(x: pe:x, y: pe:y, payload: dds:payload);
			}
		} else {
			if { !isToolbarDrag && dropHovered } then {
				dropHovered: false;
				dropInsertIdx: -1;
				invalidate();
			}
		}

		return handled;
	}

	## Paints this node onto [ctx].
	replace Function is onPaint(DrawContext is ctx){
		local Float is sf: activeScale:factor * activeTheme:sizes:uiScaleFactor;
		local Int is accentCol: activeTheme:accent:resolvedBackground():fill:baseColorA():toArgb();

		if { toolbars:length() == 0 } then {
			if { dragSlotActive && bounds:width > 0 && bounds:height > 0 } then {
				local Int is fillCol: if({ dropHovered }, { (accentCol & 16777215) | (56 << 24) }, { (accentCol & 16777215) | (24 << 24) });
				local Int is borderCol: if({ dropHovered }, { accentCol }, { (accentCol & 16777215) | (120 << 24) });
				local Int is bPx: if({ dropHovered }, { 2 }, { 1 });
				ctx:fillRect(x: bounds:x, y: bounds:y, w: bounds:width, h: bounds:height, color: fillCol);
				ctx:strokeRect(x: bounds:x, y: bounds:y, w: bounds:width, h: bounds:height, color: borderCol, thickness: bPx);
			}
			return;
		}

		local Material is surf: if({ useBackgroundSurface }, { activeTheme:background }, { activeTheme:surface });
		local MaterialEdge is ed: activeTheme:surface:resolvedEdge();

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

			if { edge == TabEdge:TOP && selR:width > 0 } then {
				if { selR:x > cx } then { ctx:fillRect(x: cx, y: cy, w: selR:x - cx, h: thPx, color: ec); }
				local Int is rightStart: selR:x + selR:width;
				if { rightStart < cx + cw } then { ctx:fillRect(x: rightStart, y: cy, w: (cx + cw) - rightStart, h: thPx, color: ec); }
			} else {
				ctx:fillRect(x: cx, y: cy, w: cw, h: thPx, color: ec);
			}

			if { edge == TabEdge:BOTTOM && selR:width > 0 } then {
				if { selR:x > cx } then { ctx:fillRect(x: cx, y: cy + ch - thPx, w: selR:x - cx, h: thPx, color: ec); }
				local Int is rightStart: selR:x + selR:width;
				if { rightStart < cx + cw } then { ctx:fillRect(x: rightStart, y: cy + ch - thPx, w: (cx + cw) - rightStart, h: thPx, color: ec); }
			} else {
				ctx:fillRect(x: cx, y: cy + ch - thPx, w: cw, h: thPx, color: ec);
			}

			if { edge == TabEdge:LEFT && selR:height > 0 } then {
				if { selR:y > cy } then { ctx:fillRect(x: cx, y: cy, w: thPx, h: selR:y - cy, color: ec); }
				local Int is botStart: selR:y + selR:height;
				if { botStart < cy + ch } then { ctx:fillRect(x: cx, y: botStart, w: thPx, h: (cy + ch) - botStart, color: ec); }
			} else {
				ctx:fillRect(x: cx, y: cy, w: thPx, h: ch, color: ec);
			}

			if { edge == TabEdge:RIGHT && selR:height > 0 } then {
				if { selR:y > cy } then { ctx:fillRect(x: cx + cw - thPx, y: cy, w: thPx, h: selR:y - cy, color: ec); }
				local Int is botStart: selR:y + selR:height;
				if { botStart < cy + ch } then { ctx:fillRect(x: cx + cw - thPx, y: botStart, w: thPx, h: (cy + ch) - botStart, color: ec); }
			} else {
				ctx:fillRect(x: cx + cw - thPx, y: cy, w: thPx, h: ch, color: ec);
			}
		}

		if { dropHovered && bounds:width > 0 && bounds:height > 0 } then {
			ctx:strokeRect(x: bounds:x, y: bounds:y, w: bounds:width, h: bounds:height, color: accentCol, thickness: 2);
		}
	}
}
