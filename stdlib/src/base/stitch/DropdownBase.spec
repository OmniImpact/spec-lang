#! Package base:stitch
#! Reactive [DropdownBase] extending `base:scrap:DropdownBase` with [BoolEmitter] visibility binding.

Class of DropdownBase is DropdownBase{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'scrap', DropdownBase],
		['base', 'signal', [BoolEmitter, FloatEmitter, TextEmitter]],
		['base', 'stitch', StitchBind]
	];

	## Initializes a reactive [DropdownBase] accepting static values or emitters for every property.
	merge Function is init(
		Float | FloatEmitter is popupWidthPt: 180.0,
		Float | FloatEmitter is popupHeightPt: 160.0,
		Boolean | BoolEmitter is visible: true,
		String | TextEmitter is tooltip: ''
	){
		(
			StitchBind:float(prop: popupWidthPt, onUpdate: local Function(Float is v){ :popupWidthPt: v; invalidate(); }),
			StitchBind:float(prop: popupHeightPt, onUpdate: local Function(Float is v){ :popupHeightPt: v; invalidate(); })
		);
		:visible: StitchBind:bool(prop: visible, onUpdate: local Function(Boolean is v){ :visible: v; invalidate(); });
		:tooltip: StitchBind:text(prop: tooltip, onUpdate: local Function(String is v){ :tooltip: v; invalidate(); });
	}
}
