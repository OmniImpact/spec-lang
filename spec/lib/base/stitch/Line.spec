#! Package base:stitch
#! Reactive [Line] extending `base:scrap:Line` with [BoolEmitter] visibility binding.

Class of Line is Line{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'fabric', StrokeStyle],
		['base', 'scrap', Line],
		['base', 'signal', BoolEmitter]
	];

	## Initializes a static [Line].
	merge Function is init(
		Int is orientation: 0,
		Float is lengthPt: 0.0,
		Float is thicknessPt: 0.0,
		Int is color: 0,
		Int is secondaryColor: 0,
		StrokeStyle is style: StrokeStyle:SINGLE
	){
		(orientation, lengthPt, thicknessPt, color, secondaryColor, style);
	}

	## Initializes a [Line] whose visibility stays bound to [visible].
	replace Function is init(
		BoolEmitter is visible,
		Int is orientation: 0,
		Float is lengthPt: 0.0,
		Float is thicknessPt: 0.0,
		Int is color: 0,
		Int is secondaryColor: 0,
		StrokeStyle is style: StrokeStyle:SINGLE
	){
		:orientation: orientation;
		:lengthPt: lengthPt;
		:thicknessPt: thicknessPt;
		:color: color;
		:secondaryColor: secondaryColor;
		:style: style;
		pointerTransparent: true;
		:visible: visible:current();
		visible:collect(onEmit: local Function(Boolean is next){
			:visible: next;
			invalidate();
		});
	}
}
