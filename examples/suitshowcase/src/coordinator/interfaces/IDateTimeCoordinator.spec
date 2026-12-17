#! Package suitshowcase:coordinator:interfaces
#! Cohesive CIMV interface hoisted into [DateTimeView].

Interface is IDateTimeCoordinator{
	replace [String] is namespace: ['suitshowcase', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'sys', DateTime],
		['base', 'struct', Array],
		['base', 'signal', TextEmitter],
		['base', 'fabric', FillStyle]
	];

	## Returns the initial [DateTime] selection.
	Function of DateTime is initialDateTime();

	## Returns the minimum selectable [DateTime] bound.
	Function of DateTime is minDate();

	## Returns the maximum selectable [DateTime] bound.
	Function of DateTime is maxDate();

	## Returns the highlighted [DateTime] array.
	Function of Array of DateTime is highlightedDates();

	## Returns the highlight [FillStyle] for calendar pickers.
	Function of FillStyle is highlightFill();

	## Returns the reactive combined live readout emitter.
	Function of TextEmitter is liveReadout();

	## Returns the reactive calendar selector readout emitter.
	Function of TextEmitter is calReadout();

	## Returns the reactive unconstrained calendar readout emitter.
	Function of TextEmitter is freeCalReadout();

	## Returns the reactive linear date selector readout emitter.
	Function of TextEmitter is linearReadout();

	## Returns the reactive 12-hour time selector readout emitter.
	Function of TextEmitter is time12Readout();

	## Returns the reactive 24-hour time selector readout emitter.
	Function of TextEmitter is time24Readout();

	## Handles date dropdown changes.
	Function is onDateDropdownChange(DateTime is next);

	## Handles 12-hour time dropdown changes.
	Function is onTime12DropdownChange(DateTime is next);

	## Handles 24-hour time dropdown changes.
	Function is onTime24DropdownChange(DateTime is next);

	## Handles inline calendar selector changes.
	Function is onCalChange(DateTime is next);

	## Handles unconstrained calendar selector changes.
	Function is onFreeCalChange(DateTime is next);

	## Handles inline linear date selector changes.
	Function is onLinearCalChange(DateTime is next);

	## Handles inline 12-hour time selector changes.
	Function is onTime12Change(DateTime is next);

	## Handles inline 24-hour time selector changes.
	Function is onTime24Change(DateTime is next);
}
