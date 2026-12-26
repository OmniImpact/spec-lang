#! Package specbuild:coordinator
#! Thin CLI adapter delegating packaging and installation to `base:tooling:install`
#! while preserving `specbuild`'s Cleo progress output.

Class is AppInstaller{
	replace [String] is namespace: ['specbuild', 'coordinator'];

	merge [[String]] is using: [
		['base', 'cli', 'cleo', [Cleo, CleoColor, CleoSection]],
		['base', 'cli', 'cleo', as CleoColor()],
		['base', 'struct', Array],
		['base', 'sys', [as Output(), as Process(), as Stderr()]],
		['base', 'tooling', 'install', [
			AppInstallService, InstallManifest, InstallResult, InstallScope, InstallStep,
			MacOsInstaller, StepStatus, WindowsInstaller
		]],
		['specbuild', 'util', [BuildPaths, IBuildReporter]]
	];

	BuildPaths is paths: ();
	String is errorMessage: '';

	## Generates a Windows `.res.o` icon resource via `base:tooling:install:WindowsInstaller`.
	Function of String is buildWindowsIconResource(String is iconPath){
		return WindowsInstaller:buildWindowsIconResource(iconPath: iconPath);
	}

	## Packages a macOS `.app` bundle via `base:tooling:install:MacOsInstaller`.
	Function of Boolean is packageMacosAppBundle(
		String is bundlePath,
		String is name,
		String is version,
		String is description,
		String is cleanExe,
		String is bundleBlob,
		String is iconPath,
		Array is fileExtsCfg
	){
		return MacOsInstaller:packageMacosAppBundle(
			bundlePath: bundlePath, name: name, version: version, description: description,
			cleanExe: cleanExe, bundleBlob: bundleBlob, iconPath: iconPath, fileExtsCfg: fileExtsCfg
		);
	}

	## Packages a macOS `.dmg` or `.zip` archive via `base:tooling:install:MacOsInstaller`.
	Function of Boolean is packageMacosArchive(
		String is bundleFmt,
		String is builtAppBundle,
		String is output,
		String is name,
		IBuildReporter is reporter
	){
		errorMessage: MacOsInstaller:packageMacosArchive(
			bundleFmt: bundleFmt, builtAppBundle: builtAppBundle, output: output, name: name
		);
		if { errorMessage != '' } then { return false; }
		local String is label: if({ bundleFmt == 'zip' }, { "ZIP bundle -> {{output}}.zip" }, { "DMG bundle -> {{output}}.dmg" });
		local String is detail: if({ bundleFmt == 'zip' }, { 'ZIP' }, { 'DMG' });
		reporter:substep(label: label, detail: detail);
		return true;
	}

	## Performs a user-scope install using `base:tooling:install:AppInstallService` and prints Cleo summary output.
	Function is installApp(
		String is name,
		String is version,
		String is description,
		String is output,
		String is cleanMacExe,
		String is bundleBlob,
		String is iconPath,
		String is category,
		Array is fileExtsCfg,
		Array is defaultExtsCfg
	){
		local InstallManifest is manifest: (
			name: name,
			version: version,
			description: description,
			category: category,
			fileExtensions: fileExtsCfg,
			defaultExtensions: defaultExtsCfg
		);
		local String is exePath: if({ Process:isMacOs }, { cleanMacExe }, { output });
		local String is libsDir: "{{paths:dirOf(path: exePath)}}/libs";
		local InstallResult is res: AppInstallService:install(
			manifest: manifest,
			scope: InstallScope:USER,
			customDir: '',
			exePath: exePath,
			libsDir: libsDir,
			bundleBlob: bundleBlob,
			iconPath: iconPath
		);
		if { !res:ok } then {
			Stderr:line("[specbuild] Error: {{res:error}}");
			Process:exit(status: 1);
		}
		if { Process:isWindows } then {
			Output:line("[specbuild] Installed binary:  {{res:installPath}}");
			return;
		}
		local String is osLabel: if({ Process:isMacOs }, { 'macOS' }, { 'Linux' });
		local Cleo is instUi: Cleo:toolUi(title: ' specbuild ');
		local CleoSection is iSec: instUi:addToolSection(title: " Install · {{name}} ({{osLabel}}) ");
		times res:steps:length() { (Int is i)
			local InstallStep is s: res:steps:get(index: i);
			if { s:status == StepStatus:DONE } then {
				local String is text: if({ s:detail != '' }, { "{{s:label}} -> {{s:detail}}" }, { s:label });
				iSec:addLine(text: text, color: CleoColor:ansi(code: 250), rightText: '✔');
			}
		}
		instUi:render();
	}
}
