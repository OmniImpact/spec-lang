#! Package specifide:coordinator
#! Feature coordinator owning discovered entry points, Run configs, `.specifide/specifide.json` persistence, and launches.

## Implements [IRunCoordinator] over [IParserService], [IProjectSettingsStore], and [ITerminalsCoordinator].
Class of IRunCoordinator is RunCoordinator{
	replace [String] is namespace: ['specifide', 'coordinator'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, IntEmitter, StringListEmitter, TextEmitter]],
		['base', 'struct', Array],
		['specifide', 'coordinator', 'interfaces', [
			IIdeHost, IParserService, IProjectSettingsStore, IRunCoordinator,
			InMemoryParserService, InMemoryProjectSettingsStore, NoOpIdeHost
		]],
		['specifide', 'model', [BuildLaunchPlan, DirBrowseMode, EntryPointInfo, LaunchMode, ParserRequestKind, ParserResult, ProjectSettings, RunCommandKind, RunConfig, RunLtoMode]],
		['specifide', 'util', [IdePaths, RunCommandBuilder]]
	];

	local IParserService is parserService: InMemoryParserService();
	local IProjectSettingsStore is settingsStore: InMemoryProjectSettingsStore();
	local IIdeHost is host: NoOpIdeHost();
	local Function(DirBrowseMode, Boolean, String) is onOpenPickerCb: local Function(DirBrowseMode is _m, Boolean is _d, String is _t){};
	local Function(String, String, String) is onLaunchInTerminalCb: local Function(String is _title, String is _cmd, String is _cwd){};
	local Function(BuildLaunchPlan) is onStartBuildPlanCb: local Function(BuildLaunchPlan is _plan){};
	local Boolean is hasBuildPlanCb: false;
	local Function(RunCommandKind, Boolean) is onConfirmUnsavedCb: local Function(RunCommandKind is _k, Boolean is _ov){};
	local Function of Boolean() is hasDirtyDocsCb: local Function of Boolean(){ false };

	local String is projectDir: '';
	local String is manifestPath: '';
	local Int is latestScanReqId: 0;
	local Int is nextCustomNum: 1;
	local ProjectSettings is settings: ();
	local Array of EntryPointInfo is entries: Array();
	local Array of RunConfig is allConfigs: Array();
	local Int is selEntryIdx: 0;
	local Int is selConfigIdx: 0;
	local RunConfig is draft: RunConfig:defaultDebug();
	local Boolean is syncingForm: false;

	local StringListEmitter is entryLabelsEm: (initial: []);
	local IntEmitter is selEntryEm: (initial: 0);
	local StringListEmitter is configNamesEm: (initial: ['Debug', 'Release']);
	local IntEmitter is selConfigEm: (initial: 0);
	local BoolEmitter is popoverOpenEm: (initial: false);
	local BoolEmitter is editBuiltInEm: (initial: true);
	local BoolEmitter is canDeleteEm: (initial: false);
	local BoolEmitter is editDirtyEm: (initial: false);

	local TextEmitter is editNameEm: (initial: 'Debug');
	local IntEmitter is editCmdEm: (initial: 0);
	local StringListEmitter is editEntryOptsEm: (initial: ['Use Toolbar Selection']);
	local IntEmitter is editEntryIdxEm: (initial: 0);
	local IntEmitter is editLaunchModeEm: (initial: 0);
	local BoolEmitter is editDebugEm: (initial: true);
	local BoolEmitter is editReleaseEm: (initial: false);
	local IntEmitter is editOptEm: (initial: 7);
	local IntEmitter is editLtoEm: (initial: 2);
	local BoolEmitter is editNoCacheEm: (initial: false);
	local BoolEmitter is editVerboseEm: (initial: false);
	local TextEmitter is editExtraFlagsEm: (initial: '');
	local TextEmitter is editProgArgsEm: (initial: '');
	local TextEmitter is editWorkDirEm: (initial: '');
	local TextEmitter is editCompilerEm: (initial: '');
	local TextEmitter is editLinterEm: (initial: '');
	local TextEmitter is editErrorEm: (initial: '');

	## Initializes [RunCoordinator] with injected ports and shell callbacks.
	replace Function is init(
		IParserService is parserService: InMemoryParserService(),
		IProjectSettingsStore is settingsStore: InMemoryProjectSettingsStore(),
		IIdeHost is host: NoOpIdeHost(),
		Function(DirBrowseMode, Boolean, String) is onOpenPicker: local Function(DirBrowseMode is _m, Boolean is _d, String is _t){},
		Function(String, String, String) is onLaunchInTerminal: local Function(String is _title, String is _cmd, String is _cwd){},
		Function(BuildLaunchPlan) is onStartBuildPlan: local Function(BuildLaunchPlan is _plan){},
		Boolean is useBuildService: false,
		Function(RunCommandKind, Boolean) is onConfirmUnsaved: local Function(RunCommandKind is _k, Boolean is _ov){},
		Function of Boolean() is hasDirtyDocs: local Function of Boolean(){ false }
	){
		:parserService: parserService;
		:settingsStore: settingsStore;
		:host: host;
		onOpenPickerCb: onOpenPicker;
		onLaunchInTerminalCb: onLaunchInTerminal;
		onStartBuildPlanCb: onStartBuildPlan;
		hasBuildPlanCb: useBuildService;
		onConfirmUnsavedCb: onConfirmUnsaved;
		hasDirtyDocsCb: hasDirtyDocs;
		rebuildAllConfigs();
		loadDraftFromSelected();
	}

	## Clears callback and host references during teardown.
	Function is destroy(){
		host: NoOpIdeHost();
		onOpenPickerCb: local Function(DirBrowseMode is _m, Boolean is _d, String is _t){};
		onLaunchInTerminalCb: local Function(String is _title, String is _cmd, String is _cwd){};
		onStartBuildPlanCb: local Function(BuildLaunchPlan is _plan){};
		hasBuildPlanCb: false;
		onConfirmUnsavedCb: local Function(RunCommandKind is _k, Boolean is _ov){};
		hasDirtyDocsCb: local Function of Boolean(){ false };
	}

	replace Function of StringListEmitter is entryPointLabels(){ return entryLabelsEm; }
	replace Function of IntEmitter is selectedEntryIndex(){ return selEntryEm; }
	replace Function of StringListEmitter is configNames(){ return configNamesEm; }
	replace Function of IntEmitter is selectedConfigIndex(){ return selConfigEm; }
	replace Function of BoolEmitter is popoverOpen(){ return popoverOpenEm; }
	replace Function of BoolEmitter is editIsBuiltIn(){ return editBuiltInEm; }
	replace Function of BoolEmitter is canDeleteEdit(){ return canDeleteEm; }
	replace Function of BoolEmitter is editDirty(){ return editDirtyEm; }

	replace Function of TextEmitter is editName(){ return editNameEm; }
	replace Function of IntEmitter is editCommandIndex(){ return editCmdEm; }
	replace Function of StringListEmitter is editEntryOptions(){ return editEntryOptsEm; }
	replace Function of IntEmitter is editEntryIndex(){ return editEntryIdxEm; }
	replace Function of IntEmitter is editLaunchModeIndex(){ return editLaunchModeEm; }
	replace Function of BoolEmitter is editDebug(){ return editDebugEm; }
	replace Function of BoolEmitter is editRelease(){ return editReleaseEm; }
	replace Function of IntEmitter is editOptIndex(){ return editOptEm; }
	replace Function of IntEmitter is editLtoIndex(){ return editLtoEm; }
	replace Function of BoolEmitter is editNoCache(){ return editNoCacheEm; }
	replace Function of BoolEmitter is editVerbose(){ return editVerboseEm; }
	replace Function of TextEmitter is editExtraFlags(){ return editExtraFlagsEm; }
	replace Function of TextEmitter is editProgramArgs(){ return editProgArgsEm; }
	replace Function of TextEmitter is editWorkingDir(){ return editWorkDirEm; }
	replace Function of TextEmitter is editCustomCompiler(){ return editCompilerEm; }
	replace Function of TextEmitter is editCustomLinter(){ return editLinterEm; }
	replace Function of TextEmitter is editError(){ return editErrorEm; }

	local Function of Int is commandToIndex(RunCommandKind is k){
		return match k when [
			RunCommandKind:RUN:   { 0 },
			RunCommandKind:BUILD: { 1 },
			RunCommandKind:TEST:  { 2 },
			RunCommandKind:LINT:  { 3 },
			RunCommandKind:CLEAN: { 4 }
		];
	}

	local Function of RunCommandKind is indexToCommand(Int is idx){
		if { idx == 1 } then { return RunCommandKind:BUILD; }
		if { idx == 2 } then { return RunCommandKind:TEST; }
		if { idx == 3 } then { return RunCommandKind:LINT; }
		if { idx == 4 } then { return RunCommandKind:CLEAN; }
		return RunCommandKind:RUN;
	}

	local Function of Int is optToIndex(String is opt){
		local String is o: opt:trim():toLower();
		if { o == '0' } then { return 1; }
		if { o == '1' } then { return 2; }
		if { o == '2' } then { return 3; }
		if { o == '3' } then { return 4; }
		if { o == 's' } then { return 5; }
		if { o == 'z' } then { return 6; }
		if { o == 'g' } then { return 7; }
		return 0;
	}

	local Function of String is indexToOpt(Int is idx){
		if { idx == 1 } then { return '0'; }
		if { idx == 2 } then { return '1'; }
		if { idx == 3 } then { return '2'; }
		if { idx == 4 } then { return '3'; }
		if { idx == 5 } then { return 's'; }
		if { idx == 6 } then { return 'z'; }
		if { idx == 7 } then { return 'g'; }
		return '';
	}

	local Function of Int is ltoToIndex(RunLtoMode is m){
		return match m when [
			RunLtoMode:AUTO: { 0 },
			RunLtoMode:ON:   { 1 },
			RunLtoMode:OFF:  { 2 }
		];
	}

	local Function of RunLtoMode is indexToLto(Int is idx){
		if { idx == 1 } then { return RunLtoMode:ON; }
		if { idx == 2 } then { return RunLtoMode:OFF; }
		return RunLtoMode:AUTO;
	}

	local Function is rebuildAllConfigs(){
		allConfigs: Array([RunConfig:defaultDebug(), RunConfig:defaultRelease()]);
		times settings:customRunConfigs:length() { (Int is i)
			allConfigs:add(item: settings:customRunConfigs:get(index: i));
		}
		local [String] is names: [];
		local Int is hit: 0;
		times allConfigs:length() { (Int is i)
			local RunConfig is c: allConfigs:get(index: i);
			names:push(item: c:name);
			if { c:id == settings:activeRunConfigId } then {
				hit: i;
			}
		}
		selConfigIdx: hit;
		configNamesEm:emit(value: names);
		selConfigEm:emit(value: selConfigIdx);
	}

	local Function is syncEntryDropdowns(){
		local [String] is labels: [];
		local [String] is editOpts: ['Use Toolbar Selection'];
		local Int is hit: 0;
		times entries:length() { (Int is i)
			local EntryPointInfo is ep: entries:get(index: i);
			labels:push(item: ep:label);
			editOpts:push(item: ep:label);
			if { settings:activeEntryPath != '' && ep:relPath == settings:activeEntryPath } then {
				hit: i;
			}
		}
		selEntryIdx: hit;
		entryLabelsEm:emit(value: labels);
		selEntryEm:emit(value: selEntryIdx);
		editEntryOptsEm:emit(value: editOpts);
		syncDraftEntryIndex();
	}

	local Function is syncDraftEntryIndex(){
		local Int is hit: 0;
		if { draft:entryOverride != '' } then {
			times entries:length() { (Int is i)
				if { entries:get(index: i):relPath == draft:entryOverride } then {
					hit: i + 1;
				}
			}
		}
		editEntryIdxEm:emit(value: hit);
	}

	local Function is loadDraftFromSelected(){
		if { selConfigIdx < 0 || selConfigIdx >= allConfigs:length() } then { return; }
		draft: allConfigs:get(index: selConfigIdx):clone();
		syncingForm: true;
		editBuiltInEm:emit(value: draft:isBuiltIn);
		canDeleteEm:emit(value: !draft:isBuiltIn);
		editDirtyEm:emit(value: false);
		editNameEm:emit(value: draft:name);
		editCmdEm:emit(value: commandToIndex(k: draft:command));
		syncDraftEntryIndex();
		editLaunchModeEm:emit(value: launchModeToIndex(m: draft:launchMode));
		editDebugEm:emit(value: draft:debug);
		editReleaseEm:emit(value: draft:release);
		editOptEm:emit(value: optToIndex(opt: draft:optLevel));
		editLtoEm:emit(value: ltoToIndex(m: draft:lto));
		editNoCacheEm:emit(value: draft:noCache);
		editVerboseEm:emit(value: draft:verbose);
		editExtraFlagsEm:emit(value: draft:extraFlags);
		editProgArgsEm:emit(value: draft:programArgs);
		editWorkDirEm:emit(value: draft:workingDir);
		editCompilerEm:emit(value: draft:customCompiler);
		editLinterEm:emit(value: draft:customLinter);
		editErrorEm:emit(value: '');
		syncingForm: false;
	}

	local Function of String is nextUniqueConfigId(){
		local Int is n: nextCustomNum;
		local Boolean is unique: false;
		local String is candidate: '';
		while { !unique } {
			candidate: "custom_{{n}}";
			unique: true;
			times settings:customRunConfigs:length() { (Int is i)
				if { settings:customRunConfigs:get(index: i):id == candidate } then {
					unique: false;
				}
			}
			n: n + 1;
		}
		nextCustomNum: n;
		return candidate;
	}

	local Function is persistSettings(){
		if { projectDir == '' } then { return; }
		if { !settingsStore:save(projectDir: projectDir, settings: settings) } then {
			editErrorEm:emit(value: 'Failed to save .specifide/specifide.json.');
		}
	}

	## Activates [dirPath], loads `.specifide/specifide.json`, and requests a background entry-point scan.
	Function is setActiveProject(String is dirPath){
		projectDir: dirPath;
		if { dirPath == '' } then {
			manifestPath: '';
			latestScanReqId: 0;
			entries: Array();
			settings: ProjectSettings();
			rebuildAllConfigs();
			syncEntryDropdowns();
			loadDraftFromSelected();
			popoverOpenEm:emit(value: false);
			return;
		}
		manifestPath: IdePaths:findManifestPath(dirPath: dirPath);
		settings: settingsStore:load(projectDir: dirPath);
		nextCustomNum: settings:customRunConfigs:length() + 1;
		entries: Array();
		rebuildAllConfigs();
		syncEntryDropdowns();
		loadDraftFromSelected();
		refreshEntryPoints();
	}

	## Drains completed background parser results and updates entry-point dropdowns when current.
	Function is drainParserResults(){
		local Array of ParserResult is results: parserService:drainResults();
		times results:length() { (Int is i)
			local ParserResult is res: results:get(index: i);
			if { res:kind == ParserRequestKind:SCAN_PROJECT_ENTRY_POINTS
				&& res:projectDir == projectDir
				&& res:requestId == latestScanReqId } then {
				entries: res:entryPoints;
				syncEntryDropdowns();
				host:requestUiRedraw();
			}
		}
	}

	replace Function is refreshEntryPoints(){
		if { projectDir == '' } then { return; }
		manifestPath: IdePaths:findManifestPath(dirPath: projectDir);
		latestScanReqId: parserService:requestScanEntryPoints(projectDir: projectDir, manifestPath: manifestPath);
	}

	replace Function is selectEntryAt(Int is idx){
		if { idx < 0 || idx >= entries:length() } then { return; }
		selEntryIdx: idx;
		settings:activeEntryPath: entries:get(index: idx):relPath;
		selEntryEm:emit(value: idx);
		persistSettings();
	}

	replace Function is selectConfigAt(Int is idx){
		if { idx < 0 || idx >= allConfigs:length() } then { return; }
		selConfigIdx: idx;
		settings:activeRunConfigId: allConfigs:get(index: idx):id;
		selConfigEm:emit(value: idx);
		loadDraftFromSelected();
		persistSettings();
	}

	replace Function is togglePopover(){
		popoverOpenEm:emit(value: !popoverOpenEm:current());
		host:requestUiRedraw();
	}

	replace Function is setPopoverOpen(Boolean is open){
		popoverOpenEm:emit(value: open);
	}

	replace Function is createConfig(){
		local String is id: nextUniqueConfigId();
		local String is name: "Custom {{nextCustomNum - 1}}";
		local RunConfig is cfg: (
			id: id,
			name: name,
			isBuiltIn: false,
			command: RunCommandKind:RUN,
			debug: true,
			optLevel: 'g',
			lto: RunLtoMode:OFF
		);
		settings:customRunConfigs:add(item: cfg);
		settings:activeRunConfigId: id;
		rebuildAllConfigs();
		loadDraftFromSelected();
		persistSettings();
		host:requestUiRedraw();
	}

	replace Function is duplicateConfig(){
		if { selConfigIdx < 0 || selConfigIdx >= allConfigs:length() } then { return; }
		local RunConfig is src: allConfigs:get(index: selConfigIdx):clone();
		local String is id: nextUniqueConfigId();
		src:id: id;
		src:name: "{{src:name}} Copy";
		src:isBuiltIn: false;
		settings:customRunConfigs:add(item: src);
		settings:activeRunConfigId: id;
		rebuildAllConfigs();
		loadDraftFromSelected();
		persistSettings();
		host:requestUiRedraw();
	}

	replace Function is deleteConfig(){
		if { selConfigIdx < 0 || selConfigIdx >= allConfigs:length() } then { return; }
		local RunConfig is cur: allConfigs:get(index: selConfigIdx);
		if { cur:isBuiltIn } then { return; }
		local Int is customIdx: selConfigIdx - 2;
		if { customIdx >= 0 && customIdx < settings:customRunConfigs:length() } then {
			settings:customRunConfigs:removeAt(index: customIdx);
		}
		settings:activeRunConfigId: 'debug';
		rebuildAllConfigs();
		loadDraftFromSelected();
		persistSettings();
		host:requestUiRedraw();
	}

	local Function is markEditDirty(){
		if { syncingForm || draft:isBuiltIn } then { return; }
		editDirtyEm:emit(value: true);
	}

	replace Function is saveEdit(){
		if { draft:isBuiltIn } then { return; }
		local String is trimmed: draft:name:trim();
		if { trimmed == '' } then {
			editErrorEm:emit(value: 'Configuration name is required.');
			return;
		}
		draft:name: trimmed;
		local Int is customIdx: selConfigIdx - 2;
		if { customIdx >= 0 && customIdx < settings:customRunConfigs:length() } then {
			settings:customRunConfigs:set(index: customIdx, item: draft:clone());
		}
		settings:activeRunConfigId: draft:id;
		editErrorEm:emit(value: '');
		editDirtyEm:emit(value: false);
		rebuildAllConfigs();
		loadDraftFromSelected();
		persistSettings();
		host:requestUiRedraw();
	}

	replace Function is revertEdit(){
		loadDraftFromSelected();
	}

	replace Function is setEditName(String is value){
		if { syncingForm || draft:isBuiltIn } then { return; }
		draft:name: value;
		editNameEm:emit(value: value);
		markEditDirty();
	}

	replace Function is setEditCommandIndex(Int is idx){
		if { syncingForm || draft:isBuiltIn } then { return; }
		draft:command: indexToCommand(idx: idx);
		editCmdEm:emit(value: idx);
		markEditDirty();
	}

	replace Function is setEditEntryIndex(Int is idx){
		if { syncingForm || draft:isBuiltIn } then { return; }
		if { idx <= 0 || idx > entries:length() } then {
			draft:entryOverride: '';
		} else {
			draft:entryOverride: entries:get(index: idx - 1):relPath;
		}
		editEntryIdxEm:emit(value: idx);
		markEditDirty();
	}

	replace Function is setEditDebug(Boolean is enabled){
		if { syncingForm || draft:isBuiltIn } then { return; }
		draft:debug: enabled;
		editDebugEm:emit(value: enabled);
		markEditDirty();
	}

	replace Function is setEditRelease(Boolean is enabled){
		if { syncingForm || draft:isBuiltIn } then { return; }
		draft:release: enabled;
		editReleaseEm:emit(value: enabled);
		markEditDirty();
	}

	replace Function is setEditOptIndex(Int is idx){
		if { syncingForm || draft:isBuiltIn } then { return; }
		draft:optLevel: indexToOpt(idx: idx);
		editOptEm:emit(value: idx);
		markEditDirty();
	}

	replace Function is setEditLtoIndex(Int is idx){
		if { syncingForm || draft:isBuiltIn } then { return; }
		draft:lto: indexToLto(idx: idx);
		editLtoEm:emit(value: idx);
		markEditDirty();
	}

	local Function of Int is launchModeToIndex(LaunchMode is m){
		return match m when [
			LaunchMode:AUTO:            { 0 },
			LaunchMode:GUI:             { 1 },
			LaunchMode:TERMINAL_WINDOW: { 2 },
			LaunchMode:TERMINAL_TAB:    { 3 }
		];
	}

	local Function of LaunchMode is indexToLaunchMode(Int is idx){
		if { idx == 1 } then { return LaunchMode:GUI; }
		if { idx == 2 } then { return LaunchMode:TERMINAL_WINDOW; }
		if { idx == 3 } then { return LaunchMode:TERMINAL_TAB; }
		return LaunchMode:AUTO;
	}

	replace Function is setEditLaunchModeIndex(Int is idx){
		if { syncingForm || draft:isBuiltIn } then { return; }
		draft:launchMode: indexToLaunchMode(idx: idx);
		editLaunchModeEm:emit(value: idx);
		markEditDirty();
	}

	replace Function is setEditNoCache(Boolean is enabled){
		if { syncingForm || draft:isBuiltIn } then { return; }
		draft:noCache: enabled;
		editNoCacheEm:emit(value: enabled);
		markEditDirty();
	}

	replace Function is setEditVerbose(Boolean is enabled){
		if { syncingForm || draft:isBuiltIn } then { return; }
		draft:verbose: enabled;
		editVerboseEm:emit(value: enabled);
		markEditDirty();
	}

	replace Function is setEditExtraFlags(String is value){
		if { syncingForm || draft:isBuiltIn } then { return; }
		draft:extraFlags: value;
		editExtraFlagsEm:emit(value: value);
		markEditDirty();
	}

	replace Function is setEditProgramArgs(String is value){
		if { syncingForm || draft:isBuiltIn } then { return; }
		draft:programArgs: value;
		editProgArgsEm:emit(value: value);
		markEditDirty();
	}

	replace Function is setEditWorkingDir(String is value){
		if { syncingForm || draft:isBuiltIn } then { return; }
		draft:workingDir: value;
		editWorkDirEm:emit(value: value);
		markEditDirty();
	}

	replace Function is setEditCustomCompiler(String is value){
		if { syncingForm || draft:isBuiltIn } then { return; }
		draft:customCompiler: value;
		editCompilerEm:emit(value: value);
		markEditDirty();
	}

	replace Function is setEditCustomLinter(String is value){
		if { syncingForm || draft:isBuiltIn } then { return; }
		draft:customLinter: value;
		editLinterEm:emit(value: value);
		markEditDirty();
	}

	replace Function is browseWorkingDir(){
		if { draft:isBuiltIn } then { return; }
		local Function(DirBrowseMode, Boolean, String) is cb: onOpenPickerCb;
		cb(DirBrowseMode:RUN_WORKDIR, true, 'Select Working Directory');
	}

	replace Function is browseCompiler(){
		if { draft:isBuiltIn } then { return; }
		local Function(DirBrowseMode, Boolean, String) is cb: onOpenPickerCb;
		cb(DirBrowseMode:RUN_COMPILER, false, 'Select Spec Compiler Binary');
	}

	replace Function is browseLinter(){
		if { draft:isBuiltIn } then { return; }
		local Function(DirBrowseMode, Boolean, String) is cb: onOpenPickerCb;
		cb(DirBrowseMode:RUN_LINTER, false, 'Select SpecLint Binary');
	}

	local Function of EntryPointInfo is resolveLaunchEntry(RunConfig is cfg){
		if { cfg:entryOverride != '' } then {
			local EntryPointInfo is hit: ();
			times entries:length() { (Int is i)
				local EntryPointInfo is ep: entries:get(index: i);
				if { ep:relPath == cfg:entryOverride } then {
					hit: ep;
				}
			}
			if { hit:filePath != '' } then { return hit; }
		}
		if { selEntryIdx >= 0 && selEntryIdx < entries:length() } then {
			return entries:get(index: selEntryIdx);
		}
		return EntryPointInfo();
	}

	replace Function is triggerCommand(RunCommandKind is kind, Boolean is useOverride: false){
		if { projectDir == '' } then { return; }
		if { hasDirtyDocsCb() } then {
			local Function(RunCommandKind, Boolean) is cb: onConfirmUnsavedCb;
			cb(kind, useOverride);
			return;
		}
		executeLaunch(kind: kind, useOverride: useOverride);
	}

	## Builds a headless `--debug` [BuildLaunchPlan] for the active target without auto-launching via Run.
	Function of BuildLaunchPlan is buildDebugPlan(){
		if { projectDir == '' || selConfigIdx < 0 || selConfigIdx >= allConfigs:length() } then {
			return BuildLaunchPlan();
		}
		local RunConfig is cfg: allConfigs:get(index: selConfigIdx):clone();
		cfg:debug: true;
		cfg:release: false;
		local EntryPointInfo is ep: resolveLaunchEntry(cfg: cfg);
		return RunCommandBuilder:buildHeadlessPlan(
			projectDir: projectDir,
			manifestPath: manifestPath,
			entry: ep,
			cfg: cfg,
			commandOverride: RunCommandKind:BUILD,
			useOverride: true
		);
	}

	replace Function is executeLaunch(RunCommandKind is kind, Boolean is useOverride: false){
		if { projectDir == '' || selConfigIdx < 0 || selConfigIdx >= allConfigs:length() } then { return; }
		local RunConfig is cfg: allConfigs:get(index: selConfigIdx);
		local RunCommandKind is effKind: if({ useOverride }, { kind }, { cfg:command });
		local EntryPointInfo is ep: resolveLaunchEntry(cfg: cfg);
		if { hasBuildPlanCb } then {
			local BuildLaunchPlan is plan: RunCommandBuilder:buildHeadlessPlan(
				projectDir: projectDir,
				manifestPath: manifestPath,
				entry: ep,
				cfg: cfg,
				commandOverride: effKind,
				useOverride: true
			);
			local Function(BuildLaunchPlan) is startCb: onStartBuildPlanCb;
			startCb(plan);
			return;
		}
		local String is cmd: RunCommandBuilder:buildCommand(
			projectDir: projectDir,
			manifestPath: manifestPath,
			entry: ep,
			cfg: cfg,
			commandOverride: effKind,
			useOverride: true
		);
		local String is cwd: RunCommandBuilder:resolveWorkingDir(projectDir: projectDir, cfg: cfg);
		local String is labelBase: if({ ep:className != '' }, { ep:className }, { IdePaths:baseName(path: projectDir) });
		local String is tabTitle: "{{RunConfig:commandKey(kind: effKind)}}: {{labelBase}} ({{cfg:name}})";
		local Function(String, String, String) is launch: onLaunchInTerminalCb;
		launch(tabTitle, cmd, cwd);
	}
}
