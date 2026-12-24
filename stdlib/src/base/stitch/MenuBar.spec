#! Package base:stitch
#! Reactive [MenuBar] extending `base:scrap:MenuBar` with [BoolEmitter] visibility binding.

Class of MenuBar is MenuBar{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', 'layout', Node],
		['base', 'scrap', [MenuBar, MenuEntry]],
		['base', 'signal', [BoolEmitter, FloatEmitter]],
		['base', 'stitch', StitchBind]
	];

	## Initializes a reactive [MenuBar] accepting static values or emitters for every property.
	merge Function is init(
		Array of MenuEntry is menus: Array(),
		Array of Node is trailing: Array(),
		Boolean | BoolEmitter is drawChrome: true,
		Boolean | BoolEmitter is useOsMenuBar: true,
		Boolean | BoolEmitter is showTopShortcutBadges: false,
		Float | FloatEmitter is widthPt: 0.0,
		Boolean | BoolEmitter is visible: true
	){
		(
			menus,
			trailing,
			StitchBind:bool(bag: signals(), prop: drawChrome, onUpdate: local Function(Boolean is v){ :drawChrome: v; invalidate(); }),
			StitchBind:bool(bag: signals(), prop: useOsMenuBar, onUpdate: local Function(Boolean is v){ :useOsMenuBar: v; invalidate(); }),
			StitchBind:bool(bag: signals(), prop: showTopShortcutBadges, onUpdate: local Function(Boolean is v){ :showTopShortcutBadges: v; invalidate(); }),
			StitchBind:float(bag: signals(), prop: widthPt, onUpdate: local Function(Float is v){ :widthPt: v; invalidate(); })
		);
		:visible: StitchBind:bool(bag: signals(), prop: visible, onUpdate: local Function(Boolean is v){ :visible: v; invalidate(); });
	}
}
