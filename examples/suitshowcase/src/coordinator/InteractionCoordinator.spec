#! Package suitshowcase:coordinator
#! Sub-Coordinator owning the Interaction, Drag & Drop & Reorder gallery page state.

Class of IInteractionCoordinator is InteractionCoordinator{
	replace [String] is namespace: ['suitshowcase', 'coordinator'];

	merge [[String]] is using: [
		['base', 'signal', TextEmitter],
		['suitshowcase', 'util', ShowcaseStrings],
		['suitshowcase', 'coordinator', 'interfaces', IInteractionCoordinator]
	];

	local TextEmitter is statusEm: (initial: ShowcaseStrings:DEFAULT_INTERACT_STATUS);
	local TextEmitter is dropEm: (initial: 'Drop Zone — drag an item here');

	replace Function of TextEmitter is statusText(){ return statusEm; }
	replace Function of TextEmitter is dropZoneText(){ return dropEm; }

	replace Function is onMouseFollow(Int is mx, Int is my){
		statusEm:emit(value: "MouseFollow: ({{mx}}, {{my}})");
	}

	replace Function is onDragStart(String is payload){
		statusEm:emit(value: "Dragging: {{payload}}");
	}

	replace Function is onDrop(String is payload){
		dropEm:emit(value: "Dropped: {{payload}}");
		statusEm:emit(value: "Dropped payload: {{payload}}");
	}

	replace Function is onTabBarReorder(Int is fromIdx, Int is toIdx){
		statusEm:emit(value: "TabBar reordered: {{fromIdx}} -> {{toIdx}}");
	}

	replace Function is onTabContainerReorder(Int is fromIdx, Int is toIdx){
		statusEm:emit(value: "TabContainer reordered: {{fromIdx}} -> {{toIdx}}");
	}

	replace Function is onSectionHSelect(Int is idx){
		statusEm:emit(value: "SegmentH selected: {{idx}}");
	}

	replace Function is onSectionHReorder(Int is fromIdx, Int is toIdx){
		statusEm:emit(value: "SegmentH reordered: {{fromIdx}} -> {{toIdx}}");
	}

	replace Function is onSectionVSelect(Int is idx){
		statusEm:emit(value: "SegmentV selected: {{idx}}");
	}

	replace Function is onSectionVReorder(Int is fromIdx, Int is toIdx){
		statusEm:emit(value: "SegmentV reordered: {{fromIdx}} -> {{toIdx}}");
	}
}
