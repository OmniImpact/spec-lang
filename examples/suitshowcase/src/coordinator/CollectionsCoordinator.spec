#! Package suitshowcase:coordinator
#! Sub-Coordinator owning the Lists & Tables gallery page state.

Class of ICollectionsCoordinator is CollectionsCoordinator{
	replace [String] is namespace: ['suitshowcase', 'coordinator'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', TextEmitter],
		['suitshowcase', 'model', ShowcaseGalleryModel],
		['suitshowcase', 'coordinator', 'interfaces', ICollectionsCoordinator]
	];

	ShowcaseGalleryModel is model: ();

	local TextEmitter is listStatusEm: (initial: 'Select or drag-reorder list items.');
	local TextEmitter is tableStatusEm: (initial: 'Click headers to sort, drag dividers to resize, or click rows.');

	replace Function of TextEmitter is listStatusText(){ return listStatusEm; }
	replace Function of TextEmitter is tableStatusText(){ return tableStatusEm; }
	replace Function of Array of String is baseItems(){ return model:getListBaseItems(); }
	replace Function of Array of String is reorderItems(){ return model:getListReorderItems(); }

	replace Function of Array of String is tableColumns(){
		return Array(['Widget', 'Package', 'Status', 'Active']);
	}

	replace Function of Array of Float is tableColWidths(){
		return Array([130.0, 110.0, 90.0, 70.0]);
	}

	replace Function of Array of Array of String is tableRows(){
		return Array([
			Array(['Toast', 'base:wardrobe', 'Ported', '']),
			Array(['Popover', 'base:wardrobe', 'Ported', '']),
			Array(['ListView', 'base:wardrobe', 'Ported', '']),
			Array(['TableView', 'base:wardrobe', 'Ported', '']),
			Array(['DateSelector', 'base:suit', 'Ported', '']),
			Array(['TimeSelector', 'base:suit', 'Ported', ''])
		]);
	}

	replace Function is onBaseListSelect(Int is idx){
		listStatusEm:emit(value: "Selected list item #{{idx}}: {{model:listBaseItemAt(idx: idx)}}");
	}

	replace Function is onReorderListSelect(Int is idx){
		listStatusEm:emit(value: "Reorderable item selected: #{{idx}}");
	}

	replace Function is onReorderListReorder(Int is fromIdx, Int is toIdx){
		listStatusEm:emit(value: "Reordered item {{fromIdx}} -> {{toIdx}}");
	}

	replace Function is onTableSelect(Int is idx){
		tableStatusEm:emit(value: "Selected row #{{idx}}");
	}

	replace Function is onTableDoubleClick(Int is idx){
		tableStatusEm:emit(value: "Double-clicked row #{{idx}}");
	}

	replace Function is onTableSort(Int is colIdx, Boolean is asc){
		local String is dir: if({ asc }, { 'ASC' }, { 'DESC' });
		tableStatusEm:emit(value: "Sorted col #{{colIdx}} ({{dir}})");
	}

	replace Function of Int is sortNumForSwitch(Boolean is next){
		return if({ next }, { 1 }, { 0 });
	}

	replace Function is onRowSwitchChanged(Int is rowIdx, Boolean is next){
		local String is state: if({ next }, { 'ON' }, { 'OFF' });
		tableStatusEm:emit(value: "Row #{{rowIdx}} switch: {{state}}");
	}
}
