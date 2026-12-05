#! Package base:stitch
#! Reactive [Spinner] extending `base:scrap:Spinner` with [BoolEmitter] and [FloatEmitter] bindings.

Class of Spinner is Spinner{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'scrap', Spinner],
		['base', 'signal', [BoolEmitter, FloatEmitter, TextEmitter]],
		['base', 'stitch', StitchBind]
	];

	## Initializes a reactive [Spinner] accepting static values or emitters for every property.
	merge Function is init(
		Boolean | BoolEmitter is active: true,
		Float | FloatEmitter is sizePt: 26.0,
		Boolean | BoolEmitter is indeterminate: true,
		Float | FloatEmitter is progress: 0.0,
		Boolean | BoolEmitter is showLabel: false,
		String | TextEmitter is label: '',
		String | TextEmitter is tooltip: '',
		Boolean | BoolEmitter is visible: true
	){
		(
			StitchBind:bool(prop: active, onUpdate: local Function(Boolean is v){ :active: v; invalidate(); }),
			StitchBind:float(prop: sizePt, onUpdate: local Function(Float is v){ :sizePt: v; invalidate(); }),
			StitchBind:bool(prop: indeterminate, onUpdate: local Function(Boolean is v){ setIndeterminate(next: v); invalidate(); }),
			StitchBind:float(prop: progress, onUpdate: local Function(Float is v){ setProgress(next: v); invalidate(); }),
			StitchBind:bool(prop: showLabel, onUpdate: local Function(Boolean is v){ :showLabel: v; invalidate(); }),
			StitchBind:text(prop: label, onUpdate: local Function(String is v){ :label: v; invalidate(); }),
			StitchBind:text(prop: tooltip, onUpdate: local Function(String is v){ :tooltip: v; invalidate(); })
		);
		:visible: StitchBind:bool(prop: visible, onUpdate: local Function(Boolean is v){ :visible: v; invalidate(); });
	}
}
