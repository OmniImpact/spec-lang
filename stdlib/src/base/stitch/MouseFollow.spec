#! Package base:stitch
#! Reactive [MouseFollow] extending `base:scrap:MouseFollow` with [BoolEmitter] visibility binding.

Class of MouseFollow is MouseFollow{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'suit', 'layout', Node],
		['base', 'scrap', MouseFollow],
		['base', 'signal', [BoolEmitter, TextEmitter]],
		['base', 'stitch', StitchBind]
	];

	## Initializes a reactive [MouseFollow] accepting static values or emitters for every property.
	merge Function is init(
		Node is child: (),
		String | TextEmitter is badgeText: '',
		Boolean | BoolEmitter is showCrosshair: false,
		Function is onFollow: local Function(Int is _x, Int is _y){},
		Boolean | BoolEmitter is visible: true,
		String | TextEmitter is tooltip: ''
	){
		(
			child,
			StitchBind:text(bag: signals(), prop: badgeText, onUpdate: local Function(String is v){ :badgeText: v; invalidate(); }),
			StitchBind:bool(bag: signals(), prop: showCrosshair, onUpdate: local Function(Boolean is v){ :showCrosshair: v; invalidate(); }),
			onFollow
		);
		:visible: StitchBind:bool(bag: signals(), prop: visible, onUpdate: local Function(Boolean is v){ :visible: v; invalidate(); });
		:tooltip: StitchBind:text(bag: signals(), prop: tooltip, onUpdate: local Function(String is v){ :tooltip: v; invalidate(); });
	}
}
