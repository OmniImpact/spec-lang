#! Package suitshowcase:coordinator:interfaces
#! Cohesive CIMV interface hoisted into [InteractionView].

Interface is IInteractionCoordinator{
	replace [String] is namespace: ['suitshowcase', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'signal', TextEmitter]
	];

	## Returns the reactive interaction status text emitter.
	Function of TextEmitter is statusText();

	## Returns the reactive drop zone status text emitter.
	Function of TextEmitter is dropZoneText();

	## Handles pointer coordinates from [MouseFollow].
	Function is onMouseFollow(Int is mx, Int is my);

	## Handles drag start for [payload].
	Function is onDragStart(String is payload);

	## Handles drop of [payload] onto the drop target.
	Function is onDrop(String is payload);

	## Handles [TabBar] reorder events.
	Function is onTabBarReorder(Int is fromIdx, Int is toIdx);

	## Handles [TabContainer] reorder events.
	Function is onTabContainerReorder(Int is fromIdx, Int is toIdx);

	## Handles [SectionH] selection events.
	Function is onSectionHSelect(Int is idx);

	## Handles [SectionH] reorder events.
	Function is onSectionHReorder(Int is fromIdx, Int is toIdx);

	## Handles [SectionV] selection events.
	Function is onSectionVSelect(Int is idx);

	## Handles [SectionV] reorder events.
	Function is onSectionVReorder(Int is fromIdx, Int is toIdx);
}
