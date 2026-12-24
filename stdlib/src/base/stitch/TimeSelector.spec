#! Package base:stitch
#! Reactive [TimeSelector] extending `base:scrap:TimeSelector` with [BoolEmitter] visibility binding.

Class of TimeSelector is TimeSelector{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'sys', DateTime],
		['base', 'sys', as DateTime()],
		['base', 'scrap', TimeSelector],
		['base', 'signal', [BoolEmitter, TextEmitter]],
		['base', 'stitch', StitchBind]
	];

	## Initializes a reactive [TimeSelector] accepting static values or emitters for every property.
	merge Function is init(
		DateTime is value: DateTime:now(),
		DateTime is minTime: DateTime:of(year: 2000, month: 1, day: 1, hour: 0, minute: 0, second: 0),
		DateTime is maxTime: DateTime:of(year: 2000, month: 1, day: 1, hour: 23, minute: 59, second: 59),
		Boolean | BoolEmitter is use24Hour: false,
		Boolean | BoolEmitter is showSeconds: false,
		String | TextEmitter is upIconSvg: '',
		String | TextEmitter is downIconSvg: '',
		Function is onChange: local Function(DateTime is _dt){},
		String | TextEmitter is tooltip: '',
		Boolean | BoolEmitter is visible: true
	){
		(
			value,
			minTime,
			maxTime,
			StitchBind:bool(bag: signals(), prop: use24Hour, onUpdate: local Function(Boolean is v){ :use24Hour: v; invalidate(); }),
			StitchBind:bool(bag: signals(), prop: showSeconds, onUpdate: local Function(Boolean is v){ :showSeconds: v; invalidate(); }),
			StitchBind:text(bag: signals(), prop: upIconSvg, onUpdate: local Function(String is v){ :upIconSvg: v; invalidate(); }),
			StitchBind:text(bag: signals(), prop: downIconSvg, onUpdate: local Function(String is v){ :downIconSvg: v; invalidate(); }),
			onChange,
			StitchBind:text(bag: signals(), prop: tooltip, onUpdate: local Function(String is v){ :tooltip: v; invalidate(); })
		);
		:visible: StitchBind:bool(bag: signals(), prop: visible, onUpdate: local Function(Boolean is v){ :visible: v; invalidate(); });
	}
}
