#! Package specinstaller:coordinator
#! Production [IInstallBackend] adapter delegating directly to `base:tooling:install:AppInstallService`.

## OS-backed implementation of [IInstallBackend].
Class of IInstallBackend is OsInstallBackend{
	replace [String] is namespace: ['specinstaller', 'coordinator'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'tooling', 'install', [AppInstallService, InstallAction, InstalledAppInfo, InstallManifest, InstallMetaUtil, InstallResult, InstallScope]],
		['specinstaller', 'coordinator', 'interfaces', IInstallBackend]
	];

	replace Function of Boolean is supportsCustomInstallDir(){
		return InstallMetaUtil:supportsCustomInstallDir();
	}

	replace Function of String is defaultInstallDir(String is name, InstallScope is scope){
		return AppInstallService:defaultInstallDir(name: name, scope: scope);
	}

	replace Function of InstalledAppInfo is inspect(String is name, InstallScope is scope, String is customDir){
		return AppInstallService:inspect(name: name, scope: scope, customDir: customDir);
	}

	replace Function of Array of Int is findRunningPids(String is name, String is installPath){
		return AppInstallService:findRunningPids(name: name, installPath: installPath);
	}

	replace Function of Boolean is closeRunningPids(Array of Int is pids, Boolean is force){
		return AppInstallService:closeRunningPids(pids: pids, force: force, waitMs: 3000);
	}

	replace Function of InstallResult is installLocal(
		InstallManifest is manifest, InstallScope is scope, String is customDir,
		String is exePath, String is libsDir, String is bundleBlob, String is iconPath, Function is onStep
	){
		return AppInstallService:install(
			manifest: manifest, scope: scope, customDir: customDir,
			exePath: exePath, libsDir: libsDir, bundleBlob: bundleBlob, iconPath: iconPath, onStep: onStep
		);
	}

	replace Function of InstallResult is extractStandalone(
		InstallManifest is manifest, String is destDir,
		String is exePath, String is libsDir, String is bundleBlob, String is iconPath, Function is onStep
	){
		return AppInstallService:extractStandalone(
			manifest: manifest, destDir: destDir,
			exePath: exePath, libsDir: libsDir, bundleBlob: bundleBlob, iconPath: iconPath, onStep: onStep
		);
	}

	replace Function of InstallResult is uninstallLocal(
		InstallManifest is manifest, InstallScope is scope, String is customDir, Function is onStep
	){
		return AppInstallService:uninstall(
			manifest: manifest, scope: scope, customDir: customDir, onStep: onStep
		);
	}

	replace Function of Boolean is launchPath(String is targetPath){
		return AppInstallService:launchPath(targetPath: targetPath);
	}

	replace Function of Boolean is revealFolder(String is targetPath){
		return AppInstallService:revealFolder(targetPath: targetPath);
	}

	replace Function of Boolean is isElevated(){
		return AppInstallService:isElevated();
	}

	replace Function of String is createPrivateTempDir(){
		return AppInstallService:createPrivateTempDir(prefix: 'specinstall');
	}

	replace Function of Int is runElevatedHelper(
		String is helperExe, InstallAction is action, InstallScope is scope,
		String is metaPath, String is appPath, String is libsDir, String is bundlePath,
		String is iconPath, String is customDir, String is ipcEndpoint
	){
		return AppInstallService:runElevatedHelper(
			helperExe: helperExe, action: action, scope: scope, metaPath: metaPath,
			appPath: appPath, libsDir: libsDir, bundlePath: bundlePath, iconPath: iconPath,
			customDir: customDir, ipcEndpoint: ipcEndpoint
		);
	}
}
