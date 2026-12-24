#! Package base:stitch
#! Reactive [MenuContext] extending `base:scrap:MenuContext` with [BoolEmitter] visibility binding.

Class of MenuContext is MenuContext{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'scrap', MenuContext],
		['base', 'signal', BoolEmitter]
	];

	## Initializes a reactive [MenuContext] accepting static values or emitters for every property.
	merge Function is init(
		Boolean | BoolEmitter is visible: true
	){
		();
		bindVisible(prop: visible);
	}
}
