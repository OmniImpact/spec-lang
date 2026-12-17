#! Package suitshowcase:view
#! Inputs & Feedback showcase view (Checkbox, RadioGroup, Switch, TextInput, DecoratedTextInput, NumberInput, TextArea, Badge, Tooltip).

Class of SuitView is InputsView{
	replace [String] is namespace: ['suitshowcase', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'stitch', SuitView],
		['suitshowcase', 'util', [ShowcaseIcons, ShowcaseStrings]],
		['suitshowcase', 'coordinator', 'interfaces', IInputsCoordinator]
	];

	held Function of Node is buildTogglesSection(IInputsCoordinator is coord){
		Column(
			gapPt: 10.0,
			children: Array([
				Label(text: 'Checkbox & RadioGroup', bold: true),
				Row(
					gapPt: 16.0,
					children: Array([
						Checkbox(label: 'Enable animations', checked: true, onChange: coord:onAnimationsChanged),
						Checkbox(label: 'Compact mode', checked: false, onChange: coord:onCompactChanged)
					])
				),
				RadioGroup(
					options: Array(['Option Alpha', 'Option Beta', 'Option Gamma']),
					selectedIndex: 0,
					onSelect: coord:onRadioSelected
				),
				Label(text: 'Switch', bold: true),
				Row(
					gapPt: 8.0,
					children: Array([
						Label(text: 'Auto-save:'),
						Switch(checked: true, onChange: coord:onAutoSaveChanged),
						Label(text: 'Verbose:'),
						Switch(checked: false, onChange: coord:onVerboseChanged)
					])
				)
			])
		)
	}

	held Function of Node is buildTextFieldsSection(IInputsCoordinator is coord){
		Column(
			gapPt: 10.0,
			children: Array([
				Label(text: 'TextInput, DecoratedTextInput, NumberInput & TextArea', bold: true),
				TextInput(placeholder: 'Type here...', clearable: true, onChange: coord:onTextInputChanged),
				DecoratedTextInput(
					text: coord:decoratedText(),
					placeholder: 'Copy / Paste...',
					leftIconSvg: ShowcaseIcons:COPY_SVG,
					rightIconSvg: ShowcaseIcons:PASTE_SVG,
					tooltip: 'Left: Copy | Right: Paste',
					onLeftClick: coord:onCopyDecorated,
					onRightClick: coord:onPasteDecorated,
					onChange: coord:onDecoratedChanged
				),
				Row(
					gapPt: 8.0,
					children: Array([
						Label(text: 'Count:'),
						NumberInput(value: 12.0, minVal: 0.0, maxVal: 100.0, step: 1.0, onChange: coord:onNumberChanged)
					])
				),
				TextArea(text: "Line 1\nLine 2", placeholder: 'Multi-line notes...', heightPt: 74.0, onChange: coord:onNotesChanged)
			])
		)
	}

	held Function of Node is build(IInputsCoordinator is coord){
		ScrollView(
			child: Padding(
				all: 12.0,
				child: Column(
					gapPt: 10.0,
					children: Array([
						Label(text: 'Inputs & Feedback', sizeMultiplier: 1.25, bold: true),
						Label(text: coord:statusText(), muted: true),
						InputsView:buildTogglesSection(coord: coord),
						InputsView:buildTextFieldsSection(coord: coord),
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
