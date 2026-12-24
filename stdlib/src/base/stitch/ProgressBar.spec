#! Package base:stitch
#! Reactive [ProgressBar] extending `base:scrap:ProgressBar` with [FloatEmitter] binding.

Class of ProgressBar is ProgressBar{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'scrap', ProgressBar],
		['base', 'signal', [BoolEmitter, FloatEmitter, TextEmitter]],
		['base', 'stitch', StitchBind]
	];

	## Initializes a reactive [ProgressBar] accepting static values or emitters for every property.
	merge Function is init(
		Float | FloatEmitter is value: 0.0,
		Boolean | BoolEmitter is showPercent: false,
		Boolean | BoolEmitter is showLabel: false,
		String | TextEmitter is label: '',
		Boolean | BoolEmitter is indeterminate: false,
		Float | FloatEmitter is minWidthPt: 160.0,
		Float | FloatEmitter is maxWidthPt: 0.0,
		Float | FloatEmitter is heightPt: 14.0,
		String | TextEmitter is tooltip: '',
		Boolean | BoolEmitter is visible: true
	){
		(
			StitchBind:float(bag: signals(), prop: value, onUpdate: local Function(Float is v){ setValue(next: v); invalidate(); }),
			StitchBind:bool(bag: signals(), prop: showPercent, onUpdate: local Function(Boolean is v){ :showPercent: v; invalidate(); }),
			StitchBind:bool(bag: signals(), prop: showLabel, onUpdate: local Function(Boolean is v){ :showLabel: v; invalidate(); }),
			StitchBind:text(bag: signals(), prop: label, onUpdate: local Function(String is v){ :label: v; invalidate(); }),
			StitchBind:bool(bag: signals(), prop: indeterminate, onUpdate: local Function(Boolean is v){ :indeterminate: v; invalidate(); }),
			StitchBind:float(bag: signals(), prop: minWidthPt, onUpdate: local Function(Float is v){ :minWidthPt: v; invalidate(); }),
			StitchBind:float(bag: signals(), prop: maxWidthPt, onUpdate: local Function(Float is v){ :maxWidthPt: v; invalidate(); }),
			StitchBind:float(bag: signals(), prop: heightPt, onUpdate: local Function(Float is v){ :heightPt: v; invalidate(); }),
			StitchBind:text(bag: signals(), prop: tooltip, onUpdate: local Function(String is v){ :tooltip: v; invalidate(); })
		);
		:visible: StitchBind:bool(bag: signals(), prop: visible, onUpdate: local Function(Boolean is v){ :visible: v; invalidate(); });
	}
}
