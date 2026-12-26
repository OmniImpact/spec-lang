#! Package base:tooling:install
#! Structured result returned by every `base:tooling:install` operation (never calls `Process:exit`).

## Structured result returned by every `base:tooling:install` operation (never calls `Process:exit`).
Class is InstallResult{
	replace [String] is namespace: ['base', 'tooling', 'install'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'tooling', 'install', [InstallAction, InstallScope, InstallStep]]
	];

	Boolean is ok: false;
	InstallAction is action: InstallAction:INSTALL;
	InstallScope is scope: InstallScope:USER;
	String is installPath: '';
	Array of InstallStep is steps: Array();
	String is error: '';
}
