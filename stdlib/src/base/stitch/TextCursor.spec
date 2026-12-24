#! Package base:stitch
#! Reactive [TextCursor] extending `base:scrap:TextCursor` with [BoolEmitter] visibility binding.

Class of TextCursor is TextCursor{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'scrap', TextCursor],
		['base', 'signal', [BoolEmitter, IntEmitter]],
		['base', 'stitch', StitchBind]
	];

	## Initializes a reactive [TextCursor] accepting static values or emitters for every property.
	merge Function is init(
		Int | IntEmitter is blinkIntervalMs: 530,
		Boolean | BoolEmitter is visible: true
	){
		(
			StitchBind:int(bag: signals(), prop: blinkIntervalMs, onUpdate: local Function(Int is v){ :blinkIntervalMs: v; invalidate(); })
		);
		:visible: StitchBind:bool(bag: signals(), prop: visible, onUpdate: local Function(Boolean is v){ :visible: v; invalidate(); });
	}
}
