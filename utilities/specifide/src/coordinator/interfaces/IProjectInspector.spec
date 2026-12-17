#! Package specifide:coordinator:interfaces
#! Outbound port for inspecting candidate project directories and checking `specinit` conflicts.

## Outbound port classifying directories as Spec projects, initializable directories, or conflicting directories.
Interface is IProjectInspector{
	replace [String] is namespace: ['specifide', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['specifide', 'model', ProjectKind]
	];

	## Returns `true` if [dirPath] contains a compliant `specbuild` manifest.
	Function of Boolean is isSpecProject(String is dirPath);

	## Classifies [dirPath] as `SPEC_PROJECT`, `INITIALIZABLE_DIR`, `CONFLICTING_DIR`, or `NONE`.
	Function of ProjectKind is inspectDirectory(String is dirPath);

	## Returns `''` if [dirPath] can be selected/opened, or a human-readable conflict message otherwise.
	Function of String is validateDirectory(String is dirPath);
}

## In-memory [IProjectInspector] implementation for headless tests.
Class of IProjectInspector is InMemoryProjectInspector{
	replace [String] is namespace: ['specifide', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'struct', Map],
		['specifide', 'coordinator', 'interfaces', IProjectInspector]
	];

	Map of ProjectKind is kinds: Map();
	Map of String is errors: Map();

	## Registers [dirPath] with [kind] and optional [errorMessage].
	Function is setEntry(String is dirPath, ProjectKind is kind, String is errorMessage: ''){
		kinds:set(key: dirPath, value: kind);
		if { errorMessage != '' } then {
			errors:set(key: dirPath, value: errorMessage);
		}
	}

	replace Function of Boolean is isSpecProject(String is dirPath){
		return inspectDirectory(dirPath: dirPath) == ProjectKind:SPEC_PROJECT;
	}

	replace Function of ProjectKind is inspectDirectory(String is dirPath){
		return kinds:get(key: dirPath, default: ProjectKind:INITIALIZABLE_DIR);
	}

	replace Function of String is validateDirectory(String is dirPath){
		local ProjectKind is k: inspectDirectory(dirPath: dirPath);
		if { k == ProjectKind:CONFLICTING_DIR } then {
			return errors:get(key: dirPath, default: 'Directory contains files that conflict with a Spec project.');
		}
		if { k == ProjectKind:NONE } then {
			return 'Directory does not exist.';
		}
		return '';
	}
}
