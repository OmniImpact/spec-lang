#! Package specinstallHelper
#! Minimal headless CLI worker invoked elevated for System-scope installs and uninstalls.
#! Connects to the GUI's [IpcChannel] and streams newline-delimited JSON step/result events.

## Wire event emitted for step progress over [IpcChannel].
Class of JsonModel is StepEvent{
	replace [String] is namespace: ['specinstallHelper'];

	merge [[String]] is using: [
		['base', 'data', JsonModel]
	];

	String is kind: 'step';
	String is id: '';
	String is label: '';
	String is status: '';
	String is detail: '';
}

## Wire event emitted when the operation finishes over [IpcChannel].
Class of JsonModel is DoneEvent{
	replace [String] is namespace: ['specinstallHelper'];

	merge [[String]] is using: [
		['base', 'data', JsonModel]
	];

	String is kind: 'done';
	Boolean is ok: false;
	String is installPath: '';
	String is error: '';
}

## Headless entrypoint delegating directly to `base:tooling:install:AppInstallService`.
Class is Main{
	replace [String] is namespace: ['specinstallHelper'];

	merge [[String]] is using: [
		['base', 'cli', Cli],
		['base', 'core', [Result, SpecError]],
		['base', 'data', [JsonError, JsonMapper]],
		['base', 'sys', [as File(), IpcChannel, as Process(), as Stderr()]],
		['base', 'tooling', 'install', [AppInstallService, InstallAction, InstallManifest, InstallMetaUtil, InstallResult, InstallScope, InstallStep]],
		['specinstallHelper', [DoneEvent, StepEvent]]
	];

	local Function is sendStep(IpcChannel is ipc, InstallStep is s){
		if { !ipc:isOpen() } then { return; }
		local StepEvent is ev: (
			kind: 'step',
			id: s:id,
			label: s:label,
			status: InstallMetaUtil:stepStatusToken(status: s:status),
			detail: s:detail
		);
		ipc:sendLine(line: JsonMapper():serialize(source: ev));
	}

	local Function is sendDone(IpcChannel is ipc, InstallResult is res){
		if { !ipc:isOpen() } then { return; }
		local DoneEvent is ev: (
			kind: 'done',
			ok: res:ok,
			installPath: res:installPath,
			error: res:error
		);
		ipc:sendLine(line: JsonMapper():serialize(source: ev));
	}

	replace Function is init(){
		local Cli is cli: Cli():parseOrExit();
		local InstallAction is action: InstallMetaUtil:parseActionToken(token: cli:getString(name: 'action'));
		local InstallScope is scope: InstallMetaUtil:parseScopeToken(token: cli:getString(name: 'scope'));
		local String is metaPath: cli:getString(name: 'meta');
		local String is appPath: cli:getString(name: 'app');
		local String is libsDir: cli:getString(name: 'libs-dir');
		local String is bundlePath: cli:getString(name: 'bundle');
		local String is iconPath: cli:getString(name: 'icon');
		local String is customDir: cli:getString(name: 'install-dir');
		local String is ipcEndpoint: cli:getString(name: 'ipc');

		local IpcChannel is ipc: ();
		if { ipcEndpoint != '' } then {
			ipc:connect(endpoint: ipcEndpoint, timeoutMs: 5000);
		}
		local String is rawMeta: File:fileRead(path: metaPath, default: '');
		if { rawMeta == '' } then {
			local InstallResult is failRes: (ok: false, action: action, scope: scope, error: "Could not read metadata: {{metaPath}}");
			sendDone(ipc: ipc, res: failRes);
			ipc:close();
			Stderr:line("[specinstall-helper] {{failRes:error}}");
			Process:exit(status: 1);
		}
		local InstallManifest is manifest: ();
		local Boolean is metaOk: false;
		match InstallMetaUtil:parseManifestResult(rawMeta: rawMeta) when [
			Result:Ok: local Function of Void(InstallManifest is m){
				manifest: m;
				metaOk: true;
			},
			Result:Err: local Function of Void(SpecError of JsonError is _e){}
		]
		if { !metaOk } then {
			local InstallResult is failRes2: (ok: false, action: action, scope: scope, error: "Invalid metadata JSON: {{metaPath}}");
			sendDone(ipc: ipc, res: failRes2);
			ipc:close();
			Stderr:line("[specinstall-helper] {{failRes2:error}}");
			Process:exit(status: 1);
		}
		local String is bundleBlob: if({ bundlePath != '' }, { File:fileRead(path: bundlePath, default: '') }, { '' });
		local Function is onStep: local Function(InstallStep is s){ sendStep(ipc: ipc, s: s); };
		local InstallResult is res: if({ action == InstallAction:UNINSTALL }, {
			AppInstallService:uninstall(manifest: manifest, scope: scope, customDir: customDir, onStep: onStep)
		}, {
			AppInstallService:install(
				manifest: manifest, scope: scope, customDir: customDir,
				exePath: appPath, libsDir: libsDir, bundleBlob: bundleBlob, iconPath: iconPath, onStep: onStep
			)
		});
		sendDone(ipc: ipc, res: res);
		ipc:close();
		if { !res:ok } then {
			Stderr:line("[specinstall-helper] {{res:error}}");
			Process:exit(status: 1);
		}
	}
}
