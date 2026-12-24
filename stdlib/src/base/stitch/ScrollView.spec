#! Package base:stitch
#! Reactive [ScrollView] extending `base:scrap:ScrollView` with [BoolEmitter] visibility binding.

Class of ScrollView is ScrollView{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'suit', 'layout', Node],
		['base', 'scrap', ScrollView],
		['base', 'signal', [BoolEmitter, FloatEmitter, IntEmitter]],
		['base', 'stitch', StitchBind]
	];

	## Initializes a reactive [ScrollView] accepting static values or emitters for every property.
	merge Function is init(
		Node is child: (),
		Boolean | BoolEmitter is horizontal: false,
		Boolean | BoolEmitter is compact: false,
		Boolean | BoolEmitter is smoothScroll: true,
		Boolean | BoolEmitter is showEndCaps: true,
		Boolean | BoolEmitter is showJumpButtons: true,
		Float | FloatEmitter is stepPt: -1.0,
		Int | IntEmitter is stepPx: -1,
		Boolean | BoolEmitter is visible: true,
		Function is onScroll: local Function(Int is _sx, Int is _sy){}
	){
		(
			child,
			StitchBind:bool(bag: signals(), prop: horizontal, onUpdate: local Function(Boolean is v){ :horizontal: v; invalidate(); }),
			StitchBind:bool(bag: signals(), prop: compact, onUpdate: local Function(Boolean is v){ :compact: v; invalidate(); }),
			StitchBind:bool(bag: signals(), prop: smoothScroll, onUpdate: local Function(Boolean is v){ :smoothScroll: v; invalidate(); }),
			StitchBind:bool(bag: signals(), prop: showEndCaps, onUpdate: local Function(Boolean is v){ :showEndCaps: v; invalidate(); }),
			StitchBind:bool(bag: signals(), prop: showJumpButtons, onUpdate: local Function(Boolean is v){ :showJumpButtons: v; invalidate(); }),
			StitchBind:float(bag: signals(), prop: stepPt, onUpdate: local Function(Float is v){ :stepPt: v; invalidate(); }),
			StitchBind:int(bag: signals(), prop: stepPx, onUpdate: local Function(Int is v){ :stepPx: v; invalidate(); })
		);
		:visible: StitchBind:bool(bag: signals(), prop: visible, onUpdate: local Function(Boolean is v){ :visible: v; invalidate(); });
		setOnScroll(action: onScroll);
	}
}
