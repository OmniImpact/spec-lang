#! Package specifide:view:run
#! Declarative CIMV popover for viewing, creating, duplicating, deleting, and editing Run configurations.

## Builds the Run Configurations popover anchored to the action-bar gear button.
Class is RunConfigPopoverView{
	replace [String] is namespace: ['specifide', 'view', 'run'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, TextEmitter]],
		['base', 'struct', Array],
		['base', 'stitch', [Button, Checkbox, Label, ScrollView, SelectDropdown, TextInput]],
		['base', 'suit', 'layout', [Align, Column, Node, Row]],
		['base', 'wardrobe', Popover],
		['specifide', 'coordinator', 'interfaces', IRunCoordinator],
		['specifide', 'util', IdeStrings],
		['specifide', 'view', 'shared', ModifiedDot]
	];

	## Builds a muted wrapping explanation label for a configuration field.
	held local Function of Node is hintLabel(String is text, Float is maxWidthPt: 0.0){
		return Label(text: text, muted: true, wrap: true, maxWidthPt: maxWidthPt) as Node;
	}

	## Builds the left configuration selector and CRUD action column.
	held local Function of Node is buildLeftPane(IRunCoordinator is runCoord){
		return Column(
			gapPt: 6.0,
			crossAlign: Align:STRETCH,
			children: Array([
				Label(text: IdeStrings:RUN_CFG_TITLE_CONFIGURATIONS, bold: true) as Node,
				SelectDropdown(
					optionsEmitter: runCoord:configNames(),
					selectedIndex: runCoord:selectedConfigIndex(),
					onSelect: runCoord:selectConfigAt
				) as Node,
				RunConfigPopoverView:hintLabel(text: IdeStrings:RUN_CFG_HINT_CONFIGURATIONS, maxWidthPt: 170.0),
				Button(
					label: IdeStrings:RUN_CFG_BTN_NEW,
					compact: true,
					tooltip: IdeStrings:RUN_CFG_TOOLTIP_NEW,
					onClick: runCoord:createConfig
				) as Node,
				Button(
					label: IdeStrings:RUN_CFG_BTN_DUPLICATE,
					compact: true,
					tooltip: IdeStrings:RUN_CFG_TOOLTIP_DUPLICATE,
					onClick: runCoord:duplicateConfig
				) as Node,
				Button(
					label: IdeStrings:RUN_CFG_BTN_DELETE,
					compact: true,
					enabled: runCoord:canDeleteEdit(),
					tooltip: IdeStrings:RUN_CFG_TOOLTIP_DELETE,
					onClick: runCoord:deleteConfig
				) as Node,
				Button(
					label: IdeStrings:RUN_CFG_BTN_REFRESH_ENTRIES,
					compact: true,
					tooltip: IdeStrings:RUN_CFG_TOOLTIP_REFRESH_ENTRIES,
					onClick: runCoord:refreshEntryPoints
				) as Node
			])
		) as Node;
	}

	## Builds the side-by-side Optimization and LTO dropdown row.
	held local Function of Node is buildOptLtoRow(IRunCoordinator is runCoord){
		return Row(
			gapPt: 8.0,
			flexFlags: Array([true, true]),
			children: Array([
				Column(
					gapPt: 4.0,
					crossAlign: Align:STRETCH,
					children: Array([
						Label(text: IdeStrings:RUN_CFG_LABEL_OPT, bold: true) as Node,
						SelectDropdown(
							options: IdeStrings:optimizationOptions(),
							selectedIndex: runCoord:editOptIndex(),
							onSelect: runCoord:setEditOptIndex
						) as Node,
						RunConfigPopoverView:hintLabel(text: IdeStrings:RUN_CFG_HINT_OPT)
					])
				) as Node,
				Column(
					gapPt: 4.0,
					crossAlign: Align:STRETCH,
					children: Array([
						Label(text: IdeStrings:RUN_CFG_LABEL_LTO, bold: true) as Node,
						SelectDropdown(
							options: IdeStrings:ltoOptions(),
							selectedIndex: runCoord:editLtoIndex(),
							onSelect: runCoord:setEditLtoIndex
						) as Node,
						RunConfigPopoverView:hintLabel(text: IdeStrings:RUN_CFG_HINT_LTO)
					])
				) as Node
			])
		) as Node;
	}

	## Builds a labeled path input row with a Browse button and hint label.
	held local Function of Node is buildPathRow(
		String is label,
		String is placeholder,
		String is hint,
		TextEmitter is value,
		BoolEmitter is enabled,
		Function(String) is onChange,
		Function() is onBrowse
	){
		return Column(
			gapPt: 4.0,
			crossAlign: Align:STRETCH,
			children: Array([
				Label(text: label, bold: true) as Node,
				Row(
					gapPt: 6.0,
					flexFlags: Array([true, false]),
					children: Array([
						TextInput(text: value, placeholder: placeholder, enabled: enabled, onChange: onChange) as Node,
						Button(
							label: IdeStrings:RUN_CFG_BTN_BROWSE,
							compact: true,
							enabled: enabled,
							tooltip: IdeStrings:RUN_CFG_TOOLTIP_BROWSE,
							onClick: onBrowse
						) as Node
					])
				) as Node,
				RunConfigPopoverView:hintLabel(text: hint)
			])
		) as Node;
	}

	## Builds a pair of checkboxes with a shared plain-English explanation.
	held local Function of Node is buildCheckboxRow(
		String is leftLabel,
		BoolEmitter is leftChecked,
		Function(Boolean) is onLeft,
		String is rightLabel,
		BoolEmitter is rightChecked,
		Function(Boolean) is onRight,
		BoolEmitter is enabled,
		String is hint
	){
		return Column(
			gapPt: 4.0,
			crossAlign: Align:STRETCH,
			children: Array([
				Row(
					gapPt: 12.0,
					children: Array([
						Checkbox(label: leftLabel, checked: leftChecked, enabled: enabled, onChange: onLeft) as Node,
						Checkbox(label: rightLabel, checked: rightChecked, enabled: enabled, onChange: onRight) as Node
					])
				) as Node,
				RunConfigPopoverView:hintLabel(text: hint)
			])
		) as Node;
	}

	## Builds the Working Directory, Custom Compiler, and Custom Linter rows.
	held local Function of Node is buildPathsSection(IRunCoordinator is runCoord){
		return Column(
			gapPt: 8.0,
			crossAlign: Align:STRETCH,
			children: Array([
				RunConfigPopoverView:buildPathRow(
					label: IdeStrings:RUN_CFG_LABEL_WORK_DIR,
					placeholder: IdeStrings:RUN_CFG_PLACEHOLDER_WORK_DIR,
					hint: IdeStrings:RUN_CFG_HINT_WORK_DIR,
					value: runCoord:editWorkingDir(),
					enabled: runCoord:canDeleteEdit(),
					onChange: runCoord:setEditWorkingDir,
					onBrowse: runCoord:browseWorkingDir
				),
				RunConfigPopoverView:buildPathRow(
					label: IdeStrings:RUN_CFG_LABEL_COMPILER,
					placeholder: IdeStrings:RUN_CFG_PLACEHOLDER_COMPILER,
					hint: IdeStrings:RUN_CFG_HINT_COMPILER,
					value: runCoord:editCustomCompiler(),
					enabled: runCoord:canDeleteEdit(),
					onChange: runCoord:setEditCustomCompiler,
					onBrowse: runCoord:browseCompiler
				),
				RunConfigPopoverView:buildPathRow(
					label: IdeStrings:RUN_CFG_LABEL_LINTER,
					placeholder: IdeStrings:RUN_CFG_PLACEHOLDER_LINTER,
					hint: IdeStrings:RUN_CFG_HINT_LINTER,
					value: runCoord:editCustomLinter(),
					enabled: runCoord:canDeleteEdit(),
					onChange: runCoord:setEditCustomLinter,
					onBrowse: runCoord:browseLinter
				)
			])
		) as Node;
	}

	## Builds the reactive Run Configuration popover anchored to [anchor].
	held Function of Popover is build(IRunCoordinator is runCoord, Node is anchor){
		local Node is leftPane: RunConfigPopoverView:buildLeftPane(runCoord: runCoord);
		local Node is formCol: Column(
			gapPt: 8.0,
			crossAlign: Align:STRETCH,
			children: Array([
				Row(
					gapPt: 6.0,
					flexFlags: Array([false, false, true]),
					children: Array([
						Label(text: IdeStrings:RUN_CFG_LABEL_NAME, bold: true) as Node,
						ModifiedDot(dirty: runCoord:editDirty()) as Node,
						Label(text: '') as Node
					])
				) as Node,
				Label(text: IdeStrings:RUN_CFG_READONLY_NOTICE, muted: true, visible: runCoord:editIsBuiltIn(), wrap: true) as Node,
				TextInput(text: runCoord:editName(), enabled: runCoord:canDeleteEdit(), onChange: runCoord:setEditName) as Node,
				RunConfigPopoverView:hintLabel(text: IdeStrings:RUN_CFG_HINT_NAME),
				Label(text: IdeStrings:RUN_CFG_LABEL_COMMAND, bold: true) as Node,
				SelectDropdown(
					options: IdeStrings:runCommandOptions(),
					selectedIndex: runCoord:editCommandIndex(),
					onSelect: runCoord:setEditCommandIndex
				) as Node,
				RunConfigPopoverView:hintLabel(text: IdeStrings:RUN_CFG_HINT_COMMAND),
				Label(text: IdeStrings:RUN_CFG_LABEL_ENTRY, bold: true) as Node,
				SelectDropdown(
					optionsEmitter: runCoord:editEntryOptions(),
					selectedIndex: runCoord:editEntryIndex(),
					onSelect: runCoord:setEditEntryIndex
				) as Node,
				RunConfigPopoverView:hintLabel(text: IdeStrings:RUN_CFG_HINT_ENTRY),
				Label(text: IdeStrings:RUN_CFG_LABEL_LAUNCH_MODE, bold: true) as Node,
				SelectDropdown(
					options: IdeStrings:launchModeOptions(),
					selectedIndex: runCoord:editLaunchModeIndex(),
					onSelect: runCoord:setEditLaunchModeIndex
				) as Node,
				RunConfigPopoverView:hintLabel(text: IdeStrings:RUN_CFG_HINT_LAUNCH_MODE),
				RunConfigPopoverView:buildCheckboxRow(
					leftLabel: IdeStrings:RUN_CFG_LABEL_DEBUG,
					leftChecked: runCoord:editDebug(),
					onLeft: runCoord:setEditDebug,
					rightLabel: IdeStrings:RUN_CFG_LABEL_RELEASE,
					rightChecked: runCoord:editRelease(),
					onRight: runCoord:setEditRelease,
					enabled: runCoord:canDeleteEdit(),
					hint: IdeStrings:RUN_CFG_HINT_BUILD_MODE
				),
				RunConfigPopoverView:buildOptLtoRow(runCoord: runCoord),
				RunConfigPopoverView:buildCheckboxRow(
					leftLabel: IdeStrings:RUN_CFG_LABEL_NO_CACHE,
					leftChecked: runCoord:editNoCache(),
					onLeft: runCoord:setEditNoCache,
					rightLabel: IdeStrings:RUN_CFG_LABEL_VERBOSE,
					rightChecked: runCoord:editVerbose(),
					onRight: runCoord:setEditVerbose,
					enabled: runCoord:canDeleteEdit(),
					hint: IdeStrings:RUN_CFG_HINT_CACHE_VERBOSE
				),
				Label(text: IdeStrings:RUN_CFG_LABEL_EXTRA_FLAGS, bold: true) as Node,
				TextInput(
					text: runCoord:editExtraFlags(),
					placeholder: IdeStrings:RUN_CFG_PLACEHOLDER_EXTRA_FLAGS,
					enabled: runCoord:canDeleteEdit(),
					onChange: runCoord:setEditExtraFlags
				) as Node,
				RunConfigPopoverView:hintLabel(text: IdeStrings:RUN_CFG_HINT_EXTRA_FLAGS),
				Label(text: IdeStrings:RUN_CFG_LABEL_PROGRAM_ARGS, bold: true) as Node,
				TextInput(
					text: runCoord:editProgramArgs(),
					placeholder: IdeStrings:RUN_CFG_PLACEHOLDER_PROGRAM_ARGS,
					enabled: runCoord:canDeleteEdit(),
					onChange: runCoord:setEditProgramArgs
				) as Node,
				RunConfigPopoverView:hintLabel(text: IdeStrings:RUN_CFG_HINT_PROGRAM_ARGS),
				RunConfigPopoverView:buildPathsSection(runCoord: runCoord),
				Label(text: runCoord:editError(), muted: true, wrap: true) as Node,
				Row(
					gapPt: 8.0,
					flexFlags: Array([true, false, false]),
					children: Array([
						Label(text: '') as Node,
						Button(
							label: IdeStrings:RUN_CFG_BTN_REVERT,
							compact: true,
							enabled: runCoord:editDirty(),
							tooltip: IdeStrings:RUN_CFG_TOOLTIP_REVERT,
							onClick: runCoord:revertEdit
						) as Node,
						Button(
							label: IdeStrings:RUN_CFG_BTN_SAVE,
							compact: true,
							enabled: runCoord:editDirty(),
							tooltip: IdeStrings:RUN_CFG_TOOLTIP_SAVE,
							onClick: runCoord:saveEdit
						) as Node
					])
				) as Node
			])
		) as Node;

		return Popover(
			anchor: anchor,
			open: runCoord:popoverOpen(),
			content: Row(
				gapPt: 12.0,
				flexFlags: Array([false, true]),
				children: Array([
					leftPane,
					ScrollView(child: formCol) as Node
				])
			) as Node,
			scrollable: false,
			toggleOnAnchorClick: false,
			closeOnOutsideClick: true,
			resizable: true,
			maxWidthPt: 600.0,
			maxHeightPt: 500.0,
			onOpenChange: runCoord:setPopoverOpen
		);
	}
}
