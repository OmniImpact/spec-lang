#! Package specwidgets:coordinator:interfaces
#! Cohesive CIMV interface for the left item list and Add buttons.

## Capability contract for the left-hand item list panel.
Interface is IItemListCoordinator{
	replace [String] is namespace: ['specwidgets', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'signal', [IntEmitter, StringListEmitter]]
	];

	## Item labels starting with `Widget Properties` followed by each item.
	Function of StringListEmitter is itemLabels();

	## Selected row index (`0` = Widget Properties, `1..N` = items).
	Function of IntEmitter is selectedRowIndex();

	## Selects row [idx] (`0` = Widget Properties).
	Function is selectRow(Int is idx);

	## Opens context menu for right-clicked row [idx] at ([x], [y]).
	Function is onItemRightClick(Int is idx, Int is x, Int is y);

	## Reorders item from [fromIdx] to [toIdx] (`0` = Widget Properties stays fixed).
	Function is reorderRow(Int is fromIdx, Int is toIdx);

	## Adds a new Surface item and selects it.
	Function is addSurface();

	## Adds a new Line item and selects it.
	Function is addLine();

	## Adds a new Text item and selects it.
	Function is addText();
}
