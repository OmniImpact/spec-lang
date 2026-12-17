#! Package suitshowcase:coordinator
#! Sub-Coordinator owning the Color Pickers gallery page state and emitters.

Class of IColorsCoordinator is ColorsCoordinator{
	replace [String] is namespace: ['suitshowcase', 'coordinator'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', [BoolEmitter, IntEmitter, TextEmitter]],
		['base', 'fabric', Color],
		['suitshowcase', 'model', ShowcaseGalleryModel],
		['suitshowcase', 'coordinator', 'interfaces', IColorsCoordinator]
	];

	ShowcaseGalleryModel is model: ();
	Function is onRedraw: local Function(){};

	local TextEmitter is configStatusEm: (initial: 'Selected: #64B4FFDC');
	local BoolEmitter is linearEm: (initial: false);
	local BoolEmitter is compactEm: (initial: false);
	local BoolEmitter is alphaEm: (initial: true);
	local BoolEmitter is currentEm: (initial: true);
	local Color is initCol: (r: 100, g: 180, b: 255, a: 220);
	local IntEmitter is selectedColorEm: (initial: 0);
	local IntEmitter is committedColorEm: (initial: 0, replay: 0);

	replace Function is init(ShowcaseGalleryModel is model: (), Function is onRedraw: local Function(){}){
		:model: model;
		:onRedraw: onRedraw;
		selectedColorEm:emit(value: initCol:toArgb());
	}

	replace Function of TextEmitter is configStatusText(){ return configStatusEm; }
	replace Function of BoolEmitter is linear(){ return linearEm; }
	replace Function of BoolEmitter is compact(){ return compactEm; }
	replace Function of BoolEmitter is showAlpha(){ return alphaEm; }
	replace Function of BoolEmitter is hasCurrent(){ return currentEm; }
	replace Function of IntEmitter is selectedColorInt(){ return selectedColorEm; }
	replace Function of IntEmitter is committedColorInt(){ return committedColorEm; }
	replace Function of Color is initialColor(){ return initCol; }

	replace Function of Array of Color is initialHistoryColors(){
		return Array([
			Color(r: 20, g: 23, b: 33),
			Color(r: 66, g: 133, b: 244),
			Color(r: 76, g: 175, b: 80),
			Color(r: 239, g: 83, b: 80),
			Color(r: 255, g: 193, b: 7)
		]);
	}

	local Function of String is formatHex(Color is c){
		return if({ model:isColorAlpha() }, { c:toHexAlpha() }, { c:toHex() });
	}

	replace Function is setLinear(Boolean is next){
		model:setColorLinear(next: next);
		linearEm:emit(value: next);
		onRedraw();
	}

	replace Function is setCompact(Boolean is next){
		model:setColorCompact(next: next);
		compactEm:emit(value: next);
		onRedraw();
	}

	replace Function is setShowAlpha(Boolean is next){
		model:setColorAlpha(next: next);
		alphaEm:emit(value: next);
		onRedraw();
	}

	replace Function is setHasCurrent(Boolean is next){
		model:setColorCurrent(next: next);
		currentEm:emit(value: next);
		onRedraw();
	}

	replace Function is onSelectorChange(Color is next){
		selectedColorEm:emit(value: next:toArgb());
		configStatusEm:emit(value: "Selected: {{formatHex(c: next)}}");
	}

	replace Function is onSelectorCommit(Color is next){
		selectedColorEm:emit(value: next:toArgb());
		committedColorEm:emit(value: next:toArgb());
		onRedraw();
	}

	replace Function is onDropdownChange(Color is next){
		selectedColorEm:emit(value: next:toArgb());
		configStatusEm:emit(value: "Dropdown: {{formatHex(c: next)}}");
	}

	replace Function is onHistorySelect(Color is next){
		selectedColorEm:emit(value: next:toArgb());
		configStatusEm:emit(value: "History: {{formatHex(c: next)}}");
	}
}
