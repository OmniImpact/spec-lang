#! specunit: suite
#! Headless unit tests for `base:tooling:install` helpers and [InstallerCoordinator].

## Exercises version comparison, action selection, running-app prompts, browse, extract, and uninstall.
Class of SpecUnitTest is InstallerTest{
	replace [String] is namespace: ['specinstaller', 'tests'];

	merge [[String]] is using: [
		['base', 'core', [Result, SpecError]],
		['base', 'data', JsonError],
		['base', 'struct', Array],
		['base', 'tooling', 'install', [InstallAction, InstalledAppInfo, InstallManifest, InstallMetaUtil, InstallScope]],
		['specinstaller', 'coordinator', InstallerCoordinator],
		['specunit', [SpecUnitTest, TestScope, as Assert()]]
	];

	replace [Str] is testGroup: ['tooling', 'install'];
	replace TestScope is testScope: TestScope:SURFACE;

	Function is testVersionCompareAndActions(){
		Assert:areEqualInt(0, InstallMetaUtil:compareVersions(a: '1.2.3', b: 'v1.2.3'));
		Assert:areEqualInt(1, InstallMetaUtil:compareVersions(a: '1.10.0', b: '1.2.9'));
		Assert:areEqualInt(-1, InstallMetaUtil:compareVersions(a: '1.0.0-alpha', b: '1.0.0'));
		Assert:areEqualString('Unknown', InstallMetaUtil:formatBuildDate(epochSec: 0));
		Assert:areEqualString('Newer build', InstallMetaUtil:buildDateComparison(instTs: 1000, pkgTs: 2000));
		Assert:areEqualString('Older build', InstallMetaUtil:buildDateComparison(instTs: 2000, pkgTs: 1000));
		Assert:areEqualString('Same build', InstallMetaUtil:buildDateComparison(instTs: 1000, pkgTs: 1000));

		local InstallManifest is pkg: (name: 'demo', version: '2.0.0');
		local InstalledAppInfo is none: (installed: false);
		Assert:areEqualInt(1, InstallMetaUtil:availableActions(info: none, pkg: pkg):length());
		Assert:isTrue(InstallMetaUtil:availableActions(info: none, pkg: pkg):get(index: 0) == InstallAction:INSTALL);

		local InstalledAppInfo is older: (installed: true, version: '1.0.0', hasMetadata: true);
		Assert:isTrue(InstallMetaUtil:availableActions(info: older, pkg: pkg):get(index: 0) == InstallAction:UPGRADE);
		Assert:isTrue(InstallMetaUtil:availableActions(info: older, pkg: pkg):get(index: 1) == InstallAction:UNINSTALL);

		local InstalledAppInfo is newer: (installed: true, version: '3.0.0', hasMetadata: true);
		Assert:isTrue(InstallMetaUtil:availableActions(info: newer, pkg: pkg):get(index: 0) == InstallAction:DOWNGRADE);

		local InstalledAppInfo is same: (installed: true, version: '2.0.0', hasMetadata: true);
		Assert:isTrue(InstallMetaUtil:availableActions(info: same, pkg: pkg):get(index: 0) == InstallAction:REINSTALL);

		local InstalledAppInfo is legacy: (installed: true, version: 'Unknown', hasMetadata: false);
		Assert:isTrue(InstallMetaUtil:availableActions(info: legacy, pkg: pkg):get(index: 0) == InstallAction:REINSTALL);

		local String is rawJson: '{"name":"Demo","displayName":"Demo App","version":"1.2.0","description":null,"category":null,"buildTimestamp":1234,"iconExt":".svg"}';
		local InstallManifest is parsed: ();
		local Boolean is parsedOk: false;
		match InstallMetaUtil:parseManifestResult(rawMeta: rawJson) when [
			Result:Ok: local Function of Void(InstallManifest is m){
				parsed: m;
				parsedOk: true;
			},
			Result:Err: local Function of Void(SpecError of JsonError is _e){}
		]
		Assert:isTrue(parsedOk);
		Assert:areEqualString('.svg', parsed:iconExt);
		Assert:areEqualInt(1234, parsed:buildTimestamp);
		Assert:areEqualString('Demo App', parsed:displayName);
	}

	Function is testCoordinatorScopeAndCustomDir(){
		local FakeInstallBackend is fb: ();
		fb:customDirSupported: true;
		fb:userInfo: (installed: true, scope: InstallScope:USER, installDir: '/opt/demo', version: '1.0.0', buildTimestamp: 1000, hasMetadata: true);
		fb:systemInfo: (installed: false, scope: InstallScope:SYSTEM);
		local InstallManifest is m: (name: 'demo', displayName: 'Demo App', version: '2.0.0', buildTimestamp: 2000);
		local InstallerCoordinator is coord: (backend: fb, manifestOverride: m, loadEmbeddedBundle: false);

		Assert:areEqualString('Demo App', coord:appTitle:current());
		Assert:areEqualString('Demo App  v2.0.0', coord:footerAppLabel:current());
		Assert:isTrue(coord:isDarkTheme:current());
		coord:toggleTheme();
		Assert:isTrue(coord:isLightTheme:current());
		coord:toggleTheme();
		Assert:isTrue(coord:isDarkTheme:current());
		Assert:areEqualString('Upgrade', coord:primaryActionLabel:current());
		Assert:isTrue(coord:showUninstall:current());
		Assert:isTrue(coord:showConfigButton:current());
		Assert:areEqualString('Newer build', coord:buildComparison:current());

		coord:onScopeChange(idx: 1);
		Assert:areEqualString('Install', coord:primaryActionLabel:current());
		Assert:isFalse(coord:showUninstall:current());

		coord:openInstallDirConfig();
		Assert:areEqualString('browse', coord:activeRoute:current());
		Assert:areEqualString('Select Location', coord:crumb2:current());
		coord:onBrowseConfirm(path: '/custom/apps');
		Assert:areEqualString('overview', coord:activeRoute:current());
		Assert:areEqualString('Location: /custom/apps', coord:customDirLabel:current());
	}

	Function is testExtractStandaloneAndRunningAppPrompt(){
		local FakeInstallBackend is fb: ();
		fb:userInfo: (installed: true, scope: InstallScope:USER, installPath: '/apps/demo', version: '1.0.0', hasMetadata: true);
		fb:runningPids: Array([4242]);
		local InstallManifest is m: (name: 'demo', displayName: 'Demo App', version: '1.0.0');
		local InstallerCoordinator is coord: (backend: fb, manifestOverride: m, loadEmbeddedBundle: false);

		# Primary action opens Confirm screen, which detects running PID and prompts user
		coord:runPrimaryAction();
		Assert:areEqualString('confirm', coord:activeRoute:current());
		Assert:areEqualString('Confirm', coord:crumb2:current());
		coord:confirmPendingAction();
		Assert:isTrue(coord:closePromptVisible:current());
		Assert:isFalse(coord:confirmActionsVisible:current());
		coord:cancelCloseRunningApp();
		Assert:isFalse(coord:closePromptVisible:current());
		Assert:isTrue(coord:confirmActionsVisible:current());

		# Asynchronous worker events serialized through JsonMapper (empty strings -> null) must drain cleanly
		Assert:isTrue(InstallMetaUtil:plannedSteps(action: InstallAction:INSTALL):length() > 0);
		coord:startAction(action: InstallAction:INSTALL, destDir: '', synchronous: false);
		coord:drainEvents();
		Assert:areEqualString('progress', coord:activeRoute:current());
		Assert:isTrue(coord:progressFinished:current());
		Assert:isTrue(coord:progressValue:current() > 0.99);
		Assert:isTrue(coord:stepRows:current():length() > 0);
		coord:openResultsScreen();
		Assert:areEqualString('results', coord:activeRoute:current());
		Assert:areEqualString('Success', coord:resultBadge:current());

		# Standalone extract goes Overview -> Browse (Select Location) -> Progress -> Finish -> Results with Open Folder
		coord:openExtractStandalone();
		Assert:areEqualString('browse', coord:activeRoute:current());
		Assert:areEqualString('Select Location', coord:crumb2:current());
		Assert:areEqualString('Extract', coord:crumb3:current());
		coord:startAction(action: InstallAction:EXTRACT_STANDALONE, destDir: '/tmp/out', synchronous: true);
		Assert:areEqualString('progress', coord:activeRoute:current());
		Assert:isTrue(coord:progressFinished:current());
		coord:openResultsScreen();
		Assert:areEqualString('results', coord:activeRoute:current());
		Assert:areEqualString('Select Location', coord:crumb2:current());
		Assert:areEqualString('Extract', coord:crumb3:current());
		Assert:areEqualString('Success', coord:crumb4:current());
		Assert:areEqualString('Success', coord:resultBadge:current());
		Assert:isTrue(coord:canLaunch:current());
		Assert:isTrue(coord:canOpenFolder:current());
		coord:launchApp();
		coord:openExtractedFolder();
		Assert:areEqualString('/tmp/out/demo', fb:lastLaunched);
		Assert:areEqualString('/tmp/out/demo', fb:lastRevealed);
	}
}

