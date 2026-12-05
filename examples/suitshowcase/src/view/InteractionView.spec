#! Package suitshowcase:view
#! Interaction, Drag & Drop & Reorder showcase view.

Class of SuitView is InteractionView{
	replace [String] is namespace: ['suitshowcase', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', TextEmitter],
		['base', 'stitch', SuitView],
		['suitshowcase', 'util', ShowcaseStrings],
		['suitshowcase', 'viewmodel', ShowcaseViewModel]
	];

	held Function of Node is buildDragDropSection(TextEmitter is statusEm){
		local TextEmitter is dropEm: TextEmitter(initial: 'Drop Zone — drag an item here');
		Column(
			gapPt: 10.0,
			children: Array([
				Label(text: 'Draggable (with Gripper) & DropTarget', bold: true),
				Row(
					gapPt: 8.0,
					children: Array([
						Draggable(
							child: Button(label: 'Alpha Item'),
							payload: 'alpha',
							dragLabel: 'Dragging Alpha',
							onDragStart: local Function(String is p){ statusEm:emit(value: 'Dragging: ' . p); }
						),
						Draggable(
							child: Button(label: 'Beta Item'),
							payload: 'beta',
							dragLabel: 'Dragging Beta',
							onDragStart: local Function(String is p){ statusEm:emit(value: 'Dragging: ' . p); }
						),
						Draggable(
							child: Button(label: 'Gamma Item'),
							payload: 'gamma',
							dragLabel: 'Dragging Gamma',
							onDragStart: local Function(String is p){ statusEm:emit(value: 'Dragging: ' . p); }
						)
					])
				),
				DropTarget(
					child: Panel(child: Label(text: dropEm, muted: true), heightPt: 52.0),
					onDrop: local Function(String is payload){
						dropEm:emit(value: 'Dropped: ' . payload);
						statusEm:emit(value: 'Dropped payload: ' . payload);
					}
				)
			])
		)
	}

	held Function of Node is buildReorderSection(TextEmitter is statusEm){
		Column(
			gapPt: 10.0,
			children: Array([
				Label(text: 'Draggable TabBar & TabContainer', bold: true),
				TabBar(
					tabs: Array(['Files', 'Search', 'Debug', 'Terminal']),
					selectedIndex: 0,
					draggable: true,
					onReorder: local Function(Int is fromIdx, Int is toIdx){
						statusEm:emit(value: 'TabBar reordered: ' . (fromIdx as String) . ' -> ' . (toIdx as String));
					}
				),
				TabContainer(
					titles: Array(['First', 'Second', 'Third']),
					pages: Array([
						Label(text: 'First tab content (drag tabs above to reorder)'),
						Label(text: 'Second tab content'),
						Label(text: 'Third tab content')
					]),
					draggable: true,
					onReorder: local Function(Int is fromIdx, Int is toIdx){
						statusEm:emit(value: 'TabContainer reordered: ' . (fromIdx as String) . ' -> ' . (toIdx as String));
					}
				),
				Label(text: 'Draggable Segmented Buttons (SectionH & SectionV)', bold: true),
				SectionH(
					segmented: true,
					draggable: true,
					options: Array(['One', 'Two', 'Three', 'Four']),
					selectedIndex: 0,
					onSelect: local Function(Int is idx){
						statusEm:emit(value: 'SegmentH selected: ' . (idx as String));
					},
					onReorder: local Function(Int is fromIdx, Int is toIdx){
						statusEm:emit(value: 'SegmentH reordered: ' . (fromIdx as String) . ' -> ' . (toIdx as String));
					}
				),
				SectionV(
					segmented: true,
					draggable: true,
					options: Array(['Top', 'Middle', 'Bottom']),
					selectedIndex: 0,
					onSelect: local Function(Int is idx){
						statusEm:emit(value: 'SegmentV selected: ' . (idx as String));
					},
					onReorder: local Function(Int is fromIdx, Int is toIdx){
						statusEm:emit(value: 'SegmentV reordered: ' . (fromIdx as String) . ' -> ' . (toIdx as String));
					}
				)
			])
		)
	}

	held Function of Node is build(ShowcaseViewModel is _vm){
		local TextEmitter is statusEm: TextEmitter(initial: ShowcaseStrings:DEFAULT_INTERACT_STATUS);
		ScrollView(
			child: Padding(
				all: 12.0,
				child: Column(
					gapPt: 10.0,
					children: Array([
						Label(text: 'Interaction, Drag & Drop & Reorder', sizeMultiplier: 1.25, bold: true),
						Label(text: statusEm, muted: true),
						Label(text: 'MouseFollow (Crosshair & Follower Badge)', bold: true),
						MouseFollow(
							child: Panel(child: Label(text: 'Move pointer inside this panel', muted: true), heightPt: 64.0),
							badgeText: 'Tracking',
							showCrosshair: true,
							onFollow: local Function(Int is mx, Int is my){
								statusEm:emit(value: 'MouseFollow: (' . (mx as String) . ', ' . (my as String) . ')');
							}
						),
						InteractionView:buildDragDropSection(statusEm: statusEm),
						InteractionView:buildReorderSection(statusEm: statusEm)
					])
				)
			),
			showEndCaps: true,
			showJumpButtons: true
		)
	}
}
