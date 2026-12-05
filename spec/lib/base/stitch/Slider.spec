#! Package base:stitch
#! Reactive [Slider] extending `base:scrap:Slider` with [FloatEmitter] binding.

Class of Slider is Slider{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'scrap', Slider],
		['base', 'signal', FloatEmitter]
	];

	## Initializes a static [Slider].
	merge Function is init(
		Float is minVal: 0.0,
		Float is maxVal: 100.0,
		Float is value: 50.0,
		Float is step: 0.0,
		Function is onChange: local Function(Float is next){}
	){
		(minVal, maxVal, value, step, onChange);
	}

	## Initializes a [Slider] whose value stays bound to [value].
	replace Function is init(
		FloatEmitter is value,
		Float is minVal: 0.0,
		Float is maxVal: 100.0,
		Float is step: 0.0,
		Function is onChange: local Function(Float is next){}
	){
		:minVal: minVal;
		:maxVal: maxVal;
		:step: step;
		:onChange: onChange;
		setValue(next: value:current());
		value:collect(onEmit: local Function(Float is next){
			setValue(next: next);
			invalidate();
		});
	}
}
