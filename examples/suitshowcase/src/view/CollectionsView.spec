#! Package suitshowcase:view
#! Collections showcase view: Wardrobe ListView (selectable + reorderable) and TableView (sortable + cell widgets).

Class of SuitView is CollectionsView{
	replace [String] is namespace: ['suitshowcase', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', TextEmitter],
		['base', 'stitch', SuitView],
		['base', 'wardrobe', [ListView, TableView]],
		['suitshowcase', 'viewmodel', ShowcaseViewModel]
	];

	held Function of Node is build(ShowcaseViewModel is _vm){
		local TextEmitter is listStatusEm: TextEmitter(initial: 'Select or drag-reorder list items.');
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

		local TextEmitter is tableStatusEm: TextEmitter(initial: 'Click headers to sort, drag dividers to resize, or click rows.');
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
				tableStatusEm:emit(value: "Selected row #{{idx}}");
			},
			onDoubleClick: local Function(Int is idx){
				tableStatusEm:emit(value: "Double-clicked row #{{idx}}");
			},
			onSort: local Function(Int is colIdx, Boolean is asc){
				local String is dir: Conditional:if({ asc }, { 'ASC' }, { 'DESC' });
				tableStatusEm:emit(value: "Sorted col #{{colIdx}} ({{dir}})");
			}
		);

		Loops:times(count: 6, worker: local Function(Int is r){
			local Boolean is initOn: r % 2 == 0;
			local Switch is sw: Switch(checked: initOn);
			sw:onChange: local Function(Boolean is next){
				local Int is curRow: tbl:rowOfWidget(widget: sw);
				tbl:setCellSortNumForWidget(widget: sw, col: 3, num: Conditional:if({ next }, { 1 }, { 0 }));
				local String is state: Conditional:if({ next }, { 'ON' }, { 'OFF' });
				tableStatusEm:emit(value: "Row #{{curRow}} switch: {{state}}");
			};
			tbl:setCellWidget(
				row: r,
				col: 3,
				widget: sw,
				sortNum: Conditional:if({ initOn }, { 1 }, { 0 }),
				hasSortNum: true
			);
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
												listStatusEm:emit(value: "Selected list item #{{idx}}: {{baseItems:get(index: idx)}}");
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
												listStatusEm:emit(value: "Reorderable item selected: #{{idx}}");
											},
											onReorder: local Function(Int is fromIdx, Int is toIdx){
												listStatusEm:emit(value: "Reordered item {{fromIdx}} -> {{toIdx}}");
											}
										)
									])
								)
							])
						),
						Label(text: listStatusEm, muted: true),
						Label(text: 'TableView', bold: true),
						tbl,
						Label(text: tableStatusEm, muted: true)
					])
				)
			),
			showEndCaps: true,
			showJumpButtons: true
		)
	}
}
