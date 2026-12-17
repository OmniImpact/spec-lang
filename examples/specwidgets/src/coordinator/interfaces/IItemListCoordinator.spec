#! Package specwidgets:coordinator:interfaces
#! Cohesive CIMV interface for the left item list and Add buttons.

## Capability contract for the left-hand item list panel.
Interface is IItemListCoordinator{
	replace [String] is namespace: ['specwidgets', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', [IntEmitter, StringListEmitter]],
		['specwidgets', 'model', WidgetMenuItem]
	];

	## Item labels starting with `Widget Properties` and `Widget Variables` followed by each item.
	Function of StringListEmitter is itemLabels();

	## Selected row index (`0` = Widget Properties, `1` = Widget Variables, `2..N+1` = items).
	Function of IntEmitter is selectedRowIndex();

	## Selects row [idx] (`0` = Widget Properties, `1` = Widget Variables).
	Function is selectRow(Int is idx);

	## Selects row [idx] and returns context menu descriptors when [idx] is an item row (`>= 2`).
	Function of Array of WidgetMenuItem is itemContextMenuItems(Int is idx);

	## Reorders item from [fromIdx] to [toIdx] (`0` and `1` stay fixed).
	Function is reorderRow(Int is fromIdx, Int is toIdx);

	## Adds a new Surface item and selects it.
	Function is addSurface();

	## Adds a new Line item and selects it.
	Function is addLine();

	## Adds a new Text item and selects it.
	Function is addText();
}
