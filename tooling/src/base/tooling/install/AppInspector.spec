#! Package base:tooling:install
#! Detects installed Spec apps, persisted custom install directories, embedded metadata,
#! and running process instances across Linux, macOS, and Windows.

## Inspects existing installations and running processes for a given application name and scope.
Class is AppInspector{
	replace [String] is namespace: ['base', 'tooling', 'install'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'sys', [Bundle, as Dir(), as File(), as Path(), Process, ProcessAction, ProcessInfo, ProcessPipe, as Time(), as Uri()]],
		['base', 'tooling', 'install', [EmbeddedBuildConfig, InstalledAppInfo, InstallMetaUtil, InstallScope, LinuxInstallRecord]]
	];

	## Returns the default installation directory for [name] and [scope] on the host OS.
	held Function of String is defaultInstallDir(String is name, InstallScope is scope){
		if { Process:isMacOs } then {
			if { scope == InstallScope:SYSTEM } then { return '/Applications'; }
			local String is home: Uri:homeDir();
			return if({ home != '' }, { "{{home}}/Applications" }, { '/Applications' });
		}
		if { Process:isWindows } then {
			if { scope == InstallScope:SYSTEM } then {
				local String is pf: Process():getEnv(key: 'ProgramFiles', default: 'C:/Program Files');
				return "{{pf:replaceAll(search: '\\', replacement: '/')}}/{{name}}";
			}
			local String is la: Process():getEnv(key: 'LOCALAPPDATA', default: '');
			if { la == '' } then {
				local String is home: Uri:homeDir();
				la: if({ home != '' }, { "{{home}}/AppData/Local" }, { 'C:/Users/Default/AppData/Local' });
			}
			return "{{la:replaceAll(search: '\\', replacement: '/')}}/Programs/{{name}}";
		}
		if { scope == InstallScope:SYSTEM } then { return '/usr/local/bin'; }
		local String is home: Uri:homeDir();
		return if({ home != '' }, { "{{home}}/.local/bin" }, { '/usr/local/bin' });
	}

	## Returns the expected Linux install-record metadata file path for [name] and [scope].
	held Function of String is linuxRecordPath(String is name, InstallScope is scope){
		if { scope == InstallScope:SYSTEM } then {
			return "/var/lib/specinstall/{{name}}.json";
		}
		local String is home: Uri:homeDir();
		return "{{home}}/.local/state/specinstall/{{name}}.json";
	}

	## Spawns [command] with [args] via [ProcessPipe] and returns captured stdout (empty on failure).
	held Function of String is captureCommand(String is command, Array of String is args){
		local ProcessPipe is pipe: ();
		if { !pipe:spawn(command: command, args: args) } then { return ''; }
		local Array of String is parts: Array();
		local Int is waited: 0;
		while { pipe:isAlive() && waited < 3000 } {
			local String is chunk: pipe:readChunk(maxBytes: 4096);
			if { chunk != '' } then {
				parts:add(item: chunk);
			} else {
				Time:sleepMs(ms: 10);
				waited: waited + 10;
			}
		}
		local String is tail: pipe:readChunk(maxBytes: 8192);
		if { tail != '' } then { parts:add(item: tail); }
		pipe:close();
		return parts:join(separator: '');
	}

	## Loads a persisted custom install directory for [name] and [scope], or `''` if none is recorded.
	held Function of String is loadPersistedInstallDir(String is name, InstallScope is scope){
		if { Process:isMacOs } then { return ''; }
		if { Process:isLinux } then {
			local String is recPath: AppInspector:linuxRecordPath(name: name, scope: scope);
			local String is raw: File:fileRead(path: recPath, default: '');
			if { raw == '' } then { return ''; }
			local LinuxInstallRecord is rec: ();
			if { InstallMetaUtil:deserializeSkippingNulls(rawJson: raw, target: rec):isOk() } then {
				return rec:installDir;
			}
			return '';
		}
		local String is hive: if({ scope == InstallScope:SYSTEM }, { 'HKLM' }, { 'HKCU' });
		local String is key: "{{hive}}\\Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\{{name}}";
		local String is out: AppInspector:captureCommand(command: 'reg', args: Array(['query', key, '/v', 'InstallLocation']));
		local Int is idx: out:indexOf(search: 'REG_SZ');
		if { idx < 0 } then { return ''; }
		local String is val: out:substring(start: idx + 6, end: out:length()):trim();
		local Int is nl: val:indexOf(search: "\n");
		if { nl >= 0 } then { val: val:substring(start: 0, end: nl):trim(); }
		return val:replaceAll(search: '\\', replacement: '/');
	}

	## Resolves the installed executable or `.app` bundle path for [name], [scope], and optional [customDir].
	held Function of String is installedPathFor(String is name, InstallScope is scope, String is customDir: ''){
		local String is dir: if({ customDir != '' }, { customDir }, { AppInspector:defaultInstallDir(name: name, scope: scope) });
		if { Process:isMacOs } then {
			return "{{dir}}/{{name}}.app";
		}
		if { Process:isWindows } then {
			local String is exeName: if({ name:toLower():endsWith(suffix: '.exe') }, { name }, { "{{name}}.exe" });
			return "{{dir}}/{{exeName}}";
		}
		return "{{dir}}/{{name}}";
	}

	## Detects whether [name] is installed under [scope] (or [customDir]) and reads its embedded metadata.
	held Function of InstalledAppInfo is inspect(String is name, InstallScope is scope, String is customDir: ''){
		local String is effDir: customDir:trim():replaceAll(search: '\\', replacement: '/');
		local Boolean is isCustom: effDir != '';
		if { effDir == '' } then {
			local String is persisted: AppInspector:loadPersistedInstallDir(name: name, scope: scope);
			local String is defDir: AppInspector:defaultInstallDir(name: name, scope: scope);
			if { persisted != '' } then {
				effDir: persisted;
				isCustom: persisted != defDir;
			} else {
				effDir: defDir;
			}
		}
		local String is targetPath: AppInspector:installedPathFor(name: name, scope: scope, customDir: effDir);
		local Boolean is exists: if({ Process:isMacOs }, { Dir:isDir(path: targetPath) }, { File:fileExists(path: targetPath) });
		local InstalledAppInfo is info: (
			installed: exists,
			scope: scope,
			installPath: targetPath,
			installDir: effDir,
			isCustomDir: isCustom
		);
		if { !exists } then { return info; }
		local String is bundleSrc: if({ Process:isMacOs }, { "{{targetPath}}/Contents/Resources/spec.bundle" }, { targetPath });
		local Bundle is b: (autoLoad: false);
		local Boolean is loaded: b:loadFromFile(path: bundleSrc);
		if { !loaded && Process:isMacOs } then {
			loaded: b:loadFromFile(path: "{{targetPath}}/Contents/MacOS/{{name}}");
		}
		if { loaded } then {
			local String is cfgJson: b:readText(path: '.specbuild/config.json', default: '');
			if { cfgJson != '' } then {
				local EmbeddedBuildConfig is cfg: ();
				if { InstallMetaUtil:deserializeSkippingNulls(rawJson: cfgJson, target: cfg):isOk() } then {
					info:hasMetadata: true;
					info:version: if({ cfg:version != '' }, { cfg:version }, { 'Unknown' });
					info:buildTimestamp: cfg:buildTimestamp;
					return info;
				}
			}
		}
		info:hasMetadata: false;
		info:version: 'Unknown';
		return info;
	}

	## Returns PIDs of currently running processes matching [name] or [installPath].
	held Function of Array of Int is findRunningPids(String is name, String is installPath: ''){
		local Array of Int is pids: Array();
		local Process is proc: ();
		local Int is selfPid: proc:getPid();
		local String is lowName: name:toLower();
		local String is exeBase: if({ installPath != '' }, { Path:basename(path: installPath):toLower() }, { lowName });
		local String is winExe: if({ Process:isWindows && !exeBase:endsWith(suffix: '.exe') }, { "{{exeBase}}.exe" }, { exeBase });
		local String is lowPath: installPath:toLower();
		local Array of ProcessInfo is all: proc:listProcesses();
		times all:length() { (Int is i)
			local ProcessInfo is p: all:get(index: i);
			if { p:pid > 0 && p:pid != selfPid } then {
				local String is pn: p:name:toLower();
				if { pn == lowName || pn == exeBase || pn == winExe } then {
					pids:add(item: p:pid);
				} else if { Process:isLinux && pn:length() == 15 && (lowName:startsWith(prefix: pn) || exeBase:startsWith(prefix: pn)) } then {
					local Array of String is det: proc:pidDetails(pid: p:pid);
					local String is exe: det:get(index: 0, default: ''):toLower();
					if { exe != '' && ((lowPath != '' && exe == lowPath) || Path:basename(path: exe) == exeBase || Path:basename(path: exe) == lowName) } then {
						pids:add(item: p:pid);
					}
				}
			}
		}
		return pids;
	}

	## Requests termination of [pids] (graceful [ProcessAction:TERMINATE] unless [force] is `true`),
	## returning `true` when all targeted processes have exited within [waitMs].
	held Function of Boolean is closeRunningPids(Array of Int is pids, Boolean is force: false, Int is waitMs: 3000){
		if { pids:length() == 0 } then { return true; }
		local Process is proc: ();
		local ProcessAction is act: if({ force }, { ProcessAction:KILL }, { ProcessAction:TERMINATE });
		times pids:length() { (Int is i)
			proc:sendAction(pid: pids:get(index: i, default: 0), action: act);
		}
		local Int is waited: 0;
		while { waited < waitMs } {
			Time:sleepMs(ms: 100);
			waited: waited + 100;
			local Boolean is anyAlive: false;
			local Array of ProcessInfo is live: proc:listProcesses();
			times pids:length() { (Int is i)
				local Int is target: pids:get(index: i, default: 0);
				times live:length() { (Int is j)
					if { live:get(index: j):pid == target } then { anyAlive: true; }
				}
			}
			if { !anyAlive } then { return true; }
		}
		return false;
	}
}
