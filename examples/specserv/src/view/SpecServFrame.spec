#! Package specserv:view
#! Pure CIMV Theo frame for configuring SpecServ sites, saving/loading JSON config, and starting/stopping the server.

## Pure declarative dashboard bound exclusively to [ISpecServCoordinator].
Class of Frame is SpecServFrame{
	replace [String] is namespace: ['specserv', 'view'];

	merge [[String]] is using: [
		['base', 'theo', '*'],
		['specserv', 'coordinator', 'interfaces', ISpecServCoordinator]
	];

	ISpecServCoordinator is coord;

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

	## Initializes the dashboard frame with its hoisted [ISpecServCoordinator].
	replace Function is init(ISpecServCoordinator is coord){
		:coord: coord;
	}

	replace Function of Boolean is onTick(){
		return coord:pollLogs();
	}

	replace Function of Boolean is onKey(KeyEvent is event){
		if { event:ctrl && (event:key == 'q' || event:key == 'Q') } then {
			coord:quit();
			return true;
		}
		return false;
	}

	local Function of Widget is buildEditorPanel(){
		return Panel(
			border: true,
			padX: 1,
			padY: 0,
			topTitle: ' Site & Config Editor ',
			child: Col(
				gap: 0,
				children: Array([
					Row(gap: 1, children: Array([
						TextLine(value: 'Name:  '),
						TextInput(value: coord:draftName(), placeholder: 'Site Name', focusTarget: nameFocus, onChange: coord:onDraftNameChanged)
					])),
					Row(gap: 1, children: Array([
						TextLine(value: 'Dir:   '),
						TextInput(value: coord:draftDirectory(), placeholder: 'Directory path', focusTarget: dirFocus, onChange: coord:onDraftDirectoryChanged)
					])),
					Row(gap: 1, children: Array([
						TextLine(value: 'Port:  '),
						TextInput(value: coord:draftPort(), placeholder: 'Port (default 47321)', focusTarget: portFocus, onChange: coord:onDraftPortChanged)
					])),
					Row(
						gap: 1,
						arrowFocus: true,
						children: Array([
							Button(label: ' Add ', focusTarget: addFocus, onClick: coord:addDraftSite),
							Button(label: ' Update ', focusTarget: updateFocus, onClick: coord:updateDraftSite),
							Button(label: ' Enable/Disable ', focusTarget: toggleFocus, onClick: coord:toggleSelectedEnabled),
							Button(label: ' Remove ', focusTarget: removeFocus, onClick: coord:removeSelectedSite)
						])
					),
					Row(gap: 1, children: Array([
						TextLine(value: 'Config:'),
						TextInput(value: coord:configPath(), placeholder: 'specserv.json', focusTarget: cfgPathFocus, onChange: coord:onConfigPathChanged)
					])),
					Row(
						gap: 1,
						arrowFocus: true,
						children: Array([
							Button(label: ' Save JSON ', focusTarget: saveFocus, onClick: coord:saveDraftConfig),
							Button(label: ' Load JSON ', focusTarget: loadFocus, onClick: coord:loadDraftConfig)
						])
					)
				])
			)
		);
	}

	replace Function of Widget is ui(){
		local Widget is header: Panel(
			border: true,
			padX: 1,
			padY: 0,
			topTitle: ' SpecServ — Web Server & Config Manager ',
			topTitleAlign: TitleAlign:LEFT,
			child: Grid(
				orientation: Orientation:HORIZONTAL,
				panes: Array([
					Grid:weight(weight: 1.0, child: TextLine(value: coord:formattedStatus(), bold: true)),
					Grid:fixed(size: 10, child: Button(label: coord:startStopLabel(), focusTarget: startStopFocus, onClick: coord:toggleStartStop)),
					Grid:fixed(size: 9, child: Button(label: ' Quit ', focusTarget: quitFocus, onClick: coord:quit))
				])
			)
		);

		local Widget is sitesPanel: Panel(
			border: true,
			padX: 1,
			padY: 0,
			topTitle: ' Configured Sites ',
			child: ListView(
				items: coord:siteItems(),
				selectedIdx: coord:selectedIndex(),
				focusTarget: sitesFocus,
				onSelectChange: coord:selectSiteByLabel
			)
		);

		local Widget is topSplit: Grid(
			orientation: Orientation:HORIZONTAL,
			panes: Array([
				Grid:weight(weight: 1.0, child: sitesPanel),
				Grid:weight(weight: 1.2, child: buildEditorPanel())
			])
		);

		local Widget is logPanel: Panel(
			border: true,
			padX: 1,
			padY: 0,
			topTitle: coord:logPanelTitle(),
			child: ListView(
				items: coord:logItems(),
				selectedIdx: coord:logSelectedIndex(),
				focusTarget: logFocus
			)
		);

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
