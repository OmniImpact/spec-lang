#! Package base:stitch
#! Reactive [ProgressBar] extending `base:scrap:ProgressBar` with [FloatEmitter] binding.

Class of ProgressBar is ProgressBar{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'scrap', ProgressBar],
		['base', 'signal', FloatEmitter]
	];

	## Initializes a static [ProgressBar].
	merge Function is init(
		Float is value: 0.0,
		Boolean is showPercent: false,
		Boolean is showLabel: false,
		String is label: '',
		Boolean is indeterminate: false,
		Float is minWidthPt: 160.0,
		Float is maxWidthPt: 0.0,
		Float is heightPt: 14.0,
		String is tooltip: ''
	){
		(value, showPercent, showLabel, label, indeterminate, minWidthPt, maxWidthPt, heightPt, tooltip);
	}

	## Initializes a [ProgressBar] whose progress stays bound to [value].
	replace Function is init(
		FloatEmitter is value,
		Boolean is showPercent: false,
		Boolean is showLabel: false,
		String is label: '',
		Boolean is indeterminate: false,
		Float is minWidthPt: 160.0,
		Float is maxWidthPt: 0.0,
		Float is heightPt: 14.0,
		String is tooltip: ''
	){
		local Float is initVal: value:current();
		if({ initVal < 0.0 }, { initVal: 0.0; });
		if({ initVal > 1.0 }, { initVal: 1.0; });
		:value: initVal;
		:showPercent: showPercent;
		:showLabel: showLabel;
		:label: label;
		:indeterminate: indeterminate;
		:minWidthPt: minWidthPt;
		:maxWidthPt: maxWidthPt;
		:heightPt: heightPt;
		:tooltip: tooltip;
		:anim:offsetX:stop(snapVal: :value);
		pointerTransparent: true;
		value:collect(onEmit: local Function(Float is next){
			setValue(next: next);
			invalidate();
		});
	}
}
