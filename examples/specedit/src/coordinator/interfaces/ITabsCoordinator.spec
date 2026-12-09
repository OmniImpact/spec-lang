#! Package specedit:coordinator:interfaces
#! Interface contract driving the tab strip ([TabContainer]) in [EditorView].

Interface is ITabsCoordinator{
	replace [String] is namespace: ['specedit', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'signal', [IntEmitter, StringListEmitter]]
	];

	## Reactive tab title list and selected tab index.
	Function of StringListEmitter is getTabTitles();
	Function of IntEmitter is getSelectedIndex();

	## User tab commands.
	Function is selectTab(Int is index);
	Function is reorderTab(Int is fromIdx, Int is toIdx);
	Function is closeTab(Int is index);
	Function is showTabContextMenu(Int is index, Int is x, Int is y);
}
