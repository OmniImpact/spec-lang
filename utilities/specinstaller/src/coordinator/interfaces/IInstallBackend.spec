#! Package specinstaller:coordinator:interfaces
#! Outbound port isolating [InstallerCoordinator] from OS filesystem, process, and elevation calls.

## Port implemented by [OsInstallBackend] in production and by fakes in headless tests.
Interface is IInstallBackend{
	replace [String] is namespace: ['specinstaller', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'tooling', 'install', [InstallAction, InstalledAppInfo, InstallManifest, InstallResult, InstallScope]]
	];

	## Returns `true` when custom installation directories are supported on the host OS.
	Function of Boolean is supportsCustomInstallDir();

	## Returns the default install directory for [name] and [scope].
	Function of String is defaultInstallDir(String is name, InstallScope is scope);

	## Inspects current installation state for [name], [scope], and optional [customDir].
	Function of InstalledAppInfo is inspect(String is name, InstallScope is scope, String is customDir);

	## Returns running PIDs matching [name] or [installPath].
	Function of Array of Int is findRunningPids(String is name, String is installPath);

	## Requests termination of [pids], returning `true` when all exit.
	Function of Boolean is closeRunningPids(Array of Int is pids, Boolean is force);

	## Performs a local (non-elevated) install.
	Function of InstallResult is installLocal(
		InstallManifest is manifest, InstallScope is scope, String is customDir,
		String is exePath, String is libsDir, String is bundleBlob, String is iconPath, Function is onStep
	);

	## Performs standalone extraction into [destDir].
	Function of InstallResult is extractStandalone(
		InstallManifest is manifest, String is destDir,
		String is exePath, String is libsDir, String is bundleBlob, String is iconPath, Function is onStep
	);

	## Performs a local (non-elevated) uninstall.
	Function of InstallResult is uninstallLocal(
		InstallManifest is manifest, InstallScope is scope, String is customDir, Function is onStep
	);

	## Launches an installed or extracted binary / `.app` bundle.
	Function of Boolean is launchPath(String is targetPath);

	## Opens the containing folder in the OS file manager.
	Function of Boolean is revealFolder(String is targetPath);

	## Returns `true` when the current process already holds admin/root privileges.
	Function of Boolean is isElevated();

	## Creates a private (`0700` on POSIX) staging directory.
	Function of String is createPrivateTempDir();

	## Runs the extracted helper binary elevated with live JSONL reporting over [ipcEndpoint].
	Function of Int is runElevatedHelper(
		String is helperExe, InstallAction is action, InstallScope is scope,
		String is metaPath, String is appPath, String is libsDir, String is bundlePath,
		String is iconPath, String is customDir, String is ipcEndpoint
	);
}
