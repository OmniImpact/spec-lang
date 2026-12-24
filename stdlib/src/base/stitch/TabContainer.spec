#! Package base:stitch
#! Reactive [TabContainer] extending `base:scrap:TabContainer` with [IntEmitter] and [BoolEmitter] bindings.

Class of TabContainer is TabContainer{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', 'layout', Node],
		['base', 'scrap', [TabContainer, TabEdge]],
		['base', 'signal', [BoolEmitter, EnumEmitter, FloatEmitter, IntEmitter, StringListEmitter]],
		['base', 'stitch', StitchBind]
	];

	## Initializes a reactive [TabContainer] accepting static values or emitters for every property.
	merge Function is init(
		Array of String is titles: Array(),
		StringListEmitter is titlesEmitter: (),
		Array of Node is pages: Array(),
		TabEdge | EnumEmitter of TabEdge is edge: TabEdge:TOP,
		Int | IntEmitter is selectedIndex: 0,
		Boolean | BoolEmitter is draggable: false,
		Boolean | BoolEmitter is closable: false,
		Boolean | BoolEmitter is useBackgroundSurface: false,
		Float | FloatEmitter is contentPaddingPt: -1.0,
		Function is onTabChange: local Function(Int is idx){},
		Function is onReorder: local Function(Int is fromIdx, Int is toIdx){},
		Function is onCloseTab: local Function(Int is idx){},
		Function is onRightClickTab: local Function(Int is idx, Int is x, Int is y){},
		Boolean | BoolEmitter is visible: true
	){
		(
			titles,
			pages,
			StitchBind:tabEdge(bag: signals(), prop: edge, onUpdate: local Function(TabEdge is v){ setEdge(edge: v); invalidate(); }),
			StitchBind:int(bag: signals(), prop: selectedIndex, onUpdate: local Function(Int is v){ setSelectedIndex(idx: v); invalidate(); }),
			StitchBind:bool(bag: signals(), prop: draggable, onUpdate: local Function(Boolean is v){ :draggable: v; invalidate(); }),
			StitchBind:bool(bag: signals(), prop: closable, onUpdate: local Function(Boolean is v){ :closable: v; invalidate(); }),
			StitchBind:bool(bag: signals(), prop: useBackgroundSurface, onUpdate: local Function(Boolean is v){ :useBackgroundSurface: v; invalidate(); }),
			StitchBind:float(bag: signals(), prop: contentPaddingPt, onUpdate: local Function(Float is v){ :contentPaddingPt: v; invalidate(); }),
			onTabChange,
			onReorder,
			onCloseTab,
			onRightClickTab
		);
		:visible: StitchBind:bool(bag: signals(), prop: visible, onUpdate: local Function(Boolean is v){ :visible: v; invalidate(); });
		if { titles:length() == 0 } then {
			local Array of String is initTitles: StitchBind:stringList(
				bag: signals(),
				emitter: titlesEmitter,
				onUpdate: local Function(Array of String is v){ setTabs(titles: v, selectedIndex: :selectedIndex); invalidate(); }
			);
			if { initTitles:length() > 0 } then { setTabs(titles: initTitles, selectedIndex: :selectedIndex); }
		}
	}
}
