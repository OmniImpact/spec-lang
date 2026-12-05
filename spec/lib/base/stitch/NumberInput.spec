#! Package base:stitch
#! Reactive [NumberInput] extending `base:scrap:NumberInput` with [FloatEmitter] binding.

Class of NumberInput is NumberInput{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'scrap', NumberInput],
		['base', 'signal', FloatEmitter]
	];

	## Initializes a static [NumberInput].
	merge Function is init(
		Float is value: 0.0,
		Float is minVal: 0.0,
		Float is maxVal: 100.0,
		Float is step: 1.0,
		Int is decimals: 0,
		String is suffix: '',
		Float is minWidthPt: 110.0,
		Float is heightPt: 0.0,
		String is tooltip: '',
		Function is onChange: local Function(Float is next){}
	){
		(value, minVal, maxVal, step, decimals, suffix, minWidthPt, heightPt, tooltip, onChange);
	}

	## Initializes a [NumberInput] whose value stays bound to [value].
	replace Function is init(
		FloatEmitter is value,
		Float is minVal: 0.0,
		Float is maxVal: 100.0,
		Float is step: 1.0,
		Int is decimals: 0,
		String is suffix: '',
		Float is minWidthPt: 110.0,
		Float is heightPt: 0.0,
		String is tooltip: '',
		Function is onChange: local Function(Float is next){}
	){
		:minVal: minVal;
		:maxVal: maxVal;
		:step: if({ step > 0.0 }, { step }, { 1.0 });
		:decimals: if({ decimals < 0 }, { 0 }, { decimals });
		:suffix: suffix;
		:minWidthPt: minWidthPt;
		:heightPt: heightPt;
		:tooltip: tooltip;
		:onChange: onChange;
		:value: value:current();
		value:collect(onEmit: local Function(Float is next){
			:value: next;
			invalidate();
		});
	}
}
