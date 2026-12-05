#! Package base:stitch
#! Reactive [Spinner] extending `base:scrap:Spinner` with [BoolEmitter] and [FloatEmitter] bindings.

Class of Spinner is Spinner{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'scrap', Spinner],
		['base', 'signal', [BoolEmitter, FloatEmitter]]
	];

	## Initializes a static [Spinner].
	merge Function is init(
		Boolean is active: true,
		Float is sizePt: 26.0,
		Boolean is indeterminate: true,
		Float is progress: 0.0,
		Boolean is showLabel: false,
		String is label: '',
		String is tooltip: ''
	){
		(active, sizePt, indeterminate, progress, showLabel, label, tooltip);
	}

	## Initializes a [Spinner] whose `active` state stays bound to [active].
	replace Function is init(
		BoolEmitter is active,
		Float is sizePt: 26.0,
		Boolean is indeterminate: true,
		Float is progress: 0.0,
		Boolean is showLabel: false,
		String is label: '',
		String is tooltip: ''
	){
		:active: active:current();
		:sizePt: sizePt;
		:indeterminate: indeterminate;
		local Float is p: progress;
		if({ p < 0.0 }, { p: 0.0; });
		if({ p > 1.0 }, { p: 1.0; });
		:progress: p;
		:showLabel: showLabel;
		:label: label;
		:tooltip: tooltip;
		pointerTransparent: true;
		active:collect(onEmit: local Function(Boolean is next){
			:active: next;
			invalidate();
		});
	}

	## Initializes a [Spinner] whose `progress` stays bound to [progress].
	replace Function is init(
		FloatEmitter is progress,
		Boolean is active: true,
		Float is sizePt: 26.0,
		Boolean is showLabel: false,
		String is label: '',
		String is tooltip: ''
	){
		:active: active;
		:sizePt: sizePt;
		:indeterminate: false;
		local Float is p: progress:current();
		if({ p < 0.0 }, { p: 0.0; });
		if({ p > 1.0 }, { p: 1.0; });
		:progress: p;
		:showLabel: showLabel;
		:label: label;
		:tooltip: tooltip;
		pointerTransparent: true;
		progress:collect(onEmit: local Function(Float is next){
			local Float is np: next;
			if({ np < 0.0 }, { np: 0.0; });
			if({ np > 1.0 }, { np: 1.0; });
			:progress: np;
			invalidate();
		});
	}
}
