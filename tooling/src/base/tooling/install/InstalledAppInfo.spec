#! Package base:tooling:install
#! Detected installation state for a given app and [InstallScope].

## Detected installation state for a given app and [InstallScope].
Class is InstalledAppInfo{
	replace [String] is namespace: ['base', 'tooling', 'install'];

	merge [[String]] is using: [
		['base', 'tooling', 'install', InstallScope]
	];

	Boolean is installed: false;
	InstallScope is scope: InstallScope:USER;
	String is installPath: '';
	String is installDir: '';
	String is version: '';
	Int is buildTimestamp: 0;
	Boolean is hasMetadata: false;
	Boolean is isCustomDir: false;
}
