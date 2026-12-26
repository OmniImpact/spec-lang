#! Package base:tooling:install
#! Linux XDG/system installation, sidecar `libs/` copying, custom install-dir persistence,
#! standalone extraction, and uninstall (never calls `Process:exit`).

## Linux implementation of `base:tooling:install`.
Class is LinuxInstaller{
	replace [String] is namespace: ['base', 'tooling', 'install'];

	merge [[String]] is using: [
		['base', 'data', [as Json(), JsonMapper]],
		['base', 'struct', [Array, Map]],
		['base', 'sys', [as Dir(), as File(), as Path(), as Process(), as Uri()]],
		['base', 'tooling', 'install', [AppInspector, InstallAction, InstallManifest, InstallMetaUtil, InstallResult, InstallScope, InstallStep, LinuxInstallRecord, StepStatus]]
	];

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

	local held Function of String is installLinuxIcon(String is name, String is iconPath, String is iconRootDir){
		if { iconPath == '' || !File:fileExists(path: iconPath) } then { return ''; }
		local Boolean is isSvg: iconPath:toLower():endsWith(suffix: '.svg');
		local String is subDir: if({ isSvg }, { "{{iconRootDir}}/scalable/apps" }, { "{{iconRootDir}}/256x256/apps" });
		local String is ext: if({ isSvg }, { '.svg' }, { '.png' });
		Process:execute(command: 'mkdir', args: Array(['-p', subDir]));
		local String is destIcon: "{{subDir}}/{{name}}{{ext}}";
		Process:execute(command: 'cp', args: Array(['-f', iconPath, destIcon]));
		return destIcon;
	}

	local held Function is writeCustomMimeXml(
		String is name,
		String is mimePkgDir,
		String is mimeRootDir,
		Array of String is customMimes,
		Array of String is customExts
	){
		local Array of String is xmlParts: Array([
			"<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n"
				. "<mime-info xmlns=\"http://www.freedesktop.org/standards/shared-mime-info\">\n"
		]);
		times customMimes:length() { (Int is ci)
			local String is cm: customMimes:get(index: ci, default: '');
			local String is ce: customExts:get(index: ci, default: '');
			xmlParts:add(item: "  <mime-type type=\"{{cm}}\">\n    <comment>{{name}} file ({{ce}})</comment>\n    <glob pattern=\"*{{ce}}\"/>\n  </mime-type>\n");
		}
		xmlParts:add(item: "</mime-info>\n");
		File:fileWriteResult(path: "{{mimePkgDir}}/{{name}}.xml", content: xmlParts:join(separator: '')):isOk();
		Process:execute(command: 'update-mime-database', args: Array([mimeRootDir]));
	}

	local held Function of String is writeDesktopEntry(
		String is name,
		String is description,
		String is destBin,
		String is iconEntry,
		String is category,
		String is appDir,
		String is desktopFile,
		Array of String is mimeTypes
	){
		local String is normCat: InstallMetaUtil:normalizeCategory(cat: category);
		local Array of String is mimeParts: Array();
		times mimeTypes:length() { (Int is mi)
			mimeParts:add(item: "{{mimeTypes:get(index: mi, default: '')}};");
		}
		local String is mimeLine: mimeParts:join(separator: '');
		local Array of String is parts: Array(["[Desktop Entry]\n", "Type=Application\n", "Name={{name}}\n"]);
		if { description != '' } then { parts:add(item: "Comment={{description}}\n"); }
		parts:add(item: "Exec=\"{{destBin}}\" %F\n");
		if { iconEntry != '' } then { parts:add(item: "Icon={{iconEntry}}\n"); }
		parts:add(item: "Terminal=false\nCategories={{normCat}};\n");
		if { mimeLine != '' } then { parts:add(item: "MimeType={{mimeLine}}\n"); }
		local String is desktopPath: "{{appDir}}/{{desktopFile}}";
		File:fileWriteResult(path: desktopPath, content: parts:join(separator: '')):isOk();
		return desktopPath;
	}

	local held Function is refreshCaches(
		String is home,
		String is appDir,
		String is iconRootDir,
		String is iconEntry,
		String is desktopFile,
		Array of String is defaultMimes
	){
		times defaultMimes:length() { (Int is dmi)
			Process:execute(command: 'xdg-mime', args: Array(['default', desktopFile, defaultMimes:get(index: dmi, default: '')]));
		}
		Process:execute(command: 'update-desktop-database', args: Array([appDir]));
		if { iconEntry != '' } then {
			Process:execute(command: 'gtk-update-icon-cache', args: Array(['-f', '-t', iconRootDir]));
			local String is kdeCache: "{{home}}/.cache/icon-cache.kcache";
			if { home != '' && File:fileExists(path: kdeCache) } then { File:fileRemove(path: kdeCache); }
		}
		if { File:fileExists(path: '/usr/bin/kbuildsycoca6') } then {
			Process:execute(command: 'kbuildsycoca6', args: Array(['--noincremental']));
		} else if { File:fileExists(path: '/usr/bin/kbuildsycoca5') } then {
			Process:execute(command: 'kbuildsycoca5', args: Array(['--noincremental']));
		}
	}

	local held Function is saveRecord(String is name, InstallScope is scope, String is installDir, String is exePath, Boolean is hasLibs){
		local String is recPath: AppInspector:linuxRecordPath(name: name, scope: scope);
		local String is recDir: Path:dirname(path: recPath);
		Process:execute(command: 'mkdir', args: Array(['-p', recDir]));
		local LinuxInstallRecord is rec: (installDir: installDir, exePath: exePath, hasLibs: hasLibs);
		File:fileWrite(path: recPath, content: JsonMapper():serialize(source: rec));
	}

	## Installs [manifest] for [scope] (placing the executable in [customDir] when supplied).
	held Function of InstallResult is install(
		InstallManifest is manifest,
		InstallScope is scope,
		String is customDir,
		String is exePath,
		String is libsDir,
		String is iconPath,
		Function is onStep: local Function(InstallStep is _s){}
	){
		local Array of InstallStep is steps: Array();
		local Boolean is isSys: scope == InstallScope:SYSTEM;
		local String is home: Uri:homeDir();
		if { !isSys && home == '' } then {
			return InstallResult(ok: false, action: InstallAction:INSTALL, scope: scope, steps: steps, error: 'Could not determine user home directory.');
		}
		local String is binDir: if({ customDir != '' }, { customDir }, { AppInspector:defaultInstallDir(name: manifest:name, scope: scope) });
		local String is shareRoot: if({ isSys }, { '/usr/share' }, { "{{home}}/.local/share" });
		local String is appDir: "{{shareRoot}}/applications";
		local String is mimePkgDir: "{{shareRoot}}/mime/packages";
		local String is mimeRootDir: "{{shareRoot}}/mime";
		local String is iconRootDir: "{{shareRoot}}/icons/hicolor";
		local String is destBin: "{{binDir}}/{{manifest:name}}";

		LinuxInstaller:emitStep(steps: steps, onStep: onStep, id: 'bin', label: 'Install executable', status: StepStatus:RUNNING);
		Process:execute(command: 'mkdir', args: Array(['-p', binDir, appDir, mimePkgDir]));
		local String is tmpBin: "{{destBin}}.new";
		if { Process:execute(command: 'cp', args: Array(['-f', exePath, tmpBin])) != 0 } then {
			if { File:fileExists(path: tmpBin) } then { File:fileRemove(path: tmpBin); }
			local String is err: "Failed to copy executable to {{destBin}}";
			LinuxInstaller:emitStep(steps: steps, onStep: onStep, id: 'bin', label: 'Install executable', status: StepStatus:FAILED, detail: err);
			return InstallResult(ok: false, action: InstallAction:INSTALL, scope: scope, installPath: destBin, steps: steps, error: err);
		}
		Process:execute(command: 'chmod', args: Array(['755', tmpBin]));
		if { Process:execute(command: 'mv', args: Array(['-f', tmpBin, destBin])) != 0 } then {
			if { File:fileExists(path: tmpBin) } then { File:fileRemove(path: tmpBin); }
			local String is err: "Failed to install executable at {{destBin}}";
			LinuxInstaller:emitStep(steps: steps, onStep: onStep, id: 'bin', label: 'Install executable', status: StepStatus:FAILED, detail: err);
			return InstallResult(ok: false, action: InstallAction:INSTALL, scope: scope, installPath: destBin, steps: steps, error: err);
		}
		local Boolean is copiedLibs: false;
		if { libsDir != '' && Dir:isDir(path: libsDir) } then {
			Process:execute(command: 'rm', args: Array(['-rf', "{{binDir}}/libs"]));
			if { Process:execute(command: 'cp', args: Array(['-R', libsDir, "{{binDir}}/libs"])) == 0 } then { copiedLibs: true; }
		}
		LinuxInstaller:emitStep(steps: steps, onStep: onStep, id: 'bin', label: 'Install executable', status: StepStatus:DONE, detail: destBin);

		LinuxInstaller:emitStep(steps: steps, onStep: onStep, id: 'icon', label: 'Install icon', status: StepStatus:RUNNING);
		local String is iconEntry: LinuxInstaller:installLinuxIcon(name: manifest:name, iconPath: iconPath, iconRootDir: iconRootDir);
		LinuxInstaller:emitStep(steps: steps, onStep: onStep, id: 'icon', label: 'Install icon',
			status: if({ iconEntry != '' }, { StepStatus:DONE }, { StepStatus:SKIPPED }), detail: iconEntry);

		local Array of String is defaultExts: Array();
		times manifest:defaultExtensions:length() { (Int is di)
			InstallMetaUtil:appendUniqueStr(list: defaultExts, val: InstallMetaUtil:normalizeExt(ext: manifest:defaultExtensions:get(index: di, default: '')));
		}
		local Array of String is mimeTypes: Array();
		local Array of String is defaultMimes: Array();
		local Array of String is customMimes: Array();
		local Array of String is customExts: Array();
		times manifest:fileExtensions:length() { (Int is ei)
			local String is rawExt: Json:getStringAt(arr: manifest:fileExtensions, index: ei, default: '');
			local String is ext: '';
			local String is explicitMime: '';
			local Boolean is isDefault: false;
			if { rawExt != '' } then {
				ext: InstallMetaUtil:normalizeExt(ext: rawExt);
			} else {
				local Map is obj: Json:getObjectAt(arr: manifest:fileExtensions, index: ei);
				ext: InstallMetaUtil:normalizeExt(ext: Json:getString(obj: obj, key: 'ext'));
				explicitMime: Json:getString(obj: obj, key: 'mime');
				isDefault: Json:getBool(obj: obj, key: 'default', default: false);
			}
			if { ext != '' } then {
				local String is mime: if({ explicitMime != '' }, { explicitMime }, { InstallMetaUtil:mimeTypeForExt(ext: ext) });
				InstallMetaUtil:appendUniqueStr(list: mimeTypes, val: mime);
				if { isDefault || InstallMetaUtil:arrayContainsStr(list: defaultExts, val: ext) } then {
					InstallMetaUtil:appendUniqueStr(list: defaultMimes, val: mime);
				}
				if { explicitMime != '' || InstallMetaUtil:needsCustomMimeDef(ext: ext) } then {
					customMimes:add(item: mime);
					customExts:add(item: ext);
				}
			}
		}
		if { customMimes:length() > 0 } then {
			LinuxInstaller:emitStep(steps: steps, onStep: onStep, id: 'mime', label: 'Write MIME definitions', status: StepStatus:RUNNING);
			LinuxInstaller:writeCustomMimeXml(name: manifest:name, mimePkgDir: mimePkgDir, mimeRootDir: mimeRootDir,
				customMimes: customMimes, customExts: customExts);
			LinuxInstaller:emitStep(steps: steps, onStep: onStep, id: 'mime', label: 'Write MIME definitions', status: StepStatus:DONE);
		}

		LinuxInstaller:emitStep(steps: steps, onStep: onStep, id: 'desktop', label: 'Write desktop entry', status: StepStatus:RUNNING);
		local String is desktopFile: "{{manifest:name}}.desktop";
		local String is desktopPath: LinuxInstaller:writeDesktopEntry(
			name: manifest:name, description: manifest:description, destBin: destBin, iconEntry: iconEntry,
			category: manifest:category, appDir: appDir, desktopFile: desktopFile, mimeTypes: mimeTypes
		);
		LinuxInstaller:saveRecord(name: manifest:name, scope: scope, installDir: binDir, exePath: destBin, hasLibs: copiedLibs);
		LinuxInstaller:emitStep(steps: steps, onStep: onStep, id: 'desktop', label: 'Write desktop entry', status: StepStatus:DONE, detail: desktopPath);

		LinuxInstaller:emitStep(steps: steps, onStep: onStep, id: 'cache', label: 'Refresh desktop caches', status: StepStatus:RUNNING);
		LinuxInstaller:refreshCaches(home: if({ isSys }, { '' }, { home }), appDir: appDir, iconRootDir: iconRootDir,
			iconEntry: iconEntry, desktopFile: desktopFile, defaultMimes: defaultMimes);
		LinuxInstaller:emitStep(steps: steps, onStep: onStep, id: 'cache', label: 'Refresh desktop caches', status: StepStatus:DONE);
		return InstallResult(ok: true, action: InstallAction:INSTALL, scope: scope, installPath: destBin, steps: steps);
	}

	## Extracts the standalone executable (and optional sidecar [libsDir]) into [destDir] without system entries.
	held Function of InstallResult is extractStandalone(
		InstallManifest is manifest,
		String is destDir,
		String is exePath,
		String is libsDir,
		Function is onStep: local Function(InstallStep is _s){}
	){
		local Array of InstallStep is steps: Array();
		local String is destBin: "{{destDir}}/{{manifest:name}}";
		LinuxInstaller:emitStep(steps: steps, onStep: onStep, id: 'extract', label: 'Extract executable', status: StepStatus:RUNNING);
		Process:execute(command: 'mkdir', args: Array(['-p', destDir]));
		if { Process:execute(command: 'cp', args: Array(['-f', exePath, destBin])) != 0 } then {
			local String is err: "Failed to extract executable to {{destBin}}";
			LinuxInstaller:emitStep(steps: steps, onStep: onStep, id: 'extract', label: 'Extract executable', status: StepStatus:FAILED, detail: err);
			return InstallResult(ok: false, action: InstallAction:EXTRACT_STANDALONE, scope: InstallScope:USER, installPath: destBin, steps: steps, error: err);
		}
		Process:execute(command: 'chmod', args: Array(['755', destBin]));
		if { libsDir != '' && Dir:isDir(path: libsDir) } then {
			Process:execute(command: 'rm', args: Array(['-rf', "{{destDir}}/libs"]));
			Process:execute(command: 'cp', args: Array(['-R', libsDir, "{{destDir}}/libs"]));
		}
		LinuxInstaller:emitStep(steps: steps, onStep: onStep, id: 'extract', label: 'Extract executable', status: StepStatus:DONE, detail: destBin);
		return InstallResult(ok: true, action: InstallAction:EXTRACT_STANDALONE, scope: InstallScope:USER, installPath: destBin, steps: steps);
	}

	## Removes the installed binary, desktop entry, icon, MIME XML, and persisted install record for [manifest].
	held Function of InstallResult is uninstall(
		InstallManifest is manifest,
		InstallScope is scope,
		String is customDir: '',
		Function is onStep: local Function(InstallStep is _s){}
	){
		local Array of InstallStep is steps: Array();
		local Boolean is isSys: scope == InstallScope:SYSTEM;
		local String is home: Uri:homeDir();
		local String is shareRoot: if({ isSys }, { '/usr/share' }, { "{{home}}/.local/share" });
		local String is appDir: "{{shareRoot}}/applications";
		local String is mimePkgDir: "{{shareRoot}}/mime/packages";
		local String is mimeRootDir: "{{shareRoot}}/mime";
		local String is iconRootDir: "{{shareRoot}}/icons/hicolor";
		local String is recPath: AppInspector:linuxRecordPath(name: manifest:name, scope: scope);
		local String is binDir: customDir;
		if { binDir == '' } then {
			local String is rawRec: File:fileRead(path: recPath, default: '');
			if { rawRec != '' } then {
				local LinuxInstallRecord is rec: ();
				if { InstallMetaUtil:deserializeSkippingNulls(rawJson: rawRec, target: rec):isOk() } then {
					binDir: rec:installDir;
				}
			}
		}
		if { binDir == '' } then { binDir: AppInspector:defaultInstallDir(name: manifest:name, scope: scope); }
		local String is destBin: "{{binDir}}/{{manifest:name}}";

		LinuxInstaller:emitStep(steps: steps, onStep: onStep, id: 'bin', label: 'Remove executable', status: StepStatus:RUNNING);
		if { File:fileExists(path: destBin) } then { File:fileRemove(path: destBin); }
		LinuxInstaller:emitStep(steps: steps, onStep: onStep, id: 'bin', label: 'Remove executable', status: StepStatus:DONE, detail: destBin);

		LinuxInstaller:emitStep(steps: steps, onStep: onStep, id: 'meta', label: 'Remove desktop entries & icons', status: StepStatus:RUNNING);
		local String is desktopPath: "{{appDir}}/{{manifest:name}}.desktop";
		if { File:fileExists(path: desktopPath) } then { File:fileRemove(path: desktopPath); }
		local String is svgIcon: "{{iconRootDir}}/scalable/apps/{{manifest:name}}.svg";
		local String is pngIcon: "{{iconRootDir}}/256x256/apps/{{manifest:name}}.png";
		if { File:fileExists(path: svgIcon) } then { File:fileRemove(path: svgIcon); }
		if { File:fileExists(path: pngIcon) } then { File:fileRemove(path: pngIcon); }
		local String is mimeXml: "{{mimePkgDir}}/{{manifest:name}}.xml";
		if { File:fileExists(path: mimeXml) } then {
			File:fileRemove(path: mimeXml);
			Process:execute(command: 'update-mime-database', args: Array([mimeRootDir]));
		}
		if { File:fileExists(path: recPath) } then { File:fileRemove(path: recPath); }
		LinuxInstaller:emitStep(steps: steps, onStep: onStep, id: 'meta', label: 'Remove desktop entries & icons', status: StepStatus:DONE);

		LinuxInstaller:emitStep(steps: steps, onStep: onStep, id: 'cache', label: 'Refresh desktop caches', status: StepStatus:RUNNING);
		LinuxInstaller:refreshCaches(home: if({ isSys }, { '' }, { home }), appDir: appDir, iconRootDir: iconRootDir,
			iconEntry: svgIcon, desktopFile: "{{manifest:name}}.desktop", defaultMimes: Array());
		LinuxInstaller:emitStep(steps: steps, onStep: onStep, id: 'cache', label: 'Refresh desktop caches', status: StepStatus:DONE);
		return InstallResult(ok: true, action: InstallAction:UNINSTALL, scope: scope, installPath: destBin, steps: steps);
	}
}
