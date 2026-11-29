#! Package suitshowcase:view
#! Showcase page for TextInput, DecoratedTextInput, and Switch controls.

Class is InputsPageView{
	replace [String] is namespace: ['suitshowcase', 'view'];

	replace [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', TextEmitter],
		['base', 'sew', SewNode],
		['base', 'sew', Row],
		['base', 'fabric', TextStyle],
		['base', 'scrap', Frame],
		['base', 'scrap', Label],
		['base', 'scrap', Switch],
		['base', 'scrap', Checkbox],
		['base', 'scrap', RadioButton],
		['base', 'scrap', RadioGroup],
		['base', 'scrap', Accordion],
		['base', 'scrap', TextInput],
		['base', 'scrap', DecoratedTextInput],
		['base', 'scrap', NumberInput],
		['base', 'scrap', TextArea],
		['base', 'scrap', SectionV],
		['base', 'scrap', SectionH],
		['base', 'scrap', 'text', TextScrap],
		['suitshowcase', 'viewmodel', ShowcaseViewModel]
	];

	ShowcaseViewModel is vm: ShowcaseViewModel();
	DecoratedTextInput is stepperInput: DecoratedTextInput();
	Switch is swA: Switch();
	Switch is swB: Switch();
	TextEmitter is echoLabel: TextEmitter(initial: '');
	TextEmitter is toggleStatus: TextEmitter(initial: 'Radio: Medium | Checkboxes: Auto-save');

	replace Function is init(ShowcaseViewModel is vm){
		:vm: vm;
	}

	Function of SewNode is build(){
		echoLabel:emit(value: 'Text: ' . vm:sampleInputText:current() . ' | Stepper: ' . (vm:stepperVal as String));

		local TextInput is textBox: TextInput(
			text: vm:sampleInputText:current(),
			placeholder: 'Type here...',
			minWidthPt: 180.0,
			tooltip: 'Supports Left/Right/Home/End cursor navigation and horizontal scrolling',
			onChange: local Function(String is next){
				vm:sampleInputText:emit(value: next);
				echoLabel:emit(value: 'Text: ' . next . ' | Stepper: ' . (vm:stepperVal as String));
			}
		);

		local Array of String is widgetCatalog: Array([
			'Accordion', 'Badge', 'Checkbox', 'ColorSelector', 'DateDropdown',
			'Dialog', 'ListView', 'Popover', 'ProgressBar', 'RadioButton',
			'ScrollView', 'SelectDropdown', 'Slider', 'Spinner', 'Switch',
			'TabBar', 'TableView', 'TextArea', 'TextInput', 'TimeDropdown', 'Toast', 'Toolbar', 'TreeView'
		]);
		local TextInput is searchBox: TextInput(
			placeholder: 'Search widgets (autocomplete)...',
			leftIconSvg: TextInput:ICON_SEARCH_SVG,
			clearable: true,
			hasAutocomplete: true,
			autocompleteProvider: local Function of Array of String(String is q){
				local Array of String is out: Array();
				local String is lowQ: q:toLower();
				local Int is i: 0;
				while({ i < widgetCatalog:length() }, {
					local String is item: widgetCatalog:get(index: i);
					if({ lowQ == '' || item:toLower():contains(needle: lowQ) }, {
						out:add(item: item);
					});
					i: i + 1;
				});
				return out;
			},
			minWidthPt: 240.0,
			tooltip: 'Search icon + clear button + autocomplete provider',
			onChange: local Function(String is next){
				echoLabel:emit(value: 'Search: ' . next);
			},
			onAutocompleteSelect: local Function(String is chosen){
				echoLabel:emit(value: 'Selected suggestion: ' . chosen);
			}
		);

		local String is copySvg: "<svg viewBox=\"0 0 16 16\"><rect x=\"5\" y=\"5\" width=\"8\" height=\"9\" rx=\"1.2\" fill=\"none\" stroke=\"#ffffff\" stroke-width=\"1.4\"/><path d=\"M3 11V3.2C3 2.5 3.5 2 4.2 2H10\" fill=\"none\" stroke=\"#ffffff\" stroke-width=\"1.4\" stroke-linecap=\"round\"/></svg>";
		local String is pasteSvg: "<svg viewBox=\"0 0 16 16\"><rect x=\"3\" y=\"3.5\" width=\"10\" height=\"10.5\" rx=\"1.2\" fill=\"none\" stroke=\"#ffffff\" stroke-width=\"1.4\"/><rect x=\"5.5\" y=\"1.5\" width=\"5\" height=\"2.8\" rx=\"0.8\" fill=\"none\" stroke=\"#ffffff\" stroke-width=\"1.3\"/><path d=\"M5.5 7.5h5M5.5 10.2h3.5\" fill=\"none\" stroke=\"#ffffff\" stroke-width=\"1.3\" stroke-linecap=\"round\"/></svg>";
		:stepperInput: DecoratedTextInput(
			text: 'Copy or paste text',
			placeholder: 'Enter text...',
			leftIconSvg: copySvg,
			rightIconSvg: pasteSvg,
			inputMinWidthPt: 140.0,
			tooltip: 'Copy (left) or Paste (right)',
			onLeftClick: local Function(){
				local String is txt: stepperInput:currentText();
				vm:writeClipboard(text: txt);
				vm:statusText:emit(value: 'Copied to clipboard: ' . txt);
			},
			onRightClick: local Function(){
				local String is clip: vm:readClipboard();
				if({ clip != '' }, {
					stepperInput:setText(next: clip);
					vm:statusText:emit(value: 'Pasted from clipboard: ' . clip);
				}, {
					vm:statusText:emit(value: 'Clipboard is empty');
				});
			},
			onChange: local Function(String is next){
				echoLabel:emit(value: 'DecoratedTextInput: ' . next);
			}
		);

		:swA: Switch(
			checked: vm:switchA:current(),
			tooltip: 'Toggle option A (Space or Enter when focused)',
			onToggle: local Function(Boolean is next){ vm:switchA:emit(value: next); }
		);
		:swB: Switch(
			checked: vm:switchB:current(),
			tooltip: 'Toggle option B (Space or Enter when focused)',
			onToggle: local Function(Boolean is next){ vm:switchB:emit(value: next); }
		);

		local Checkbox is cbAuto: Checkbox(
			checked: true,
			label: 'Auto-save changes',
			tooltip: 'Checkbox with Space/Enter keyboard support',
			onToggle: local Function(Boolean is next){
				toggleStatus:emit(value: 'Auto-save: ' . (if({ next }, { 'On' }, { 'Off' })));
			}
		);
		local Checkbox is cbLine: Checkbox(
			checked: false,
			label: 'Show whitespace markers',
			onToggle: local Function(Boolean is next){
				toggleStatus:emit(value: 'Whitespace: ' . (if({ next }, { 'On' }, { 'Off' })));
			}
		);
		local Checkbox is cbDis: Checkbox(
			checked: true,
			label: 'Disabled checked option',
			enabled: false
		);

		local Array of String is sizeOpts: Array(['Small', 'Medium', 'Large']);
		local RadioGroup is rgVert: RadioGroup(
			options: sizeOpts,
			selectedIndex: 1,
			onSelect: local Function(Int is idx){
				toggleStatus:emit(value: 'Vertical Radio: ' . sizeOpts:get(index: idx));
			}
		);
		local Array of String is modeOpts: Array(['Auto', 'Light', 'Dark']);
		local RadioGroup is rgHoriz: RadioGroup(
			options: modeOpts,
			selectedIndex: 0,
			horizontal: true,
			onSelect: local Function(Int is idx){
				toggleStatus:emit(value: 'Horizontal Radio: ' . modeOpts:get(index: idx));
			}
		);

		local Accordion is acc1: Accordion(
			title: 'General Preferences',
			expanded: true,
			tooltip: 'Click header or press Space/Enter to collapse/expand',
			child: SectionV(
				children: Array([
					Checkbox(checked: true, label: 'Restore previous session'),
					Checkbox(checked: false, label: 'Check for updates automatically')
				])
			)
		);
		local Accordion is acc2: Accordion(
			title: 'Advanced Options',
			expanded: false,
			child: SectionV(
				children: Array([
					RadioGroup(options: Array(['Balanced', 'Low Latency', 'Power Saver']), selectedIndex: 0)
				])
			)
		);

		local NumberInput is intSpin: NumberInput(
			value: 45.0,
			minVal: 0.0,
			maxVal: 100.0,
			step: 5.0,
			decimals: 0,
			suffix: '%',
			onChange: local Function(Float is v){
				vm:statusText:emit(value: 'Integer NumberInput: ' . (v as String) . '%');
			}
		);

		local NumberInput is decSpin: NumberInput(
			value: 1.5,
			minVal: 0.0,
			maxVal: 10.0,
			step: 0.25,
			decimals: 2,
			suffix: 'x',
			onChange: local Function(Float is v){
				vm:statusText:emit(value: 'Scale multiplier: ' . (v as String));
			}
		);

		local TextArea is notesArea: TextArea(
			text: "Multi-line TextArea\nSupports Enter, arrows, Home/End,\nand vertical wheel scrolling.",
			minLines: 4,
			minWidthPt: 260.0,
			onChange: local Function(String is next){
				vm:statusText:emit(value: 'TextArea length: ' . (next:length() as String));
			}
		);

		return SectionV(
			children: Array([
				Label(text: 'Inputs & Toggles', style: TextStyle:H1),
				Frame(
					title: 'TextInput, DecoratedTextInput, NumberInput & TextArea',
					child: SectionV(
						children: Array([
							SectionV(title: 'Single-Line TextInput', children: Array([textBox])),
							SectionV(title: 'Search TextInput (Left Icon + Clear Button + Autocomplete)', children: Array([searchBox])),
							SectionV(title: 'DecoratedTextInput (Copy & Paste Icons)', children: Array([stepperInput])),
							SectionV(title: 'NumberInput (Integer & Decimal)', children: Array([Row(gapPt: 10.0, children: Array([intSpin, decSpin]))])),
							SectionV(title: 'Multi-Line TextArea', children: Array([notesArea])),
							TextScrap(text: echoLabel, muted: true)
						])
					)
				),
				Frame(
					title: 'Switch, Checkbox & RadioGroup',
					child: SectionV(
						children: Array([
							SectionH(children: Array([swA, Label(text: 'Enable Feature A')])),
							SectionH(children: Array([swB, Label(text: 'Enable Feature B')])),
							SectionV(title: 'Checkboxes', children: Array([cbAuto, cbLine, cbDis])),
							SectionV(title: 'RadioGroup (Vertical)', children: Array([rgVert])),
							SectionV(title: 'RadioGroup (Horizontal)', children: Array([rgHoriz])),
							TextScrap(text: toggleStatus, muted: true)
						])
					)
				),
				Frame(
					title: 'Accordion Sections',
					child: SectionV(
						children: Array([acc1, acc2])
					)
				)
			])
		);
	}

	Function is sync(){
		echoLabel:emit(value: 'Text: ' . vm:sampleInputText:current());
		swA:setChecked(next: vm:switchA:current());
		swB:setChecked(next: vm:switchB:current());
	}
}