## In-memory fake implementing [IInstallBackend] for headless tests.
Class of IInstallBackend is FakeInstallBackend{
	replace [String] is namespace: ['specinstaller', 'tests'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'tooling', 'install', [InstallAction, InstalledAppInfo, InstallManifest, InstallResult, InstallScope, InstallStep, StepStatus]],
		['specinstaller', 'coordinator', 'interfaces', IInstallBackend]
	];

	Boolean is customDirSupported: false;
	InstalledAppInfo is userInfo: ();
	InstalledAppInfo is systemInfo: ();
	Array of Int is runningPids: Array();
	String is lastLaunched: '';
	String is lastRevealed: '';

	replace Function of Boolean is supportsCustomInstallDir(){ customDirSupported }
	replace Function of String is defaultInstallDir(String is name, InstallScope is scope){
		return if({ scope == InstallScope:SYSTEM }, { "/sys/{{name}}" }, { "/usr/{{name}}" });
	}
	replace Function of InstalledAppInfo is inspect(String is name, InstallScope is scope, String is customDir){
		return if({ scope == InstallScope:SYSTEM }, { systemInfo }, { userInfo });
	}
	replace Function of Array of Int is findRunningPids(String is name, String is installPath){ runningPids }
	replace Function of Boolean is closeRunningPids(Array of Int is pids, Boolean is force){
		runningPids: Array();
		return true;
	}
	replace Function of InstallResult is installLocal(
		InstallManifest is manifest, InstallScope is scope, String is customDir,
		String is exePath, String is libsDir, String is bundleBlob, String is iconPath, Function is onStep
	){
		onStep(InstallStep(id: 'copy', label: 'Copy', status: StepStatus:DONE));
		return InstallResult(ok: true, action: InstallAction:INSTALL, scope: scope, installPath: "/ok/{{manifest:name}}");
	}
	replace Function of InstallResult is extractStandalone(
		InstallManifest is manifest, String is destDir,
		String is exePath, String is libsDir, String is bundleBlob, String is iconPath, Function is onStep
	){
		onStep(InstallStep(id: 'extract', label: 'Extract', status: StepStatus:DONE));
		return InstallResult(ok: true, action: InstallAction:EXTRACT_STANDALONE, scope: InstallScope:USER, installPath: "{{destDir}}/{{manifest:name}}");
	}
	replace Function of InstallResult is uninstallLocal(
		InstallManifest is manifest, InstallScope is scope, String is customDir, Function is onStep
	){
		onStep(InstallStep(id: 'remove', label: 'Remove', status: StepStatus:DONE));
		return InstallResult(ok: true, action: InstallAction:UNINSTALL, scope: scope, installPath: "/removed/{{manifest:name}}");
	}
	replace Function of Boolean is launchPath(String is targetPath){
		lastLaunched: targetPath;
		return true;
	}
	replace Function of Boolean is revealFolder(String is targetPath){
		lastRevealed: targetPath;
		return true;
	}
	replace Function of Boolean is isElevated(){ false }
	replace Function of String is createPrivateTempDir(){ '/tmp/fake_stage' }
	replace Function of Int is runElevatedHelper(
		String is helperExe, InstallAction is action, InstallScope is scope,
		String is metaPath, String is appPath, String is libsDir, String is bundlePath,
		String is iconPath, String is customDir, String is ipcEndpoint
	){ 0 }
}
