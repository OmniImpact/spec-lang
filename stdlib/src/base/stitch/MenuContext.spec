#! Package base:stitch
#! Reactive [MenuContext] extending `base:scrap:MenuContext` with [BoolEmitter] visibility binding.

Class of MenuContext is MenuContext{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'scrap', MenuContext],
		['base', 'signal', BoolEmitter],
		['base', 'stitch', StitchBind]
	];

	## Initializes a reactive [MenuContext] accepting static values or emitters for every property.
	merge Function is init(
		Boolean | BoolEmitter is visible: true
	){
		();
		:visible: StitchBind:bool(bag: signals(), prop: visible, onUpdate: local Function(Boolean is v){ :visible: v; invalidate(); });
	}
}
