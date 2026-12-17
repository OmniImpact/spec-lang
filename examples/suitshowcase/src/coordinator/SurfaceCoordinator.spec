#! Package suitshowcase:coordinator
#! Sub-Coordinator owning the Surface & Container gallery page state.

Class of ISurfaceCoordinator is SurfaceCoordinator{
	replace [String] is namespace: ['suitshowcase', 'coordinator'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', [EnumEmitter, TextEmitter]],
		['base', 'fabric', Color],
		['base', 'scrap', TabEdge],
		['suitshowcase', 'coordinator', 'interfaces', ISurfaceCoordinator]
	];

	Function is onRedraw: local Function(){};

	local EnumEmitter of TabEdge is tabEdgeEm: (initial: TabEdge:TOP);
	local TextEmitter is inlineRouteEm: (initial: 'one');
	local TextEmitter is ddStatusEm: (initial: 'Select an option, color, or menu item');
	local Array of TabEdge is tabEdges: Array([TabEdge:TOP, TabEdge:BOTTOM, TabEdge:LEFT, TabEdge:RIGHT]);
	local Array of String is routeHistory: Array(['one']);

	replace Function of EnumEmitter of TabEdge is tabEdge(){ return tabEdgeEm; }
	replace Function of TextEmitter is inlineRoute(){ return inlineRouteEm; }
	replace Function of TextEmitter is dropdownStatusText(){ return ddStatusEm; }

	replace Function is onSectionChanged(Int is _idx){
		onRedraw();
	}

	replace Function is onTabChanged(Int is _idx){
		onRedraw();
	}

	replace Function is selectTabEdge(Int is idx){
		if { idx >= 0 && idx < tabEdges:length() } then {
			tabEdgeEm:emit(value: tabEdges:get(index: idx));
			onRedraw();
		}
	}

	replace Function is goRouteOne(){
		routeHistory: Array(['one']);
		inlineRouteEm:emit(value: 'one');
		onRedraw();
	}

	replace Function is goRouteTwo(){
		routeHistory:add(item: 'two');
		inlineRouteEm:emit(value: 'two');
		onRedraw();
	}

	replace Function is goRouteThree(){
		routeHistory:add(item: 'three');
		inlineRouteEm:emit(value: 'three');
		onRedraw();
	}

	replace Function is popRoute(){
		if { routeHistory:length() > 1 } then {
			routeHistory:removeAt(index: routeHistory:length() - 1);
			inlineRouteEm:emit(value: routeHistory:get(index: routeHistory:length() - 1));
			onRedraw();
		}
	}

	replace Function is onSelectDropdown(Int is idx){
		ddStatusEm:emit(value: "Selected option #{{idx}}");
	}

	replace Function is onColorDropdown(Color is nextCol){
		ddStatusEm:emit(value: "Picked color: {{nextCol:toHexAlpha()}}");
	}

	replace Function is onMenuDropdown(Int is idx){
		ddStatusEm:emit(value: "Menu action #{{idx}}");
	}
}
