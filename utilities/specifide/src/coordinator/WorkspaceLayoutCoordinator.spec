#! Package specifide:coordinator
#! Feature coordinator for persisted dockable toolbar layout and generic tool-window visibility.

## Implements [IWorkspaceLayoutCoordinator] over [IAppConfigStore].
Class of IWorkspaceLayoutCoordinator is WorkspaceLayoutCoordinator{
	replace [String] is namespace: ['specifide', 'coordinator'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, TextEmitter]],
		['base', 'struct', Map],
		['specifide', 'coordinator', 'interfaces', [IAppConfigStore, IIdeHost, IWorkspaceLayoutCoordinator, InMemoryAppConfigStore, NoOpIdeHost]]
	];

	local IAppConfigStore is configStore: InMemoryAppConfigStore();
	local IIdeHost is host: NoOpIdeHost();
	local String is toolbarLayoutJson: '';
	local Map of BoolEmitter is toolEmitters: Map();
	local TextEmitter is activateToolEm: (initial: '');

	## Initializes [WorkspaceLayoutCoordinator] with [configStore] and [host].
	replace Function is init(
		IAppConfigStore is configStore: InMemoryAppConfigStore(),
		IIdeHost is host: NoOpIdeHost()
	){
		:configStore: configStore;
		:host: host;
		toolbarLayoutJson: :configStore:loadToolbarLayout();
	}

	## Replaces outbound host reference during teardown.
	Function is destroy(){
		host: NoOpIdeHost();
	}

	replace Function of String is toolbarLayout(){ return toolbarLayoutJson; }

	replace Function is saveToolbarLayout(String is json){
		toolbarLayoutJson: json;
		configStore:saveToolbarLayout(json: json);
	}

	replace Function of BoolEmitter is toolVisible(String is toolId, Boolean is defaultVisible: true){
		if { toolEmitters:has(key: toolId) } then {
			return toolEmitters:get(key: toolId, default: BoolEmitter(initial: defaultVisible));
		}
		local Boolean is initial: configStore:loadToolVisible(toolId: toolId, defaultVisible: defaultVisible);
		local BoolEmitter is em: (initial: initial);
		toolEmitters:set(key: toolId, value: em);
		return em;
	}

	replace Function is toggleTool(String is toolId){
		local BoolEmitter is em: toolVisible(toolId: toolId, defaultVisible: true);
		setToolVisible(toolId: toolId, visible: !em:current());
	}

	replace Function is setToolVisible(String is toolId, Boolean is visible){
		local BoolEmitter is em: toolVisible(toolId: toolId, defaultVisible: visible);
		if { em:current() == visible } then { return; }
		em:emit(value: visible);
		configStore:saveToolVisible(toolId: toolId, visible: visible);
		host:requestUiRedraw();
	}

	replace Function of TextEmitter is toolActivated(){
		return activateToolEm;
	}

	replace Function is activateTool(String is toolId){
		setToolVisible(toolId: toolId, visible: true);
		activateToolEm:emit(value: toolId);
		host:requestUiRedraw();
	}
}
