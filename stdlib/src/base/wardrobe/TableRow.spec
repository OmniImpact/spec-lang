#! Package base:wardrobe
#! Structured row payload for [TableView] with optional numeric sort keys, row tint, and stable key.

## Row descriptor accepted by [TableView:setTableRows] and `tableRowsEmitter`.
Class is TableRow{
	replace [String] is namespace: ['base', 'wardrobe'];

	merge [[String]] is using: [
		['base', 'struct', Array]
	];

	Array of String is cells: Array();
	Array of Int is sortNums: Array();
	Array of Boolean is hasSortNum: Array();
	Int is rowTintKind: 0;
	String is rowKey: '';
	Boolean is canActivate: true;
	String is badgeText: '';
	Boolean is badgeClickable: false;
}
