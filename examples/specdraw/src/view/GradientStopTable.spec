#! Package specdraw:view
#! Drag-sortable table of gradient stops accepting palette color swatch drops and row drag reordering.

## Drag-sortable stop list bound to [IPropertiesCoordinator].
Class of Node is GradientStopTable{
	replace [String] is namespace: ['specdraw', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', SignalBag],
		['base', 'fabric', GradientStop],
		['base', 'suit', 'layout', [Column, Constraints, Node, Rect, Row, Size]],
		['base', 'stitch', [Button, Draggable, DropTarget, Label, Panel]],
		['specdraw', 'model', DrawShape],
		['specdraw', 'view', ColorSwatchNode],
		['specdraw', 'coordinator', 'interfaces', IPropertiesCoordinator]
	];

	IPropertiesCoordinator is coord;
	local SignalBag is bag: ();
	local Column is listCol: (gapPt: 3.0);

	replace Function is init(IPropertiesCoordinator is coord){
		:coord: coord;
		addChild(child: listCol);
		bag:track(slot: 'rev', emitter: coord:gradStopRev(), collector: coord:gradStopRev():collect(onEmit: local Function(Int is _r){
			rebuildRows();
		}));
		bag:track(slot: 'sel', emitter: coord:selectedGradStopIndex(), collector: coord:selectedGradStopIndex():collect(onEmit: local Function(Int is _i){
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
		listCol:clearChildren();
		local Array of GradientStop is stops: coord:activeGradStops();
		local Int is selIdx: coord:selectedGradStopIndex():current();
		local Boolean is canRemove: stops:length() > 2;
		local Int is i: 0;
		while { i < stops:length() } {
			local Int is rowIdx: i;
			local GradientStop is st: stops:get(index: i);
			local Int is pct: (st:offset * 100.0 + 0.5) as Int;
			local Int is argb: DrawShape:colorToArgb(c: st:color);
			local Boolean is isSel: i == selIdx;
			local Node is rowNode: DropTarget(
				onDrop: local Function(String is payload){
					if { payload:startsWith(prefix: 'gstop:') } then {
						local Int is fromIdx: parseIntAfterPrefix(s: payload, prefixLen: 6, fallback: -1);
						if { fromIdx >= 0 } then {
							coord:swapGradStopColors(fromIdx: fromIdx, toIdx: rowIdx);
						}
					} else if { payload:startsWith(prefix: 'color:') } then {
						coord:dropGradStopColor(index: rowIdx, payload: payload);
					}
				},
				onClick: local Function(){
					coord:selectGradStop(index: rowIdx);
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
									coord:selectGradStop(index: rowIdx);
								},
								child: Label(text: "{{pct}}%")
							),
							ColorSwatchNode(color: argb, widthPx: 32, heightPx: 16),
							Button(
								label: '×',
								compact: true,
								enabled: canRemove,
								tooltip: 'Remove stop',
								onClick: local Function(){
									coord:removeGradStop(index: rowIdx);
								}
							)
						])
					)
				)
			) as Node;
			listCol:addChild(child: rowNode);
			i: i + 1;
		}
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
