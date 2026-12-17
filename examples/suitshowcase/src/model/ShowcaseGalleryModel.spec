#! Package suitshowcase:model
#! Pure domain state and formatting helpers for Suit Showcase gallery pages.

Class is ShowcaseGalleryModel{
	replace [String] is namespace: ['suitshowcase', 'model'];

	merge [[String]] is using: [
		['base', 'sys', DateTime],
		['base', 'sys', as DateTime()],
		['base', 'struct', Array]
	];

	local DateTime is currentDt: DateTime:now();
	local DateTime is minDateLim: DateTime:now();
	local DateTime is maxDateLim: DateTime:now();
	local Array of DateTime is highlightedDates: Array();

	replace Function is init(){
		minDateLim: currentDt:addDays(days: -45);
		maxDateLim: currentDt:addDays(days: 45);
		highlightedDates: Array([
			currentDt:addDays(days: -2),
			currentDt:addDays(days: 2),
			currentDt:addDays(days: 5)
		]);
	}

	local Boolean is cfgLinear: false;
	local Boolean is cfgCompact: false;
	local Boolean is cfgAlpha: true;
	local Boolean is cfgCurrent: true;

	local String is editorDocText: "#! Spec syntax highlighting demo\nClass is Greeter{\n\tString is name: 'World';\n\tInt is count: 42;\n\n\tFunction is greet(){\n\t\t# Print a greeting\n\t\tlocal String is msg: 'Hello, ' . :name;\n\t}\n}\n";
	local Array of String is editorLanguages: Array(['spec', 'json', 'python', 'c', 'markdown', 'plain']);

	local Array of String is listBaseItems: Array([
		'Alpha Component',
		'Beta Renderer',
		'Gamma Shader',
		'Delta Compositor',
		'Epsilon Layout',
		'Zeta Typography',
		'Eta Vector Cache',
		'Theta Event Bus'
	]);
	local Array of String is listReorderItems: Array([
		'1. Load Assets',
		'2. Build Theme',
		'3. Measure Tree',
		'4. Arrange Bounds',
		'5. Paint Layers',
		'6. Present Frame'
	]);

	## Returns the active [DateTime] selection.
	Function of DateTime is getDateTime(){ return currentDt; }

	## Returns the minimum selectable [DateTime] bound.
	Function of DateTime is getMinDate(){ return minDateLim; }

	## Returns the maximum selectable [DateTime] bound.
	Function of DateTime is getMaxDate(){ return maxDateLim; }

	## Returns the highlighted [DateTime] list.
	Function of Array of DateTime is getHighlightedDates(){ return highlightedDates; }

	## Updates the date portion of [currentDt] from [next].
	Function is updateDate(DateTime is next){
		currentDt: currentDt:withDate(year: next:getYear(), month: next:getMonth(), day: next:getDay());
	}

	## Updates the time portion of [currentDt] from [next].
	Function is updateTime(DateTime is next){
		currentDt: currentDt:withTime(hour: next:getHour(), minute: next:getMinute(), second: next:getSecond());
	}

	## Formats the combined live date/time readout string.
	Function of String is formatLiveReadout(){
		return "Selected: {{currentDt:formatDate()}} {{currentDt:formatTime()}}";
	}

	## Returns whether the configurable color picker uses linear mode.
	Function of Boolean is isColorLinear(){ return cfgLinear; }

	## Sets linear mode for the configurable color picker.
	Function is setColorLinear(Boolean is next){ cfgLinear: next; }

	## Returns whether the configurable color picker uses compact mode.
	Function of Boolean is isColorCompact(){ return cfgCompact; }

	## Sets compact mode for the configurable color picker.
	Function is setColorCompact(Boolean is next){ cfgCompact: next; }

	## Returns whether the configurable color picker shows the alpha channel.
	Function of Boolean is isColorAlpha(){ return cfgAlpha; }

	## Sets alpha visibility for the configurable color picker.
	Function is setColorAlpha(Boolean is next){ cfgAlpha: next; }

	## Returns whether the configurable color picker shows the current swatch.
	Function of Boolean is isColorCurrent(){ return cfgCurrent; }

	## Sets current-swatch visibility for the configurable color picker.
	Function is setColorCurrent(Boolean is next){ cfgCurrent: next; }

	## Returns the initial code editor document text.
	Function of String is getEditorDocText(){ return editorDocText; }

	## Returns the available code editor syntax languages.
	Function of Array of String is getEditorLanguages(){ return editorLanguages; }

	## Returns the language at [idx], or the first language if out of bounds.
	Function of String is editorLanguageAt(Int is idx){
		if { idx >= 0 && idx < editorLanguages:length() } then {
			return editorLanguages:get(index: idx);
		}
		return editorLanguages:get(index: 0);
	}

	## Returns the standard selectable ListView items.
	Function of Array of String is getListBaseItems(){ return listBaseItems; }

	## Returns the reorderable ListView items.
	Function of Array of String is getListReorderItems(){ return listReorderItems; }

	## Returns the base list item label at [idx], or empty string if out of bounds.
	Function of String is listBaseItemAt(Int is idx){
		if { idx >= 0 && idx < listBaseItems:length() } then {
			return listBaseItems:get(index: idx);
		}
		return '';
	}
}
