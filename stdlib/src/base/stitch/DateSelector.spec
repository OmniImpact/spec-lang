#! Package base:stitch
#! Reactive [DateSelector] extending `base:scrap:DateSelector` with [BoolEmitter] visibility binding.

Class of DateSelector is DateSelector{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'sys', DateTime],
		['base', 'sys', as DateTime()],
		['base', 'struct', Array],
		['base', 'fabric', [Color, FillStyle, SolidFill]],
		['base', 'scrap', DateSelector],
		['base', 'signal', [BoolEmitter, IntEmitter, TextEmitter]],
		['base', 'stitch', StitchBind]
	];

	## Initializes a reactive [DateSelector] accepting static values or emitters for every property.
	merge Function is init(
		DateTime is value: DateTime:now(),
		DateTime is minDate: DateTime:of(year: 1, month: 1, day: 1),
		DateTime is maxDate: DateTime:of(year: 9999, month: 12, day: 31),
		Array of DateTime is highlightedDates: Array(),
		FillStyle is highlightFill: SolidFill(colorA: Color(r: 255, g: 193, b: 7, a: 110)),
		Boolean | BoolEmitter is allowMonthSelect: true,
		Boolean | BoolEmitter is allowYearSelect: true,
		Int | IntEmitter is minYear: DateTime:now():getYear() - 100,
		Int | IntEmitter is maxYear: DateTime:now():getYear() + 100,
		String | TextEmitter is prevIconSvg: '',
		String | TextEmitter is nextIconSvg: '',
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
			StitchBind:bool(bag: signals(), prop: allowMonthSelect, onUpdate: local Function(Boolean is v){ :allowMonthSelect: v; invalidate(); }),
			StitchBind:bool(bag: signals(), prop: allowYearSelect, onUpdate: local Function(Boolean is v){ :allowYearSelect: v; invalidate(); }),
			StitchBind:int(bag: signals(), prop: minYear, onUpdate: local Function(Int is v){ :minYear: v; invalidate(); }),
			StitchBind:int(bag: signals(), prop: maxYear, onUpdate: local Function(Int is v){ :maxYear: v; invalidate(); }),
			StitchBind:text(bag: signals(), prop: prevIconSvg, onUpdate: local Function(String is v){ :prevIconSvg: v; invalidate(); }),
			StitchBind:text(bag: signals(), prop: nextIconSvg, onUpdate: local Function(String is v){ :nextIconSvg: v; invalidate(); }),
			onChange,
			StitchBind:text(bag: signals(), prop: tooltip, onUpdate: local Function(String is v){ :tooltip: v; invalidate(); })
		);
		:visible: StitchBind:bool(bag: signals(), prop: visible, onUpdate: local Function(Boolean is v){ :visible: v; invalidate(); });
	}
}
