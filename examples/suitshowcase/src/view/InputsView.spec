#! Package suitshowcase:view
#! Inputs & Feedback showcase view (Checkbox, RadioGroup, Switch, TextInput, DecoratedTextInput, NumberInput, TextArea, Badge, Tooltip).

Class of SuitView is InputsView{
	replace [String] is namespace: ['suitshowcase', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', TextEmitter],
		['base', 'stitch', SuitView],
		['base', 'scrap', TextEditUtil],
		['suitshowcase', 'util', [ShowcaseIcons, ShowcaseStrings]],
		['suitshowcase', 'viewmodel', ShowcaseViewModel]
	];

	held Function of Node is buildTogglesSection(TextEmitter is statusEm){
		Column(
			gapPt: 10.0,
			children: Array([
				Label(text: 'Checkbox & RadioGroup', bold: true),
				Row(
					gapPt: 16.0,
					children: Array([
						Checkbox(label: 'Enable animations', checked: true, onChange: local Function(Boolean is next){
							local String is state: Conditional:if({ next }, { 'checked' }, { 'unchecked' });
							statusEm:emit(value: "Checkbox: {{state}}");
						}),
						Checkbox(label: 'Compact mode', checked: false, onChange: local Function(Boolean is next){
							local String is state: Conditional:if({ next }, { 'on' }, { 'off' });
							statusEm:emit(value: "Compact: {{state}}");
						})
					])
				),
				RadioGroup(
					options: Array(['Option Alpha', 'Option Beta', 'Option Gamma']),
					selectedIndex: 0,
					onSelect: local Function(Int is idx){
						statusEm:emit(value: "Radio index: {{idx}}");
					}
				),
				Label(text: 'Switch', bold: true),
				Row(
					gapPt: 8.0,
					children: Array([
						Label(text: 'Auto-save:'),
						Switch(checked: true, onChange: local Function(Boolean is next){
							local String is state: Conditional:if({ next }, { 'ON' }, { 'OFF' });
							statusEm:emit(value: "Auto-save: {{state}}");
						}),
						Label(text: 'Verbose:'),
						Switch(checked: false, onChange: local Function(Boolean is next){
							local String is state: Conditional:if({ next }, { 'ON' }, { 'OFF' });
							statusEm:emit(value: "Verbose: {{state}}");
						})
					])
				)
			])
		)
	}

	held Function of Node is buildTextFieldsSection(ShowcaseViewModel is vm, TextEmitter is statusEm){
		local DecoratedTextInput is decInput: DecoratedTextInput(
			text: 'Copy or paste me',
			placeholder: 'Copy / Paste...',
			leftIconSvg: ShowcaseIcons:COPY_SVG,
			rightIconSvg: ShowcaseIcons:PASTE_SVG,
			tooltip: 'Left: Copy | Right: Paste',
			onChange: local Function(String is next){
				statusEm:emit(value: "Decorated: {{next}}");
			}
		);
		decInput:onLeftClick: local Function(){
			Conditional:if({ decInput:input:hasSelection() }, {
				decInput:input:copySelection();
			}, {
				TextEditUtil:shared:writeClipboard(text: decInput:currentText());
			});
			statusEm:emit(value: "Copied: {{TextEditUtil:shared:readClipboard()}}");
		};
		decInput:onRightClick: local Function(){
			decInput:input:pasteText();
			statusEm:emit(value: "Pasted: {{decInput:currentText()}}");
		};

		Column(
			gapPt: 10.0,
			children: Array([
				Label(text: 'TextInput, DecoratedTextInput, NumberInput & TextArea', bold: true),
				TextInput(placeholder: 'Type here...', clearable: true, onChange: local Function(String is next){
					statusEm:emit(value: "TextInput: {{next}}");
				}),
				decInput,
				Row(
					gapPt: 8.0,
					children: Array([
						Label(text: 'Count:'),
						NumberInput(value: 12.0, minVal: 0.0, maxVal: 100.0, step: 1.0, onChange: local Function(Float is next){
							statusEm:emit(value: "NumberInput: {{next as Int}}");
						})
					])
				),
				TextArea(text: "Line 1{{'':fromCharCode(code: 10)}}Line 2", placeholder: 'Multi-line notes...', heightPt: 74.0, onChange: local Function(String is _next){
					vm:requestRedraw();
				})
			])
		)
	}

	held Function of Node is build(ShowcaseViewModel is vm){
		local TextEmitter is statusEm: TextEmitter(initial: ShowcaseStrings:DEFAULT_INPUT_STATUS);

		ScrollView(
			child: Padding(
				all: 12.0,
				child: Column(
					gapPt: 10.0,
					children: Array([
						Label(text: 'Inputs & Feedback', sizeMultiplier: 1.25, bold: true),
						Label(text: statusEm, muted: true),
						InputsView:buildTogglesSection(statusEm: statusEm),
						InputsView:buildTextFieldsSection(vm: vm, statusEm: statusEm),
						Label(text: 'Badge & Tooltip', bold: true),
						Row(gapPt: 8.0, children: Array([
							Badge(text: 'NEW'),
							Badge(text: '99+', tint: 'alert')
						])),
						Button(label: 'Hover me for Tooltip', tooltip: ShowcaseStrings:TOOLTIP_TEXT)
					])
				)
			),
			showEndCaps: true,
			showJumpButtons: true
		)
	}
}
