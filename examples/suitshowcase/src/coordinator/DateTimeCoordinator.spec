#! Package suitshowcase:coordinator
#! Sub-Coordinator owning the Date & Time gallery page state and formatted readouts.

Class of IDateTimeCoordinator is DateTimeCoordinator{
	replace [String] is namespace: ['suitshowcase', 'coordinator'];

	merge [[String]] is using: [
		['base', 'sys', DateTime],
		['base', 'struct', Array],
		['base', 'signal', TextEmitter],
		['base', 'fabric', [Color, FillStyle, SolidFill]],
		['suitshowcase', 'model', ShowcaseGalleryModel],
		['suitshowcase', 'coordinator', 'interfaces', IDateTimeCoordinator]
	];

	ShowcaseGalleryModel is model: ();

	local SolidFill is hlFill: (colorA: Color(r: 66, g: 133, b: 244, a: 85));
	local TextEmitter is liveReadoutEm: (initial: '');
	local TextEmitter is calEm: (initial: '');
	local TextEmitter is freeCalEm: (initial: '');
	local TextEmitter is linEm: (initial: '');
	local TextEmitter is t12Em: (initial: '');
	local TextEmitter is t24Em: (initial: '');

	replace Function is init(ShowcaseGalleryModel is model){
		:model: model;
		local DateTime is dt: model:getDateTime();
		liveReadoutEm:emit(value: model:formatLiveReadout());
		calEm:emit(value: "DateSelector: {{dt:formatDate()}}");
		freeCalEm:emit(value: "Unconstrained (±100y): {{dt:formatDate()}}");
		linEm:emit(value: "Linear: {{dt:formatDate()}}");
		t12Em:emit(value: "12h: {{dt:formatTime12(includeSeconds: false)}}");
		t24Em:emit(value: "24h: {{dt:formatTime()}}");
	}

	replace Function of DateTime is initialDateTime(){ return model:getDateTime(); }
	replace Function of DateTime is minDate(){ return model:getMinDate(); }
	replace Function of DateTime is maxDate(){ return model:getMaxDate(); }
	replace Function of Array of DateTime is highlightedDates(){ return model:getHighlightedDates(); }
	replace Function of FillStyle is highlightFill(){ return hlFill; }

	replace Function of TextEmitter is liveReadout(){ return liveReadoutEm; }
	replace Function of TextEmitter is calReadout(){ return calEm; }
	replace Function of TextEmitter is freeCalReadout(){ return freeCalEm; }
	replace Function of TextEmitter is linearReadout(){ return linEm; }
	replace Function of TextEmitter is time12Readout(){ return t12Em; }
	replace Function of TextEmitter is time24Readout(){ return t24Em; }

	replace Function is onDateDropdownChange(DateTime is next){
		model:updateDate(next: next);
		liveReadoutEm:emit(value: model:formatLiveReadout());
	}

	replace Function is onTime12DropdownChange(DateTime is next){
		model:updateTime(next: next);
		liveReadoutEm:emit(value: model:formatLiveReadout());
	}

	replace Function is onTime24DropdownChange(DateTime is next){
		model:updateTime(next: next);
		liveReadoutEm:emit(value: model:formatLiveReadout());
	}

	replace Function is onCalChange(DateTime is next){
		calEm:emit(value: "DateSelector: {{next:formatDate()}}");
	}

	replace Function is onFreeCalChange(DateTime is next){
		freeCalEm:emit(value: "Unconstrained (±100y): {{next:formatDate()}}");
	}

	replace Function is onLinearCalChange(DateTime is next){
		linEm:emit(value: "Linear: {{next:formatDate()}}");
	}

	replace Function is onTime12Change(DateTime is next){
		t12Em:emit(value: "12h: {{next:formatTime12(includeSeconds: false)}}");
	}

	replace Function is onTime24Change(DateTime is next){
		t24Em:emit(value: "24h: {{next:formatTime()}}");
	}
}
