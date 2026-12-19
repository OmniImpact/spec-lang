#! Package specifide:coordinator:interfaces
#! Narrow coordinator interface for dockable toolbar layout and generic tool-window visibility.

## Feature coordinator interface for workspace dock layout and `Tools` menu visibility toggles.
Interface is IWorkspaceLayoutCoordinator{
	replace [String] is namespace: ['specifide', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, TextEmitter]]
	];

	## Returns the persisted dockable toolbar layout JSON string.
	Function of String is toolbarLayout();

	## Persists the dockable toolbar layout [json].
	Function is saveToolbarLayout(String is json);

	## Returns the visibility [BoolEmitter] for [toolId], initializing from persistence with [defaultVisible].
	Function of BoolEmitter is toolVisible(String is toolId, Boolean is defaultVisible: true);

	## Toggles visibility for [toolId] and persists the new state.
	Function is toggleTool(String is toolId);

	## Sets visibility for [toolId] to [visible] and persists the new state.
	Function is setToolVisible(String is toolId, Boolean is visible);

	## Emits the tool ID whenever a dockable tool tab should be brought to the front.
	Function of TextEmitter is toolActivated();

	## Ensures [toolId] is visible and activates its tab inside its dock container.
	Function is activateTool(String is toolId);
}
