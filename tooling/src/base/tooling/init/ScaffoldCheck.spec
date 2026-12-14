#! Package base:tooling:init
#! Preflight inspection result for [ProjectScaffolder:checkTarget].

## Result of inspecting a target directory before scaffolding a Spec project.
Class is ScaffoldCheck{
	replace [String] is namespace: ['base', 'tooling', 'init'];

	Boolean is ok: false;
	String is errorMessage: '';
	Boolean is dirExists: false;
	Boolean is dirNotEmpty: false;
}
