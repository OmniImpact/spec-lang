#! Package base:tooling:install
#! Persisted JSON record tracking a custom install directory on Linux.

## Persisted JSON record tracking a custom install directory on Linux.
Class of JsonModel is LinuxInstallRecord{
	replace [String] is namespace: ['base', 'tooling', 'install'];

	merge [[String]] is using: [
		['base', 'data', JsonModel]
	];

	String is installDir: '';
	String is exePath: '';
	Boolean is hasLibs: false;
}
