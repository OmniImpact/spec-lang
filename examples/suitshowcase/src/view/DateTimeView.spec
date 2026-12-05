#! Package suitshowcase:view
#! Date & Time showcase view: DateSelector, TimeSelector (12h/24h, seconds), DateDropdown, and TimeDropdown.

Class of SuitView is DateTimeView{
	replace [String] is namespace: ['suitshowcase', 'view'];

	merge [[String]] is using: [
		['base', 'sys', DateTime],
		['base', 'sys', as DateTime()],
		['base', 'struct', Array],
		['base', 'signal', TextEmitter],
		['base', 'fabric', [Color, SolidFill]],
		['base', 'stitch', SuitView],
		['suitshowcase', 'util', ShowcaseIcons],
		['suitshowcase', 'viewmodel', ShowcaseViewModel]
	];

	held Function of Node is build(ShowcaseViewModel is _vm){
		local DateTime is currentDt: DateTime:now();
		local Array of DateTime is highlights: Array([
			currentDt:addDays(days: -2),
			currentDt:addDays(days: 2),
			currentDt:addDays(days: 5)
		]);
		local SolidFill is hlFill: SolidFill(colorA: Color(r: 66, g: 133, b: 244, a: 85));
		local DateTime is minLim: currentDt:addDays(days: -45);
		local DateTime is maxLim: currentDt:addDays(days: 45);
		local TextEmitter is liveReadoutEm: TextEmitter(
			initial: 'Selected: ' . currentDt:formatDate() . ' ' . currentDt:formatTime()
		);

		local DateDropdown is dateDrop: DateDropdown(
			value: currentDt,
			minDate: minLim,
			maxDate: maxLim,
			highlightedDates: highlights,
			highlightFill: hlFill,
			iconSvg: ShowcaseIcons:CALENDAR_SVG,
			tooltip: 'Select a date',
			onChange: local Function(DateTime is next){
				currentDt: currentDt:withDate(year: next:getYear(), month: next:getMonth(), day: next:getDay());
				liveReadoutEm:emit(value: 'Selected: ' . currentDt:formatDate() . ' ' . currentDt:formatTime());
			}
		);

		local DateDropdown is linearDateDrop: DateDropdown(
			value: currentDt,
			linear: true,
			minDate: minLim,
			maxDate: maxLim,
			highlightedDates: highlights,
			highlightFill: hlFill,
			tooltip: 'Select a date (linear stepper)',
			onChange: local Function(DateTime is next){
				currentDt: currentDt:withDate(year: next:getYear(), month: next:getMonth(), day: next:getDay());
				liveReadoutEm:emit(value: 'Selected: ' . currentDt:formatDate() . ' ' . currentDt:formatTime());
			}
		);

		local TimeDropdown is timeDrop12: TimeDropdown(
			value: currentDt,
			use24Hour: false,
			showSeconds: false,
			tooltip: 'Select a 12-hour time',
			onChange: local Function(DateTime is next){
				currentDt: currentDt:withTime(hour: next:getHour(), minute: next:getMinute(), second: next:getSecond());
				liveReadoutEm:emit(value: 'Selected: ' . currentDt:formatDate() . ' ' . currentDt:formatTime());
			}
		);

		local TimeDropdown is timeDrop24: TimeDropdown(
			value: currentDt,
			use24Hour: true,
			showSeconds: true,
			tooltip: 'Select a 24-hour time with seconds',
			onChange: local Function(DateTime is next){
				currentDt: currentDt:withTime(hour: next:getHour(), minute: next:getMinute(), second: next:getSecond());
				liveReadoutEm:emit(value: 'Selected: ' . currentDt:formatDate() . ' ' . currentDt:formatTime());
			}
		);

		local TextEmitter is calEm: TextEmitter(initial: 'DateSelector: ' . currentDt:formatDate());
		local TextEmitter is freeCalEm: TextEmitter(initial: 'Unconstrained (±100y): ' . currentDt:formatDate());
		local TextEmitter is linEm: TextEmitter(initial: 'Linear: ' . currentDt:formatDate());
		local TextEmitter is t12Em: TextEmitter(initial: '12h: ' . currentDt:formatTime12(includeSeconds: false));
		local TextEmitter is t24Em: TextEmitter(initial: '24h: ' . currentDt:formatTime());

		ScrollView(
			child: Padding(
				all: 12.0,
				child: Column(
					gapPt: 12.0,
					children: Array([
						Label(text: 'Date & Time Pickers', sizeMultiplier: 1.25, bold: true),
						Label(text: 'Calendar DateSelector (with 4x3 month & ScrollView year), LinearDateSelector, TimeSelector, and DateDropdown / TimeDropdown with limits and FillStyle highlights.', muted: true),
						Label(text: 'Dropdown Pickers', bold: true),
						Panel(
							paddingPt: 10.0,
							child: FlowH(
								mainGapPt: 16.0,
								crossGapPt: 16.0,
								children: Array([
									Column(gapPt: 4.0, children: Array([Label(text: 'DateDropdown', sizeMultiplier: 0.9, muted: true), dateDrop])),
									Column(gapPt: 4.0, children: Array([Label(text: 'DateDropdown (Linear)', sizeMultiplier: 0.9, muted: true), linearDateDrop])),
									Column(gapPt: 4.0, children: Array([Label(text: 'TimeDropdown (12h)', sizeMultiplier: 0.9, muted: true), timeDrop12])),
									Column(gapPt: 4.0, children: Array([Label(text: 'TimeDropdown (24h + sec)', sizeMultiplier: 0.9, muted: true), timeDrop24]))
								])
							)
						),
						Label(text: liveReadoutEm, bold: true),
						Label(text: 'Inline Selectors', bold: true),
						FlowH(
							mainGapPt: 16.0,
							crossGapPt: 16.0,
							children: Array([
								Panel(
									paddingPt: 8.0,
									child: Column(
										gapPt: 6.0,
										children: Array([
											Label(text: calEm, sizeMultiplier: 0.9, muted: true),
											DateSelector(
												value: currentDt,
												minDate: minLim,
												maxDate: maxLim,
												highlightedDates: highlights,
												highlightFill: hlFill,
												allowMonthSelect: true,
												allowYearSelect: true,
												tooltip: 'Inline calendar selector (click month or year to switch)',
												onChange: local Function(DateTime is next){
													calEm:emit(value: 'DateSelector: ' . next:formatDate());
													dateDrop:setValue(next: next);
												}
											)
										])
									)
								),
								Panel(
									paddingPt: 8.0,
									child: Column(
										gapPt: 6.0,
										children: Array([
											Label(text: freeCalEm, sizeMultiplier: 0.9, muted: true),
											DateSelector(
												value: currentDt,
												highlightedDates: highlights,
												highlightFill: hlFill,
												allowMonthSelect: true,
												allowYearSelect: true,
												tooltip: 'Default ±100 year range (click month or year)',
												onChange: local Function(DateTime is next){
													freeCalEm:emit(value: 'Unconstrained (±100y): ' . next:formatDate());
												}
											)
										])
									)
								),
								Panel(
									paddingPt: 8.0,
									child: Column(
										gapPt: 6.0,
										children: Array([
											Label(text: linEm, sizeMultiplier: 0.9, muted: true),
											LinearDateSelector(
												value: currentDt,
												minDate: minLim,
												maxDate: maxLim,
												highlightedDates: highlights,
												highlightFill: hlFill,
												tooltip: 'Inline linear date stepper',
												onChange: local Function(DateTime is next){
													linEm:emit(value: 'Linear: ' . next:formatDate());
													linearDateDrop:setValue(next: next);
												}
											)
										])
									)
								),
								Panel(
									paddingPt: 8.0,
									child: Column(
										gapPt: 6.0,
										children: Array([
											Label(text: t12Em, sizeMultiplier: 0.9, muted: true),
											TimeSelector(
												value: currentDt,
												use24Hour: false,
												showSeconds: false,
												tooltip: '12-hour time stepper',
												onChange: local Function(DateTime is next){
													t12Em:emit(value: '12h: ' . next:formatTime12(includeSeconds: false));
													timeDrop12:setValue(next: next);
												}
											)
										])
									)
								),
								Panel(
									paddingPt: 8.0,
									child: Column(
										gapPt: 6.0,
										children: Array([
											Label(text: t24Em, sizeMultiplier: 0.9, muted: true),
											TimeSelector(
												value: currentDt,
												use24Hour: true,
												showSeconds: true,
												tooltip: '24-hour time stepper with seconds',
												onChange: local Function(DateTime is next){
													t24Em:emit(value: '24h: ' . next:formatTime());
													timeDrop24:setValue(next: next);
												}
											)
										])
									)
								)
							])
						)
					])
				)
			),
			showEndCaps: true,
			showJumpButtons: true
		)
	}
}
