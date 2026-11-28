#! Package specedit:view:settings
#! Interface settings category view using Grid, Frame, Label, and Switch.

Class is InterfaceSettingsView{
	replace [String] is namespace: ['specedit', 'view', 'settings'];

	replace [[String]] is using: [
		['base', 'struct', Array],
		['base', 'sew', SewNode],
		['base', 'sew', Column],
		['base', 'sew', Grid],
		['base', 'fabric', TextStyle],
		['base', 'scrap', Frame],
		['base', 'scrap', Label],
		['base', 'scrap', Switch],
		['specedit', 'util', SpecEditNumerics],
		['specedit', 'util', SpecEditStrings],
		['specedit', 'viewmodel', SettingsViewModel]
	];

	SettingsViewModel is vm: SettingsViewModel();
	Switch is monoSwitch: Switch();
	Switch is wrapSwitch: Switch();
	Switch is treeSwitch: Switch();

	replace Function is init(SettingsViewModel is vm){
		:vm: vm;
	}

	Function of SewNode is build(){
		:monoSwitch: Switch(
			checked: vm:model:defaultMonospace,
			tooltip: SpecEditStrings:TOOLTIP_DEFAULT_MONO,
			onToggle: local Function(Boolean is _next){ vm:toggleDefaultMonospace(); }
		);
		:wrapSwitch: Switch(
			checked: vm:model:defaultWrap,
			tooltip: SpecEditStrings:TOOLTIP_DEFAULT_WRAP,
			onToggle: local Function(Boolean is _next){ vm:toggleDefaultWrap(); }
		);
		:treeSwitch: Switch(
			checked: vm:model:defaultShowFileTree,
			tooltip: SpecEditStrings:TOOLTIP_SHOW_TREE,
			onToggle: local Function(Boolean is _next){ vm:toggleDefaultShowFileTree(); }
		);

		local Grid is defaultsGrid: Grid(
			columns: 2,
			colGapPt: SpecEditNumerics:GRID_COL_GAP_PT,
			rowGapPt: SpecEditNumerics:INTERFACE_ROW_GAP_PT,
			flexCols: Array([true, false]),
			children: Array([
				Column(
					gapPt: SpecEditNumerics:LABEL_PAIR_GAP_PT,
					children: Array([
						Label(text: SpecEditStrings:LABEL_DEFAULT_MONO),
						Label(text: SpecEditStrings:DESC_DEFAULT_MONO, style: TextStyle:CAPTION, muted: true)
					])
				),
				monoSwitch,
				Column(
					gapPt: SpecEditNumerics:LABEL_PAIR_GAP_PT,
					children: Array([
						Label(text: SpecEditStrings:LABEL_DEFAULT_WRAP),
						Label(text: SpecEditStrings:DESC_DEFAULT_WRAP, style: TextStyle:CAPTION, muted: true)
					])
				),
				wrapSwitch,
				Column(
					gapPt: SpecEditNumerics:LABEL_PAIR_GAP_PT,
					children: Array([
						Label(text: SpecEditStrings:LABEL_SHOW_TREE),
						Label(text: SpecEditStrings:DESC_SHOW_TREE, style: TextStyle:CAPTION, muted: true)
					])
				),
				treeSwitch
			])
		);

		return Column(
			gapPt: SpecEditNumerics:SECTION_GAP_PT,
			children: Array([
				Label(text: SpecEditStrings:SETTINGS_LABEL_INTERFACE, heading: true),
				Frame(
					title: SpecEditStrings:SECTION_INTERFACE_DEFAULTS,
					fillBg: true,
					child: defaultsGrid
				)
			])
		);
	}

	Function is sync(){
		monoSwitch:setChecked(next: vm:model:defaultMonospace);
		wrapSwitch:setChecked(next: vm:model:defaultWrap);
		treeSwitch:setChecked(next: vm:model:defaultShowFileTree);
	}
}