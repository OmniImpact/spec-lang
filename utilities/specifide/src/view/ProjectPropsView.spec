#! Package specifide:view
#! Dockable `Project Properties` [SuitView] for editing the open project's `specbuild` manifest.

## Pure CIMV [SuitView] editing the same manifest properties shown in the setup wizard.
Class of SuitView is ProjectPropsView{
	replace [String] is namespace: ['specifide', 'view'];

	merge [[String]] is using: [
		['base', 'signal', BoolEmitter],
		['base', 'struct', Array],
		['base', 'suit', 'layout', [Align, Column, Node, Row]],
		['base', 'stitch', [Button, Label, Panel, RadioGroup, ScrollView, SuitView, TextInput]],
		['specifide', 'coordinator', 'interfaces', IIdeCoordinator],
		['specifide', 'view', ModifiedDot]
	];

	IIdeCoordinator is coord;

	## Initializes [ProjectPropsView] with hoisted [coord].
	replace Function is init(IIdeCoordinator is coord){
		:coord: coord;
	}

	local Function of Node is fieldTitleRow(String is title, BoolEmitter is dirty){
		return Row(
			gapPt: 6.0,
			crossAlign: Align:CENTER,
			children: Array([
				Label(text: title, bold: true) as Node,
				ModifiedDot(dirty: dirty, sizePt: 6.0, tint: 'alert') as Node
			])
		) as Node;
	}

	local Function of Node is labeledField(String is title, String is hint, TextInput is input, BoolEmitter is dirty){
		return Column(
			gapPt: 4.0,
			crossAlign: Align:STRETCH,
			children: Array([
				fieldTitleRow(title: title, dirty: dirty),
				input as Node,
				Label(text: hint, muted: true, wrap: true)
			])
		) as Node;
	}

	replace Function of Node is onCreate(){
		local Node is form: Column(
			gapPt: 10.0,
			crossAlign: Align:STRETCH,
			children: Array([
				Label(text: coord:projPropsManifestFile(), muted: true),
				labeledField(
					title: 'Project Name',
					hint: 'Package and binary name written into the project JSON manifest ("name").',
					input: TextInput(text: coord:projPropsName(), onChange: coord:setProjPropsName),
					dirty: coord:projPropsNameDirty()
				),
				labeledField(
					title: 'Version',
					hint: 'Semantic version string for the project ("version", e.g. 0.1.0).',
					input: TextInput(text: coord:projPropsVersion(), onChange: coord:setProjPropsVersion),
					dirty: coord:projPropsVersionDirty()
				),
				labeledField(
					title: 'Description',
					hint: 'Short summary stored in the manifest ("description").',
					input: TextInput(text: coord:projPropsDescription(), onChange: coord:setProjPropsDescription),
					dirty: coord:projPropsDescriptionDirty()
				),
				labeledField(
					title: 'Category',
					hint: 'Application or library category ("category", e.g. Utility, Development, AudioVideo).',
					input: TextInput(text: coord:projPropsCategory(), onChange: coord:setProjPropsCategory),
					dirty: coord:projPropsCategoryDirty()
				),
				fieldTitleRow(title: 'Scaling Type', dirty: coord:projPropsScalingDirty()),
				RadioGroup(
					options: Array([
						'Logical Points (DPI-scaled layout coordinates, default)',
						'Physical Pixels (physicalPixelDimensions: true, 1:1 device pixels)'
					]),
					selectedIndex: coord:projPropsScalingIndex(),
					gapPt: 6.0,
					onSelect: coord:setProjPropsScalingIndex
				) as Node,
				Label(
					text: 'Controls whether Suit layout coordinates use DPI-scaled logical points or raw physical pixels.',
					muted: true,
					wrap: true
				),
				Row(
					gapPt: 8.0,
					flexFlags: Array([false, true]),
					children: Array([
						Button(label: 'Save', enabled: coord:projPropsDirty(), onClick: coord:saveProjectProps) as Node,
						Label(text: coord:projPropsStatus(), muted: true, wrap: true)
					])
				) as Node
			])
		) as Node;
		return ScrollView(child: Panel(paddingPt: 10.0, child: form) as Node) as Node;
	}
}
