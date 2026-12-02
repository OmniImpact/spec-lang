#! Package suitshowcase:view
#! Interaction, Drag & Drop & Reorder showcase view.

Class is InteractionView{
	replace [String] is namespace: ['suitshowcase', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', 'layout', [Node, Row, Column, Padding]],
		['base', 'scrap', [Label, Button, ScrollView, TabBar, TabContainer, SectionH, SectionV, Panel, Draggable, DropTarget, MouseFollow]],
		['suitshowcase', 'util', ShowcaseStrings],
		['suitshowcase', 'viewmodel', ShowcaseViewModel]
	];

	held Function of Node is buildDragDropSection(ShowcaseViewModel is vm, Label is statusLbl){
		local Label is dropLbl: Label(text: 'Drop Zone — drag an item here', muted: true);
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
							onDragStart: local Function(String is p){ statusLbl:setText(next: 'Dragging: ' . p); vm:requestRedraw(); }
						),
						Draggable(
							child: Button(label: 'Beta Item'),
							payload: 'beta',
							dragLabel: 'Dragging Beta',
							onDragStart: local Function(String is p){ statusLbl:setText(next: 'Dragging: ' . p); vm:requestRedraw(); }
						),
						Draggable(
							child: Button(label: 'Gamma Item'),
							payload: 'gamma',
							dragLabel: 'Dragging Gamma',
							onDragStart: local Function(String is p){ statusLbl:setText(next: 'Dragging: ' . p); vm:requestRedraw(); }
						)
					])
				),
				DropTarget(
					child: Panel(child: dropLbl, heightPt: 52.0),
					onDrop: local Function(String is payload){
						dropLbl:setText(next: 'Dropped: ' . payload);
						statusLbl:setText(next: 'Dropped payload: ' . payload);
						vm:requestRedraw();
					}
				)
			])
		)
	}

	held Function of Node is buildReorderSection(ShowcaseViewModel is vm, Label is statusLbl){
		Column(
			gapPt: 10.0,
			children: Array([
				Label(text: 'Draggable TabBar & TabContainer', bold: true),
				TabBar(
					tabs: Array(['Files', 'Search', 'Debug', 'Terminal']),
					selectedIndex: 0,
					draggable: true,
					onReorder: local Function(Int is fromIdx, Int is toIdx){
						statusLbl:setText(next: 'TabBar reordered: ' . (fromIdx as String) . ' -> ' . (toIdx as String));
						vm:requestRedraw();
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
						statusLbl:setText(next: 'TabContainer reordered: ' . (fromIdx as String) . ' -> ' . (toIdx as String));
						vm:requestRedraw();
					}
				),
				Label(text: 'Draggable Segmented Buttons (SectionH & SectionV)', bold: true),
				SectionH(
					segmented: true,
					draggable: true,
					options: Array(['One', 'Two', 'Three', 'Four']),
					selectedIndex: 0,
					onSelect: local Function(Int is idx){
						statusLbl:setText(next: 'SegmentH selected: ' . (idx as String));
						vm:requestRedraw();
					},
					onReorder: local Function(Int is fromIdx, Int is toIdx){
						statusLbl:setText(next: 'SegmentH reordered: ' . (fromIdx as String) . ' -> ' . (toIdx as String));
						vm:requestRedraw();
					}
				),
				SectionV(
					segmented: true,
					draggable: true,
					options: Array(['Top', 'Middle', 'Bottom']),
					selectedIndex: 0,
					onSelect: local Function(Int is idx){
						statusLbl:setText(next: 'SegmentV selected: ' . (idx as String));
						vm:requestRedraw();
					},
					onReorder: local Function(Int is fromIdx, Int is toIdx){
						statusLbl:setText(next: 'SegmentV reordered: ' . (fromIdx as String) . ' -> ' . (toIdx as String));
						vm:requestRedraw();
					}
				)
			])
		)
	}

	held Function of Node is build(ShowcaseViewModel is vm){
		local Label is interactEcho: Label(text: ShowcaseStrings:DEFAULT_INTERACT_STATUS, muted: true);
		ScrollView(
			child: Padding(
				all: 12.0,
				child: Column(
					gapPt: 10.0,
					children: Array([
						Label(text: 'Interaction, Drag & Drop & Reorder', sizeMultiplier: 1.25, bold: true),
						interactEcho,
						Label(text: 'MouseFollow (Crosshair & Follower Badge)', bold: true),
						MouseFollow(
							child: Panel(child: Label(text: 'Move pointer inside this panel', muted: true), heightPt: 64.0),
							badgeText: 'Tracking',
							showCrosshair: true,
							onFollow: local Function(Int is mx, Int is my){
								interactEcho:setText(next: 'MouseFollow: (' . (mx as String) . ', ' . (my as String) . ')');
								vm:requestRedraw();
							}
						),
						InteractionView:buildDragDropSection(vm: vm, statusLbl: interactEcho),
						InteractionView:buildReorderSection(vm: vm, statusLbl: interactEcho)
					])
				)
			),
			showEndCaps: true,
			showJumpButtons: true
		)
	}
}
