#! Package specifide:util
#! Filesystem-backed [IProjectInspector] checking `BuildManifest` compliance and `ProjectScaffolder` conflicts.

## Classifies directories using `BuildManifest` and `ProjectScaffolder:checkTarget`.
Class of IProjectInspector is ProjectInspectorAdapter{
	replace [String] is namespace: ['specifide', 'util'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'sys', as Dir()],
		['base', 'tooling', 'build', BuildManifest],
		['base', 'tooling', 'init', [ProjectScaffolder, ScaffoldCheck]],
		['specifide', 'model', ProjectKind],
		['specifide', 'coordinator', 'interfaces', IProjectInspector]
	];

	local Function of String is joinPath(String is dirPath, String is entry){
		if { dirPath == '' || dirPath == '.' } then { return entry; }
		if { dirPath:endsWith(suffix: '/') || dirPath:endsWith(suffix: '\\') } then {
			return "{{dirPath}}{{entry}}";
		}
		return "{{dirPath}}/{{entry}}";
	}

	local Function of Boolean is hasCompliantManifest(String is dirPath){
		local Array of String is entries: Dir:dirList(path: dirPath);
		local Int is i: 0;
		while { i < entries:length() } {
			local String is name: entries:get(index: i);
			local String is low: name:toLower();
			if { low:endsWith(suffix: '.json') && low != 'cli.json' } then {
				local String is full: joinPath(dirPath: dirPath, entry: name);
				local BuildManifest is mf: BuildManifest():load(path: full);
				if { mf:ok } then { return true; }
			}
			i: i + 1;
		}
		return false;
	}

	replace Function of Boolean is isSpecProject(String is dirPath){
		if { dirPath:trim() == '' || !Dir:isDir(path: dirPath) } then {
			return false;
		}
		return hasCompliantManifest(dirPath: dirPath);
	}

	replace Function of ProjectKind is inspectDirectory(String is dirPath){
		if { dirPath:trim() == '' || !Dir:isDir(path: dirPath) } then {
			return ProjectKind:NONE;
		}
		if { hasCompliantManifest(dirPath: dirPath) } then {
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
		if { hasCompliantManifest(dirPath: dirPath) } then {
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
