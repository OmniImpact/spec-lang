#! Package specserv:coordinator:interfaces
#! Cohesive CIMV interface contract for the SpecServ TUI dashboard.

## Exposes reactive site/config/log emitters and user intent methods for [SpecServFrame].
Interface is ISpecServCoordinator{
	replace [String] is namespace: ['specserv', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'signal', [IntEmitter, StringListEmitter, TextEmitter]]
	];

	## Reactive formatted status bar text.
	Function of TextEmitter is formattedStatus();

	## Reactive label for the Start/Stop button.
	Function of TextEmitter is startStopLabel();

	## Reactive title for the log panel including CPU/memory/RPS stats.
	Function of TextEmitter is logPanelTitle();

	## Reactive list of configured site summary strings.
	Function of StringListEmitter is siteItems();

	## Reactive index of the currently selected site.
	Function of IntEmitter is selectedIndex();

	## Reactive list of recent server log lines.
	Function of StringListEmitter is logItems();

	## Reactive selected index for auto-scrolling the log list.
	Function of IntEmitter is logSelectedIndex();

	## Reactive draft site name input text.
	Function of TextEmitter is draftName();

	## Reactive draft site directory input text.
	Function of TextEmitter is draftDirectory();

	## Reactive draft site port input text.
	Function of TextEmitter is draftPort();

	## Reactive JSON config file path input text.
	Function of TextEmitter is configPath();

	## Selects a site matching the displayed summary [label].
	Function is selectSiteByLabel(String is label);

	## Updates the draft site name from user input.
	Function is onDraftNameChanged(String is text);

	## Updates the draft site directory from user input.
	Function is onDraftDirectoryChanged(String is text);

	## Updates the draft site port from user input.
	Function is onDraftPortChanged(String is text);

	## Updates the config file path from user input.
	Function is onConfigPathChanged(String is text);

	## Adds a new site using the current draft fields.
	Function is addDraftSite();

	## Updates the currently selected site using the current draft fields.
	Function is updateDraftSite();

	## Toggles enabled/disabled state on the selected site.
	Function is toggleSelectedEnabled();

	## Removes the currently selected site.
	Function is removeSelectedSite();

	## Saves the current configuration to the draft config path.
	Function is saveDraftConfig();

	## Loads configuration from the draft config path.
	Function is loadDraftConfig();

	## Starts or stops the SpecServ daemon depending on current state.
	Function is toggleStartStop();

	## Polls daemon logs and exit status; returns `true` when new output arrived.
	Function of Boolean is pollLogs();

	## Handles a dashboard key shortcut, returning `true` when consumed.
	Function of Boolean is handleKey(Boolean is ctrl, String is key);

	## Quits the TUI (stopping managed servers if not externally attached).
	Function is quit();
}
