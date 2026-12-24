#! Package base:stitch
#! Reactive [TabBar] extending `base:scrap:TabBar` with [IntEmitter] and [BoolEmitter] bindings.

Class of TabBar is TabBar{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', 'layout', Axis],
		['base', 'scrap', TabBar],
		['base', 'signal', [BoolEmitter, EnumEmitter, IntEmitter]],
		['base', 'stitch', StitchBind]
	];

	## Initializes a reactive [TabBar] accepting static values or emitters for every property.
	merge Function is init(
		Array of String is tabs: Array(),
		Int | IntEmitter is selectedIndex: 0,
		Axis | EnumEmitter of Axis is axis: Axis:HORIZONTAL,
		Boolean | BoolEmitter is draggable: false,
		Boolean | BoolEmitter is closable: false,
		Boolean | BoolEmitter is useBackgroundSurface: false,
		Function is onSelect: local Function(Int is idx){},
		Function is onReorder: local Function(Int is fromIdx, Int is toIdx){},
		Function is onRightClickTab: local Function(Int is idx, Int is x, Int is y){},
		Function is onCloseTab: local Function(Int is idx){},
		Boolean | BoolEmitter is visible: true
	){
		(
			tabs: tabs,
			selectedIndex: StitchBind:int(bag: signals(), prop: selectedIndex, onUpdate: local Function(Int is v){ setSelectedIndex(idx: v); invalidate(); }),
			axis: StitchBind:axis(bag: signals(), prop: axis, onUpdate: local Function(Axis is v){ :axis: v; invalidate(); }),
			draggable: StitchBind:bool(bag: signals(), prop: draggable, onUpdate: local Function(Boolean is v){ :draggable: v; invalidate(); }),
			closable: StitchBind:bool(bag: signals(), prop: closable, onUpdate: local Function(Boolean is v){ :closable: v; invalidate(); }),
			useBackgroundSurface: StitchBind:bool(
				bag: signals(),
				prop: useBackgroundSurface,
				onUpdate: local Function(Boolean is v){ :useBackgroundSurface: v; invalidate(); }
			),
			onSelect: onSelect,
			onReorder: onReorder,
			onRightClickTab: onRightClickTab,
			onCloseTab: onCloseTab,
			compact: false,
			dragPayloadPrefix: ''
		);
		:visible: StitchBind:bool(bag: signals(), prop: visible, onUpdate: local Function(Boolean is v){ :visible: v; invalidate(); });
	}
}
