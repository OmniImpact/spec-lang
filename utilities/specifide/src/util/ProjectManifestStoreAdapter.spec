#! Package specifide:util
#! Filesystem-backed [IProjectManifestStore] reading and updating `specbuild` JSON manifests.

## Reads and atomically updates the editable subset of a project's `specbuild` JSON manifest.
Class of IProjectManifestStore is ProjectManifestStoreAdapter{
	replace [String] is namespace: ['specifide', 'util'];

	merge [[String]] is using: [
		['base', 'core', Result],
		['base', 'data', [JsonBool, JsonError, as Json()]],
		['base', 'struct', Map],
		['base', 'sys', [as Dir(), as File()]],
		['specifide', 'model', ProjectProps],
		['specifide', 'coordinator', 'interfaces', IProjectManifestStore],
		['specifide', 'util', IdePaths]
	];

	replace Function of ProjectProps is loadProjectProps(String is dirPath){
		local ProjectProps is out: ();
		if { dirPath:trim() == '' || !Dir:isDir(path: dirPath) } then {
			out:errorMessage: 'Directory does not exist.';
			return out;
		}
		local String is path: IdePaths:findManifestPath(dirPath: dirPath);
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
		m['physicalPixelDimensions']: JsonBool(value: props:physicalPixelDimensions);
		local String is formatted: "{{Json:format(value: m)}}\n";
		if { !IdePaths:writeFileAtomic(path: path, content: formatted) } then {
			return 'Failed to write project manifest.';
		}
		return '';
	}
}
