#! Package suitshowcase:coordinator
#! Sub-Coordinator owning the Bars, Tabs & Menus gallery page state.

Class of IBarsCoordinator is BarsCoordinator{
	replace [String] is namespace: ['suitshowcase', 'coordinator'];

	merge [[String]] is using: [
		['base', 'signal', TextEmitter],
		['suitshowcase', 'util', ShowcaseStrings],
		['suitshowcase', 'coordinator', 'interfaces', IBarsCoordinator]
	];

	local TextEmitter is statusEm: (initial: ShowcaseStrings:DEFAULT_BARS_STATUS);
	local Boolean is gridShown: true;
	local Boolean is snapEnabled: false;

	replace Function of TextEmitter is statusText(){ return statusEm; }

	replace Function is onRunClick(){
		statusEm:emit(value: 'Bar embedded Run clicked');
	}

	replace Function is onEmbeddedSwitch(Boolean is next){
		local String is state: if({ next }, { 'ON' }, { 'OFF' });
		statusEm:emit(value: "Bar embedded Switch: {{state}}");
	}

	replace Function is onFileNew(){
		statusEm:emit(value: 'Demo Menu: File -> New');
	}

	replace Function is onUndo(){
		statusEm:emit(value: 'MenuBar Action: Undo (Ctrl+Z)');
	}

	replace Function is onExportPng(){
		statusEm:emit(value: 'Demo Menu: Export PNG');
	}

	replace Function is onExportSvg(){
		statusEm:emit(value: 'Demo Menu: Export SVG');
	}

	replace Function is onToggleGrid(){
		gridShown: !gridShown;
		local String is state: if({ gridShown }, { 'ON' }, { 'OFF' });
		statusEm:emit(value: "MenuBar Toggle: Show Grid = {{state}}");
	}

	replace Function is onToggleSnap(){
		snapEnabled: !snapEnabled;
		local String is state: if({ snapEnabled }, { 'ON' }, { 'OFF' });
		statusEm:emit(value: "MenuBar Toggle: Snap = {{state}}");
	}

	replace Function is onZoom100(){
		statusEm:emit(value: 'MenuBar Radio: 100% Zoom');
	}

	replace Function is onZoom150(){
		statusEm:emit(value: 'MenuBar Radio: 150% Zoom');
	}

	replace Function is onTabSelect(Int is idx){
		statusEm:emit(value: "Standalone TabBar: Tab {{idx}}");
	}

	replace Function is onOverflowTabSelect(Int is idx){
		statusEm:emit(value: "Overflow TabBar: Tab {{idx}}");
	}

	replace Function is onFileMenuSelect(Int is idx){
		statusEm:emit(value: "File menu item #{{idx}}");
	}

	replace Function is onDensitySelect(Int is idx){
		statusEm:emit(value: "Density: #{{idx}}");
	}
}
