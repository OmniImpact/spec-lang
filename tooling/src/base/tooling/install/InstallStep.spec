#! Package base:tooling:install
#! Progress record for one discrete step in an install, extract, or uninstall operation.

## Progress record for one discrete step in an install, extract, or uninstall operation.
Class is InstallStep{
	replace [String] is namespace: ['base', 'tooling', 'install'];

	merge [[String]] is using: [
		['base', 'tooling', 'install', StepStatus]
	];

	String is id: '';
	String is label: '';
	StepStatus is status: StepStatus:PENDING;
	String is detail: '';
}
