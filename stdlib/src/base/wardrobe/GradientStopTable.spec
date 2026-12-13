#! Package base:wardrobe
#! Drag-sortable table of gradient stops accepting palette color swatch drops and row drag reordering.

## Drag-sortable gradient stop list widget.
Class of Node is GradientStopTable{
	replace [String] is namespace: ['base', 'wardrobe'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', [IntEmitter, SignalBag]],
		['base', 'fabric', GradientStop],
		['base', 'suit', 'layout', [Column, Constraints, Node, Rect, Row, Size]],
		['base', 'scrap', ColorSwatch],
		['base', 'stitch', [Button, Draggable, DropTarget, Label, Panel]]
	];

	IntEmitter is revision: ();
	IntEmitter is selectedIndex: ();
	Function of Array of GradientStop() is getStops: local Function of Array of GradientStop(){ return Array(); };
	Function(Int) is onSelect: local Function(Int is _i){};
	Function(Int) is onRemove: local Function(Int is _i){};
	Function(Int, Int) is onSwapColors: local Function(Int is _from, Int is _to){};
	Function(Int, String) is onDropColor: local Function(Int is _i, String is _payload){};

	local SignalBag is bag: ();
	local Column is listCol: (gapPt: 3.0);

	## Initializes a [GradientStopTable] wired to [revision], [selectedIndex], [getStops], and stop callbacks.
	replace Function is init(
		IntEmitter is revision: (),
		IntEmitter is selectedIndex: (),
		Function of Array of GradientStop() is getStops: local Function of Array of GradientStop(){ return Array(); },
		Function(Int) is onSelect: local Function(Int is _i){},
		Function(Int) is onRemove: local Function(Int is _i){},
		Function(Int, Int) is onSwapColors: local Function(Int is _from, Int is _to){},
		Function(Int, String) is onDropColor: local Function(Int is _i, String is _payload){}
	){
		:revision: revision;
		:selectedIndex: selectedIndex;
		:getStops: getStops;
		:onSelect: onSelect;
		:onRemove: onRemove;
		:onSwapColors: onSwapColors;
		:onDropColor: onDropColor;
		addChild(child: listCol);
		bag:track(slot: 'rev', emitter: revision, collector: revision:collect(onEmit: local Function(Int is _r){
			rebuildRows();
		}));
		bag:track(slot: 'sel', emitter: selectedIndex, collector: selectedIndex:collect(onEmit: local Function(Int is _i){
			rebuildRows();
		}));
		rebuildRows();
	}

	replace Function is onDispose(){
		bag:clear();
	}

	replace Function of Size is onMeasure(Constraints is c){
		return listCol:measure(c: c);
	}

	replace Function is onArrange(Rect is bounds){
		listCol:arrange(bounds: bounds);
	}

	local Function is rebuildRows(){
		local Function of Array of GradientStop() is fetch: getStops;
		local Array of GradientStop is stops: fetch();
		local Int is selIdx: selectedIndex:current();
		local Boolean is canRemove: stops:length() > 2;
		local Array of Node is rows: Array();
		local Function(Int) is selCb: onSelect;
		local Function(Int) is remCb: onRemove;
		local Function(Int, Int) is swapCb: onSwapColors;
		local Function(Int, String) is dropCb: onDropColor;
		local Int is i: 0;
		while { i < stops:length() } {
			local Int is rowIdx: i;
			local GradientStop is st: stops:get(index: i);
			local Int is pct: (st:offset * 100.0 + 0.5) as Int;
			local Int is argb: st:color:toArgb();
			local Boolean is isSel: i == selIdx;
			local Node is rowNode: DropTarget(
				onDrop: local Function(String is payload){
					if { payload:startsWith(prefix: 'gstop:') } then {
						local Int is fromIdx: parseIntAfterPrefix(s: payload, prefixLen: 6, fallback: -1);
						if { fromIdx >= 0 } then {
							swapCb(fromIdx, rowIdx);
						}
					} else if { payload:startsWith(prefix: 'color:') } then {
						dropCb(rowIdx, payload);
					}
				},
				onClick: local Function(){
					selCb(rowIdx);
				},
				armed: isSel,
				tooltip: 'Drag to reorder stops or drop a palette swatch here',
				child: Panel(
					paddingPt: 2.0,
					child: Row(
						gapPt: 6.0,
						flexFlags: Array([false, true, false]),
						children: Array([
							Draggable(
								payload: "gstop:{{rowIdx}}",
								dragLabel: "{{pct}}% stop",
								showGrip: true,
								tooltip: 'Drag to reorder stop color',
								onClick: local Function(String is _p){
									selCb(rowIdx);
								},
								child: Label(text: "{{pct}}%")
							),
							ColorSwatch(color: argb, widthPx: 32, heightPx: 16),
							Button(
								label: '×',
								compact: true,
								enabled: canRemove,
								tooltip: 'Remove stop',
								onClick: local Function(){
									remCb(rowIdx);
								}
							)
						])
					)
				)
			) as Node;
			rows:add(item: rowNode);
			i: i + 1;
		}
		listCol:setChildren(children: rows);
		markLayoutDirty();
		invalidate();
	}

	local Function of Int is parseIntAfterPrefix(String is s, Int is prefixLen, Int is fallback){
		if { s:length() <= prefixLen } then { return fallback; }
		local Int is acc: 0;
		local Int is i: prefixLen;
		while { i < s:length() } {
			local Int is code: s:charCodeAt(index: i);
			if { code < 48 || code > 57 } then { return fallback; }
			acc: acc * 10 + (code - 48);
			i: i + 1;
		}
		return acc;
	}
}
