#! Package specifide:util
#! Filesystem-backed [IProjectInspector] checking `BuildManifest` compliance and `ProjectScaffolder` conflicts.

## Classifies directories using `BuildManifest` and `ProjectScaffolder:checkTarget`.
Class of IProjectInspector is ProjectInspectorAdapter{
	replace [String] is namespace: ['specifide', 'util'];

	merge [[String]] is using: [
		['base', 'sys', as Dir()],
		['base', 'tooling', 'init', [ProjectScaffolder, ScaffoldCheck]],
		['specifide', 'model', ProjectKind],
		['specifide', 'coordinator', 'interfaces', IProjectInspector],
		['specifide', 'util', IdePaths]
	];

	replace Function of Boolean is isSpecProject(String is dirPath){
		if { dirPath:trim() == '' || !Dir:isDir(path: dirPath) } then {
			return false;
		}
		return IdePaths:findManifestPath(dirPath: dirPath) != '';
	}

	replace Function of ProjectKind is inspectDirectory(String is dirPath){
		if { dirPath:trim() == '' || !Dir:isDir(path: dirPath) } then {
			return ProjectKind:NONE;
		}
		if { IdePaths:findManifestPath(dirPath: dirPath) != '' } then {
			return ProjectKind:SPEC_PROJECT;
		}
		local ProjectScaffolder is scaffolder: ();
		local ScaffoldCheck is chk: scaffolder:checkTarget(targetPath: dirPath, isLib: false, isGui: false, force: false);
		if { !chk:ok } then {
			return ProjectKind:CONFLICTING_DIR;
		}
		return ProjectKind:INITIALIZABLE_DIR;
	}

	replace Function of String is validateDirectory(String is dirPath){
		if { dirPath:trim() == '' || !Dir:isDir(path: dirPath) } then {
			return 'Directory does not exist.';
		}
		if { IdePaths:findManifestPath(dirPath: dirPath) != '' } then {
			return '';
		}
		local ProjectScaffolder is scaffolder: ();
		local ScaffoldCheck is chk: scaffolder:checkTarget(targetPath: dirPath, isLib: false, isGui: false, force: false);
		if { !chk:ok } then {
			return chk:errorMessage;
		}
		return '';
	}
}
