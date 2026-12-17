#! Package suitshowcase:view
#! Date & Time showcase view: DateSelector, TimeSelector (12h/24h, seconds), DateDropdown, and TimeDropdown.

Class of SuitView is DateTimeView{
	replace [String] is namespace: ['suitshowcase', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'stitch', SuitView],
		['suitshowcase', 'util', ShowcaseIcons],
		['suitshowcase', 'coordinator', 'interfaces', IDateTimeCoordinator]
	];

	held Function of Node is buildDropdownsSection(IDateTimeCoordinator is coord){
		Panel(
			paddingPt: 10.0,
			child: FlowH(
				mainGapPt: 16.0,
				crossGapPt: 16.0,
				children: Array([
					Column(gapPt: 4.0, children: Array([
						Label(text: 'DateDropdown', sizeMultiplier: 0.9, muted: true),
						DateDropdown(
							value: coord:initialDateTime(),
							minDate: coord:minDate(),
							maxDate: coord:maxDate(),
							highlightedDates: coord:highlightedDates(),
							highlightFill: coord:highlightFill(),
							iconSvg: ShowcaseIcons:CALENDAR_SVG,
							tooltip: 'Select a date',
							onChange: coord:onDateDropdownChange
						)
					])),
					Column(gapPt: 4.0, children: Array([
						Label(text: 'DateDropdown (Linear)', sizeMultiplier: 0.9, muted: true),
						DateDropdown(
							value: coord:initialDateTime(),
							linear: true,
							minDate: coord:minDate(),
							maxDate: coord:maxDate(),
							highlightedDates: coord:highlightedDates(),
							highlightFill: coord:highlightFill(),
							tooltip: 'Select a date (linear stepper)',
							onChange: coord:onDateDropdownChange
						)
					])),
					Column(gapPt: 4.0, children: Array([
						Label(text: 'TimeDropdown (12h)', sizeMultiplier: 0.9, muted: true),
						TimeDropdown(
							value: coord:initialDateTime(),
							use24Hour: false,
							showSeconds: false,
							tooltip: 'Select a 12-hour time',
							onChange: coord:onTime12DropdownChange
						)
					])),
					Column(gapPt: 4.0, children: Array([
						Label(text: 'TimeDropdown (24h + sec)', sizeMultiplier: 0.9, muted: true),
						TimeDropdown(
							value: coord:initialDateTime(),
							use24Hour: true,
							showSeconds: true,
							tooltip: 'Select a 24-hour time with seconds',
							onChange: coord:onTime24DropdownChange
						)
					]))
				])
			)
		)
	}

	held Function of Node is buildInlineSelectorsSection(IDateTimeCoordinator is coord){
		FlowH(
			mainGapPt: 16.0,
			crossGapPt: 16.0,
			children: Array([
				Panel(
					paddingPt: 8.0,
					child: Column(
						gapPt: 6.0,
						children: Array([
							Label(text: coord:calReadout(), sizeMultiplier: 0.9, muted: true),
							DateSelector(
								value: coord:initialDateTime(),
								minDate: coord:minDate(),
								maxDate: coord:maxDate(),
								highlightedDates: coord:highlightedDates(),
								highlightFill: coord:highlightFill(),
								allowMonthSelect: true,
								allowYearSelect: true,
								tooltip: 'Inline calendar selector (click month or year to switch)',
								onChange: coord:onCalChange
							)
						])
					)
				),
				Panel(
					paddingPt: 8.0,
					child: Column(
						gapPt: 6.0,
						children: Array([
							Label(text: coord:freeCalReadout(), sizeMultiplier: 0.9, muted: true),
							DateSelector(
								value: coord:initialDateTime(),
								highlightedDates: coord:highlightedDates(),
								highlightFill: coord:highlightFill(),
								allowMonthSelect: true,
								allowYearSelect: true,
								tooltip: 'Default ±100 year range (click month or year)',
								onChange: coord:onFreeCalChange
							)
						])
					)
				),
				Panel(
					paddingPt: 8.0,
					child: Column(
						gapPt: 6.0,
						children: Array([
							Label(text: coord:linearReadout(), sizeMultiplier: 0.9, muted: true),
							LinearDateSelector(
								value: coord:initialDateTime(),
								minDate: coord:minDate(),
								maxDate: coord:maxDate(),
								highlightedDates: coord:highlightedDates(),
								highlightFill: coord:highlightFill(),
								tooltip: 'Inline linear date stepper',
								onChange: coord:onLinearCalChange
							)
						])
					)
				),
				Panel(
					paddingPt: 8.0,
					child: Column(
						gapPt: 6.0,
						children: Array([
							Label(text: coord:time12Readout(), sizeMultiplier: 0.9, muted: true),
							TimeSelector(
								value: coord:initialDateTime(),
								use24Hour: false,
								showSeconds: false,
								tooltip: '12-hour time stepper',
								onChange: coord:onTime12Change
							)
						])
					)
				),
				Panel(
					paddingPt: 8.0,
					child: Column(
						gapPt: 6.0,
						children: Array([
							Label(text: coord:time24Readout(), sizeMultiplier: 0.9, muted: true),
							TimeSelector(
								value: coord:initialDateTime(),
								use24Hour: true,
								showSeconds: true,
								tooltip: '24-hour time stepper with seconds',
								onChange: coord:onTime24Change
							)
						])
					)
				)
			])
		)
	}

	held Function of Node is build(IDateTimeCoordinator is coord){
		ScrollView(
			child: Padding(
				all: 12.0,
				child: Column(
					gapPt: 12.0,
					children: Array([
						Label(text: 'Date & Time Pickers', sizeMultiplier: 1.25, bold: true),
						Label(text: 'Calendar DateSelector (with 4x3 month & ScrollView year), LinearDateSelector, TimeSelector, and DateDropdown / TimeDropdown with limits and FillStyle highlights.', muted: true),
						Label(text: 'Dropdown Pickers', bold: true),
						DateTimeView:buildDropdownsSection(coord: coord),
						Label(text: coord:liveReadout(), bold: true),
						Label(text: 'Inline Selectors', bold: true),
						DateTimeView:buildInlineSelectorsSection(coord: coord)
					])
				)
			),
			showEndCaps: true,
			showJumpButtons: true
		)
	}
}
