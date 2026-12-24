#! Package base:stitch
#! Reactive [Tooltip] extending `base:scrap:Tooltip` with [BoolEmitter] visibility binding.

Class of Tooltip is Tooltip{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'scrap', Tooltip],
		['base', 'signal', BoolEmitter],
		['base', 'stitch', StitchBind]
	];

	## Initializes a reactive [Tooltip] accepting static values or emitters for every property.
	merge Function is init(
		Boolean | BoolEmitter is visible: true
	){
		();
		:visible: StitchBind:bool(bag: signals(), prop: visible, onUpdate: local Function(Boolean is v){ :visible: v; invalidate(); });
	}
}
