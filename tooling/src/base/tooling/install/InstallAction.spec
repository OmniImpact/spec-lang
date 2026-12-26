#! Package base:tooling:install
#! Operation performed by the installer or helper worker.

## Operation performed by the installer or helper worker.
Enum of String is InstallAction{
	replace [String] is namespace: ['base', 'tooling', 'install'];

	INSTALL: 'install',
	UPGRADE: 'upgrade',
	DOWNGRADE: 'downgrade',
	REINSTALL: 'reinstall',
	UNINSTALL: 'uninstall',
	EXTRACT_STANDALONE: 'extract'
}
