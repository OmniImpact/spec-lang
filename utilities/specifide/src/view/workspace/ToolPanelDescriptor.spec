#! Package specifide:view:workspace
#! Data-driven descriptor pairing a dockable tool window's view, metadata, menu entry, and persistence.

## Describes a single dockable tool window registered with `WorkspaceView`.
Class is ToolPanelDescriptor{
	replace [String] is namespace: ['specifide', 'view', 'workspace'];

	merge [[String]] is using: [
		['base', 'signal', BoolEmitter],
		['base', 'scrap', [MenuEntry, TabToolbar]],
		['base', 'stitch', SuitView]
	];

	String is id: '';
	String is title: '';
	String is defaultContainerId: '';
	Boolean is defaultVisible: true;
	SuitView is view;
	BoolEmitter is visibleEmitter: (initial: true);
	MenuEntry is menuItem: ();
	TabToolbar is toolbar: ();
	String is lastContainerId: '';

	## Initializes a [ToolPanelDescriptor] for a dockable tool window.
	replace Function is init(
		String is id,
		String is title,
		String is defaultContainerId,
		SuitView is view,
		BoolEmitter is visibleEmitter,
		Boolean is defaultVisible: true
	){
		:id: id;
		:title: title;
		:defaultContainerId: defaultContainerId;
		lastContainerId: defaultContainerId;
		:view: view;
		:visibleEmitter: visibleEmitter;
		:defaultVisible: defaultVisible;
	}
}
