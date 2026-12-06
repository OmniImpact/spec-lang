#! Package base:tooling:build
#! Structured result returned by [BuildRunner].

Class is BuildResult{
	replace [String] is namespace: ['base', 'tooling', 'build'];

	merge [[String]] is using: [
		['base', 'tooling', 'build', BuildManifest]
	];

	Boolean is ok: false;
	Int is exitCode: 0;
	BuildManifest is manifest: BuildManifest();
	String is outputPath: '';
	Int is bundledCount: 0;
	String is errorMessage: '';
}
