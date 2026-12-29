#! Package base:tooling:install
#! Windows icon resource generation, install (per-user or system), Start Menu shortcut,
#! `HKCU`/`HKLM` file associations, Add/Remove Programs `Uninstall` key, extract, and uninstall.

## Windows implementation of `base:tooling:install` (never calls `Process:exit`).
Class is WindowsInstaller{
	replace [String] is namespace: ['base', 'tooling', 'install'];

	merge [[String]] is using: [
		['base', 'data', as Json()],
		['base', 'fabric', 'svg', [SvgBitmap, SvgRenderer]],
		['base', 'struct', [Array, List, Map]],
		['base', 'sys', [as Dir(), as File(), as Mem(), as Process(), as Time(), as Uri()]],
		['base', 'tooling', 'install', [AppInspector, InstallAction, InstallManifest, InstallMetaUtil, InstallResult, InstallScope, InstallStep, StepStatus]]
	];

	local held Function is pushIcoU16(List of Byte is buf, Int is val){
		buf:push(item: (val & 255) as Byte);
		buf:push(item: ((val >> 8) & 255) as Byte);
	}

	local held Function is pushIcoU32(List of Byte is buf, Int is val){
		buf:push(item: (val & 255) as Byte);
		buf:push(item: ((val >> 8) & 255) as Byte);
		buf:push(item: ((val >> 16) & 255) as Byte);
		buf:push(item: ((val >> 24) & 255) as Byte);
	}

	## Builds a COFF `.res.o` icon resource from [iconPath] (`.ico` or `.svg`) via `windres` on Windows.
	held Function of String is buildWindowsIconResource(String is iconPath){
		if { !Process:isWindows || iconPath == '' || !File:fileExists(path: iconPath) } then { return ''; }
		local String is low: iconPath:toLower();
		local String is tmpDir: Uri:systemTempDir();
		local String is pidStr: "{{Process:getPid()}}_{{Time:monotonicMs()}}";
		local String is icoPath: '';
		local Boolean is tempIco: false;

		if { low:endsWith(suffix: '.ico') } then {
			icoPath: iconPath;
		} else {
			if { !low:endsWith(suffix: '.svg') } then { return ''; }
			local String is svgText: File:fileRead(path: iconPath, default: '');
			if { svgText == '' } then { return ''; }
			local Array of Int is sizes: Array([16, 32, 48, 256]);
			local Array of String is dibBlobs: Array();
			local Array of Int is validSizes: Array();
			times sizes:length() { (Int is si)
				local Int is sz: sizes:get(index: si);
				local SvgBitmap is bmp: SvgRenderer:shared:rasterize(svgSrc: svgText, widthPx: sz, heightPx: sz);
				if { bmp:argbAddr != 0 && bmp:width == sz && bmp:height == sz } then {
					local Int is maskRow: ((sz + 31) / 32) * 4;
					local Int is imgBytes: sz * sz * 4 + maskRow * sz;
					local List of Byte is dib: List(byteMode: true);
					WindowsInstaller:pushIcoU32(buf: dib, val: 40);
					WindowsInstaller:pushIcoU32(buf: dib, val: sz);
					WindowsInstaller:pushIcoU32(buf: dib, val: sz * 2);
					WindowsInstaller:pushIcoU16(buf: dib, val: 1);
					WindowsInstaller:pushIcoU16(buf: dib, val: 32);
					WindowsInstaller:pushIcoU32(buf: dib, val: 0);
					WindowsInstaller:pushIcoU32(buf: dib, val: imgBytes);
					times 4 { (Int is _z) WindowsInstaller:pushIcoU32(buf: dib, val: 0); }
					local Int is y: sz - 1;
					while { y >= 0 } {
						local Int is rowOff: y * sz * 4;
						times sz * 4 { (Int is x)
							dib:push(item: (Mem:loadByte(ptr: bmp:argbAddr, byteOffset: rowOff + x) & 255) as Byte);
						}
						y: y - 1;
					}
					times maskRow * sz { (Int is _mi) dib:push(item: 0 as Byte); }
					dibBlobs:add(item: dib:toString());
					validSizes:add(item: sz);
				}
			}
			if { dibBlobs:length() == 0 } then { return ''; }
			local List of Byte is ico: List(byteMode: true);
			local Int is cnt: dibBlobs:length();
			WindowsInstaller:pushIcoU16(buf: ico, val: 0);
			WindowsInstaller:pushIcoU16(buf: ico, val: 1);
			WindowsInstaller:pushIcoU16(buf: ico, val: cnt);
			local Int is dataOff: 6 + cnt * 16;
			times cnt { (Int is di)
				local Int is s: validSizes:get(index: di);
				local Int is dLen: dibBlobs:get(index: di):byteLength();
				local Int is dimVal: if({ s >= 256 }, { 0 }, { s });
				ico:push(item: (dimVal & 255) as Byte);
				ico:push(item: (dimVal & 255) as Byte);
				ico:push(item: 0 as Byte);
				ico:push(item: 0 as Byte);
				WindowsInstaller:pushIcoU16(buf: ico, val: 1);
				WindowsInstaller:pushIcoU16(buf: ico, val: 32);
				WindowsInstaller:pushIcoU32(buf: ico, val: dLen);
				WindowsInstaller:pushIcoU32(buf: ico, val: dataOff);
				dataOff: dataOff + dLen;
			}
			times cnt { (Int is di)
				ico:appendString(value: dibBlobs:get(index: di));
			}
			icoPath: "{{tmpDir}}/spec_icon_{{pidStr}}.ico";
			if { !File:fileWrite(path: icoPath, content: ico:toString()) } then { return ''; }
			tempIco: true;
		}
		local String is rcPath: "{{tmpDir}}/spec_icon_{{pidStr}}.rc";
		local String is resPath: "{{tmpDir}}/spec_icon_{{pidStr}}.res.o";
		local String is icoEsc: icoPath:replaceAll(search: '\\', replacement: '/');
		if { !File:fileWrite(path: rcPath, content: "1 ICON \"{{icoEsc}}\"\n") } then {
			if { tempIco } then { File:fileRemove(path: icoPath); }
			return '';
		}
		local Int is wrCode: Process:execute(command: 'windres', args: Array(['-i', rcPath, '-O', 'coff', '-o', resPath]));
		File:fileRemove(path: rcPath);
		if { tempIco } then { File:fileRemove(path: icoPath); }
		if { wrCode != 0 } then {
			File:fileRemove(path: resPath);
			return '';
		}
		return resPath;
	}

	local held Function is emitStep(
		Array of InstallStep is steps,
		Function is onStep,
		String is id,
		String is label,
		StepStatus is status,
		String is detail: ''
	){
		local InstallStep is step: (id: id, label: label, status: status, detail: detail);
		local Int is foundIdx: -1;
		times steps:length() { (Int is i)
			if { steps:get(index: i):id == id } then { foundIdx: i; }
		}
		if { foundIdx >= 0 } then { steps:set(index: foundIdx, item: step); }
		else { steps:add(item: step); }
		onStep(step);
	}

	local held Function of String is startMenuDir(InstallScope is scope){
		if { scope == InstallScope:SYSTEM } then {
			local String is pd: Process:getEnv(key: 'ProgramData', default: '');
			if { pd == '' } then { return ''; }
			return "{{pd:replaceAll(search: '\\', replacement: '/')}}/Microsoft/Windows/Start Menu/Programs";
		}
		local String is ad: Process:getEnv(key: 'APPDATA', default: '');
		if { ad == '' } then { return ''; }
		return "{{ad:replaceAll(search: '\\', replacement: '/')}}/Microsoft/Windows/Start Menu/Programs";
	}

	local held Function of Boolean is copyDirFiles(String is srcDir, String is dstDir){
		if { !Dir:isDir(path: srcDir) } then { return false; }
		Dir:makeDirAll(path: dstDir);
		local Array of String is entries: Dir:dirList(path: srcDir);
		local Boolean is ok: true;
		times entries:length() { (Int is i)
			local String is name: entries:get(index: i, default: '');
			if { name != '' && name != '.' && name != '..' } then {
				local String is src: "{{srcDir}}/{{name}}";
				local String is dst: "{{dstDir}}/{{name}}";
				if { Dir:isDir(path: src) } then {
					if { !WindowsInstaller:copyDirFiles(srcDir: src, dstDir: dst) } then { ok: false; }
				} else {
					local String is data: File:fileReadResult(path: src):unwrapOr(default: '');
					if { !File:fileWrite(path: dst, content: data) } then { ok: false; }
				}
			}
		}
		return ok;
	}

	local held Function of Boolean is copyFilePure(String is srcPath, String is dstPath){
		if { !File:fileExists(path: srcPath) } then { return false; }
		return File:fileWrite(path: dstPath, content: File:fileReadResult(path: srcPath):unwrapOr(default: ''));
	}

	## Installs [manifest] for [scope] into [customDir] or the default Windows Programs folder,
	## registering Start Menu shortcut, file associations, and Add/Remove Programs `Uninstall` key.
	held Function of InstallResult is install(
		InstallManifest is manifest,
		InstallScope is scope,
		String is customDir,
		String is exePath,
		String is libsDir,
		Function is onStep: local Function(InstallStep is _s){}
	){
		local Array of InstallStep is steps: Array();
		local String is installDir: if({ customDir != '' }, { customDir }, { AppInspector:defaultInstallDir(name: manifest:name, scope: scope) });
		local String is normDir: installDir:replaceAll(search: '\\', replacement: '/');
		local String is exeName: if({ manifest:name:toLower():endsWith(suffix: '.exe') }, { manifest:name }, { "{{manifest:name}}.exe" });
		local String is destBin: "{{normDir}}/{{exeName}}";
		local String is destBinWin: destBin:replaceAll(search: '/', replacement: '\\');
		local String is installDirWin: normDir:replaceAll(search: '/', replacement: '\\');
		local String is descStr: if({ manifest:description != '' }, { manifest:description }, { manifest:name });
		local String is displayStr: if({ manifest:displayName != '' }, { manifest:displayName }, { manifest:name });
		local String is hive: if({ scope == InstallScope:SYSTEM }, { 'HKLM' }, { 'HKCU' });

		WindowsInstaller:emitStep(steps: steps, onStep: onStep, id: 'copy', label: 'Copy executable', status: StepStatus:RUNNING);
		Dir:makeDirAll(path: normDir);
		if { !WindowsInstaller:copyFilePure(srcPath: exePath, dstPath: destBin) } then {
			local String is err: "Failed to copy executable to {{destBinWin}}";
			WindowsInstaller:emitStep(steps: steps, onStep: onStep, id: 'copy', label: 'Copy executable', status: StepStatus:FAILED, detail: err);
			return InstallResult(ok: false, action: InstallAction:INSTALL, scope: scope, installPath: destBinWin, steps: steps, error: err);
		}
		if { libsDir != '' && Dir:isDir(path: libsDir) } then {
			WindowsInstaller:copyDirFiles(srcDir: libsDir, dstDir: "{{normDir}}/libs");
		}
		WindowsInstaller:emitStep(steps: steps, onStep: onStep, id: 'copy', label: 'Copy executable', status: StepStatus:DONE, detail: destBinWin);

		WindowsInstaller:emitStep(steps: steps, onStep: onStep, id: 'shortcut', label: 'Create Start Menu shortcut', status: StepStatus:RUNNING);
		local String is smDir: WindowsInstaller:startMenuDir(scope: scope);
		if { smDir != '' } then {
			Dir:makeDirAll(path: smDir);
			local String is lnkPath: "{{smDir}}/{{manifest:name}}.lnk":replaceAll(search: '/', replacement: '\\');
			local String is safeDesc: descStr:replaceAll(search: "'", replacement: "''");
			local String is psCmd: Array([
				'$ws = New-Object -ComObject WScript.Shell',
				"$s = $ws.CreateShortcut('{{lnkPath}}')",
				"$s.TargetPath = '{{destBinWin}}'",
				"$s.WorkingDirectory = '{{installDirWin}}'",
				"$s.Description = '{{safeDesc}}'",
				"$s.IconLocation = '{{destBinWin}},0'",
				'$s.Save()'
			]):join(separator: '; ');
			Process:execute(command: 'powershell', args: Array(['-NoProfile', '-NonInteractive', '-Command', psCmd]));
			Process:execute(command: 'ie4uinit.exe', args: Array(['-show']));
			WindowsInstaller:emitStep(steps: steps, onStep: onStep, id: 'shortcut', label: 'Create Start Menu shortcut', status: StepStatus:DONE, detail: lnkPath);
		} else {
			WindowsInstaller:emitStep(steps: steps, onStep: onStep, id: 'shortcut', label: 'Create Start Menu shortcut', status: StepStatus:SKIPPED);
		}

		WindowsInstaller:emitStep(steps: steps, onStep: onStep, id: 'reg', label: 'Register app & file associations', status: StepStatus:RUNNING);
		local String is progId: "SpecBuild.{{manifest:name}}";
		local String is openCmd: "\"{{destBinWin}}\" \"%1\"";
		local String is clsRoot: "{{hive}}\\Software\\Classes";
		Process:execute(command: 'reg', args: Array(['add', "{{clsRoot}}\\{{progId}}", '/ve', '/d', descStr, '/f']));
		Process:execute(command: 'reg', args: Array(['add', "{{clsRoot}}\\{{progId}}\\DefaultIcon", '/ve', '/d', "{{destBinWin}},0", '/f']));
		Process:execute(command: 'reg', args: Array(['add', "{{clsRoot}}\\{{progId}}\\shell\\open\\command", '/ve', '/d', openCmd, '/f']));
		Process:execute(command: 'reg', args: Array(['add', "{{clsRoot}}\\Applications\\{{exeName}}\\shell\\open\\command", '/ve', '/d', openCmd, '/f']));

		local Array of String is defaultExts: Array();
		times manifest:defaultExtensions:length() { (Int is di)
			InstallMetaUtil:appendUniqueStr(list: defaultExts, val: InstallMetaUtil:normalizeExt(ext: manifest:defaultExtensions:get(index: di, default: '')));
		}
		times manifest:fileExtensions:length() { (Int is ei)
			local String is rawExt: Json:getStringAt(arr: manifest:fileExtensions, index: ei, default: '');
			local String is ext: '';
			local Boolean is isDefault: false;
			if { rawExt != '' } then {
				ext: InstallMetaUtil:normalizeExt(ext: rawExt);
			} else {
				local Map is obj: Json:getObjectAt(arr: manifest:fileExtensions, index: ei);
				ext: InstallMetaUtil:normalizeExt(ext: Json:getString(obj: obj, key: 'ext'));
				isDefault: Json:getBool(obj: obj, key: 'default', default: false);
			}
			if { ext != '' } then {
				Process:execute(command: 'reg', args: Array(['add', "{{clsRoot}}\\{{ext}}\\OpenWithProgids", '/v', progId, '/t', 'REG_NONE', '/f']));
				if { isDefault || InstallMetaUtil:arrayContainsStr(list: defaultExts, val: ext) } then {
					Process:execute(command: 'reg', args: Array(['add', "{{clsRoot}}\\{{ext}}", '/ve', '/d', progId, '/f']));
				}
			}
		}

		local String is uninstKey: "{{hive}}\\Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\{{manifest:name}}";
		Process:execute(command: 'reg', args: Array(['add', uninstKey, '/v', 'DisplayName', '/d', displayStr, '/f']));
		Process:execute(command: 'reg', args: Array(['add', uninstKey, '/v', 'DisplayVersion', '/d', manifest:version, '/f']));
		Process:execute(command: 'reg', args: Array(['add', uninstKey, '/v', 'DisplayIcon', '/d', "{{destBinWin}},0", '/f']));
		Process:execute(command: 'reg', args: Array(['add', uninstKey, '/v', 'InstallLocation', '/d', installDirWin, '/f']));
		Process:execute(command: 'reg', args: Array(['add', uninstKey, '/v', 'NoModify', '/t', 'REG_DWORD', '/d', '1', '/f']));
		Process:execute(command: 'reg', args: Array(['add', uninstKey, '/v', 'NoRepair', '/t', 'REG_DWORD', '/d', '1', '/f']));
		WindowsInstaller:emitStep(steps: steps, onStep: onStep, id: 'reg', label: 'Register app & file associations', status: StepStatus:DONE);
		return InstallResult(ok: true, action: InstallAction:INSTALL, scope: scope, installPath: destBinWin, steps: steps);
	}

	## Extracts the standalone Windows executable (and optional sidecar [libsDir]) into [destDir].
	held Function of InstallResult is extractStandalone(
		InstallManifest is manifest,
		String is destDir,
		String is exePath,
		String is libsDir,
		Function is onStep: local Function(InstallStep is _s){}
	){
		local Array of InstallStep is steps: Array();
		local String is normDir: destDir:replaceAll(search: '\\', replacement: '/');
		local String is exeName: if({ manifest:name:toLower():endsWith(suffix: '.exe') }, { manifest:name }, { "{{manifest:name}}.exe" });
		local String is destBin: "{{normDir}}/{{exeName}}";
		local String is destBinWin: destBin:replaceAll(search: '/', replacement: '\\');
		WindowsInstaller:emitStep(steps: steps, onStep: onStep, id: 'extract', label: 'Extract executable', status: StepStatus:RUNNING);
		Dir:makeDirAll(path: normDir);
		if { !WindowsInstaller:copyFilePure(srcPath: exePath, dstPath: destBin) } then {
			local String is err: "Failed to extract executable to {{destBinWin}}";
			WindowsInstaller:emitStep(steps: steps, onStep: onStep, id: 'extract', label: 'Extract executable', status: StepStatus:FAILED, detail: err);
			return InstallResult(ok: false, action: InstallAction:EXTRACT_STANDALONE, scope: InstallScope:USER, installPath: destBinWin, steps: steps, error: err);
		}
		if { libsDir != '' && Dir:isDir(path: libsDir) } then {
			WindowsInstaller:copyDirFiles(srcDir: libsDir, dstDir: "{{normDir}}/libs");
		}
		WindowsInstaller:emitStep(steps: steps, onStep: onStep, id: 'extract', label: 'Extract executable', status: StepStatus:DONE, detail: destBinWin);
		return InstallResult(ok: true, action: InstallAction:EXTRACT_STANDALONE, scope: InstallScope:USER, installPath: destBinWin, steps: steps);
	}

	## Removes registry entries, Start Menu shortcut, and installed directory for [manifest].
	held Function of InstallResult is uninstall(
		InstallManifest is manifest,
		InstallScope is scope,
		String is customDir: '',
		Function is onStep: local Function(InstallStep is _s){}
	){
		local Array of InstallStep is steps: Array();
		local String is hive: if({ scope == InstallScope:SYSTEM }, { 'HKLM' }, { 'HKCU' });
		local String is exeName: if({ manifest:name:toLower():endsWith(suffix: '.exe') }, { manifest:name }, { "{{manifest:name}}.exe" });
		local String is installDir: customDir;
		if { installDir == '' } then { installDir: AppInspector:loadPersistedInstallDir(name: manifest:name, scope: scope); }
		if { installDir == '' } then { installDir: AppInspector:defaultInstallDir(name: manifest:name, scope: scope); }

		WindowsInstaller:emitStep(steps: steps, onStep: onStep, id: 'reg', label: 'Remove registry entries', status: StepStatus:RUNNING);
		local String is progId: "SpecBuild.{{manifest:name}}";
		local String is clsRoot: "{{hive}}\\Software\\Classes";
		Process:execute(command: 'reg', args: Array(['delete', "{{clsRoot}}\\{{progId}}", '/f']));
		Process:execute(command: 'reg', args: Array(['delete', "{{clsRoot}}\\Applications\\{{exeName}}", '/f']));
		times manifest:fileExtensions:length() { (Int is ei)
			local String is rawExt: Json:getStringAt(arr: manifest:fileExtensions, index: ei, default: '');
			local String is ext: if({ rawExt != '' }, { InstallMetaUtil:normalizeExt(ext: rawExt) }, {
				InstallMetaUtil:normalizeExt(ext: Json:getString(obj: Json:getObjectAt(arr: manifest:fileExtensions, index: ei), key: 'ext'))
			});
			if { ext != '' } then {
				Process:execute(command: 'reg', args: Array(['delete', "{{clsRoot}}\\{{ext}}\\OpenWithProgids", '/v', progId, '/f']));
			}
		}
		Process:execute(command: 'reg', args: Array(['delete', "{{hive}}\\Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\{{manifest:name}}", '/f']));
		WindowsInstaller:emitStep(steps: steps, onStep: onStep, id: 'reg', label: 'Remove registry entries', status: StepStatus:DONE);

		WindowsInstaller:emitStep(steps: steps, onStep: onStep, id: 'shortcut', label: 'Remove Start Menu shortcut', status: StepStatus:RUNNING);
		local String is smDir: WindowsInstaller:startMenuDir(scope: scope);
		if { smDir != '' } then {
			local String is lnk: "{{smDir}}/{{manifest:name}}.lnk";
			if { File:fileExists(path: lnk) } then { File:fileRemove(path: lnk); }
		}
		WindowsInstaller:emitStep(steps: steps, onStep: onStep, id: 'shortcut', label: 'Remove Start Menu shortcut', status: StepStatus:DONE);

		WindowsInstaller:emitStep(steps: steps, onStep: onStep, id: 'files', label: 'Remove application files', status: StepStatus:RUNNING);
		local String is normDir: installDir:replaceAll(search: '\\', replacement: '/');
		if { Dir:isDir(path: normDir) } then {
			WindowsInstaller:removeDirTree(dir: normDir);
		}
		WindowsInstaller:emitStep(steps: steps, onStep: onStep, id: 'files', label: 'Remove application files', status: StepStatus:DONE, detail: normDir);
		return InstallResult(ok: true, action: InstallAction:UNINSTALL, scope: scope, installPath: normDir, steps: steps);
	}

	## Recursively removes [dir] using pure-Spec `Dir`/`File` APIs without spawning `cmd.exe`.
	held Function is removeDirTree(String is dir){
		if { dir == '' || !Dir:isDir(path: dir) } then { return; }
		local Array of String is stack: Array([dir]);
		local Array of String is order: Array();
		while { stack:length() > 0 } {
			local String is cur: stack:get(index: stack:length() - 1, default: '');
			stack:removeAt(index: stack:length() - 1);
			order:add(item: cur);
			local Array of String is entries: Dir:dirList(path: cur);
			times entries:length() { (Int is i)
				local String is name: entries:get(index: i, default: '');
				if { name != '' && name != '.' && name != '..' } then {
					local String is child: "{{cur}}/{{name}}";
					if { Dir:isDir(path: child) } then {
						stack:add(item: child);
					} else {
						File:fileRemove(path: child);
					}
				}
			}
		}
		local Int is oi: order:length() - 1;
		while { oi >= 0 } {
			Dir:removeDir(path: order:get(index: oi, default: ''));
			oi: oi - 1;
		}
	}
}
