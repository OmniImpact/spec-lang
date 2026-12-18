#! Package specifide:util
#! Filesystem-backed [IProjectInspector] checking `BuildManifest` compliance and `ProjectScaffolder` conflicts.

## Classifies directories using `BuildManifest` and `ProjectScaffolder:checkTarget`.
Class of IProjectInspector is ProjectInspectorAdapter{
	replace [String] is namespace: ['specifide', 'util'];

	merge [[String]] is using: [
		['base', 'core', Result],
		['base', 'data', [JsonBool, JsonError, as Json()]],
		['base', 'struct', [Array, Map]],
		['base', 'sys', [as Dir(), as File()]],
		['base', 'tooling', 'build', BuildManifest],
		['base', 'tooling', 'init', [ProjectScaffolder, ScaffoldCheck]],
		['specifide', 'model', [ProjectKind, ProjectProps]],
		['specifide', 'coordinator', 'interfaces', IProjectInspector]
	];

	local Function of String is joinPath(String is dirPath, String is entry){
		if { dirPath == '' || dirPath == '.' } then { return entry; }
		if { dirPath:endsWith(suffix: '/') || dirPath:endsWith(suffix: '\\') } then {
			return "{{dirPath}}{{entry}}";
		}
		return "{{dirPath}}/{{entry}}";
	}

	local Function of String is findManifestPath(String is dirPath){
		local Array of String is entries: Dir:dirList(path: dirPath);
		local Int is i: 0;
		while { i < entries:length() } {
			local String is name: entries:get(index: i);
			local String is low: name:toLower();
			if { low:endsWith(suffix: '.json') && low != 'cli.json' } then {
				local String is full: joinPath(dirPath: dirPath, entry: name);
				local BuildManifest is mf: BuildManifest():load(path: full);
				if { mf:ok } then { return full; }
			}
			i: i + 1;
		}
		return '';
	}

	local Function of Boolean is hasCompliantManifest(String is dirPath){
		return findManifestPath(dirPath: dirPath) != '';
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

	replace Function of ProjectProps is loadProjectProps(String is dirPath){
		local ProjectProps is out: ();
		if { dirPath:trim() == '' || !Dir:isDir(path: dirPath) } then {
			out:errorMessage: 'Directory does not exist.';
			return out;
		}
		local String is path: findManifestPath(dirPath: dirPath);
		if { path == '' } then {
			out:errorMessage: 'No compliant specbuild manifest found.';
			return out;
		}
		local String is raw: File:fileReadResult(path: path):unwrapOr(default: '');
		if { raw == '' } then {
			out:errorMessage: 'Could not read project manifest.';
			return out;
		}
		local Result[Map of Any, JsonError] is parsed: Json:parseMapResult(text: raw);
		if { !parsed:isOk() } then {
			out:errorMessage: 'Project manifest contains invalid JSON.';
			return out;
		}
		local Map of Any is m: parsed:unwrapOr(default: Map());
		out:manifestPath: path;
		out:projectName: Json:getString(obj: m, key: 'name');
		out:version: Json:getString(obj: m, key: 'version', default: '0.1.0');
		out:description: Json:getString(obj: m, key: 'description');
		out:category: Json:getString(obj: m, key: 'category');
		out:physicalPixelDimensions: Json:getBool(obj: m, key: 'physicalPixelDimensions', default: false);
		out:ok: true;
		return out;
	}

	replace Function of String is saveProjectProps(ProjectProps is props){
		if { !props:validate() } then { return props:errorMessage; }
		local String is path: props:manifestPath:trim();
		if { path == '' } then { return 'No project manifest loaded.'; }
		local String is raw: File:fileReadResult(path: path):unwrapOr(default: '');
		if { raw == '' } then { return 'Could not read project manifest.'; }
		local Result[Map of Any, JsonError] is parsed: Json:parseMapResult(text: raw);
		if { !parsed:isOk() } then { return 'Project manifest contains invalid JSON.'; }
		local Map of Any is m: parsed:unwrapOr(default: Map());
		m['name']: props:projectName:trim();
		m['version']: props:version:trim();
		m['description']: props:description:trim();
		m['category']: props:category:trim();
		if { props:physicalPixelDimensions } then {
			m['physicalPixelDimensions']: JsonBool(value: true);
		} else {
			m['physicalPixelDimensions']: JsonBool(value: false);
		}
		local String is formatted: "{{Json:format(value: m)}}\n";
		if { !File:fileWriteResult(path: path, content: formatted):isOk() } then {
			return 'Failed to write project manifest.';
		}
		return '';
	}
}
