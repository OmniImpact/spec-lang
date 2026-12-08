#! Package specserv:view
#! Theo TUI frame for configuring sites, saving/loading JSON config, and starting/stopping SpecServ.

Class of Frame, SpecServHost is SpecServFrame{
	replace [String] is namespace: ['specserv', 'view'];

	merge [[String]] is using: [
		['base', 'theo', '*'],
		['specserv', 'vm', [SpecServHost, SpecServViewModel]]
	];

	SpecServViewModel is vm: ();

	FocusTarget is sitesFocus: (initial: true);
	FocusTarget is nameFocus: ();
	FocusTarget is dirFocus: ();
	FocusTarget is portFocus: ();
	FocusTarget is cfgPathFocus: ();
	FocusTarget is addFocus: ();
	FocusTarget is updateFocus: ();
	FocusTarget is toggleFocus: ();
	FocusTarget is removeFocus: ();
	FocusTarget is saveFocus: ();
	FocusTarget is loadFocus: ();
	FocusTarget is startStopFocus: ();
	FocusTarget is quitFocus: ();
	FocusTarget is logFocus: ();

	Array of ListView is siteLists: Array();
	Array of ListView is logLists: Array();
	Array of TextInput is nameInputs: Array();
	Array of TextInput is dirInputs: Array();
	Array of TextInput is portInputs: Array();
	Array of TextInput is cfgInputs: Array();
	Array of Button is startStopBtns: Array();
	Array of TextLine is statusLines: Array();
	Array of Panel is logPanels: Array();

	replace Function is init(SpecServViewModel is vm: ()){
		:vm: vm;
		vm:bindHost(host: :);
	}

	replace Function is dispose(){
		disposeBindings();
		local Int is i: 0;
		while { i < overlays:length() } {
			overlays:get(index: i):dispose();
			i: i + 1;
		}
		overlays: Array();
		if { built } then {
			rootWidget:dispose();
			rootWidget: Widget();
			built: false;
		}
		siteLists: Array();
		logLists: Array();
		nameInputs: Array();
		dirInputs: Array();
		portInputs: Array();
		cfgInputs: Array();
		startStopBtns: Array();
		statusLines: Array();
		logPanels: Array();
		vm:unbindHost();
	}

	replace Function is onChanged(){
		syncFromVm();
		invalidate();
	}

	replace Function is onLogsChanged(){
		syncLogs();
		invalidate();
	}

	local Function is syncLogs(){
		if { logLists:length() > 0 } then {
			local ListView is lv: logLists:get(index: 0);
			lv:setItems(nextItems: vm:logs);
			if { vm:logs:length() > 0 } then {
				lv:selectedIdx: vm:logs:length() - 1;
			}
		}
		if { logPanels:length() > 0 } then {
			local Panel is lp: logPanels:get(index: 0);
			lp:topTitle: vm:logPanelTitle();
			lp:invalidate();
		}
	}

	local Function of String is formattedStatus(){
		local String is raw: if({ vm:serversRunning && !vm:statusMessage:startsWith(prefix: 'Running') }, {
			"Status: Running ({{vm:statusMessage}})"
		}, {
			"Status: {{vm:statusMessage}}"
		});
		if { raw:length() > 46 } then {
			return "{{raw:substring(start: 0, end: 43)}}...";
		}
		return raw;
	}

	local Function is syncFromVm(){
		if { siteLists:length() > 0 } then {
			local ListView is sv: siteLists:get(index: 0);
			sv:setItems(nextItems: vm:siteItems());
			sv:selectedIdx: vm:selectedIndex;
		}
		if { nameInputs:length() > 0 } then {
			nameInputs:get(index: 0):setText(value: vm:draftName);
		}
		if { dirInputs:length() > 0 } then {
			dirInputs:get(index: 0):setText(value: vm:draftDirectory);
		}
		if { portInputs:length() > 0 } then {
			portInputs:get(index: 0):setText(value: vm:draftPort);
		}
		if { cfgInputs:length() > 0 } then {
			cfgInputs:get(index: 0):setText(value: vm:configPath);
		}
		if { startStopBtns:length() > 0 } then {
			local Button is sb: startStopBtns:get(index: 0);
			sb:label: if({ vm:serversRunning }, { ' Stop ' }, { ' Start ' });
			sb:invalidate();
		}
		if { statusLines:length() > 0 } then {
			local TextLine is sl: statusLines:get(index: 0);
			sl:textValue: formattedStatus();
			sl:invalidate();
		}
		syncLogs();
	}

	replace Function of Boolean is onTick(){
		return vm:pollLogs();
	}

	replace Function of Boolean is onKey(KeyEvent is event){
		if { event:ctrl && (event:key == 'q' || event:key == 'Q') } then {
			vm:quit();
			return true;
		}
		return false;
	}

	local Function of Widget is buildEditorPanel(
		SpecServViewModel is model,
		TextInput is nameIn,
		TextInput is dirIn,
		TextInput is portIn,
		TextInput is cfgIn
	){
		return Panel(
			border: true,
			padX: 1,
			padY: 0,
			topTitle: ' Site & Config Editor ',
			child: Col(
				gap: 0,
				children: Array([
					Row(gap: 1, children: Array([TextLine(value: 'Name:  '), nameIn])),
					Row(gap: 1, children: Array([TextLine(value: 'Dir:   '), dirIn])),
					Row(gap: 1, children: Array([TextLine(value: 'Port:  '), portIn])),
					Row(
						gap: 1,
						arrowFocus: true,
						children: Array([
							Button(label: ' Add ', focusTarget: addFocus, onClick: {
								model:addSite(name: nameIn:text, directory: dirIn:text, portText: portIn:text);
							}),
							Button(label: ' Update ', focusTarget: updateFocus, onClick: {
								model:updateSelectedSite(name: nameIn:text, directory: dirIn:text, portText: portIn:text);
							}),
							Button(label: ' Enable/Disable ', focusTarget: toggleFocus, onClick: {
								model:toggleSelectedEnabled();
							}),
							Button(label: ' Remove ', focusTarget: removeFocus, onClick: {
								model:removeSelectedSite();
							})
						])
					),
					Row(gap: 1, children: Array([TextLine(value: 'Config:'), cfgIn])),
					Row(
						gap: 1,
						arrowFocus: true,
						children: Array([
							Button(label: ' Save JSON ', focusTarget: saveFocus, onClick: {
								model:saveConfig(path: cfgIn:text);
							}),
							Button(label: ' Load JSON ', focusTarget: loadFocus, onClick: {
								model:loadConfig(path: cfgIn:text);
							})
						])
					)
				])
			)
		);
	}

	replace Function of Widget is ui(){
		local SpecServViewModel is model: vm;
		local TextLine is statusLine: (value: formattedStatus(), bold: true);
		statusLines: Array([statusLine]);

		local ListView is siteList: ListView:fromArray(
			items: model:siteItems(),
			focusTarget: sitesFocus,
			onSelectChange: local Function(String is item){
				local Array of String is items: model:siteItems();
				times items:length() { (Int is i)
					if { items:get(index: i) == item } then {
						model:selectSite(index: i);
					}
				}
			}
		);
		siteList:selectedIdx: model:selectedIndex;
		siteLists: Array([siteList]);

		local TextInput is nameIn: (value: model:draftName, placeholder: 'Site Name', focusTarget: nameFocus);
		local TextInput is dirIn: (value: model:draftDirectory, placeholder: 'Directory path', focusTarget: dirFocus);
		local TextInput is portIn: (value: model:draftPort, placeholder: 'Port (default 47321)', focusTarget: portFocus);
		local TextInput is cfgIn: (value: model:configPath, placeholder: 'specserv.json', focusTarget: cfgPathFocus);
		nameInputs: Array([nameIn]);
		dirInputs: Array([dirIn]);
		portInputs: Array([portIn]);
		cfgInputs: Array([cfgIn]);

		local Button is startBtn: (
			label: if({ model:serversRunning }, { ' Stop ' }, { ' Start ' }),
			focusTarget: startStopFocus,
			onClick: {
				if { model:serversRunning } then { model:stopServers(); } else { model:startServers(); }
			}
		);
		startStopBtns: Array([startBtn]);

		local ListView is logList: ListView:fromArray(
			items: vm:logs,
			focusTarget: logFocus
		);
		if { vm:logs:length() > 0 } then { logList:selectedIdx: vm:logs:length() - 1; }
		logLists: Array([logList]);

		local Widget is header: Panel(
			border: true,
			padX: 1,
			padY: 0,
			topTitle: ' SpecServ — Web Server & Config Manager ',
			topTitleAlign: TitleAlign:LEFT,
			child: Grid(
				orientation: Orientation:HORIZONTAL,
				panes: Array([
					Grid:weight(weight: 1.0, child: statusLine),
					Grid:fixed(size: 10, child: startBtn),
					Grid:fixed(size: 9, child: Button(label: ' Quit ', focusTarget: quitFocus, onClick: { model:quit(); }))
				])
			)
		);

		local Widget is sitesPanel: Panel(
			border: true,
			padX: 1,
			padY: 0,
			topTitle: ' Configured Sites ',
			child: siteList
		);

		local Widget is editorPanel: buildEditorPanel(
			model: model,
			nameIn: nameIn,
			dirIn: dirIn,
			portIn: portIn,
			cfgIn: cfgIn
		);

		local Widget is topSplit: Grid(
			orientation: Orientation:HORIZONTAL,
			panes: Array([
				Grid:weight(weight: 1.0, child: sitesPanel),
				Grid:weight(weight: 1.2, child: editorPanel)
			])
		);

		local Panel is logPanel: (
			border: true,
			padX: 1,
			padY: 0,
			topTitle: vm:logPanelTitle(),
			child: logList
		);
		logPanels: Array([logPanel]);

		return Grid(
			orientation: Orientation:VERTICAL,
			panes: Array([
				Grid:fixed(size: 3, child: header),
				Grid:fixed(size: 10, child: topSplit),
				Grid:weight(weight: 1.0, child: logPanel)
			])
		);
	}
}
