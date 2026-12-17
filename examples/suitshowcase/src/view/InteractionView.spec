#! Package suitshowcase:view
#! Interaction, Drag & Drop & Reorder showcase view.

Class of SuitView is InteractionView{
	replace [String] is namespace: ['suitshowcase', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'stitch', SuitView],
		['suitshowcase', 'coordinator', 'interfaces', IInteractionCoordinator]
	];

	held Function of Node is buildDragDropSection(IInteractionCoordinator is coord){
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
							onDragStart: coord:onDragStart
						),
						Draggable(
							child: Button(label: 'Beta Item'),
							payload: 'beta',
							dragLabel: 'Dragging Beta',
							onDragStart: coord:onDragStart
						),
						Draggable(
							child: Button(label: 'Gamma Item'),
							payload: 'gamma',
							dragLabel: 'Dragging Gamma',
							onDragStart: coord:onDragStart
						)
					])
				),
				DropTarget(
					child: Panel(child: Label(text: coord:dropZoneText(), muted: true), heightPt: 52.0),
					onDrop: coord:onDrop
				)
			])
		)
	}

	held Function of Node is buildReorderSection(IInteractionCoordinator is coord){
		Column(
			gapPt: 10.0,
			children: Array([
				Label(text: 'Draggable TabBar & TabContainer', bold: true),
				TabBar(
					tabs: Array(['Files', 'Search', 'Debug', 'Terminal']),
					selectedIndex: 0,
					draggable: true,
					onReorder: coord:onTabBarReorder
				),
				TabContainer(
					titles: Array(['First', 'Second', 'Third']),
					pages: Array([
						Label(text: 'First tab content (drag tabs above to reorder)'),
						Label(text: 'Second tab content'),
						Label(text: 'Third tab content')
					]),
					draggable: true,
					onReorder: coord:onTabContainerReorder
				),
				Label(text: 'Draggable Segmented Buttons (SectionH & SectionV)', bold: true),
				SectionH(
					segmented: true,
					draggable: true,
					options: Array(['One', 'Two', 'Three', 'Four']),
					selectedIndex: 0,
					onSelect: coord:onSectionHSelect,
					onReorder: coord:onSectionHReorder
				),
				SectionV(
					segmented: true,
					draggable: true,
					options: Array(['Top', 'Middle', 'Bottom']),
					selectedIndex: 0,
					onSelect: coord:onSectionVSelect,
					onReorder: coord:onSectionVReorder
				)
			])
		)
	}

	held Function of Node is build(IInteractionCoordinator is coord){
		ScrollView(
			child: Padding(
				all: 12.0,
				child: Column(
					gapPt: 10.0,
					children: Array([
						Label(text: 'Interaction, Drag & Drop & Reorder', sizeMultiplier: 1.25, bold: true),
						Label(text: coord:statusText(), muted: true),
						Label(text: 'MouseFollow (Crosshair & Follower Badge)', bold: true),
						MouseFollow(
							child: Panel(child: Label(text: 'Move pointer inside this panel', muted: true), heightPt: 64.0),
							badgeText: 'Tracking',
							showCrosshair: true,
							onFollow: coord:onMouseFollow
						),
						InteractionView:buildDragDropSection(coord: coord),
						InteractionView:buildReorderSection(coord: coord)
					])
				)
			),
			showEndCaps: true,
			showJumpButtons: true
		)
	}
}
