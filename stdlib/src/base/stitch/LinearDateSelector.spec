#! Package base:stitch
#! Reactive [LinearDateSelector] extending `base:scrap:LinearDateSelector` with [BoolEmitter] visibility binding.

Class of LinearDateSelector is LinearDateSelector{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'sys', DateTime],
		['base', 'sys', as DateTime()],
		['base', 'struct', Array],
		['base', 'fabric', [Color, FillStyle, SolidFill]],
		['base', 'scrap', LinearDateSelector],
		['base', 'signal', [BoolEmitter, TextEmitter]],
		['base', 'stitch', StitchBind]
	];

	## Initializes a reactive [LinearDateSelector] accepting static values or emitters for every property.
	merge Function is init(
		DateTime is value: DateTime:now(),
		DateTime is minDate: DateTime:of(year: 1, month: 1, day: 1),
		DateTime is maxDate: DateTime:of(year: 9999, month: 12, day: 31),
		Array of DateTime is highlightedDates: Array(),
		FillStyle is highlightFill: SolidFill(colorA: Color(r: 255, g: 193, b: 7, a: 110)),
		String | TextEmitter is upIconSvg: '',
		String | TextEmitter is downIconSvg: '',
		Function is onChange: local Function(DateTime is _dt){},
		String | TextEmitter is tooltip: '',
		Boolean | BoolEmitter is visible: true
	){
		(
			value,
			minDate,
			maxDate,
			highlightedDates,
			highlightFill,
			StitchBind:text(bag: signals(), prop: upIconSvg, onUpdate: local Function(String is v){ :upIconSvg: v; invalidate(); }),
			StitchBind:text(bag: signals(), prop: downIconSvg, onUpdate: local Function(String is v){ :downIconSvg: v; invalidate(); }),
			onChange,
			StitchBind:text(bag: signals(), prop: tooltip, onUpdate: local Function(String is v){ :tooltip: v; invalidate(); })
		);
		:visible: StitchBind:bool(bag: signals(), prop: visible, onUpdate: local Function(Boolean is v){ :visible: v; invalidate(); });
	}
}
