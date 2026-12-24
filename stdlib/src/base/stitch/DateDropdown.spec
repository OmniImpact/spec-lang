#! Package base:stitch
#! Reactive [DateDropdown] extending `base:scrap:DateDropdown` with [BoolEmitter] visibility binding.

Class of DateDropdown is DateDropdown{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'sys', DateTime],
		['base', 'sys', as DateTime()],
		['base', 'struct', Array],
		['base', 'fabric', [Color, FillStyle, SolidFill]],
		['base', 'scrap', DateDropdown],
		['base', 'signal', [BoolEmitter, TextEmitter]],
		['base', 'stitch', StitchBind]
	];

	## Initializes a reactive [DateDropdown] accepting static values or emitters for every property.
	merge Function is init(
		DateTime is value: DateTime:now(),
		DateTime is minDate: DateTime:of(year: 1, month: 1, day: 1),
		DateTime is maxDate: DateTime:of(year: 9999, month: 12, day: 31),
		Array of DateTime is highlightedDates: Array(),
		FillStyle is highlightFill: SolidFill(colorA: Color(r: 255, g: 193, b: 7, a: 110)),
		Boolean | BoolEmitter is allowMonthSelect: true,
		Boolean | BoolEmitter is allowYearSelect: true,
		Boolean | BoolEmitter is linear: false,
		String | TextEmitter is iconSvg: '',
		String | TextEmitter is prevIconSvg: '',
		String | TextEmitter is nextIconSvg: '',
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
			StitchBind:bool(bag: signals(), prop: allowMonthSelect, onUpdate: local Function(Boolean is v){ selector:allowMonthSelect: v; invalidate(); }),
			StitchBind:bool(bag: signals(), prop: allowYearSelect, onUpdate: local Function(Boolean is v){ selector:allowYearSelect: v; invalidate(); }),
			StitchBind:bool(bag: signals(), prop: linear, onUpdate: local Function(Boolean is v){ :linear: v; invalidate(); }),
			StitchBind:text(bag: signals(), prop: iconSvg, onUpdate: local Function(String is v){ :iconSvg: v; invalidate(); }),
			StitchBind:text(bag: signals(), prop: prevIconSvg, onUpdate: local Function(String is v){ selector:prevIconSvg: v; invalidate(); }),
			StitchBind:text(bag: signals(), prop: nextIconSvg, onUpdate: local Function(String is v){ selector:nextIconSvg: v; invalidate(); }),
			StitchBind:text(bag: signals(), prop: upIconSvg, onUpdate: local Function(String is v){ linearSelector:upIconSvg: v; invalidate(); }),
			StitchBind:text(bag: signals(), prop: downIconSvg, onUpdate: local Function(String is v){ linearSelector:downIconSvg: v; invalidate(); }),
			onChange,
			StitchBind:text(bag: signals(), prop: tooltip, onUpdate: local Function(String is v){ :tooltip: v; invalidate(); })
		);
		:visible: StitchBind:bool(bag: signals(), prop: visible, onUpdate: local Function(Boolean is v){ :visible: v; invalidate(); });
	}
}
