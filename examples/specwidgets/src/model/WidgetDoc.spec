#! Package specwidgets:model
#! Pure domain document holding widget dimensions, grid/snap settings, and items.

## Domain model for a Spectacular Widgets configuration.
Class is WidgetDoc{
	replace [String] is namespace: ['specwidgets', 'model'];

	merge [[String]] is using: [
		['base', 'math', as Math()],
		['base', 'struct', Array],
		['specwidgets', 'model', [CanvasHandleKind, ItemPlacement, WidgetItem, WidgetItemKind]]
	];

	String is widgetName: 'My Widget';
	Int is widthPt: 400;
	Int is heightPt: 300;
	Int is gridSizePt: 10;
	Int is gridOpacity: 64;
	Boolean is snapEnabled: true;
	Boolean is showGrid: true;
	Array of WidgetItem is items: Array();
	Array of String is variables: Array();
	Int is nextItemId: 1;

	## Allocates a unique item id and increments [nextItemId].
	Function of Int is allocateId(){
		local Int is id: nextItemId;
		nextItemId: nextItemId + 1;
		return id;
	}

	## Appends a new default Surface item and returns its index in [items].
	Function of Int is addSurface(){
		local Int is id: allocateId();
		local Array of ItemPlacement is locs: Array([ItemPlacement(x: 40.0, y: 40.0)]);
		local WidgetItem is item: (
			id: id,
			kind: WidgetItemKind:SURFACE,
			name: "Surface {{id}}",
			placements: locs
		);
		items:add(item: item);
		return items:length() - 1;
	}

	## Appends a new default Line item and returns its index in [items].
	Function of Int is addLine(){
		local Int is id: allocateId();
		local Array of ItemPlacement is locs: Array([
			ItemPlacement(x: 40.0, y: 150.0, hasEnd: true, endX: 160.0, endY: 150.0)
		]);
		local WidgetItem is item: (
			id: id,
			kind: WidgetItemKind:LINE,
			name: "Line {{id}}",
			placements: locs,
			endX: 160.0,
			endY: 150.0
		);
		items:add(item: item);
		return items:length() - 1;
	}

	## Appends a new default Text item and returns its index in [items].
	Function of Int is addText(){
		local Int is id: allocateId();
		local Array of ItemPlacement is locs: Array([ItemPlacement(x: 56.0, y: 68.0)]);
		local String is initialKey: makeUniqueControlKey(base: "text_{{id}}", excludeIdx: -1);
		local WidgetItem is item: (
			id: id,
			kind: WidgetItemKind:TEXT,
			name: "Text {{id}}",
			placements: locs,
			width: 160.0,
			height: 48.0,
			controlKey: initialKey
		);
		items:add(item: item);
		return items:length() - 1;
	}

	## Adds a linked placement copy to the item at [itemIndex], returning the new placement index (or -1).
	Function of Int is duplicatePlacement(Int is itemIndex){
		if { itemIndex < 0 || itemIndex >= items:length() } then { return -1; }
		local WidgetItem is item: items:get(index: itemIndex);
		local Int is pCount: item:placements:length();
		local ItemPlacement is prevP: if({ pCount > 0 }, { item:placements:get(index: pCount - 1) }, { ItemPlacement(x: 20.0, y: 20.0) });
		local Float is baseX: prevP:x;
		local Float is baseY: prevP:y;
		local Float is offset: if({ snapEnabled && gridSizePt > 0 }, { gridSizePt as Float }, { 16.0 });
		local Boolean is hasLineEnd: item:kind == WidgetItemKind:LINE;
		local Float is nextEndX: if({ hasLineEnd }, { item:lineEndXFor(p: prevP) + offset }, { 160.0 });
		local Float is nextEndY: if({ hasLineEnd }, { item:lineEndYFor(p: prevP) + offset }, { 150.0 });
		item:placements:add(item: ItemPlacement(
			x: baseX + offset, y: baseY + offset, hasEnd: hasLineEnd, endX: nextEndX, endY: nextEndY
		));
		return item:placements:length() - 1;
	}

	## Returns `true` if [key] is already defined in [variables].
	Function of Boolean is hasVariableKey(String is key){
		return variables:contains(search: key);
	}

	## Returns `true` if [key] is already used as a controllable text `controlKey` (excluding [excludeIdx]).
	Function of Boolean is hasControlKey(String is key, Int is excludeIdx: -1){
		local Int is i: 0;
		while { i < items:length() } {
			local WidgetItem is item: items:get(index: i);
			if { i != excludeIdx && item:kind == WidgetItemKind:TEXT && item:controllable && item:controlKey == key } then {
				return true;
			}
			i: i + 1;
		}
		return false;
	}

	## Returns [base] or a suffixed variant that does not collide with [variables] or other controllable `controlKey`s.
	Function of String is makeUniqueControlKey(String is base, Int is excludeIdx: -1){
		if { !hasVariableKey(key: base) && !hasControlKey(key: base, excludeIdx: excludeIdx) } then {
			return base;
		}
		local Int is n: 2;
		while { true } {
			local String is candidate: "{{base}}_{{n}}";
			if { !hasVariableKey(key: candidate) && !hasControlKey(key: candidate, excludeIdx: excludeIdx) } then {
				return candidate;
			}
			n: n + 1;
		}
		return base;
	}

	## Adds a unique non-empty variable key [rawKey] to [variables], returning `true` if added.
	Function of Boolean is addVariable(String is rawKey){
		local String is k: rawKey:trim();
		if { k:length() == 0 || hasVariableKey(key: k) || hasControlKey(key: k) } then { return false; }
		variables:add(item: k);
		return true;
	}

	## Removes the variable at [idx] and clears any item prefix/suffix bindings referencing it.
	Function of Boolean is removeVariableAt(Int is idx){
		if { idx < 0 || idx >= variables:length() } then { return false; }
		local String is removed: variables:removeAt(index: idx, default: '');
		if { removed:length() > 0 } then {
			items:each(action: local Function(WidgetItem is item){
				if { item:prefixVarKey == removed } then { item:prefixVarKey: ''; }
				if { item:suffixVarKey == removed } then { item:suffixVarKey: ''; }
			});
		}
		return true;
	}

	## Removes the item at [itemIndex] if valid.
	Function of Boolean is removeItemAt(Int is itemIndex){
		if { itemIndex < 0 || itemIndex >= items:length() } then { return false; }
		items:removeAt(index: itemIndex, default: WidgetItem());
		return true;
	}

	## Snaps [coord] to [gridSizePt] when [snapEnabled] is active.
	Function of Float is snapCoord(Float is coord){
		if { !snapEnabled || gridSizePt <= 1 } then { return coord; }
		local Float is g: gridSizePt as Float;
		local Float is ratio: coord / g;
		local Float is rounded: if({ ratio >= 0.0 }, { floor(value: ratio + 0.5) }, { ceil(value: ratio - 0.5) });
		return rounded * g;
	}

	## Returns all items that are controllable text elements.
	Function of Array of WidgetItem is controllableTextItems(){
		local Array of WidgetItem is out: Array();
		items:each(action: local Function(WidgetItem is item){
			if { item:kind == WidgetItemKind:TEXT && item:controllable } then {
				out:add(item: item);
			}
		});
		return out;
	}

	## Hit-tests resize handles on [itemIndex]/[placementIndex] at ([wx], [wy]) within [tolPt].
	Function of CanvasHandleKind is hitTestHandle(Int is itemIndex, Int is placementIndex, Float is wx, Float is wy, Float is tolPt){
		if { itemIndex < 0 || itemIndex >= items:length() } then { return CanvasHandleKind:NONE; }
		local WidgetItem is item: items:get(index: itemIndex);
		if { placementIndex < 0 || placementIndex >= item:placements:length() } then { return CanvasHandleKind:NONE; }
		local ItemPlacement is p: item:placements:get(index: placementIndex);
		match item:kind when [
			[WidgetItemKind:SURFACE, WidgetItemKind:TEXT]: {
				if { nearPt(ax: p:x, ay: p:y, bx: wx, by: wy, tol: tolPt) } then { return CanvasHandleKind:SURF_NW; }
				if { item:kind == WidgetItemKind:SURFACE } then {
					local Float is rOff: item:cornerRadius;
					local Float is maxOff: item:height * 0.5;
					if { rOff > maxOff } then { rOff: maxOff; }
					if { nearPt(ax: p:x + item:width, ay: p:y + rOff, bx: wx, by: wy, tol: tolPt) } then {
						return CanvasHandleKind:SURF_RADIUS;
					}
				}
				if { nearPt(ax: p:x + item:width, ay: p:y, bx: wx, by: wy, tol: tolPt) } then { return CanvasHandleKind:SURF_NE; }
				if { nearPt(ax: p:x + item:width, ay: p:y + item:height, bx: wx, by: wy, tol: tolPt) } then { return CanvasHandleKind:SURF_SE; }
				if { nearPt(ax: p:x, ay: p:y + item:height, bx: wx, by: wy, tol: tolPt) } then { return CanvasHandleKind:SURF_SW; }
				return CanvasHandleKind:NONE;
			},
			WidgetItemKind:LINE: {
				if { nearPt(ax: p:x, ay: p:y, bx: wx, by: wy, tol: tolPt) } then { return CanvasHandleKind:LINE_START; }
				if { nearPt(ax: item:lineEndXFor(p: p), ay: item:lineEndYFor(p: p), bx: wx, by: wy, tol: tolPt) } then { return CanvasHandleKind:LINE_END; }
				return CanvasHandleKind:NONE;
			}
		]
	}

	local Function of Boolean is nearPt(Float is ax, Float is ay, Float is bx, Float is by, Float is tol){
		local Float is dx: ax - bx;
		local Float is dy: ay - by;
		return (dx * dx + dy * dy) <= (tol * tol);
	}

	## Hit-tests in reverse draw order; returns `[itemIndex, placementIndex]` or `[-1, -1]`.
	Function of [Int] is hitTest(Float is wx, Float is wy){
		local Int is i: items:length() - 1;
		while { i >= 0 } {
			local WidgetItem is item: items:get(index: i);
			local Int is pi: item:placements:length() - 1;
			while { pi >= 0 } {
				local ItemPlacement is p: item:placements:get(index: pi);
				if { hitTestPlacement(item: item, p: p, wx: wx, wy: wy) } then {
					return [i, pi];
				}
				pi: pi - 1;
			}
			i: i - 1;
		}
		return [-1, -1];
	}

	local Function of Boolean is hitTestPlacement(WidgetItem is item, ItemPlacement is p, Float is wx, Float is wy){
		match item:kind when [
			[WidgetItemKind:SURFACE, WidgetItemKind:TEXT]: {
				return wx >= p:x && wx <= p:x + item:width && wy >= p:y && wy <= p:y + item:height;
			},
			WidgetItemKind:LINE: {
				return pointToSegmentDistSq(px: wx, py: wy, ax: p:x, ay: p:y, bx: item:lineEndXFor(p: p), by: item:lineEndYFor(p: p)) <= 64.0;
			}
		]
	}

	local Function of Float is pointToSegmentDistSq(Float is px, Float is py, Float is ax, Float is ay, Float is bx, Float is by){
		local Float is vx: bx - ax;
		local Float is vy: by - ay;
		local Float is lenSq: vx * vx + vy * vy;
		if { lenSq <= 0.0001 } then {
			local Float is dx0: px - ax;
			local Float is dy0: py - ay;
			return dx0 * dx0 + dy0 * dy0;
		}
		local Float is t: ((px - ax) * vx + (py - ay) * vy) / lenSq;
		local Float is ct: clamp01(val: t);
		local Float is cx: ax + ct * vx;
		local Float is cy: ay + ct * vy;
		local Float is ex: px - cx;
		local Float is ey: py - cy;
		return ex * ex + ey * ey;
	}
}
