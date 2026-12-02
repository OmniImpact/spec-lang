#! Package suitshowcase:view
#! Date & Time showcase view: DateSelector, TimeSelector (12h/24h, seconds), DateDropdown, and TimeDropdown.

Class is DateTimeView{
	replace [String] is namespace: ['suitshowcase', 'view'];

	merge [[String]] is using: [
		['base', 'sys', DateTime],
		['base', 'sys', as DateTime()],
		['base', 'struct', Array],
		['base', 'fabric', [Color, SolidFill]],
		['base', 'suit', 'layout', [Node, Row, Column, FlowH, Padding]],
		['base', 'scrap', [Label, Panel, ScrollView, DateSelector, LinearDateSelector, TimeSelector, DateDropdown, TimeDropdown]],
		['suitshowcase', 'util', ShowcaseIcons],
		['suitshowcase', 'viewmodel', ShowcaseViewModel]
	];

	held Function of Node is build(ShowcaseViewModel is vm){
		local DateTime is currentDt: DateTime:now();
		local Array of DateTime is highlights: Array([
			currentDt:addDays(days: -2),
			currentDt:addDays(days: 2),
			currentDt:addDays(days: 5)
		]);
		local SolidFill is hlFill: SolidFill(colorA: Color(r: 66, g: 133, b: 244, a: 85));
		local DateTime is minLim: currentDt:addDays(days: -45);
		local DateTime is maxLim: currentDt:addDays(days: 45);
		local Label is liveReadout: Label(
			text: 'Selected: ' . currentDt:formatDate() . ' ' . currentDt:formatTime(),
			bold: true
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
				liveReadout:setText(next: 'Selected: ' . currentDt:formatDate() . ' ' . currentDt:formatTime());
				vm:requestRedraw();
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
				liveReadout:setText(next: 'Selected: ' . currentDt:formatDate() . ' ' . currentDt:formatTime());
				vm:requestRedraw();
			}
		);

		local TimeDropdown is timeDrop12: TimeDropdown(
			value: currentDt,
			use24Hour: false,
			showSeconds: false,
			tooltip: 'Select a 12-hour time',
			onChange: local Function(DateTime is next){
				currentDt: currentDt:withTime(hour: next:getHour(), minute: next:getMinute(), second: next:getSecond());
				liveReadout:setText(next: 'Selected: ' . currentDt:formatDate() . ' ' . currentDt:formatTime());
				vm:requestRedraw();
			}
		);

		local TimeDropdown is timeDrop24: TimeDropdown(
			value: currentDt,
			use24Hour: true,
			showSeconds: true,
			tooltip: 'Select a 24-hour time with seconds',
			onChange: local Function(DateTime is next){
				currentDt: currentDt:withTime(hour: next:getHour(), minute: next:getMinute(), second: next:getSecond());
				liveReadout:setText(next: 'Selected: ' . currentDt:formatDate() . ' ' . currentDt:formatTime());
				vm:requestRedraw();
			}
		);

		local Label is calLbl: Label(text: 'DateSelector: ' . currentDt:formatDate(), sizeMultiplier: 0.9, muted: true);
		local Label is freeCalLbl: Label(text: 'Unconstrained (±100y): ' . currentDt:formatDate(), sizeMultiplier: 0.9, muted: true);
		local Label is linLbl: Label(text: 'Linear: ' . currentDt:formatDate(), sizeMultiplier: 0.9, muted: true);
		local Label is t12Lbl: Label(text: '12h: ' . currentDt:formatTime12(includeSeconds: false), sizeMultiplier: 0.9, muted: true);
		local Label is t24Lbl: Label(text: '24h: ' . currentDt:formatTime(), sizeMultiplier: 0.9, muted: true);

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
						liveReadout,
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
											calLbl,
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
													calLbl:setText(next: 'DateSelector: ' . next:formatDate());
													dateDrop:setValue(next: next);
													vm:requestRedraw();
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
											freeCalLbl,
											DateSelector(
												value: currentDt,
												highlightedDates: highlights,
												highlightFill: hlFill,
												allowMonthSelect: true,
												allowYearSelect: true,
												tooltip: 'Default ±100 year range (click month or year)',
												onChange: local Function(DateTime is next){
													freeCalLbl:setText(next: 'Unconstrained (±100y): ' . next:formatDate());
													vm:requestRedraw();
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
											linLbl,
											LinearDateSelector(
												value: currentDt,
												minDate: minLim,
												maxDate: maxLim,
												highlightedDates: highlights,
												highlightFill: hlFill,
												tooltip: 'Inline linear date stepper',
												onChange: local Function(DateTime is next){
													linLbl:setText(next: 'Linear: ' . next:formatDate());
													linearDateDrop:setValue(next: next);
													vm:requestRedraw();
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
											t12Lbl,
											TimeSelector(
												value: currentDt,
												use24Hour: false,
												showSeconds: false,
												tooltip: '12-hour time stepper',
												onChange: local Function(DateTime is next){
													t12Lbl:setText(next: '12h: ' . next:formatTime12(includeSeconds: false));
													timeDrop12:setValue(next: next);
													vm:requestRedraw();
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
											t24Lbl,
											TimeSelector(
												value: currentDt,
												use24Hour: true,
												showSeconds: true,
												tooltip: '24-hour time stepper with seconds',
												onChange: local Function(DateTime is next){
													t24Lbl:setText(next: '24h: ' . next:formatTime());
													timeDrop24:setValue(next: next);
													vm:requestRedraw();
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
