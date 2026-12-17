#! Package specserv:coordinator
#! CIMV coordinator managing SpecServ site configuration, JSON persistence, server lifecycle, and live request logs.

## Implements [ISpecServCoordinator] with unidirectional reactive emitters and zero View references.
Class of ISpecServCoordinator is SpecServCoordinator{
	replace [String] is namespace: ['specserv', 'coordinator'];

	merge [[String]] is using: [
		['specserv', 'coordinator', 'interfaces', [
			IServerConfigStore, IServerControlPort, ISpecServCoordinator,
			NoOpServerConfigStore, NoOpServerControlPort
		]],
		['specserv', 'model', [ServerConfig, SiteConfig]],
		['base', 'signal', [IntEmitter, StringListEmitter, TextEmitter]]
	];

	ServerConfig is config: ();
	IServerConfigStore is configStore: NoOpServerConfigStore();
	IServerControlPort is control: NoOpServerControlPort();
	Boolean is serversRunning: false;
	Boolean is attachedExternal: false;
	String is logFilePath: '';
	[String] is logs: [];
	String is statusMessage: 'Stopped';
	Boolean is allowThreads: false;
	Function is onQuit: {};

	local TextEmitter is formattedStatusEm: (initial: 'Status: Stopped');
	local TextEmitter is startStopLabelEm: (initial: ' Start ');
	local TextEmitter is logPanelTitleEm: (initial: ' Logs ');
	local StringListEmitter is siteItemsEm: (initial: []);
	local IntEmitter is selectedIndexEm: (initial: -1);
	local StringListEmitter is logItemsEm: (initial: []);
	local IntEmitter is logSelectedIndexEm: (initial: 0);
	local TextEmitter is draftNameEm: (initial: 'Spec Docs');
	local TextEmitter is draftDirectoryEm: (initial: 'examples/specserv/site');
	local TextEmitter is draftPortEm: (initial: '47321');
	local TextEmitter is configPathEm: (initial: 'specserv.json');

	replace Function is init(
		Boolean is allowThreads: false,
		String is configPath: 'specserv.json',
		IServerConfigStore is configStore: NoOpServerConfigStore(),
		IServerControlPort is control: NoOpServerControlPort(),
		Function is onQuit: {}
	){
		:allowThreads: allowThreads;
		:configStore: configStore;
		:control: control;
		configPathEm:emit(value: configPath);
		:onQuit: onQuit;
		if { configStore:exists(path: configPath) } then {
			config: configStore:load(path: configPath);
		} else {
			if { control:hasFilesInDir(path: 'examples/specserv/site') } then {
				config:addDirectory(name: 'Spec Docs', directory: 'examples/specserv/site', port: 0, enabled: true);
			}
		}
		if { config:sites:length() > 0 } then {
			selectSite(index: 0);
		} else {
			draftPortEm:emit(value: config:nextAvailablePort() as String);
		}
		if { allowThreads } then {
			if { control:probeExisting(port: 47320, onLog: local Function(String is ln){ appendLog(line: ln); }) } then {
				serversRunning: true;
				attachedExternal: true;
				statusMessage: 'Running (attached :47320)';
			}
		}
		publishAll();
	}

	replace Function of TextEmitter is formattedStatus(){ formattedStatusEm }
	replace Function of TextEmitter is startStopLabel(){ startStopLabelEm }
	replace Function of TextEmitter is logPanelTitle(){ logPanelTitleEm }
	replace Function of StringListEmitter is siteItems(){ siteItemsEm }
	replace Function of IntEmitter is selectedIndex(){ selectedIndexEm }
	replace Function of StringListEmitter is logItems(){ logItemsEm }
	replace Function of IntEmitter is logSelectedIndex(){ logSelectedIndexEm }
	replace Function of TextEmitter is draftName(){ draftNameEm }
	replace Function of TextEmitter is draftDirectory(){ draftDirectoryEm }
	replace Function of TextEmitter is draftPort(){ draftPortEm }
	replace Function of TextEmitter is configPath(){ configPathEm }

	local Function of String is computeFormattedStatus(){
		local String is raw: if({ serversRunning && !statusMessage:startsWith(prefix: 'Running') }, {
			"Status: Running ({{statusMessage}})"
		}, {
			"Status: {{statusMessage}}"
		});
		if { raw:length() > 46 } then {
			return "{{raw:substring(start: 0, end: 43)}}...";
		}
		return raw;
	}

	local Function of [String] is buildSiteSummaryList(){
		local [String] is out: [];
		times config:sites:length() { (Int is i)
			out:push(item: config:sites:get(index: i):summary());
		}
		return out;
	}

	local Function is publishLogs(){
		logItemsEm:emit(value: logs);
		if { logs:length() > 0 } then {
			logSelectedIndexEm:emit(value: logs:length() - 1);
		}
		logPanelTitleEm:emit(value: control:formatStatsTitle());
	}

	local Function is publishAll(){
		siteItemsEm:emit(value: buildSiteSummaryList());
		formattedStatusEm:emit(value: computeFormattedStatus());
		startStopLabelEm:emit(value: if({ serversRunning }, { ' Stop ' }, { ' Start ' }));
		publishLogs();
	}

	local Function is appendLog(String is line){
		logs:push(item: line);
		if { logs:length() > 200 } then {
			local [String] is trimmed: [];
			range (logs:length() - 200) logs:length() { (Int is i)
				trimmed:push(item: logs:get(index: i, default: ''));
			}
			logs: trimmed;
		}
	}

	## Selects site at [index] and updates draft fields.
	Function is selectSite(Int is index){
		if { index < 0 || index >= config:sites:length() } then {
			selectedIndexEm:emit(value: -1);
			return;
		}
		selectedIndexEm:emit(value: index);
		local SiteConfig is s: config:sites:get(index: index);
		draftNameEm:emit(value: s:name);
		draftDirectoryEm:emit(value: s:directory);
		draftPortEm:emit(value: s:port as String);
		publishAll();
	}

	replace Function is selectSiteByLabel(String is label){
		local [String] is items: buildSiteSummaryList();
		times items:length() { (Int is i)
			if { items:get(index: i) == label } then {
				selectSite(index: i);
				return;
			}
		}
	}

	replace Function is onDraftNameChanged(String is text){ draftNameEm:emit(value: text); }
	replace Function is onDraftDirectoryChanged(String is text){ draftDirectoryEm:emit(value: text); }
	replace Function is onDraftPortChanged(String is text){ draftPortEm:emit(value: text); }
	replace Function is onConfigPathChanged(String is text){ configPathEm:emit(value: text); }

	## Adds a site directly with [name], [directory], and [portText].
	Function is addSite(String is name, String is directory, String is portText){
		local Int is p: portText:trim():parseInt(default: 0);
		local String is dir: directory:trim();
		if { dir == '' } then { dir: '.'; }
		local SiteConfig is s: config:addDirectory(name: name, directory: dir, port: p, enabled: true);
		selectedIndexEm:emit(value: config:sites:length() - 1);
		draftNameEm:emit(value: s:name);
		draftDirectoryEm:emit(value: s:directory);
		draftPortEm:emit(value: s:port as String);
		statusMessage: "Added {{s:name}} on :{{s:port}}";
		appendLog(line: statusMessage);
		publishAll();
	}

	replace Function is addDraftSite(){
		addSite(name: draftNameEm:current(), directory: draftDirectoryEm:current(), portText: draftPortEm:current());
	}

	## Updates the selected site with [name], [directory], and [portText].
	Function is updateSelectedSite(String is name, String is directory, String is portText){
		local Int is idx: selectedIndexEm:current();
		if { idx < 0 || idx >= config:sites:length() } then {
			addSite(name: name, directory: directory, portText: portText);
			return;
		}
		local SiteConfig is s: config:sites:get(index: idx);
		local String is cleanName: name:trim();
		if { cleanName != '' } then { s:name: cleanName; }
		local String is cleanDir: directory:trim();
		if { cleanDir != '' } then { s:directory: cleanDir; }
		local Int is p: portText:trim():parseInt(default: 0);
		if { p > 0 } then {
			local Boolean is conflict: false;
			times config:sites:length() { (Int is i)
				if { i != idx && config:sites:get(index: i):port == p } then {
					conflict: true;
				}
			}
			if { !conflict } then {
				s:port: p;
			} else {
				s:port: config:nextAvailablePort();
			}
		}
		draftNameEm:emit(value: s:name);
		draftDirectoryEm:emit(value: s:directory);
		draftPortEm:emit(value: s:port as String);
		statusMessage: "Updated {{s:name}}";
		publishAll();
	}

	replace Function is updateDraftSite(){
		updateSelectedSite(name: draftNameEm:current(), directory: draftDirectoryEm:current(), portText: draftPortEm:current());
	}

	replace Function is removeSelectedSite(){
		local Int is idx: selectedIndexEm:current();
		if { idx < 0 || idx >= config:sites:length() } then { return; }
		local String is removed: config:sites:get(index: idx):name;
		config:removeAt(index: idx);
		if { config:sites:length() == 0 } then {
			selectedIndexEm:emit(value: -1);
			draftNameEm:emit(value: '');
			draftDirectoryEm:emit(value: '');
			draftPortEm:emit(value: config:nextAvailablePort() as String);
		} else {
			if { idx >= config:sites:length() } then {
				idx: config:sites:length() - 1;
			}
			selectSite(index: idx);
		}
		statusMessage: "Removed {{removed}}";
		publishAll();
	}

	replace Function is toggleSelectedEnabled(){
		local Int is idx: selectedIndexEm:current();
		if { idx < 0 || idx >= config:sites:length() } then { return; }
		local SiteConfig is s: config:sites:get(index: idx);
		s:enabled: !s:enabled;
		statusMessage: s:name . if({ s:enabled }, { ' enabled' }, { ' disabled' });
		publishAll();
	}

	## Saves configuration to [path].
	Function is saveConfig(String is path){
		local String is target: if({ path:trim() != '' }, { path:trim() }, { configPathEm:current() });
		configPathEm:emit(value: target);
		if { configStore:save(config: config, path: target) } then {
			statusMessage: "Saved config to {{target}}";
			appendLog(line: statusMessage);
		} else {
			statusMessage: "Failed to save {{target}}";
			appendLog(line: statusMessage);
		}
		publishAll();
	}

	replace Function is saveDraftConfig(){
		saveConfig(path: configPathEm:current());
	}

	## Loads configuration from [path].
	Function is loadConfig(String is path){
		local String is target: if({ path:trim() != '' }, { path:trim() }, { configPathEm:current() });
		configPathEm:emit(value: target);
		config: configStore:load(path: target);
		if { config:sites:length() > 0 } then {
			selectSite(index: 0);
		} else {
			selectedIndexEm:emit(value: -1);
			draftPortEm:emit(value: config:nextAvailablePort() as String);
		}
		statusMessage: "Loaded {{config:sites:length()}} site(s) from {{target}}";
		appendLog(line: statusMessage);
		publishAll();
	}

	replace Function is loadDraftConfig(){
		loadConfig(path: configPathEm:current());
	}

	## Starts managed SpecServ subprocess.
	Function is startServers(){
		if { serversRunning } then { return; }
		local Int is enabledCount: 0;
		times config:sites:length() { (Int is i)
			if { config:sites:get(index: i):enabled } then {
				enabledCount++;
			}
		}
		if { enabledCount == 0 } then {
			statusMessage: 'No enabled sites to start';
			appendLog(line: statusMessage);
			publishAll();
			return;
		}
		local String is cfgPath: configPathEm:current();
		if { !configStore:save(config: config, path: cfgPath) } then {
			statusMessage: "Failed to save {{cfgPath}}";
			appendLog(line: statusMessage);
			publishAll();
			return;
		}
		local String is binPath: control:spawn(config: config, configPath: cfgPath, logFilePath: logFilePath, allowThreads: allowThreads);
		serversRunning: true;
		attachedExternal: false;
		statusMessage: "Running ({{enabledCount}} site(s))";
		appendLog(line: "Started {{binPath}} ({{enabledCount}} site(s))");
		publishAll();
	}

	## Stops managed SpecServ subprocess.
	Function is stopServers(){
		if { !serversRunning } then { return; }
		control:stop(allowThreads: allowThreads, attachedExternal: attachedExternal);
		serversRunning: false;
		attachedExternal: false;
		statusMessage: 'Stopped';
		appendLog(line: 'Stopped specserv');
		publishAll();
	}

	replace Function is toggleStartStop(){
		if { serversRunning } then { stopServers(); } else { startServers(); }
	}

	replace Function of Boolean is pollLogs(){
		local Boolean is anyNew: false;
		if { serversRunning } then {
			anyNew: control:pollLogs(onLog: local Function(String is ln){ appendLog(line: ln); });
			local Int is exitCode: control:pollExitCode();
			if { exitCode != -9999 } then {
				serversRunning: false;
				control:reset();
				statusMessage: "Stopped (exit {{exitCode}})";
				appendLog(line: "specserv exited with code {{exitCode}}");
				publishAll();
				anyNew: true;
			}
		}
		if { anyNew } then {
			publishLogs();
		}
		return anyNew;
	}

	replace Function of Boolean is handleKey(Boolean is ctrl, String is key){
		if { ctrl && (key == 'q' || key == 'Q') } then {
			quit();
			return true;
		}
		return false;
	}

	replace Function is quit(){
		if { !attachedExternal } then {
			stopServers();
		}
		onQuit();
	}
}
