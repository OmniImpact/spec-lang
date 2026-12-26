#! Package base:tooling:install
#! Unified platform-dispatching service façade for inspecting, installing, extracting,
#! uninstalling, launching, and running elevated `specinstall-helper` workers.

## High-level service shared by `specbuild`, `specinstall-helper`, and `specinstaller`.
Class is AppInstallService{
	replace [String] is namespace: ['base', 'tooling', 'install'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'sys', [as Dir(), as File(), as Path(), Process, as Time(), as Uri()]],
		['base', 'tooling', 'install', [
			AppInspector, InstallAction, InstalledAppInfo, InstallManifest, InstallMetaUtil,
			InstallResult, InstallScope, InstallStep, LinuxInstaller, MacOsInstaller, WindowsInstaller
		]]
	];

	## Returns the default installation directory for [name] and [scope].
	held Function of String is defaultInstallDir(String is name, InstallScope is scope){
		return AppInspector:defaultInstallDir(name: name, scope: scope);
	}

	## Inspects the current installation state of [name] under [scope] (or [customDir]).
	held Function of InstalledAppInfo is inspect(String is name, InstallScope is scope, String is customDir: ''){
		return AppInspector:inspect(name: name, scope: scope, customDir: customDir);
	}

	## Returns running PIDs matching [name] or [installPath].
	held Function of Array of Int is findRunningPids(String is name, String is installPath: ''){
		return AppInspector:findRunningPids(name: name, installPath: installPath);
	}

	## Closes running [pids], returning `true` when all exit within [waitMs].
	held Function of Boolean is closeRunningPids(Array of Int is pids, Boolean is force: false, Int is waitMs: 3000){
		return AppInspector:closeRunningPids(pids: pids, force: force, waitMs: waitMs);
	}

	## Installs [manifest] on the host OS for [scope] (honoring [customDir] on Linux/Windows).
	held Function of InstallResult is install(
		InstallManifest is manifest,
		InstallScope is scope,
		String is customDir,
		String is exePath,
		String is libsDir,
		String is bundleBlob,
		String is iconPath,
		Function is onStep: local Function(InstallStep is _s){}
	){
		if { Process:isMacOs } then {
			return MacOsInstaller:install(
				manifest: manifest, scope: scope, exePath: exePath, libsDir: libsDir,
				bundleBlob: bundleBlob, iconPath: iconPath, onStep: onStep
			);
		}
		if { Process:isWindows } then {
			return WindowsInstaller:install(
				manifest: manifest, scope: scope, customDir: customDir,
				exePath: exePath, libsDir: libsDir, onStep: onStep
			);
		}
		return LinuxInstaller:install(
			manifest: manifest, scope: scope, customDir: customDir,
			exePath: exePath, libsDir: libsDir, iconPath: iconPath, onStep: onStep
		);
	}

	## Extracts a standalone copy of [manifest] into [destDir] with no system integration.
	held Function of InstallResult is extractStandalone(
		InstallManifest is manifest,
		String is destDir,
		String is exePath,
		String is libsDir,
		String is bundleBlob,
		String is iconPath,
		Function is onStep: local Function(InstallStep is _s){}
	){
		if { Process:isMacOs } then {
			return MacOsInstaller:extractStandalone(
				manifest: manifest, destDir: destDir, exePath: exePath, libsDir: libsDir,
				bundleBlob: bundleBlob, iconPath: iconPath, onStep: onStep
			);
		}
		if { Process:isWindows } then {
			return WindowsInstaller:extractStandalone(
				manifest: manifest, destDir: destDir, exePath: exePath, libsDir: libsDir, onStep: onStep
			);
		}
		return LinuxInstaller:extractStandalone(
			manifest: manifest, destDir: destDir, exePath: exePath, libsDir: libsDir, onStep: onStep
		);
	}

	## Uninstalls [manifest] for [scope] (honoring [customDir] on Linux/Windows).
	held Function of InstallResult is uninstall(
		InstallManifest is manifest,
		InstallScope is scope,
		String is customDir: '',
		Function is onStep: local Function(InstallStep is _s){}
	){
		if { Process:isMacOs } then {
			return MacOsInstaller:uninstall(manifest: manifest, scope: scope, onStep: onStep);
		}
		if { Process:isWindows } then {
			return WindowsInstaller:uninstall(manifest: manifest, scope: scope, customDir: customDir, onStep: onStep);
		}
		return LinuxInstaller:uninstall(manifest: manifest, scope: scope, customDir: customDir, onStep: onStep);
	}

	## Launches an installed or extracted executable / macOS `.app` bundle detached.
	held Function of Boolean is launchPath(String is targetPath){
		if { targetPath == '' } then { return false; }
		local Process is proc: ();
		if { Process:isMacOs && targetPath:endsWith(suffix: '.app') } then {
			return proc:execute(command: 'open', args: Array(['-a', targetPath])) == 0;
		}
		if { Process:isWindows } then {
			local String is bs: String:fromCodePoint(code: 92);
			local String is sq: String:fromCodePoint(code: 39);
			local String is winPath: targetPath:replaceAll(search: '/', replacement: bs):replaceAll(search: sq, replacement: "{{sq}}{{sq}}");
			local String is ps: "Start-Process -FilePath {{sq}}{{winPath}}{{sq}}";
			return proc:execute(command: 'powershell', args: Array(['-NoProfile', '-NonInteractive', '-Command', ps])) == 0;
		}
		return proc:execute(command: '/bin/sh', args: Array(['-c', '"$1" >/dev/null 2>&1 &', '_', targetPath])) == 0;
	}

	## Opens the containing folder of [targetPath] in the OS file manager.
	held Function of Boolean is revealFolder(String is targetPath){
		if { targetPath == '' } then { return false; }
		local Process is proc: ();
		if { Process:isMacOs } then {
			return proc:execute(command: 'open', args: Array(['-R', targetPath])) == 0;
		}
		if { Process:isWindows } then {
			local String is bs: String:fromCodePoint(code: 92);
			local String is winPath: targetPath:replaceAll(search: '/', replacement: bs);
			return proc:execute(command: 'explorer', args: Array(["/select,{{winPath}}"])) == 0;
		}
		local String is dir: if({ Dir:isDir(path: targetPath) }, { targetPath }, { Path:dirname(path: targetPath) });
		return proc:execute(command: 'xdg-open', args: Array([dir])) == 0;
	}

	## Creates a private (`0700` on POSIX) temporary staging directory for elevated helper payloads and sockets.
	held Function of String is createPrivateTempDir(String is prefix: 'si'){
		local Process is proc: ();
		local String is base: if({ Process:isWindows }, { Uri:systemTempDir() }, { '/tmp' });
		local String is dir: "{{base}}/{{prefix}}_{{proc:getPid()}}_{{Time:monotonicMs()}}";
		if { Process:isWindows } then {
			Dir:makeDirAll(path: dir);
			return if({ Dir:isDir(path: dir) }, { dir }, { '' });
		}
		if { proc:execute(command: '/bin/sh', args: Array(['-c', 'umask 077 && mkdir -p "$1" && chmod 700 "$1"', '_', dir])) != 0 } then {
			return '';
		}
		return dir;
	}

	## Removes a temporary staging directory cleanly on Linux, macOS, and Windows.
	held Function is removeDirRecursive(String is dir){
		if { dir == '' || !Dir:isDir(path: dir) } then { return; }
		local Process is proc: ();
		if { Process:isWindows } then {
			local String is winDir: dir:replaceAll(search: '/', replacement: String:fromCodePoint(code: 92));
			proc:execute(command: 'cmd', args: Array(['/c', 'rmdir', '/s', '/q', winDir]));
			return;
		}
		proc:execute(command: 'rm', args: Array(['-rf', dir]));
	}

	## Returns `true` when the current process already holds administrative/root privileges.
	held Function of Boolean is isElevated(){
		if { Process:isWindows } then {
			local String is out: AppInspector:captureCommand(command: 'net', args: Array(['session']));
			return out != '' && !out:toLower():contains(needle: 'denied');
		}
		local String is uid: AppInspector:captureCommand(command: 'id', args: Array(['-u'])):trim();
		return uid == '0';
	}

	local held Function of String is shellSingleQuote(String is s){
		local String is sq: String:fromCodePoint(code: 39);
		local String is bs: String:fromCodePoint(code: 92);
		local String is esc: "{{sq}}{{bs}}{{sq}}{{sq}}";
		return "{{sq}}{{s:replaceAll(search: sq, replacement: esc)}}{{sq}}";
	}

	## Executes [helperExe] with OS administrator/root elevation, passing `--ipc [ipcEndpoint]`.
	## Returns `0` on success, `126` when the user cancelled the prompt, or another non-zero exit code on failure.
	held Function of Int is runElevatedHelper(
		String is helperExe,
		InstallAction is action,
		InstallScope is scope,
		String is metaPath,
		String is appPath,
		String is libsDir,
		String is bundlePath,
		String is iconPath,
		String is customDir,
		String is ipcEndpoint
	){
		local Process is proc: ();
		local Array of String is args: Array([
			'--action', InstallMetaUtil:actionToken(action: action),
			'--scope', InstallMetaUtil:scopeToken(scope: scope),
			'--meta', metaPath,
			'--app', appPath,
			'--ipc', ipcEndpoint
		]);
		if { libsDir != '' } then { args:add(item: '--libs-dir'); args:add(item: libsDir); }
		if { bundlePath != '' } then { args:add(item: '--bundle'); args:add(item: bundlePath); }
		if { iconPath != '' } then { args:add(item: '--icon'); args:add(item: iconPath); }
		if { customDir != '' } then { args:add(item: '--install-dir'); args:add(item: customDir); }

		if { Process:isMacOs } then {
			local Array of String is quoted: Array([AppInstallService:shellSingleQuote(s: helperExe)]);
			times args:length() { (Int is i)
				quoted:add(item: AppInstallService:shellSingleQuote(s: args:get(index: i, default: '')));
			}
			local String is cmdStr: quoted:join(separator: ' ');
			local String is bs: String:fromCodePoint(code: 92);
			local String is dq: String:fromCodePoint(code: 34);
			local String is escCmd: cmdStr:replaceAll(search: bs, replacement: "{{bs}}{{bs}}"):replaceAll(search: dq, replacement: "{{bs}}{{dq}}");
			local String is osa: "do shell script {{dq}}{{escCmd}}{{dq}} with administrator privileges";
			local Int is rc: proc:execute(command: '/usr/bin/osascript', args: Array(['-e', osa]));
			if { rc != 0 } then { return 126; }
			return 0;
		}
		if { Process:isWindows } then {
			local Array of String is psArgs: Array();
			local String is bs: String:fromCodePoint(code: 92);
			local String is sq: String:fromCodePoint(code: 39);
			local String is sq2: "{{sq}}{{sq}}";
			times args:length() { (Int is i)
				local String is a: args:get(index: i, default: ''):replaceAll(search: sq, replacement: sq2);
				psArgs:add(item: "{{sq}}{{a}}{{sq}}");
			}
			local String is exeEsc: helperExe:replaceAll(search: '/', replacement: bs):replaceAll(search: sq, replacement: sq2);
			local String is argList: psArgs:join(separator: ',');
			local String is ps: "try { $p = Start-Process -FilePath {{sq}}{{exeEsc}}{{sq}} -ArgumentList @({{argList}}) -Verb RunAs -Wait -PassThru -ErrorAction Stop; exit $p.ExitCode } catch { exit 126 }";
			local Int is wRc: proc:execute(command: 'powershell', args: Array(['-NoProfile', '-NonInteractive', '-Command', ps]));
			return wRc;
		}
		local Array of String is pkArgs: Array([helperExe]);
		times args:length() { (Int is i)
			pkArgs:add(item: args:get(index: i, default: ''));
		}
		return proc:execute(command: 'pkexec', args: pkArgs);
	}
}
