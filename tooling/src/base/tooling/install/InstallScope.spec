#! Package base:tooling:install
#! Target installation privilege/location scope.

## Target installation privilege/location scope.
Enum of String is InstallScope{
	replace [String] is namespace: ['base', 'tooling', 'install'];

	USER: 'user',
	SYSTEM: 'system'
}
