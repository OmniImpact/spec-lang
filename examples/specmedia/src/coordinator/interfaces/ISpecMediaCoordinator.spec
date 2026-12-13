#! Package specmedia:coordinator:interfaces
#! Capability contract driving [SpecMediaView].

## Interface driving [SpecMediaView] to display loaded media libraries, menus, and media tabs.
Interface is ISpecMediaCoordinator{
	replace [String] is namespace: ['specmedia', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', [BoolEmitter, IntEmitter]],
		['base', 'scrap', MenuEntry],
		['base', 'wardrobe', TreeNode],
		['specmedia', 'coordinator', 'interfaces', MediaTabEntry]
	];

	## Returns the window title.
	Function of String is windowTitle();

	## Returns the top menu bar entries (`File -> Open / Close / Quit`).
	Function of Array of MenuEntry is topMenuBarMenus();

	## Builds the root [TreeNode] hierarchy of loaded media libraries and codecs.
	Function of Array of TreeNode is codecTreeRoots();

	## Emits whether the Open File dialog is visible.
	Function of BoolEmitter is fileOpenEm();

	## Emits a revision counter whenever opened media tabs change.
	Function of IntEmitter is tabsRevision();

	## Returns the currently opened [MediaTabEntry] tabs.
	Function of Array of MediaTabEntry is mediaTabs();

	## Emits the active tab index.
	Function of IntEmitter is activeTabIndex();

	## Selects tab at [index].
	Function is selectTab(Int is index);

	## Opens [path] and creates one tab per supporting decoder.
	Function is openPath(String is path);

	## Opens the first selected path from [paths], or cancels if empty.
	Function is openPaths(Array of String is paths);

	## Cancels the open-file dialog.
	Function is cancelOpen();

	## Closes the currently opened file and its tabs.
	Function is closeFile();
}
