#! Package specedit:viewmodel:interfaces
#! Interface contract driving the editor tab strip ([TabContainer]).

Interface is ITabsViewModel{
	replace [String] is namespace: ['specedit', 'viewmodel', 'interfaces'];

	merge [[String]] is using: [
		['base', 'signal', [IntEmitter, StringListEmitter]]
	];

	## Reactive tab strip titles and active tab index.
	Function of StringListEmitter is getTabTitles();
	Function of IntEmitter is getSelectedIndex();

	## User tab interactions.
	Function is selectTab(Int is index);
	Function is reorderTab(Int is fromIdx, Int is toIdx);
	Function is closeTab(Int is index);
	Function is showTabContextMenu(Int is index, Int is x, Int is y);
}
