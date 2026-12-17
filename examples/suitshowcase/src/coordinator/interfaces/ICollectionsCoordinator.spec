#! Package suitshowcase:coordinator:interfaces
#! Cohesive CIMV interface hoisted into [CollectionsView].

Interface is ICollectionsCoordinator{
	replace [String] is namespace: ['suitshowcase', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', TextEmitter]
	];

	## Returns the reactive ListView status text emitter.
	Function of TextEmitter is listStatusText();

	## Returns the reactive TableView status text emitter.
	Function of TextEmitter is tableStatusText();

	## Returns the standard selectable ListView items.
	Function of Array of String is baseItems();

	## Returns the reorderable ListView items.
	Function of Array of String is reorderItems();

	## Returns the TableView column headers.
	Function of Array of String is tableColumns();

	## Returns the TableView column widths.
	Function of Array of Float is tableColWidths();

	## Returns the TableView initial row data.
	Function of Array of Array of String is tableRows();

	## Handles standard ListView selection.
	Function is onBaseListSelect(Int is idx);

	## Handles reorderable ListView selection.
	Function is onReorderListSelect(Int is idx);

	## Handles reorderable ListView drag-reorder.
	Function is onReorderListReorder(Int is fromIdx, Int is toIdx);

	## Handles TableView row selection.
	Function is onTableSelect(Int is idx);

	## Handles TableView row double-click.
	Function is onTableDoubleClick(Int is idx);

	## Handles TableView column sort.
	Function is onTableSort(Int is colIdx, Boolean is asc);

	## Returns the numeric sort key (`1` or `0`) for a boolean switch state.
	Function of Int is sortNumForSwitch(Boolean is next);

	## Updates table status when row [rowIdx] switch changes to [next].
	Function is onRowSwitchChanged(Int is rowIdx, Boolean is next);
}
