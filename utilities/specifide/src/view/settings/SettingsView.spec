#! Package specifide:view:settings
#! Pure declarative CIMV main-area Settings tab modeled on SpecEdit and reusing [RunConfigEditorView].

## Displays Appearance, Editor, and Build Config settings inside a main-area [TabContainer] tab.
Class of SuitView is SettingsView{
	replace [String] is namespace: ['specifide', 'view', 'settings'];

	merge [[String]] is using: [
		['base', 'fabric', TextStyle],
		['base', 'struct', Array],
		['base', 'stitch', [Button, Label, NumberInput, Panel, ScrollView, SectionH, SectionV, SuitView, Switch]],
		['base', 'suit', 'layout', [Align, Column, Grid, NavRoute, NavStack, Node, Padding, Row]],
		['specifide', 'coordinator', 'interfaces', [IRunCoordinator, ISettingsCoordinator]],
		['specifide', 'view', 'run', RunConfigEditorView]
	];

	ISettingsCoordinator is settingsCoord;
	IRunCoordinator is runCoord;

	## Initializes [SettingsView] with hoisted [settingsCoord] and [runCoord].
	replace Function is init(ISettingsCoordinator is settingsCoord, IRunCoordinator is runCoord){
		:settingsCoord: settingsCoord;
		:runCoord: runCoord;
	}

	local Function of Node is settingLabel(String is title, String is subtitle){
		return Column(
			gapPt: 2.0,
			children: Array([
				Label(text: title, bold: true) as Node,
				Label(text: subtitle, style: TextStyle:CAPTION, useTextStyle: true, muted: true, wrap: true) as Node
			])
		) as Node;
	}

	local Function of Node is buildAppearancePage(){
		return Column(
			gapPt: 10.0,
			crossAlign: Align:STRETCH,
			children: Array([
				Row(
					gapPt: 8.0,
					flexFlags: Array([true, false]),
					children: Array([
						Label(text: 'Appearance', bold: true, sizeMultiplier: 1.15) as Node,
						Button(
							label: 'Reset All',
							compact: true,
							tooltip: 'Reset theme, UI zoom, and font sizes to defaults',
							onClick: settingsCoord:resetAppearance
						) as Node
					])
				) as Node,
				Label(text: 'Theme & Scale', bold: true) as Node,
				Panel(
					child: Grid(
						columns: 2,
						colGapPt: 16.0,
						rowGapPt: 10.0,
						fitColumns: true,
						children: Array([
							settingLabel(title: 'Color Theme', subtitle: 'Select light or dark interface palette.'),
							SectionH(
								segmented: true,
								options: settingsCoord:themeLabels(),
								selectedIndex: settingsCoord:themePresetIdx(),
								onSelect: settingsCoord:selectThemeByIndex
							) as Node,
							settingLabel(title: 'UI Zoom', subtitle: 'Scale interface chrome, spacing, and icons.'),
							SectionH(
								segmented: true,
								options: settingsCoord:zoomLabels(),
								selectedIndex: settingsCoord:zoomPresetIdx(),
								onSelect: settingsCoord:selectZoomByIndex
							) as Node
						])
					) as Node
				) as Node,
				Label(text: 'Typography', bold: true) as Node,
				Panel(
					child: Grid(
						columns: 2,
						colGapPt: 16.0,
						rowGapPt: 10.0,
						fitColumns: true,
						children: Array([
							settingLabel(title: 'Editor Font Offset', subtitle: 'Adjust code editor text relative to UI size.'),
							Row(
								gapPt: 6.0,
								children: Array([
									NumberInput(
										value: settingsCoord:docTextDeltaPt(),
										minVal: -4.0,
										maxVal: 12.0,
										step: 1.0,
										decimals: 0,
										suffix: ' pt',
										minWidthPt: 76.0,
										onChange: settingsCoord:setDocTextDelta
									) as Node,
									Button(label: 'Reset', compact: true, onClick: settingsCoord:resetDocTextDelta) as Node
								])
							) as Node,
							settingLabel(title: 'UI Font Size', subtitle: 'Base point size for labels, buttons, and menus.'),
							Row(
								gapPt: 6.0,
								children: Array([
									NumberInput(
										value: settingsCoord:baseTextPt(),
										minVal: 8.0,
										maxVal: 20.0,
										step: 1.0,
										decimals: 0,
										suffix: ' pt',
										minWidthPt: 76.0,
										onChange: settingsCoord:setBaseTextPt
									) as Node,
									Button(label: 'Reset', compact: true, onClick: settingsCoord:resetBaseTextPt) as Node
								])
							) as Node
						])
					) as Node
				) as Node
			])
		) as Node;
	}

	local Function of Node is buildEditorPage(){
		return Column(
			gapPt: 10.0,
			crossAlign: Align:STRETCH,
			children: Array([
				Label(text: 'Editor & Explorer', bold: true, sizeMultiplier: 1.15) as Node,
				Panel(
					child: Grid(
						columns: 2,
						colGapPt: 16.0,
						rowGapPt: 10.0,
						fitColumns: true,
						children: Array([
							settingLabel(title: 'Monospace Font', subtitle: 'Use fixed-width font in code editor tabs.'),
							Switch(checked: settingsCoord:defaultMonospace(), onChange: settingsCoord:setDefaultMonospace) as Node,
							settingLabel(title: 'Word Wrap', subtitle: 'Wrap long source lines to the viewport width.'),
							Switch(checked: settingsCoord:defaultWrap(), onChange: settingsCoord:setDefaultWrap) as Node,
							settingLabel(title: 'Line Numbers', subtitle: 'Show gutter line numbers and breakpoint dots.'),
							Switch(checked: settingsCoord:defaultLineNumbers(), onChange: settingsCoord:setDefaultLineNumbers) as Node,
							settingLabel(title: 'Show Hidden Files', subtitle: 'Show dotfiles in the Project Explorer tree.'),
							Switch(checked: settingsCoord:defaultShowHidden(), onChange: settingsCoord:setDefaultShowHidden) as Node,
							settingLabel(title: 'Undo History Limit', subtitle: 'Maximum number of undo snapshots per tab.'),
							Row(
								gapPt: 6.0,
								children: Array([
									NumberInput(
										value: settingsCoord:undoLimit(),
										minVal: 10.0,
										maxVal: 1000.0,
										step: 10.0,
										decimals: 0,
										minWidthPt: 76.0,
										onChange: settingsCoord:setUndoLimitFloat
									) as Node,
									Button(label: 'Reset', compact: true, onClick: settingsCoord:resetUndoLimit) as Node
								])
							) as Node
						])
					) as Node
				) as Node
			])
		) as Node;
	}

	local Function of NavRoute is scrollRoute(String is name, Node is child){
		return NavRoute(
			name: name,
			child: ScrollView(
				child: Padding(all: 12.0, child: child) as Node,
				compact: true,
				showEndCaps: true,
				showJumpButtons: true
			) as Node
		);
	}

	replace Function of Node is onCreate(){
		return Padding(
			all: 12.0,
			child: Row(
				gapPt: 12.0,
				crossAlign: Align:STRETCH,
				flexFlags: Array([false, true]),
				children: Array([
					Column(
						gapPt: 6.0,
						children: Array([
							Label(text: 'SETTINGS', style: TextStyle:OVERLINE, useTextStyle: true, muted: true) as Node,
							SectionV(
								segmented: true,
								options: settingsCoord:categoryLabels(),
								selectedIndex: settingsCoord:selectedCategoryIdx(),
								onSelect: settingsCoord:selectCategoryByIndex
							) as Node
						])
					) as Node,
					Panel(
						paddingPt: 0.0,
						child: NavStack(
							route: settingsCoord:selectedRoute(),
							routes: Array([
								scrollRoute(name: 'appearance', child: buildAppearancePage()),
								scrollRoute(name: 'editor', child: buildEditorPage()),
								NavRoute(
									name: 'build',
									child: Padding(all: 12.0, child: RunConfigEditorView:build(runCoord: runCoord)) as Node
								)
							])
						) as Node
					) as Node
				])
			) as Node
		) as Node;
	}
}
