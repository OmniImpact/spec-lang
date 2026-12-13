#! Package base:tooling:init
#! Result returned by [ToolchainInstaller:install].

## Result returned by [ToolchainInstaller:install].
Class is InstallResult{
	replace [String] is namespace: ['base', 'tooling', 'init'];

	Boolean is ok: false;
	String is errorMessage: '';
	String is binDir: '';
	String is shareDir: '';
	String is configPath: '';
	Boolean is binInPath: false;
	Int is installedBins: 0;
}
