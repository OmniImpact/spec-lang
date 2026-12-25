#! Package base:stitch
#! Reactive [Tooltip] extending `base:scrap:Tooltip` with [BoolEmitter] visibility binding.

Class of Tooltip is Tooltip{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'scrap', Tooltip],
		['base', 'signal', BoolEmitter]
	];

	## Initializes a reactive [Tooltip] accepting static values or emitters for every property.
	merge Function is init(
		Boolean | BoolEmitter is visible: true
	){
		();
		bindVisible(prop: visible);
	}
}
