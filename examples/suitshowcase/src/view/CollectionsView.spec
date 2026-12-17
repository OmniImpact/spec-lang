#! Package suitshowcase:view
#! Collections showcase view: Wardrobe ListView (selectable + reorderable) and TableView (sortable + cell widgets).

Class of SuitView is CollectionsView{
	replace [String] is namespace: ['suitshowcase', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'stitch', SuitView],
		['base', 'wardrobe', [ListView, TableView]],
		['suitshowcase', 'coordinator', 'interfaces', ICollectionsCoordinator]
	];

	local held Function is bindRowSwitch(TableView is tbl, ICollectionsCoordinator is coord, Int is row, Boolean is initOn){
		local Switch is sw: (checked: initOn);
		local Switch is swRef: sw;
		sw:onChange: local Function(Boolean is next){
			local Int is curRow: tbl:rowOfWidget(widget: swRef);
			tbl:setCellSortNumForWidget(widget: swRef, col: 3, num: coord:sortNumForSwitch(next: next));
			coord:onRowSwitchChanged(rowIdx: curRow, next: next);
		};
		tbl:setCellWidget(
			row: row,
			col: 3,
			widget: sw,
			sortNum: coord:sortNumForSwitch(next: initOn),
			hasSortNum: true
		);
	}

	held Function of Node is buildListSection(ICollectionsCoordinator is coord){
		Column(
			gapPt: 10.0,
			children: Array([
				Label(text: 'ListView', bold: true),
				FlowH(
					mainGapPt: 16.0,
					crossGapPt: 10.0,
					children: Array([
						Column(
							gapPt: 4.0,
							children: Array([
								Label(text: 'Standard Selectable', sizeMultiplier: 0.9, muted: true),
								ListView(
									items: coord:baseItems(),
									selectedIndex: 1,
									minWidthPt: 190.0,
									heightPt: 140.0,
									onSelect: coord:onBaseListSelect
								)
							])
						),
						Column(
							gapPt: 4.0,
							children: Array([
								Label(text: 'Reorderable (Drag Rows)', sizeMultiplier: 0.9, muted: true),
								ListView(
									items: coord:reorderItems(),
									selectedIndex: 0,
									reorderable: true,
									minWidthPt: 200.0,
									heightPt: 140.0,
									onSelect: coord:onReorderListSelect,
									onReorder: coord:onReorderListReorder
								)
							])
						)
					])
				),
				Label(text: coord:listStatusText(), muted: true)
			])
		)
	}

	held Function of Node is buildTableSection(ICollectionsCoordinator is coord){
		local TableView is tbl: (
			columns: coord:tableColumns(),
			colWidthsPt: coord:tableColWidths(),
			rows: coord:tableRows(),
			selectedIndex: 0,
			sortable: true,
			autoSort: true,
			flexCol: 1,
			minWidthPt: 420.0,
			heightPt: 170.0,
			onSelect: coord:onTableSelect,
			onDoubleClick: coord:onTableDoubleClick,
			onSort: coord:onTableSort
		);
		CollectionsView:bindRowSwitch(tbl: tbl, coord: coord, row: 0, initOn: true);
		CollectionsView:bindRowSwitch(tbl: tbl, coord: coord, row: 1, initOn: false);
		CollectionsView:bindRowSwitch(tbl: tbl, coord: coord, row: 2, initOn: true);
		CollectionsView:bindRowSwitch(tbl: tbl, coord: coord, row: 3, initOn: false);
		CollectionsView:bindRowSwitch(tbl: tbl, coord: coord, row: 4, initOn: true);
		CollectionsView:bindRowSwitch(tbl: tbl, coord: coord, row: 5, initOn: false);

		Column(
			gapPt: 10.0,
			children: Array([
				Label(text: 'TableView', bold: true),
				tbl,
				Label(text: coord:tableStatusText(), muted: true)
			])
		)
	}

	held Function of Node is build(ICollectionsCoordinator is coord){
		ScrollView(
			child: Padding(
				all: 12.0,
				child: Column(
					gapPt: 12.0,
					children: Array([
						Label(text: 'Lists & Tables', sizeMultiplier: 1.25, bold: true),
						Label(text: 'Wardrobe ListView (selection, keyboard nav, 6-dot drag reorder) and TableView (sortable headers, resizable columns, cell widgets).', muted: true),
						CollectionsView:buildListSection(coord: coord),
						CollectionsView:buildTableSection(coord: coord)
					])
				)
			),
			showEndCaps: true,
			showJumpButtons: true
		)
	}
}
