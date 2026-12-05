#! Package specedit:view:settings
#! Locations settings category view using Row, Column, Panel, Grid, Draggable, and DropTarget.

Class of BaseView is LocationsSettingsView{
	replace [String] is namespace: ['specedit', 'view', 'settings'];

	merge [[String]] is using: [
		['specedit', 'util', SpecEditStrings],
		['specedit', 'view', BaseView],
		['specedit', 'viewmodel', SettingsViewModel]
	];

	SettingsViewModel is vm: SettingsViewModel();
	Grid is listGrid: Grid(columns: 1, rowGapPt: 2.0);

	local Function is rebuildRows(){
		local Array of Node is rows: Array();
		local Int is count: vm:pinned:paths:length();
		if({ count == 0 }, {
			rows:add(item: Label(text: 'No pinned locations.', muted: true) as Node);
		}, {
			times(count: count, worker: local Function(Int is i){
				local Int is rowIdx: i;
				local String is nm: vm:pinned:names:get(index: i);
				local String is pp: vm:pinned:paths:get(index: i);
				local Boolean is canRemove: !vm:pinned:isDefaultAt(index: i);
				rows:add(item: DropTarget(
					onDrop: local Function(String is payload){
						local Int is fromIdx: payload:parseInt(default: -1);
						if({ fromIdx >= 0 && fromIdx != rowIdx }, {
							vm:movePinned(fromIdx: fromIdx, toIdx: rowIdx);
						});
					},
					child: Draggable(
						showGrip: true,
						payload: rowIdx as String,
						dragLabel: nm,
						child: Row(
							gapPt: 6.0,
							flexFlags: Array([true, false]),
							children: Array([
								Label(text: nm . '  (' . pp . ')'),
								Button(
									label: SpecEditStrings:BTN_REMOVE,
									compact: true,
									visible: canRemove,
									onClick: local Function(){ vm:removePinned(index: rowIdx); }
								)
							])
						)
					)
				) as Node);
			});
		});
		listGrid:setChildren(children: rows);
		listGrid:applyTheme(theme: listGrid:activeTheme);
		listGrid:setScale(scale: listGrid:activeScale);
		listGrid:markLayoutDirty();
	}

	Function of Node is build(){
		listGrid: Grid(columns: 1, rowGapPt: 2.0);
		rebuildRows();
		Column(
			gapPt: SpecEditNumerics:SECTION_GAP_PT,
			children: Array([
				Row(
					gapPt: SpecEditNumerics:SECTION_HEADER_GAP_PT,
					flexFlags: Array([true, false]),
					children: Array([
						Label(text: SpecEditStrings:SETTINGS_LABEL_LOCATIONS, bold: true, sizeMultiplier: 1.15),
						Row(
							gapPt: SpecEditNumerics:CONTROL_ROW_GAP_PT,
							children: Array([
								Button(
									label: SpecEditStrings:BTN_PIN_CURRENT,
									tooltip: SpecEditStrings:TOOLTIP_PIN_CURRENT,
									onClick: local Function(){ vm:pinCurrentDirectory(); }
								),
								Button(
									label: SpecEditStrings:BTN_ADD_LOCATION,
									tooltip: SpecEditStrings:TOOLTIP_ADD_LOCATION,
									onClick: local Function(){ vm:requestAddLocation(); }
								)
							])
						)
					])
				),
				Label(text: SpecEditStrings:SECTION_PINNED_LOCATIONS, bold: true),
				Panel(
					paddingPt: SpecEditNumerics:PINNED_FRAME_PAD_PT,
					child: listGrid
				),
				Label(
					text: SpecEditStrings:HINT_REORDER_PINNED,
					style: TextStyle:CAPTION,
					useTextStyle: true,
					muted: true
				)
			])
		)
	}

	Function is sync(){
		rebuildRows();
	}
}
