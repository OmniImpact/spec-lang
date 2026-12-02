#! Package suitshowcase:view
#! Collections showcase view: Wardrobe ListView (selectable + reorderable) and TableView (sortable + cell widgets).

Class is CollectionsView{
	replace [String] is namespace: ['suitshowcase', 'view'];

	merge [[String]] is using: [
		['base', 'sys', as Conditional()],
		['base', 'sys', as Loops()],
		['base', 'struct', Array],
		['base', 'suit', 'layout', [Node, Row, Column, FlowH, Padding]],
		['base', 'scrap', [Label, Button, Switch, Panel, ScrollView]],
		['base', 'wardrobe', [ListView, TableView, TextAlign]],
		['suitshowcase', 'viewmodel', ShowcaseViewModel]
	];

	held Function of Node is build(ShowcaseViewModel is vm){
		local Label is listStatus: Label(text: 'Select or drag-reorder list items.', muted: true);
		local Array of String is baseItems: Array([
			'Alpha Component',
			'Beta Renderer',
			'Gamma Shader',
			'Delta Compositor',
			'Epsilon Layout',
			'Zeta Typography',
			'Eta Vector Cache',
			'Theta Event Bus'
		]);

		local Label is tableStatus: Label(text: 'Click headers to sort, drag dividers to resize, or click rows.', muted: true);
		local TableView is tbl: TableView(
			columns: Array(['Widget', 'Package', 'Status', 'Active']),
			colWidthsPt: Array([130.0, 110.0, 90.0, 70.0]),
			rows: Array([
				Array(['Toast', 'base:wardrobe', 'Ported', '']),
				Array(['Popover', 'base:wardrobe', 'Ported', '']),
				Array(['ListView', 'base:wardrobe', 'Ported', '']),
				Array(['TableView', 'base:wardrobe', 'Ported', '']),
				Array(['DateSelector', 'base:suit', 'Ported', '']),
				Array(['TimeSelector', 'base:suit', 'Ported', ''])
			]),
			selectedIndex: 0,
			sortable: true,
			autoSort: true,
			flexCol: 1,
			minWidthPt: 420.0,
			heightPt: 170.0,
			onSelect: local Function(Int is idx){
				tableStatus:setText(next: 'Selected row #' . idx);
				vm:requestRedraw();
			},
			onDoubleClick: local Function(Int is idx){
				tableStatus:setText(next: 'Double-clicked row #' . idx);
				vm:requestRedraw();
			},
			onSort: local Function(Int is colIdx, Boolean is asc){
				tableStatus:setText(next: 'Sorted col #' . colIdx . Conditional:if({ asc }, { ' (ASC)' }, { ' (DESC)' }));
				vm:requestRedraw();
			}
		);

		local Int is r: 0;
		Loops:while({ r < 6 }, {
			local Boolean is initOn: r % 2 == 0;
			local Switch is sw: Switch(checked: initOn);
			sw:onChange: local Function(Boolean is next){
				local Int is curRow: tbl:rowOfWidget(widget: sw);
				tbl:setCellSortNumForWidget(widget: sw, col: 3, num: Conditional:if({ next }, { 1 }, { 0 }));
				tableStatus:setText(next: 'Row #' . curRow . ' switch: ' . Conditional:if({ next }, { 'ON' }, { 'OFF' }));
				vm:requestRedraw();
			};
			tbl:setCellWidget(
				row: r,
				col: 3,
				widget: sw,
				sortNum: Conditional:if({ initOn }, { 1 }, { 0 }),
				hasSortNum: true
			);
			r: r + 1;
		});

		ScrollView(
			child: Padding(
				all: 12.0,
				child: Column(
					gapPt: 12.0,
					children: Array([
						Label(text: 'Lists & Tables', sizeMultiplier: 1.25, bold: true),
						Label(text: 'Wardrobe ListView (selection, keyboard nav, 6-dot drag reorder) and TableView (sortable headers, resizable columns, cell widgets).', muted: true),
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
											items: baseItems,
											selectedIndex: 1,
											minWidthPt: 190.0,
											heightPt: 140.0,
											onSelect: local Function(Int is idx){
												listStatus:setText(next: 'Selected list item #' . idx . ': ' . baseItems:get(index: idx));
												vm:requestRedraw();
											}
										)
									])
								),
								Column(
									gapPt: 4.0,
									children: Array([
										Label(text: 'Reorderable (Drag Rows)', sizeMultiplier: 0.9, muted: true),
										ListView(
											items: Array([
												'1. Load Assets',
												'2. Build Theme',
												'3. Measure Tree',
												'4. Arrange Bounds',
												'5. Paint Layers',
												'6. Present Frame'
											]),
											selectedIndex: 0,
											reorderable: true,
											minWidthPt: 200.0,
											heightPt: 140.0,
											onSelect: local Function(Int is idx){
												listStatus:setText(next: 'Reorderable item selected: #' . idx);
												vm:requestRedraw();
											},
											onReorder: local Function(Int is fromIdx, Int is toIdx){
												listStatus:setText(next: 'Reordered item ' . fromIdx . ' -> ' . toIdx);
												vm:requestRedraw();
											}
										)
									])
								)
							])
						),
						listStatus,
						Label(text: 'TableView', bold: true),
						tbl,
						tableStatus
					])
				)
			),
			showEndCaps: true,
			showJumpButtons: true
		)
	}
}
