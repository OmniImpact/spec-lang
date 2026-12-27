#! Package specinstaller:coordinator
#! State machine and worker orchestrator implementing [IInstallerCoordinator].

## Coordinates payload loading, inspection, running-app close prompts,
## custom install-dir browsing, standalone extraction, and elevated `IpcChannel` execution.
Class of IInstallerCoordinator is InstallerCoordinator{
	replace [String] is namespace: ['specinstaller', 'coordinator'];

	merge [[String]] is using: [
		['base', 'compress', [CompressError, Gzip]],
		['base', 'core', [Result, SpecError]],
		['base', 'data', [as Json(), JsonError, JsonMapper]],
		['base', 'fabric', ThemePreset],
		['base', 'signal', [BoolEmitter, EnumEmitter, FloatEmitter, IntEmitter, ListEmitter, StringListEmitter, TextEmitter]],
		['base', 'struct', [Array, Map]],
		['base', 'sys', [Bundle, as Dir(), as File(), IpcChannel, as Process(), SyncQueue, as Time(), as Uri()]],
		['base', 'sys', 'thread', [Task, TaskWorker, ThreadScope]],
		['base', 'tooling', 'install', [
			AppInstallService, InstallAction, InstalledAppInfo, InstallManifest, InstallMetaUtil, InstallResult, InstallScope, InstallStep, StepStatus
		]],
		['specinstaller', 'coordinator', 'interfaces', [IInstallBackend, IInstallerCoordinator]],
		['specinstaller', 'model', [StepRow, WorkerEvent]]
	];

	held String is SUN_SVG: '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16" width="16" height="16"><circle cx="8" cy="8" r="3" fill="none" stroke="#ffffff" stroke-width="1.4"/><path d="M8 1.5v1.7M8 12.8v1.7M1.5 8h1.7M12.8 8h1.7M3.4 3.4l1.2 1.2M11.4 11.4l1.2 1.2M12.6 3.4l-1.2 1.2M4.6 11.4l-1.2 1.2" fill="none" stroke="#ffffff" stroke-width="1.4" stroke-linecap="round"/></svg>';
	held String is MOON_SVG: '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16" width="16" height="16"><path d="M13.2 9.8A5.5 5.5 0 0 1 6.2 2.8a5.6 5.6 0 1 0 7 7z" fill="none" stroke="#ffffff" stroke-width="1.4" stroke-linejoin="round"/></svg>';
	held String is BOX_EMPTY_SVG: '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16" width="16" height="16"><rect x="2" y="2" width="12" height="12" rx="3" fill="none" stroke="#ffffff" stroke-width="1.4" opacity="0.45"/></svg>';
	held String is BOX_ACTIVE_SVG: '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16" width="16" height="16"><rect x="2" y="2" width="12" height="12" rx="3" fill="none" stroke="#ffffff" stroke-width="1.6"/><circle cx="8" cy="8" r="2.6" fill="#ffffff"/></svg>';
	held String is BOX_DONE_SVG: '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16" width="16" height="16"><rect x="2" y="2" width="12" height="12" rx="3" fill="none" stroke="#ffffff" stroke-width="1.6"/><path d="M4.8 8.3L7 10.5L11.4 5.8" fill="none" stroke="#ffffff" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>';
	held String is BOX_FAIL_SVG: '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16" width="16" height="16"><rect x="2" y="2" width="12" height="12" rx="3" fill="none" stroke="#ffffff" stroke-width="1.6"/><path d="M5.4 5.4L10.6 10.6M10.6 5.4L5.4 10.6" fill="none" stroke="#ffffff" stroke-width="1.8" stroke-linecap="round"/></svg>';

	replace TextEmitter is activeRoute: (initial: 'overview');
	replace TextEmitter is footerAppLabel: (initial: 'App v0.1.0');
	replace EnumEmitter of ThemePreset is themePreset: (initial: ThemePreset:DARK);
	replace BoolEmitter is isDarkTheme: (initial: true);
	replace BoolEmitter is isLightTheme: (initial: false);

	replace TextEmitter is crumb1: (initial: 'Overview');
	replace TextEmitter is crumb2: (initial: 'Confirm');
	replace TextEmitter is crumb3: (initial: 'Install');
	replace TextEmitter is crumb4: (initial: 'Done');
	replace BoolEmitter is crumb1Active: (initial: true);
	replace BoolEmitter is crumb2Active: (initial: false);
	replace BoolEmitter is crumb3Active: (initial: false);
	replace BoolEmitter is crumb4Active: (initial: false);
	replace BoolEmitter is crumb1Muted: (initial: false);
	replace BoolEmitter is crumb2Muted: (initial: true);
	replace BoolEmitter is crumb3Muted: (initial: true);
	replace BoolEmitter is crumb4Muted: (initial: true);

	replace TextEmitter is appTitle: (initial: 'App');
	replace TextEmitter is appDescription: (initial: '');
	replace TextEmitter is appIconSvg: (initial: '');
	replace BoolEmitter is hasAppIcon: (initial: false);
	replace TextEmitter is installedBadge: (initial: 'Not Installed');
	replace TextEmitter is installerVersionPill: (initial: 'v0.1.0');
	replace StringListEmitter is scopeOptions: (initial: ['User', 'System']);
	replace IntEmitter is scopeIndex: (initial: 0);
	replace TextEmitter is installedVersion: (initial: '—');
	replace TextEmitter is installedBuildDate: (initial: '—');
	replace TextEmitter is installerVersion: (initial: '—');
	replace TextEmitter is installerBuildDate: (initial: '—');
	replace TextEmitter is buildComparison: (initial: '');
	replace TextEmitter is customDirLabel: (initial: '');
	replace BoolEmitter is showConfigButton: (initial: false);
	replace TextEmitter is primaryActionLabel: (initial: 'Install');
	replace BoolEmitter is showUninstall: (initial: false);

	replace TextEmitter is confirmTitle: (initial: '');
	replace TextEmitter is confirmActionLabel: (initial: '');
	replace TextEmitter is confirmScopeLabel: (initial: '');
	replace TextEmitter is confirmTargetPath: (initial: '');
	replace TextEmitter is confirmVersionSummary: (initial: '');
	replace TextEmitter is confirmNotice: (initial: '');
	replace BoolEmitter is confirmNoticeVisible: (initial: false);
	replace TextEmitter is confirmButtonLabel: (initial: 'Continue');
	replace BoolEmitter is closePromptVisible: (initial: false);
	replace BoolEmitter is confirmActionsVisible: (initial: true);
	replace TextEmitter is closePromptTitle: (initial: '');
	replace TextEmitter is closePromptMessage: (initial: '');

	replace TextEmitter is browseTitle: (initial: 'Choose Folder');
	replace TextEmitter is browseConfirmLabel: (initial: 'Select Folder');
	replace TextEmitter is browseInitialDir: (initial: '');

	replace TextEmitter is progressHeader: (initial: '');
	replace TextEmitter is progressSubtitle: (initial: 'Please wait while setup finishes.');
	replace FloatEmitter is progressValue: (initial: 0.0);
	replace BoolEmitter is progressFinished: (initial: false);
	replace ListEmitter of StepRow is stepRows: ();

	replace TextEmitter is resultBadge: (initial: '');
	replace TextEmitter is resultTitle: (initial: '');
	replace TextEmitter is resultSummary: (initial: '');
	replace TextEmitter is resultPath: (initial: '');
	replace BoolEmitter is hasResultPath: (initial: false);
	replace BoolEmitter is canLaunch: (initial: false);
	replace BoolEmitter is canOpenFolder: (initial: false);
	replace TextEmitter is launchButtonLabel: (initial: 'Launch');

	local IInstallBackend is backend;
	local Bundle is bundle: (autoLoad: false);
	local InstallManifest is manifest: ();
	local InstalledAppInfo is currentInfo: ();
	local InstallAction is primaryAction: InstallAction:INSTALL;
	local InstallAction is pendingAction: InstallAction:INSTALL;
	local InstallAction is activeFlowAction: InstallAction:INSTALL;
	local String is pendingDestDir: '';
	local String is customInstallDir: '';
	local String is browsePurpose: 'extract';
	local Array of Int is pendingRunningPids: Array();
	local Array of StepRow is activeSteps: Array();
	local String is lastResultPath: '';
	local SyncQueue is eventQueue: ();
	local Function is onCloseWindow: local Function(){};
	local Function is onRedrawRequested: local Function(){};
	local Function is spawnWorker: local Function(Function is _work){};
	local Boolean is workerActive: false;

	## Initializes [InstallerCoordinator] from [backend] and [manifest] (or embedded [Bundle] when omitted).
	replace Function is init(
		IInstallBackend is backend,
		InstallManifest is manifestOverride: (),
		Boolean is loadEmbeddedBundle: true,
		Function is onCloseWindow: local Function(){},
		Function is onRedrawRequested: local Function(){},
		Function is spawnWorker: local Function(Function is work){ work(); }
	){
		:backend: backend;
		:onCloseWindow: onCloseWindow;
		:onRedrawRequested: onRedrawRequested;
		:spawnWorker: spawnWorker;
		if { loadEmbeddedBundle } then {
			bundle: (autoLoad: true);
			loadEmbeddedMetadata();
		} else {
			manifest: manifestOverride;
		}
		applyManifestHeader();
		showConfigButton:emit(value: backend:supportsCustomInstallDir());
		refreshInspection();
	}

	local Function is loadEmbeddedMetadata(){
		local String is rawMeta: bundle:readText(path: 'installer/meta.json', default: '');
		if { rawMeta != '' } then {
			match InstallMetaUtil:parseManifestResult(rawMeta: rawMeta) when [
				Result:Ok: local Function of Void(InstallManifest is m){
					manifest: m;
				},
				Result:Err: local Function of Void(SpecError of JsonError is e){
					appDescription:emit(value: "Metadata error: {{e:description}}");
				}
			]
		}
		if { manifest:name == '' } then { manifest:name: 'App'; }
		if { manifest:displayName == '' } then { manifest:displayName: manifest:name; }
		if { manifest:iconExt == '.svg' } then {
			local String is svg: bundle:readText(path: 'payload/app-icon.svg', default: '');
			if { svg != '' } then {
				appIconSvg:emit(value: svg);
				hasAppIcon:emit(value: true);
			}
		}
	}

	local Function is applyManifestHeader(){
		local String is title: if({ manifest:displayName != '' }, { manifest:displayName }, { manifest:name });
		local String is ver: if({ manifest:version != '' }, { manifest:version }, { '0.1.0' });
		appTitle:emit(value: title);
		if { manifest:description != '' } then {
			appDescription:emit(value: manifest:description);
		}
		installerVersion:emit(value: ver);
		installerVersionPill:emit(value: "v{{ver}}");
		footerAppLabel:emit(value: "{{title}}  v{{ver}}");
		installerBuildDate:emit(value: InstallMetaUtil:formatBuildDate(epochSec: manifest:buildTimestamp));
		launchButtonLabel:emit(value: "Launch {{title}}");
	}

	replace Function of String is sunIcon(){
		return InstallerCoordinator:SUN_SVG;
	}

	replace Function of String is moonIcon(){
		return InstallerCoordinator:MOON_SVG;
	}

	replace Function is toggleTheme(){
		local ThemePreset is next: if({ themePreset:current() == ThemePreset:DARK }, { ThemePreset:LIGHT }, { ThemePreset:DARK });
		local Boolean is dark: next == ThemePreset:DARK;
		isDarkTheme:emit(value: dark);
		isLightTheme:emit(value: !dark);
		themePreset:emit(value: next);
	}

	local Function of InstallScope is currentScope(){
		return if({ scopeIndex:current() == 1 }, { InstallScope:SYSTEM }, { InstallScope:USER });
	}

	replace Function is setUiCallbacks(Function is onClose, Function is onRedraw, Function is spawner){
		onCloseWindow: onClose;
		onRedrawRequested: onRedraw;
		spawnWorker: spawner;
	}

	local Function is syncBreadcrumbs(String is routeName){
		local Boolean is isExtract: activeFlowAction == InstallAction:EXTRACT_STANDALONE;
		local String is step2: if({ isExtract || routeName == 'browse' }, { 'Select Location' }, { 'Confirm' });
		local String is step3: if({ isExtract }, { 'Extract' }, { InstallMetaUtil:actionLabel(action: activeFlowAction) });
		local String is step4: if({ routeName == 'results' }, {
			if({ resultBadge:current() == 'Success' }, { 'Success' }, { 'Failed' })
		}, { 'Done' });
		local Int is activeIdx: match(on: routeName, when: [
			'overview': { 1 },
			'confirm':  { 2 },
			'browse':   { 2 },
			'progress': { 3 },
			'results':  { 4 },
			else:       { 1 }
		]);
		crumb1:emit(value: 'Overview');
		crumb2:emit(value: step2);
		crumb3:emit(value: step3);
		crumb4:emit(value: step4);
		crumb1Active:emit(value: activeIdx == 1);
		crumb2Active:emit(value: activeIdx == 2);
		crumb3Active:emit(value: activeIdx == 3);
		crumb4Active:emit(value: activeIdx == 4);
		crumb1Muted:emit(value: activeIdx < 1);
		crumb2Muted:emit(value: activeIdx < 2);
		crumb3Muted:emit(value: activeIdx < 3);
		crumb4Muted:emit(value: activeIdx < 4);
	}

	local Function is setRoute(String is name){
		syncBreadcrumbs(routeName: name);
		activeRoute:emit(value: name);
	}

	## Refreshes installed state, version/build comparison, and available actions for the active scope.
	Function is refreshInspection(){
		local InstallScope is scope: currentScope();
		currentInfo: backend:inspect(name: manifest:name, scope: scope, customDir: customInstallDir);
		if { currentInfo:installed } then {
			installedBadge:emit(value: "Installed ({{InstallMetaUtil:scopeLabel(scope: scope)}})");
			installedVersion:emit(value: if({ currentInfo:version != '' }, { currentInfo:version }, { 'Unknown' }));
			installedBuildDate:emit(value: InstallMetaUtil:formatBuildDate(epochSec: currentInfo:buildTimestamp));
			buildComparison:emit(value: InstallMetaUtil:buildDateComparison(instTs: currentInfo:buildTimestamp, pkgTs: manifest:buildTimestamp));
		} else {
			installedBadge:emit(value: 'Not Installed');
			installedVersion:emit(value: '—');
			installedBuildDate:emit(value: '—');
			buildComparison:emit(value: '');
		}
		if { customInstallDir != '' } then {
			customDirLabel:emit(value: "Location: {{customInstallDir}}");
		} else if { currentInfo:isCustomDir } then {
			customDirLabel:emit(value: "Location: {{currentInfo:installDir}}");
		} else {
			customDirLabel:emit(value: '');
		}
		local Array of InstallAction is actions: InstallMetaUtil:availableActions(info: currentInfo, pkg: manifest);
		primaryAction: actions:get(index: 0, default: InstallAction:INSTALL);
		if { activeRoute:current() == 'overview' } then {
			activeFlowAction: primaryAction;
		}
		primaryActionLabel:emit(value: InstallMetaUtil:actionLabel(action: primaryAction));
		local Boolean is hasUninst: false;
		times actions:length() { (Int is i)
			if { actions:get(index: i, default: InstallAction:INSTALL) == InstallAction:UNINSTALL } then { hasUninst: true; }
		}
		showUninstall:emit(value: hasUninst);
		syncBreadcrumbs(routeName: activeRoute:current());
	}

	replace Function is onScopeChange(Int is idx){
		if { idx < 0 || idx > 1 } then { return; }
		scopeIndex:emit(value: idx);
		customInstallDir: '';
		refreshInspection();
	}

	replace Function is openInstallDirConfig(){
		if { !backend:supportsCustomInstallDir() } then { return; }
		browsePurpose: 'install_dir';
		browseTitle:emit(value: 'Choose Installation Directory');
		browseConfirmLabel:emit(value: 'Use Folder');
		local String is startDir: if({ customInstallDir != '' }, { customInstallDir }, {
			if({ currentInfo:installDir != '' }, { currentInfo:installDir }, { backend:defaultInstallDir(name: manifest:name, scope: currentScope()) })
		});
		browseInitialDir:emit(value: startDir);
		setRoute(name: 'browse');
	}

	replace Function is openExtractStandalone(){
		browsePurpose: 'extract';
		activeFlowAction: InstallAction:EXTRACT_STANDALONE;
		browseTitle:emit(value: 'Choose Folder for Standalone Extract');
		browseConfirmLabel:emit(value: 'Extract Here');
		local String is dl: "{{Uri:homeDir()}}/Downloads";
		browseInitialDir:emit(value: if({ Dir:isDir(path: dl) }, { dl }, { Uri:homeDir() }));
		setRoute(name: 'browse');
	}

	replace Function is onBrowseConfirm(String is path){
		if { path == '' } then {
			activeFlowAction: primaryAction;
			setRoute(name: 'overview');
			return;
		}
		if { browsePurpose == 'install_dir' } then {
			customInstallDir: path;
			refreshInspection();
			activeFlowAction: primaryAction;
			setRoute(name: 'overview');
			return;
		}
		startAction(action: InstallAction:EXTRACT_STANDALONE, destDir: path);
	}

	replace Function is onBrowseCancel(){
		activeFlowAction: primaryAction;
		setRoute(name: 'overview');
	}

	replace Function is runPrimaryAction(){
		openConfirmScreen(action: primaryAction);
	}

	replace Function is runUninstall(){
		openConfirmScreen(action: InstallAction:UNINSTALL);
	}

	local Function is setClosePromptVisible(Boolean is show){
		closePromptVisible:emit(value: show);
		confirmActionsVisible:emit(value: !show);
	}

	local Function is openConfirmScreen(InstallAction is action){
		pendingAction: action;
		activeFlowAction: action;
		pendingDestDir: '';
		setClosePromptVisible(show: false);
		pendingRunningPids: Array();
		local InstallScope is scope: currentScope();
		local String is actLabel: InstallMetaUtil:actionLabel(action: action);
		local String is targetPath: if({ currentInfo:installPath != '' }, {
			currentInfo:installPath
		}, { if({ customInstallDir != '' }, {
			customInstallDir
		}, {
			backend:defaultInstallDir(name: manifest:name, scope: scope)
		}) });
		confirmTitle:emit(value: "{{actLabel}} {{appTitle:current()}}");
		confirmActionLabel:emit(value: actLabel);
		confirmScopeLabel:emit(value: InstallMetaUtil:scopeLabel(scope: scope));
		confirmTargetPath:emit(value: targetPath);
		local String is verSum: if({ action == InstallAction:UNINSTALL }, {
			installedVersion:current()
		}, { if({ currentInfo:installed }, {
			"{{installedVersion:current()}} → {{installerVersion:current()}}"
		}, {
			installerVersion:current()
		}) });
		confirmVersionSummary:emit(value: verSum);
		if { scope == InstallScope:SYSTEM && !backend:isElevated() } then {
			confirmNotice:emit(value: 'System scope will prompt for administrator privileges using the bundled headless helper.');
			confirmNoticeVisible:emit(value: true);
		} else if { action == InstallAction:UNINSTALL } then {
			confirmNotice:emit(value: 'Application files and desktop/registry entries for this scope will be removed.');
			confirmNoticeVisible:emit(value: true);
		} else {
			confirmNotice:emit(value: '');
			confirmNoticeVisible:emit(value: false);
		}
		confirmButtonLabel:emit(value: actLabel);
		setRoute(name: 'confirm');
	}

	replace Function is confirmPendingAction(){
		requestAction(action: pendingAction, destDir: pendingDestDir);
	}

	replace Function is cancelConfirmAction(){
		setClosePromptVisible(show: false);
		pendingRunningPids: Array();
		activeFlowAction: primaryAction;
		setRoute(name: 'overview');
	}

	local Function is requestAction(InstallAction is action, String is destDir){
		local Boolean is modifiesExisting: action == InstallAction:UPGRADE || action == InstallAction:DOWNGRADE
			|| action == InstallAction:REINSTALL || action == InstallAction:UNINSTALL;
		if { modifiesExisting } then {
			local Array of Int is running: backend:findRunningPids(name: manifest:name, installPath: currentInfo:installPath);
			if { running:length() > 0 } then {
				pendingAction: action;
				pendingDestDir: destDir;
				pendingRunningPids: running;
				closePromptTitle:emit(value: "{{appTitle:current()}} is running");
				closePromptMessage:emit(value: "Close {{running:length()}} running instance(s) before continuing?");
				setClosePromptVisible(show: true);
				return;
			}
		}
		startAction(action: action, destDir: destDir);
	}

	replace Function is confirmCloseRunningApp(){
		setClosePromptVisible(show: false);
		local Boolean is closed: backend:closeRunningPids(pids: pendingRunningPids, force: false);
		if { !closed } then {
			backend:closeRunningPids(pids: pendingRunningPids, force: true);
		}
		pendingRunningPids: Array();
		startAction(action: pendingAction, destDir: pendingDestDir);
	}

	replace Function is cancelCloseRunningApp(){
		setClosePromptVisible(show: false);
		pendingRunningPids: Array();
	}

	local Function of String is iconSvgForStatus(StepStatus is status){
		return match(on: status, when: [
			StepStatus:PENDING: { InstallerCoordinator:BOX_EMPTY_SVG },
			StepStatus:RUNNING: { InstallerCoordinator:BOX_ACTIVE_SVG },
			StepStatus:DONE:    { InstallerCoordinator:BOX_DONE_SVG },
			StepStatus:FAILED:  { InstallerCoordinator:BOX_FAIL_SVG },
			StepStatus:SKIPPED: { InstallerCoordinator:BOX_EMPTY_SVG }
		]);
	}

	local Function of StepRow is stepRowFrom(InstallStep is s){
		local StepStatus is st: s:status;
		local StepRow is row: (id: s:id);
		row:update(
			nextIconSvg: iconSvgForStatus(status: st),
			nextLabel: s:label,
			nextDetail: s:detail,
			nextPending: st == StepStatus:PENDING || st == StepStatus:SKIPPED,
			nextActive: st == StepStatus:RUNNING,
			nextFinished: st == StepStatus:DONE || st == StepStatus:SKIPPED || st == StepStatus:FAILED
		);
		return row;
	}

	local Function is upsertStep(InstallStep is s){
		local Int is found: -1;
		times activeSteps:length() { (Int is i)
			if { activeSteps:get(index: i):id == s:id } then { found: i; }
		}
		local StepStatus is st: s:status;
		if { found >= 0 } then {
			activeSteps:get(index: found):update(
				nextIconSvg: iconSvgForStatus(status: st),
				nextLabel: s:label,
				nextDetail: s:detail,
				nextPending: st == StepStatus:PENDING || st == StepStatus:SKIPPED,
				nextActive: st == StepStatus:RUNNING,
				nextFinished: st == StepStatus:DONE || st == StepStatus:SKIPPED || st == StepStatus:FAILED
			);
		} else {
			activeSteps:add(item: stepRowFrom(s: s));
			local [StepRow] is out: [];
			times activeSteps:length() { (Int is i)
				out:push(item: activeSteps:get(index: i));
			}
			stepRows:emit(value: out);
		}
		local Int is doneCount: 0;
		times activeSteps:length() { (Int is i)
			if { activeSteps:get(index: i):finished } then { doneCount: doneCount + 1; }
		}
		local Int is total: if({ activeSteps:length() > 0 }, { activeSteps:length() }, { 1 });
		local Float is pct: (doneCount as Float) / (total as Float);
		if { pct > 0.95 && workerActive } then { pct: 0.95; }
		progressValue:emit(value: pct);
	}

	local held Function of String is helperFileNameForOs(){
		return if({ Process:isWindows }, { 'helper.exe' }, { 'helper' });
	}

	local held Function of String is extractEntryStream(
		Bundle is b,
		String is basePath,
		String is destPath,
		String is label,
		Boolean is isExec,
		SyncQueue is q,
		Function is redraw
	){
		local String is gzPath: "{{basePath}}.gz";
		if { b:has(path: gzPath) } then {
			local String is gzData: b:readText(path: gzPath, default: '');
			local Int is lastPct: -1;
			local Gzip is gz: ();
			local Result[Int, CompressError] is res: gz:decompressBytesToFile(
				gzData: gzData,
				destPath: destPath,
				onProgress: local Function(Int is done, Int is total){
					local Int is pct: if({ total > 0 }, { (done * 100) / total }, { 100 });
					if { pct > 100 } then { pct: 100; }
					if { pct != lastPct } then {
						lastPct: pct;
						InstallerCoordinator:pushStepJson(q: q, s: InstallStep(
							id: 'unpack', label: 'Unpack installer payload', status: StepStatus:RUNNING,
							detail: "{{label}} ({{pct}}%)"
						));
						redraw();
					}
				}
			);
			local String is errMsg: '';
			match res when [
				Result:Ok: local Function of Void(Int is _written){},
				Result:Err: local Function of Void(SpecError of CompressError is e){
					errMsg: "Failed to unpack {{label}}: {{e:description}}";
				}
			]
			if { errMsg != '' } then { return errMsg; }
		} else {
			local String is raw: b:readText(path: basePath, default: '');
			if { raw == '' } then { return ''; }
			if { !File:fileWriteResult(path: destPath, content: raw):isOk() } then {
				return "Failed to write {{label}}";
			}
		}
		if { isExec && !Process:isWindows } then {
			Process:execute(command: 'chmod', args: Array(['755', destPath]));
		}
		return '';
	}

	local held Function of String is extractHelperFromBundle(Bundle is b, String is stageDir, SyncQueue is q, Function is redraw){
		local String is hPath: "{{stageDir}}/{{InstallerCoordinator:helperFileNameForOs()}}";
		return InstallerCoordinator:extractEntryStream(
			b: b, basePath: 'payload/helper', destPath: hPath, label: 'helper', isExec: true, q: q, redraw: redraw
		);
	}

	local held Function of String is extractAllForAction(
		Bundle is b,
		InstallManifest is m,
		InstallAction is action,
		Boolean is needElevation,
		String is stageDir,
		SyncQueue is q,
		Function is redraw
	){
		File:fileWrite(path: "{{stageDir}}/meta.json", content: JsonMapper():serialize(source: m));
		InstallerCoordinator:pushStepJson(q: q, s: InstallStep(id: 'unpack', label: 'Unpack installer payload', status: StepStatus:RUNNING, detail: 'Preparing...'));
		redraw();
		if { action == InstallAction:UNINSTALL } then {
			if { needElevation } then {
				local String is hErr: InstallerCoordinator:extractHelperFromBundle(b: b, stageDir: stageDir, q: q, redraw: redraw);
				if { hErr != '' } then { return hErr; }
			}
			InstallerCoordinator:pushStepJson(q: q, s: InstallStep(id: 'unpack', label: 'Unpack installer payload', status: StepStatus:DONE, detail: ''));
			redraw();
			return '';
		}
		local String is appErr: InstallerCoordinator:extractEntryStream(
			b: b, basePath: 'payload/app', destPath: "{{stageDir}}/app", label: 'app', isExec: true, q: q, redraw: redraw
		);
		if { appErr != '' } then { return appErr; }
		local String is hErr2: InstallerCoordinator:extractHelperFromBundle(b: b, stageDir: stageDir, q: q, redraw: redraw);
		if { hErr2 != '' } then { return hErr2; }
		local String is bndErr: InstallerCoordinator:extractEntryStream(
			b: b, basePath: 'payload/spec.bundle', destPath: "{{stageDir}}/spec.bundle", label: 'resources', isExec: false, q: q, redraw: redraw
		);
		if { bndErr != '' } then { return bndErr; }
		if { m:iconExt != '' } then {
			local String is iconData: b:readText(path: "payload/app-icon{{m:iconExt}}", default: '');
			if { iconData != '' } then {
				File:fileWrite(path: "{{stageDir}}/app-icon{{m:iconExt}}", content: iconData);
			}
		}
		local Array of String is libKeys: b:list(prefix: 'payload/libs/');
		if { libKeys:length() > 0 } then {
			local String is libsOut: "{{stageDir}}/libs";
			Dir:makeDirAll(path: libsOut);
			times libKeys:length() { (Int is i)
				local String is k: libKeys:get(index: i, default: '');
				local String is fname: k:substring(start: 13, end: k:length());
				if { fname != '' } then {
					local String is baseName: if({ fname:endsWith(suffix: '.gz') }, {
						fname:substring(start: 0, end: fname:length() - 3)
					}, { fname });
					local String is baseKey: "payload/libs/{{baseName}}";
					local String is libErr: InstallerCoordinator:extractEntryStream(
						b: b, basePath: baseKey, destPath: "{{libsOut}}/{{baseName}}", label: baseName, isExec: false, q: q, redraw: redraw
					);
					if { libErr != '' } then { return libErr; }
				}
			}
		}
		InstallerCoordinator:pushStepJson(q: q, s: InstallStep(id: 'unpack', label: 'Unpack installer payload', status: StepStatus:DONE, detail: ''));
		redraw();
		return '';
	}

	local Function is finishAction(InstallAction is action, InstallResult is res){
		workerActive: false;
		lastResultPath: res:installPath;
		progressValue:emit(value: 1.0);
		local String is actLabel: InstallMetaUtil:actionLabel(action: action);
		if { res:ok } then {
			resultBadge:emit(value: 'Success');
			resultTitle:emit(value: "{{actLabel}} Complete");
			resultSummary:emit(value: "{{appTitle:current()}} is ready.");
			progressHeader:emit(value: "{{actLabel}} Complete");
			progressSubtitle:emit(value: 'All steps completed. Click Finish to continue.');
			canLaunch:emit(value: action != InstallAction:UNINSTALL && res:installPath != '');
			canOpenFolder:emit(value: action == InstallAction:EXTRACT_STANDALONE && res:installPath != '');
		} else {
			resultBadge:emit(value: 'Failed');
			resultTitle:emit(value: "{{actLabel}} Failed");
			resultSummary:emit(value: if({ res:error != '' }, { res:error }, { 'Operation did not complete.' }));
			progressHeader:emit(value: "{{actLabel}} Failed");
			progressSubtitle:emit(value: 'Setup encountered an error. Click Finish for details.');
			canLaunch:emit(value: false);
			canOpenFolder:emit(value: false);
		}
		resultPath:emit(value: res:installPath);
		hasResultPath:emit(value: res:installPath != '');
		progressFinished:emit(value: true);
		refreshInspection();
	}

	replace Function is openResultsScreen(){
		if { !progressFinished:current() } then { return; }
		setRoute(name: 'results');
	}

	## Starts [action] synchronously when running headlessly in tests, or asynchronously in the GUI.
	Function is startAction(InstallAction is action, String is destDir, Boolean is synchronous: false){
		activeFlowAction: action;
		local InstallScope is scope: if({ action == InstallAction:EXTRACT_STANDALONE }, { InstallScope:USER }, { currentScope() });
		local Boolean is needElevation: scope == InstallScope:SYSTEM && action != InstallAction:EXTRACT_STANDALONE && !backend:isElevated();
		local Boolean is needsUnpack: !synchronous && (action != InstallAction:UNINSTALL || needElevation);
		activeSteps: Array();
		local [StepRow] is seeded: [];
		if { needsUnpack } then {
			local StepRow is unpackRow: stepRowFrom(s: InstallStep(id: 'unpack', label: 'Unpack installer payload', status: StepStatus:PENDING, detail: ''));
			activeSteps:add(item: unpackRow);
			seeded:push(item: unpackRow);
		}
		local Array of InstallStep is planned: InstallMetaUtil:plannedSteps(action: action);
		times planned:length() { (Int is i)
			local StepRow is sRow: stepRowFrom(s: planned:get(index: i));
			activeSteps:add(item: sRow);
			seeded:push(item: sRow);
		}
		stepRows:emit(value: seeded);
		progressValue:emit(value: 0.0);
		progressFinished:emit(value: false);
		progressSubtitle:emit(value: 'Please wait while setup finishes.');
		progressHeader:emit(value: "{{InstallMetaUtil:actionLabel(action: action)}} {{appTitle:current()}} ({{InstallMetaUtil:scopeLabel(scope: scope)}})");
		workerActive: true;
		setRoute(name: 'progress');

		if { synchronous } then {
			local InstallResult is syncRes: runLocalOperation(action: action, scope: scope, destDir: destDir, stageDir: '');
			finishAction(action: action, res: syncRes);
			return;
		}
		local String is stageDir: backend:createPrivateTempDir();
		if { stageDir == '' } then {
			finishAction(action: action, res: InstallResult(ok: false, action: action, scope: scope, error: 'Could not create private staging directory.'));
			return;
		}
		if { needElevation } then {
			launchElevatedWorker(action: action, scope: scope, stageDir: stageDir);
		} else {
			launchLocalWorker(action: action, scope: scope, destDir: destDir, stageDir: stageDir);
		}
	}

	local held Function is pushStepJson(SyncQueue is q, InstallStep is s){
		local WorkerEvent is ev: (
			kind: 'step',
			id: s:id,
			status: InstallMetaUtil:stepStatusToken(status: s:status),
			label: s:label,
			detail: s:detail
		);
		q:push(item: JsonMapper():serialize(source: ev));
	}

	local held Function is pushDoneJson(SyncQueue is q, InstallAction is action, Boolean is ok, String is installPath, String is err){
		local WorkerEvent is ev: (
			kind: 'done',
			action: InstallMetaUtil:actionToken(action: action),
			ok: ok,
			installPath: installPath,
			error: err
		);
		q:push(item: JsonMapper():serialize(source: ev));
	}

	local held Function of InstallResult is executeLocal(
		IInstallBackend is b,
		InstallManifest is m,
		InstallAction is action,
		InstallScope is scope,
		String is destDir,
		String is customDir,
		String is stageDir,
		SyncQueue is q,
		Function is redraw
	){
		local String is exePath: if({ stageDir != '' }, { "{{stageDir}}/app" }, { '' });
		local String is libsDir: if({ stageDir != '' && m:hasLibs }, { "{{stageDir}}/libs" }, { '' });
		local String is bundleBlob: if({ stageDir != '' }, { File:fileRead(path: "{{stageDir}}/spec.bundle", default: '') }, { '' });
		local String is iconPath: if({ stageDir != '' && m:iconExt != '' }, { "{{stageDir}}/app-icon{{m:iconExt}}" }, { '' });
		local Function is onStep: local Function(InstallStep is s){
			InstallerCoordinator:pushStepJson(q: q, s: s);
			redraw();
		};
		if { action == InstallAction:UNINSTALL } then {
			return b:uninstallLocal(manifest: m, scope: scope, customDir: customDir, onStep: onStep);
		}
		if { action == InstallAction:EXTRACT_STANDALONE } then {
			return b:extractStandalone(manifest: m, destDir: destDir, exePath: exePath, libsDir: libsDir,
				bundleBlob: bundleBlob, iconPath: iconPath, onStep: onStep);
		}
		return b:installLocal(manifest: m, scope: scope, customDir: customDir,
			exePath: exePath, libsDir: libsDir, bundleBlob: bundleBlob, iconPath: iconPath, onStep: onStep);
	}

	local Function of InstallResult is runLocalOperation(InstallAction is action, InstallScope is scope, String is destDir, String is stageDir){
		return InstallerCoordinator:executeLocal(
			b: backend, m: manifest, action: action, scope: scope, destDir: destDir,
			customDir: customInstallDir, stageDir: stageDir, q: eventQueue, redraw: onRedrawRequested
		);
	}

	local Function is launchLocalWorker(InstallAction is action, InstallScope is scope, String is destDir, String is stageDir){
		local Bundle is bnd: bundle;
		local IInstallBackend is b: backend;
		local InstallManifest is m: manifest;
		local String is cDir: customInstallDir;
		local SyncQueue is q: eventQueue;
		local Function is redraw: onRedrawRequested;
		local Function is spawner: spawnWorker;
		spawner(local Function(){
			if { action != InstallAction:UNINSTALL } then {
				local String is uErr: InstallerCoordinator:extractAllForAction(
					b: bnd, m: m, action: action, needElevation: false, stageDir: stageDir, q: q, redraw: redraw
				);
				if { uErr != '' } then {
					InstallerCoordinator:pushStepJson(q: q, s: InstallStep(id: 'unpack', label: 'Unpack installer payload', status: StepStatus:FAILED, detail: uErr));
					AppInstallService:removeDirRecursive(dir: stageDir);
					InstallerCoordinator:pushDoneJson(q: q, action: action, ok: false, installPath: '', err: uErr);
					redraw();
					return;
				}
			}
			local InstallResult is res: InstallerCoordinator:executeLocal(
				b: b, m: m, action: action, scope: scope, destDir: destDir,
				customDir: cDir, stageDir: stageDir, q: q, redraw: redraw
			);
			AppInstallService:removeDirRecursive(dir: stageDir);
			InstallerCoordinator:pushDoneJson(q: q, action: action, ok: res:ok, installPath: res:installPath, err: res:error);
			redraw();
		});
	}

	local Function is launchElevatedWorker(InstallAction is action, InstallScope is scope, String is stageDir){
		local String is ep: IpcChannel:uniqueEndpoint(prefix: 'si', privateDir: stageDir);
		local IpcChannel is srv: ();
		if { !srv:listen(endpoint: ep) } then {
			AppInstallService:removeDirRecursive(dir: stageDir);
			finishAction(action: action, res: InstallResult(ok: false, action: action, scope: scope, error: 'Failed to open local IPC endpoint.'));
			return;
		}
		local Bundle is bnd: bundle;
		local InstallManifest is m: manifest;
		local String is helperExe: "{{stageDir}}/{{InstallerCoordinator:helperFileNameForOs()}}";
		local String is metaPath: "{{stageDir}}/meta.json";
		local String is appPath: "{{stageDir}}/app";
		local IInstallBackend is b: backend;
		local String is cDir: customInstallDir;
		local SyncQueue is q: eventQueue;
		local Function is redraw: onRedrawRequested;
		local Function is spawner: spawnWorker;
		spawner(local Function(){
			local String is uErr: InstallerCoordinator:extractAllForAction(
				b: bnd, m: m, action: action, needElevation: true, stageDir: stageDir, q: q, redraw: redraw
			);
			if { uErr != '' } then {
				srv:close();
				InstallerCoordinator:pushStepJson(q: q, s: InstallStep(id: 'unpack', label: 'Unpack installer payload', status: StepStatus:FAILED, detail: uErr));
				AppInstallService:removeDirRecursive(dir: stageDir);
				InstallerCoordinator:pushDoneJson(q: q, action: action, ok: false, installPath: '', err: uErr);
				redraw();
			} else {
				local String is libsDir: if({ m:hasLibs }, { "{{stageDir}}/libs" }, { '' });
				local String is bundlePath: if({ File:fileExists(path: "{{stageDir}}/spec.bundle") }, { "{{stageDir}}/spec.bundle" }, { '' });
				local String is iconPath: if({ m:iconExt != '' && File:fileExists(path: "{{stageDir}}/app-icon{{m:iconExt}}") }, {
					"{{stageDir}}/app-icon{{m:iconExt}}"
				}, { '' });
				ThreadScope:open(onError: local Function of Boolean(Any is _e){ return false; }, body: { (ThreadScope is sc)
					local Task of Int is helperTask: sc:spawn(worker: Class of TaskWorker of Int {
						(
							IInstallBackend is workerBackend: b,
							String is wHelper: helperExe,
							InstallAction is wAction: action,
							InstallScope is wScope: scope,
							String is wMeta: metaPath,
							String is wApp: appPath,
							String is wLibs: libsDir,
							String is wBundle: bundlePath,
							String is wIcon: iconPath,
							String is wDir: cDir,
							String is wEp: ep
						)
						replace Function of Int is run(){
							return workerBackend:runElevatedHelper(
								helperExe: wHelper, action: wAction, scope: wScope, metaPath: wMeta,
								appPath: wApp, libsDir: wLibs, bundlePath: wBundle, iconPath: wIcon,
								customDir: wDir, ipcEndpoint: wEp
							);
						}
					});
					local IpcChannel is peer: ();
					local Boolean is connected: false;
					local Int is waitedMs: 0;
					while { !connected && !helperTask:isDone() && waitedMs < 120000 } {
						peer: srv:accept(timeoutMs: 200);
						if { peer:isOpen() } then { connected: true; }
						waitedMs: waitedMs + 200;
					}
					if { !connected } then {
						peer: srv:accept(timeoutMs: 0);
						if { peer:isOpen() } then { connected: true; }
					}
					local Boolean is sawDone: false;
					if { connected } then {
						while { !sawDone && !peer:atEof() } {
							local String is line: peer:recvLine(timeoutMs: 500);
							if { line != '' } then {
								sawDone: InstallerCoordinator:dispatchIpcLine(line: line, action: action, q: q);
								redraw();
							}
						}
						peer:close();
					}
					srv:close();
					local Int is rc: helperTask:await();
					if { !sawDone } then {
						local String is msg: if({ rc == 126 }, { 'Administrator authorization was cancelled.' }, {
							if({ rc != 0 }, { "Elevated helper exited with code {{rc}}." }, { 'Helper exited before reporting completion.' })
						});
						InstallerCoordinator:pushDoneJson(q: q, action: action, ok: false, installPath: '', err: msg);
						redraw();
					}
					AppInstallService:removeDirRecursive(dir: stageDir);
				});
			}
		});
	}

	local held Function of Boolean is dispatchIpcLine(String is line, InstallAction is action, SyncQueue is q){
		local Map of Any is obj: Json:parseObjectText(text: line);
		local String is kind: Json:getString(obj: obj, key: 'kind');
		if { kind == 'step' } then {
			local WorkerEvent is ev: (
				kind: 'step',
				id: Json:getString(obj: obj, key: 'id'),
				status: Json:getString(obj: obj, key: 'status'),
				label: Json:getString(obj: obj, key: 'label'),
				detail: Json:getString(obj: obj, key: 'detail')
			);
			q:push(item: JsonMapper():serialize(source: ev));
			return false;
		}
		if { kind == 'done' } then {
			InstallerCoordinator:pushDoneJson(
				q: q,
				action: action,
				ok: Json:getBool(obj: obj, key: 'ok', default: false),
				installPath: Json:getString(obj: obj, key: 'installPath'),
				err: Json:getString(obj: obj, key: 'error')
			);
			return true;
		}
		return false;
	}

	## Drains queued background/IPC events onto the UI thread. Call only from the UI thread.
	Function is drainEvents(){
		local String is raw: eventQueue:pop(default: '') as String;
		while { raw != '' } {
			local WorkerEvent is ev: ();
			if { InstallMetaUtil:deserializeSkippingNulls(rawJson: raw, target: ev):isOk() } then {
				if { ev:kind == 'step' } then {
					local StepStatus is st: InstallMetaUtil:parseStepStatusToken(token: ev:status);
					upsertStep(s: InstallStep(
						id: ev:id,
						label: ev:label,
						status: st,
						detail: ev:detail
					));
				} else if { ev:kind == 'done' } then {
					local InstallAction is act: InstallMetaUtil:parseActionToken(token: ev:action);
					finishAction(action: act, res: InstallResult(ok: ev:ok, action: act, scope: currentScope(), installPath: ev:installPath, error: ev:error));
				}
			}
			raw: eventQueue:pop(default: '') as String;
		}
	}

	replace Function is launchApp(){
		if { lastResultPath != '' } then { backend:launchPath(targetPath: lastResultPath); }
	}

	replace Function is openExtractedFolder(){
		if { lastResultPath != '' } then { backend:revealFolder(targetPath: lastResultPath); }
	}

	replace Function is closeWindow(){
		local Function is cb: onCloseWindow;
		cb();
	}
}
