#! Package specbuild:coordinator
#! Packages self-contained distributable installers (`-installer`, `-installer.exe`, or `-installer.app` on macOS)
#! by bundling the target binary, sidecar `libs/`, `specinstall-helper`, icon, and `InstallManifest`
#! onto the prebuilt `specinstaller` binary.

## Produces a standalone GUI installer next to the built app binary.
Class is InstallerPackager{
	replace [String] is namespace: ['specbuild', 'coordinator'];

	merge [[String]] is using: [
		['base', 'compress', Gzip],
		['base', 'data', JsonMapper],
		['base', 'struct', Array],
		['base', 'sys', [Bundle, DateTime, as Dir(), as File(), as Process(), as Time(), as Uri()]],
		['base', 'tooling', 'install', [InstallManifest, MacOsInstaller]],
		['specbuild', 'model', BuildManifest],
		['specbuild', 'util', [BuildPaths, IBuildReporter]]
	];

	BuildPaths is paths: ();
	String is errorMessage: '';

	local Function of String is locateToolBinary(String is toolName){
		local String is exeName: if({ Process:isWindows }, { "{{toolName}}.exe" }, { toolName });
		local String is selfDir: Dir:exeDir();
		local Array of String is candidates: Array();
		if { selfDir != '' } then {
			candidates:add(item: "{{selfDir}}/{{exeName}}");
		}
		local String is specHome: Process:getEnv(key: 'SPEC_HOME', default: '');
		if { specHome != '' } then {
			candidates:add(item: "{{specHome}}/bin/{{exeName}}");
		}
		candidates:add(item: "bin/{{exeName}}");
		candidates:add(item: "../spec-lang/bin/{{exeName}}");
		local String is found: '';
		times candidates:length() { (Int is i)
			local String is c: candidates:get(index: i, default: '');
			if { found == '' && c != '' && File:fileExists(path: c) } then {
				found: c;
			}
		}
		return found;
	}

	local Function is addCompressedEntry(
		String is destBase,
		String is raw,
		Array of String is dests,
		Array of String is payloads,
		IBuildReporter is reporter
	){
		if { raw == '' } then { return; }
		local Int is rawLen: raw:byteLength();
		local Gzip is gz: ();
		local String is packed: gz:compressBytes(input: raw);
		local Int is gzLen: packed:byteLength();
		if { gzLen > 0 && gzLen < rawLen } then {
			dests:add(item: "{{destBase}}.gz");
			payloads:add(item: packed);
			reporter:substep(label: "Compressed {{destBase}} ({{rawLen / 1024}} KB -> {{gzLen / 1024}} KB)", detail: 'GZIP');
			return;
		}
		dests:add(item: destBase);
		payloads:add(item: raw);
	}

	local Function is collectLibs(String is libsDir, Array of String is dests, Array of String is payloads, IBuildReporter is reporter){
		if { libsDir == '' || !Dir:isDir(path: libsDir) } then { return; }
		local Array of String is entries: Dir:dirList(path: libsDir);
		times entries:length() { (Int is i)
			local String is name: entries:get(index: i, default: '');
			if { name != '' && name != '.' && name != '..' && !name:startsWith(prefix: '.') } then {
				local String is full: "{{libsDir}}/{{name}}";
				if { File:fileExists(path: full) && !Dir:isDir(path: full) } then {
					addCompressedEntry(
						destBase: "payload/libs/{{name}}",
						raw: File:fileReadResult(path: full):unwrapOr(default: ''),
						dests: dests,
						payloads: payloads,
						reporter: reporter
					);
				}
			}
		}
	}

	local Function of String is installerBoxSvg(){
		return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="64" height="64">'
			. '<rect x="6" y="10" width="52" height="46" rx="7" fill="#c29561" stroke="#6f4f2b" stroke-width="2.5"/>'
			. '<path d="M7 22h50" fill="none" stroke="#6f4f2b" stroke-width="2.2"/>'
			. '<rect x="27" y="10" width="10" height="12" fill="#e5cfa8" stroke="#6f4f2b" stroke-width="1.5"/>'
			. '</svg>';
	}

	local Function of String is writeMacosInstaller(
		String is targetOut,
		InstallManifest is meta,
		BuildManifest is manifest,
		String is installerBin,
		String is cleanInst,
		Boolean is stripped,
		String is instBlob,
		String is resolvedIcon,
		IBuildReporter is reporter
	){
		local String is appOut: "{{targetOut}}-installer.app";
		local String is instTitle: "{{meta:displayName}} Installer";
		local String is macExePath: installerBin;
		local String is tempClean: '';
		if { stripped } then {
			tempClean: "{{Uri:systemTempDir()}}/specinst_clean_{{Process:getPid()}}_{{Time:monotonicMs()}}";
			if { !File:fileWrite(path: tempClean, content: cleanInst) } then {
				errorMessage: "Failed to write cleaned specinstaller binary to {{tempClean}}";
				return '';
			}
			Process:execute(command: 'chmod', args: Array(['755', tempClean]));
			macExePath: tempClean;
		}
		local Boolean is packaged: MacOsInstaller:packageMacosAppBundle(
			bundlePath: appOut,
			name: instTitle,
			version: manifest:version,
			description: "Installer for {{meta:displayName}}",
			cleanExe: macExePath,
			bundleBlob: instBlob,
			iconPath: resolvedIcon,
			fileExtsCfg: Array(),
			baseBoxSvg: installerBoxSvg()
		);
		if { tempClean != '' } then { File:fileRemove(path: tempClean); }
		if { !packaged } then {
			errorMessage: "Failed to package macOS installer bundle at {{appOut}}";
			return '';
		}
		reporter:substep(label: "Installer -> {{appOut}}", detail: 'INSTALLER');
		return appOut;
	}

	local Function of String is writeBundledInstaller(
		String is targetOut,
		String is cleanInst,
		String is instBlob,
		IBuildReporter is reporter
	){
		local String is outPath: if({ Process:isWindows }, {
			local String is base: if({ targetOut:toLower():endsWith(suffix: '.exe') }, {
				targetOut:substring(start: 0, end: targetOut:length() - 4)
			}, { targetOut });
			"{{base}}-installer.exe"
		}, {
			"{{targetOut}}-installer"
		});
		if { !File:fileWrite(path: outPath, content: cleanInst) } then {
			errorMessage: "Failed to write specinstaller to {{outPath}}";
			return '';
		}
		if { !Process:isWindows } then { Process:execute(command: 'chmod', args: Array(['755', outPath])); }
		if { !File:fileAppendResult(path: outPath, content: instBlob):isOk() } then {
			errorMessage: "Failed to append installer payload to {{outPath}}";
			return '';
		}
		reporter:substep(label: "Installer -> {{outPath}}", detail: 'INSTALLER');
		return outPath;
	}

	## Packages a self-contained installer next to [targetOut].
	## Returns the installer output path on success, or `''` (with [errorMessage] set) on failure.
	Function of String is packageInstaller(
		BuildManifest is manifest,
		String is targetOut,
		String is cleanExe,
		String is bundleBlob,
		String is resolvedIcon,
		IBuildReporter is reporter
	){
		errorMessage: '';
		local String is installerBin: locateToolBinary(toolName: 'specinstaller');
		if { installerBin == '' } then {
			errorMessage: 'Prebuilt specinstaller binary not found next to specbuild or in SPEC_HOME/bin.';
			return '';
		}
		local String is helperBin: locateToolBinary(toolName: 'specinstall-helper');
		if { helperBin == '' } then {
			errorMessage: 'Prebuilt specinstall-helper binary not found next to specbuild or in SPEC_HOME/bin.';
			return '';
		}
		local String is libsDir: "{{paths:dirOf(path: cleanExe)}}/libs";
		local Boolean is hasLibs: Dir:isDir(path: libsDir);
		local String is iconExt: '';
		if { resolvedIcon != '' } then {
			local String is lowIcon: resolvedIcon:toLower();
			if { lowIcon:endsWith(suffix: '.svg') } then { iconExt: '.svg'; }
			else if { lowIcon:endsWith(suffix: '.png') } then { iconExt: '.png'; }
			else if { lowIcon:endsWith(suffix: '.icns') } then { iconExt: '.icns'; }
		}
		local InstallManifest is meta: (
			name: manifest:name,
			displayName: if({ manifest:displayName != '' }, { manifest:displayName }, { manifest:name }),
			version: manifest:version,
			description: manifest:description,
			category: manifest:category,
			buildTimestamp: DateTime():utcNow():getEpochSec(),
			iconRelPath: manifest:icon,
			iconExt: iconExt,
			hasLibs: hasLibs,
			fileExtensions: manifest:fileExtensions,
			defaultExtensions: manifest:defaultExtensions
		);
		local Array of String is dests: Array(['installer/meta.json']);
		local Array of String is payloads: Array([JsonMapper():serialize(source: meta)]);
		addCompressedEntry(
			destBase: 'payload/app', raw: File:fileReadResult(path: cleanExe):unwrapOr(default: ''),
			dests: dests, payloads: payloads, reporter: reporter
		);
		addCompressedEntry(
			destBase: 'payload/helper', raw: File:fileReadResult(path: helperBin):unwrapOr(default: ''),
			dests: dests, payloads: payloads, reporter: reporter
		);
		if { bundleBlob != '' } then {
			addCompressedEntry(destBase: 'payload/spec.bundle', raw: bundleBlob, dests: dests, payloads: payloads, reporter: reporter);
		}
		if { resolvedIcon != '' && File:fileExists(path: resolvedIcon) } then {
			dests:add(item: "payload/app-icon{{iconExt}}");
			payloads:add(item: File:fileReadResult(path: resolvedIcon):unwrapOr(default: ''));
		}
		collectLibs(libsDir: libsDir, dests: dests, payloads: payloads, reporter: reporter);

		local String is rawInst: File:fileReadResult(path: installerBin):unwrapOr(default: '');
		if { rawInst == '' } then {
			errorMessage: "Failed to read specinstaller binary at {{installerBin}}";
			return '';
		}
		local Bundle is origBundle: (autoLoad: false);
		if { origBundle:loadFromBytes(raw: rawInst) } then {
			origBundle:mergeMissing(dests: dests, payloads: payloads);
		}
		local String is cleanInst: origBundle:stripTrailer(raw: rawInst);
		local Boolean is stripped: cleanInst:byteLength() < rawInst:byteLength();
		local String is instBlob: Bundle(autoLoad: false):pack(destPaths: dests, payloads: payloads);

		if { Process:isMacOs } then {
			return writeMacosInstaller(
				targetOut: targetOut, meta: meta, manifest: manifest,
				installerBin: installerBin, cleanInst: cleanInst, stripped: stripped,
				instBlob: instBlob, resolvedIcon: resolvedIcon, reporter: reporter
			);
		}
		return writeBundledInstaller(
			targetOut: targetOut, cleanInst: cleanInst, instBlob: instBlob, reporter: reporter
		);
	}
}
