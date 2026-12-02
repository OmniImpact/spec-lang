#! Package suitshowcase:view
#! Inputs & Feedback showcase view (Checkbox, RadioGroup, Switch, TextInput, DecoratedTextInput, NumberInput, TextArea, Badge, Tooltip).

Class is InputsView{
	replace [String] is namespace: ['suitshowcase', 'view'];

	merge [[String]] is using: [
		['base', 'sys', as Conditional()],
		['base', 'struct', Array],
		['base', 'fabric', Color],
		['base', 'suit', 'layout', [Node, Row, Column, Padding]],
		['base', 'scrap', [Label, Button, Switch, ScrollView, Checkbox, RadioGroup, TextInput, DecoratedTextInput, TextEditUtil, NumberInput, TextArea, Badge]],
		['suitshowcase', 'util', [ShowcaseIcons, ShowcaseStrings]],
		['suitshowcase', 'viewmodel', ShowcaseViewModel]
	];

	held Function of Node is buildTogglesSection(ShowcaseViewModel is vm, Label is statusLbl){
		Column(
			gapPt: 10.0,
			children: Array([
				Label(text: 'Checkbox & RadioGroup', bold: true),
				Row(
					gapPt: 16.0,
					children: Array([
						Checkbox(label: 'Enable animations', checked: true, onChange: local Function(Boolean is next){
							statusLbl:setText(next: 'Checkbox: ' . Conditional:if({ next }, { 'checked' }, { 'unchecked' }));
							vm:requestRedraw();
						}),
						Checkbox(label: 'Compact mode', checked: false, onChange: local Function(Boolean is next){
							statusLbl:setText(next: 'Compact: ' . Conditional:if({ next }, { 'on' }, { 'off' }));
							vm:requestRedraw();
						})
					])
				),
				RadioGroup(
					options: Array(['Option Alpha', 'Option Beta', 'Option Gamma']),
					selectedIndex: 0,
					onSelect: local Function(Int is idx){
						statusLbl:setText(next: 'Radio index: ' . (idx as String));
						vm:requestRedraw();
					}
				),
				Label(text: 'Switch', bold: true),
				Row(
					gapPt: 8.0,
					children: Array([
						Label(text: 'Auto-save:'),
						Switch(checked: true, onChange: local Function(Boolean is next){
							statusLbl:setText(next: 'Auto-save: ' . Conditional:if({ next }, { 'ON' }, { 'OFF' }));
							vm:requestRedraw();
						}),
						Label(text: 'Verbose:'),
						Switch(checked: false, onChange: local Function(Boolean is next){
							statusLbl:setText(next: 'Verbose: ' . Conditional:if({ next }, { 'ON' }, { 'OFF' }));
							vm:requestRedraw();
						})
					])
				)
			])
		)
	}

	held Function of Node is buildTextFieldsSection(ShowcaseViewModel is vm, Label is statusLbl){
		local DecoratedTextInput is decInput: DecoratedTextInput(
			text: 'Copy or paste me',
			placeholder: 'Copy / Paste...',
			leftIconSvg: ShowcaseIcons:COPY_SVG,
			rightIconSvg: ShowcaseIcons:PASTE_SVG,
			tooltip: 'Left: Copy | Right: Paste',
			onChange: local Function(String is next){
				statusLbl:setText(next: 'Decorated: ' . next);
				vm:requestRedraw();
			}
		);
		decInput:onLeftClick: local Function(){
			Conditional:if({ decInput:input:hasSelection() }, {
				decInput:input:copySelection();
			}, {
				TextEditUtil:shared:writeClipboard(text: decInput:currentText());
			});
			statusLbl:setText(next: 'Copied: ' . TextEditUtil:shared:readClipboard());
			vm:requestRedraw();
		};
		decInput:onRightClick: local Function(){
			decInput:input:pasteText();
			statusLbl:setText(next: 'Pasted: ' . decInput:currentText());
			vm:requestRedraw();
		};

		Column(
			gapPt: 10.0,
			children: Array([
				Label(text: 'TextInput, DecoratedTextInput, NumberInput & TextArea', bold: true),
				TextInput(placeholder: 'Type here...', clearable: true, onChange: local Function(String is next){
					statusLbl:setText(next: 'TextInput: ' . next);
					vm:requestRedraw();
				}),
				decInput,
				Row(
					gapPt: 8.0,
					children: Array([
						Label(text: 'Count:'),
						NumberInput(value: 12.0, minVal: 0.0, maxVal: 100.0, step: 1.0, onChange: local Function(Float is next){
							statusLbl:setText(next: 'NumberInput: ' . ((next as Int) as String));
							vm:requestRedraw();
						})
					])
				),
				TextArea(text: 'Line 1' . '':fromCharCode(code: 10) . 'Line 2', placeholder: 'Multi-line notes...', heightPt: 74.0, onChange: local Function(String is next){
					vm:requestRedraw();
				})
			])
		)
	}

	held Function of Node is build(ShowcaseViewModel is vm){
		local Label is inputEcho: Label(text: ShowcaseStrings:DEFAULT_INPUT_STATUS, muted: true);
		local Button is tipBtn: Button(label: 'Hover me for Tooltip');
		tipBtn:tooltip: ShowcaseStrings:TOOLTIP_TEXT;

		ScrollView(
			child: Padding(
				all: 12.0,
				child: Column(
					gapPt: 10.0,
					children: Array([
						Label(text: 'Inputs & Feedback', sizeMultiplier: 1.25, bold: true),
						inputEcho,
						InputsView:buildTogglesSection(vm: vm, statusLbl: inputEcho),
						InputsView:buildTextFieldsSection(vm: vm, statusLbl: inputEcho),
						Label(text: 'Badge & Tooltip', bold: true),
						Row(gapPt: 8.0, children: Array([
							Badge(text: 'NEW'),
							Badge(text: '99+', tint: 'alert')
						])),
						tipBtn
					])
				)
			),
			showEndCaps: true,
			showJumpButtons: true
		)
	}
}
