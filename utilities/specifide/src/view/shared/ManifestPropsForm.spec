#! Package specifide:view:shared
#! Shared 5-field `specbuild` manifest properties form reused by `WizardView` and `ProjectPropsView`.

## Builds the reusable Project Name / Version / Description / Category / Scaling Type form.
Class is ManifestPropsForm{
	replace [String] is namespace: ['specifide', 'view', 'shared'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, IntEmitter, TextEmitter]],
		['base', 'struct', Array],
		['base', 'suit', 'layout', [Align, Column, Node, Row]],
		['base', 'stitch', [Label, RadioGroup, TextInput]],
		['specifide', 'view', 'shared', ModifiedDot]
	];

	local held Function of Node is fieldTitleRow(String is title, Boolean is showDirty, BoolEmitter is dirty){
		if { !showDirty } then {
			return Label(text: title, bold: true) as Node;
		}
		return Row(
			gapPt: 6.0,
			crossAlign: Align:CENTER,
			children: Array([
				Label(text: title, bold: true) as Node,
				ModifiedDot(dirty: dirty, sizePt: 6.0, tint: 'alert') as Node
			])
		) as Node;
	}

	local held Function of Node is labeledField(
		String is title,
		String is hint,
		TextInput is input,
		Boolean is showDirty,
		BoolEmitter is dirty
	){
		return Column(
			gapPt: 4.0,
			crossAlign: Align:STRETCH,
			children: Array([
				ManifestPropsForm:fieldTitleRow(title: title, showDirty: showDirty, dirty: dirty),
				input as Node,
				Label(text: hint, muted: true, wrap: true)
			])
		) as Node;
	}

	## Builds the shared manifest properties form with optional per-field dirty indicator dots.
	held Function of Array of Node is buildFields(
		TextEmitter is name,
		Function(String) is onName,
		TextEmitter is version,
		Function(String) is onVersion,
		TextEmitter is description,
		Function(String) is onDescription,
		TextEmitter is category,
		Function(String) is onCategory,
		IntEmitter is scalingIndex,
		Function(Int) is onScaling,
		Boolean is showDirty: false,
		BoolEmitter is nameDirty: (initial: false),
		BoolEmitter is versionDirty: (initial: false),
		BoolEmitter is descriptionDirty: (initial: false),
		BoolEmitter is categoryDirty: (initial: false),
		BoolEmitter is scalingDirty: (initial: false)
	){
		return Array([
			ManifestPropsForm:labeledField(
				title: 'Project Name',
				hint: 'Package and binary name written into the project JSON manifest ("name").',
				input: TextInput(text: name, onChange: onName),
				showDirty: showDirty,
				dirty: nameDirty
			),
			ManifestPropsForm:labeledField(
				title: 'Version',
				hint: 'Semantic version string for the project ("version", e.g. 0.1.0).',
				input: TextInput(text: version, onChange: onVersion),
				showDirty: showDirty,
				dirty: versionDirty
			),
			ManifestPropsForm:labeledField(
				title: 'Description',
				hint: 'Short summary stored in the manifest ("description").',
				input: TextInput(text: description, onChange: onDescription),
				showDirty: showDirty,
				dirty: descriptionDirty
			),
			ManifestPropsForm:labeledField(
				title: 'Category',
				hint: 'Application or library category ("category", e.g. Utility, Development, AudioVideo).',
				input: TextInput(text: category, onChange: onCategory),
				showDirty: showDirty,
				dirty: categoryDirty
			),
			ManifestPropsForm:fieldTitleRow(title: 'Scaling Type', showDirty: showDirty, dirty: scalingDirty),
			RadioGroup(
				options: Array([
					'Logical Points (DPI-scaled layout coordinates, default)',
					'Physical Pixels (physicalPixelDimensions: true, 1:1 device pixels)'
				]),
				selectedIndex: scalingIndex,
				gapPt: 6.0,
				onSelect: onScaling
			) as Node,
			Label(
				text: 'Controls whether Suit layout coordinates use DPI-scaled logical points or raw physical pixels.',
				muted: true,
				wrap: true
			)
		]);
	}
}
