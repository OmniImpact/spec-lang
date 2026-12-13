#! Package base:scrap
#! Coordinates dockable [TabToolbar] movement and JSON layout persistence across [TabToolbarContainer] instances.

Class is TabToolbarGroup{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'core', Result],
		['base', 'struct', [Array, Map]],
		['base', 'data', [JsonError, as Json()]],
		['base', 'scrap', [TabToolbar, TabToolbarContainer]]
	];

	Array of TabToolbarContainer is containers: Array();
	Array of TabToolbar is toolbars: Array();
	Function is onLayoutChange: local Function(String is layoutJson){};
	local Boolean is applyingLayout: false;

	## Registers [container] with this group and binds its group reference.
	Function is registerContainer(TabToolbarContainer is container){
		if { findContainerIndex(containerId: container:containerId) >= 0 } then { return; }
		container:group: :;
		container:hasGroup: true;
		containers:add(item: container);
	}

	## Registers [toolbar] with this group.
	Function is registerToolbar(TabToolbar is toolbar){
		if { findToolbarIndex(id: toolbar:id) >= 0 } then { return; }
		toolbars:add(item: toolbar);
	}

	## Returns the index of the registered [TabToolbar] matching [id], or `-1` if not found.
	Function of Int is findToolbarIndex(String is id){
		local Int is i: 0;
		while { i < toolbars:length() } {
			if { toolbars:get(index: i):id == id } then { return i; }
			i: i + 1;
		}
		return -1;
	}

	## Returns the index of the registered [TabToolbarContainer] matching [containerId], or `-1` if not found.
	Function of Int is findContainerIndex(String is containerId){
		local Int is i: 0;
		while { i < containers:length() } {
			if { containers:get(index: i):containerId == containerId } then { return i; }
			i: i + 1;
		}
		return -1;
	}

	## Notifies all registered containers that a toolbar drag started.
	Function is beginToolbarDrag(){
		local Int is i: 0;
		while { i < containers:length() } {
			containers:get(index: i):setDragSlotActive(active: true);
			i: i + 1;
		}
	}

	## Notifies all registered containers that a toolbar drag ended.
	Function is endToolbarDrag(){
		local Int is i: 0;
		while { i < containers:length() } {
			containers:get(index: i):setDragSlotActive(active: false);
			i: i + 1;
		}
	}

	## Broadcasts pointer coordinates during an active toolbar drag to all containers.
	Function is updateDragPointer(Int is x, Int is y, String is payload){
		local Int is i: 0;
		while { i < containers:length() } {
			containers:get(index: i):updateDropHover(x: x, y: y, payload: payload);
			i: i + 1;
		}
	}

	## Moves [toolbarId] into [targetContainerId] at [targetIndex] (`-1` appends) and persists the layout.
	Function is moveToolbar(String is toolbarId, String is targetContainerId, Int is targetIndex: -1){
		local Int is tbIdx: findToolbarIndex(id: toolbarId);
		local Int is dstIdx: findContainerIndex(containerId: targetContainerId);
		if { tbIdx < 0 || dstIdx < 0 } then { return; }
		local TabToolbar is tb: toolbars:get(index: tbIdx);
		local TabToolbarContainer is dst: containers:get(index: dstIdx);

		local Int is i: 0;
		while { i < containers:length() } {
			containers:get(index: i):detachToolbarById(id: toolbarId);
			i: i + 1;
		}
		dst:attachToolbar(toolbar: tb, index: targetIndex, selectIt: true);
		notifyLayoutChanged();
	}

	## Emits [onLayoutChange] with the current serialized layout unless restoring a layout.
	Function is notifyLayoutChanged(){
		if { applyingLayout } then { return; }
		local String is jsonStr: exportLayoutJson();
		onLayoutChange(jsonStr);
	}

	local Function of Int is resolveDefaultContainerIndex(String is defaultId){
		local Int is idx: findContainerIndex(containerId: defaultId);
		if { idx >= 0 } then { return idx; }
		if { containers:length() > 0 } then { return 0; }
		return -1;
	}

	## Places all registered toolbars into their [defaultContainerId] containers.
	Function is resetToDefaults(){
		applyingLayout: true;
		local Int is ci: 0;
		while { ci < containers:length() } {
			containers:get(index: ci):clearToolbars();
			ci: ci + 1;
		}
		local Int is ti: 0;
		while { ti < toolbars:length() } {
			local TabToolbar is tb: toolbars:get(index: ti);
			local Int is dstIdx: resolveDefaultContainerIndex(defaultId: tb:defaultContainerId);
			if { dstIdx >= 0 } then {
				local TabToolbarContainer is dst: containers:get(index: dstIdx);
				dst:attachToolbar(toolbar: tb, index: -1, selectIt: dst:toolbarCount() == 0);
			}
			ti: ti + 1;
		}
		applyingLayout: false;
	}

	## Serializes the current container assignments, tab order, and active tabs as a JSON string.
	Function of String is exportLayoutJson(){
		local String is ob: '{';
		local String is cb: '}';
		local Array of String is cParts: Array();
		local Int is ci: 0;
		while { ci < containers:length() } {
			local TabToolbarContainer is c: containers:get(index: ci);
			local Array of String is tParts: Array();
			local Int is ti: 0;
			while { ti < c:toolbars:length() } {
				local String is tid: Json:escapeString(str: c:toolbars:get(index: ti):id);
				tParts:add(item: "\"{{tid}}\"");
				ti: ti + 1;
			}
			local String is cid: Json:escapeString(str: c:containerId);
			local String is sel: Json:escapeString(str: c:selectedToolbarId());
			local String is tJoin: tParts:join(separator: ',');
			cParts:add(item: "\"{{cid}}\":{{ob}}\"tabs\":[{{tJoin}}],\"selected\":\"{{sel}}\"{{cb}}");
			ci: ci + 1;
		}
		local String is cJoin: cParts:join(separator: ',');
		return "{{ob}}\"containers\":{{ob}}{{cJoin}}{{cb}}{{cb}}";
	}

	## Restores container assignments, tab order, and active tabs from [jsonStr], placing unknown/new toolbars in defaults.
	Function is applyLayoutJson(String is jsonStr){
		if { jsonStr:trim() == '' } then {
			resetToDefaults();
			return;
		}
		local Result[Map of Any, JsonError] is res: Json:parseMapResult(text: jsonStr);
		if { !res:isOk() } then {
			resetToDefaults();
			return;
		}
		local Map of Any is root: res:unwrapOr(default: Map());
		local Map of Any is cMap: Json:getObject(obj: root, key: 'containers');
		if { cMap:length() == 0 } then {
			resetToDefaults();
			return;
		}

		applyingLayout: true;
		local Int is ci: 0;
		while { ci < containers:length() } {
			containers:get(index: ci):clearToolbars();
			ci: ci + 1;
		}

		local Map of Boolean is placed: Map();
		ci: 0;
		while { ci < containers:length() } {
			local TabToolbarContainer is c: containers:get(index: ci);
			local Map of Any is entry: Json:getObject(obj: cMap, key: c:containerId);
			local Array is tabIds: Json:getArray(obj: entry, key: 'tabs');
			local Int is ti: 0;
			while { ti < tabIds:length() } {
				local String is tid: Json:getStringAt(arr: tabIds, index: ti);
				if { tid != '' && !placed:has(key: tid) } then {
					local Int is tbIdx: findToolbarIndex(id: tid);
					if { tbIdx >= 0 } then {
						c:attachToolbar(toolbar: toolbars:get(index: tbIdx), index: -1, selectIt: false);
						placed:set(key: tid, value: true);
					}
				}
				ti: ti + 1;
			}
			c:selectToolbarById(id: Json:getString(obj: entry, key: 'selected'));
			ci: ci + 1;
		}

		local Int is ui: 0;
		while { ui < toolbars:length() } {
			local TabToolbar is tb: toolbars:get(index: ui);
			if { !placed:has(key: tb:id) } then {
				local Int is dstIdx: resolveDefaultContainerIndex(defaultId: tb:defaultContainerId);
				if { dstIdx >= 0 } then {
					local TabToolbarContainer is dst: containers:get(index: dstIdx);
					dst:attachToolbar(toolbar: tb, index: -1, selectIt: dst:toolbarCount() == 0);
				}
			}
			ui: ui + 1;
		}
		applyingLayout: false;
	}
}
