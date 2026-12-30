#! Package base:tooling:analysis
#! Shared project source-directory discovery and default plugin configuration
#! for [WorkspaceIndex], `speclint`, `speclsp`, and IDE tooling.

Class is ProjectSourceResolver{
	replace [String] is namespace: ['base', 'tooling', 'analysis'];

	merge [[String]] is using: [
		['base', 'compiler', 'loader', Loader],
		['base', 'compiler', 'plugin', PluginRegistry],
		['base', 'plugin', 'specobj', SpecObjPlugin],
		['base', 'plugin', 'specstruct', SpecStructPlugin],
		['base', 'core', [Result, SpecError]],
		['base', 'data', JsonError],
		['base', 'data', as Json()],
		['base', 'struct', [Array, Map]],
		['base', 'sys', as Dir()],
		['base', 'sys', as File()],
		['base', 'sys', as Uri()]
	];

	## Returns a [PluginRegistry] pre-loaded with Spec's default `specobj` and `specstruct` plugins.
	Function of PluginRegistry is defaultPlugins(){
		local PluginRegistry is reg: ();
		reg:register(plugin: SpecObjPlugin());
		reg:register(plugin: SpecStructPlugin());
		return reg;
	}

	local Function is addDirIfExists(Loader is loader, String is dirPath){
		if { dirPath != '' && Dir:isDir(path: dirPath) } then {
			loader:addSourceDir(dir: dirPath);
		}
	}

	local Function is addStandardRootsUnder(Loader is loader, String is root){
		if { root == '' } then { return; }
		addDirIfExists(loader: loader, dirPath: "{{root}}/stdlib/src");
		addDirIfExists(loader: loader, dirPath: "{{root}}/compiler/src");
		addDirIfExists(loader: loader, dirPath: "{{root}}/plugins/specobj/src");
		addDirIfExists(loader: loader, dirPath: "{{root}}/plugins/specstruct/src");
		addDirIfExists(loader: loader, dirPath: "{{root}}/tooling/src");
		addDirIfExists(loader: loader, dirPath: "{{root}}/utilities/specunit/src");
	}

	local Function is addManifestSourceDirs(Loader is loader, String is startDir, String is workspaceRoot){
		local String is dir: startDir;
		forever {
			if { dir == '' } then { return false; }
			local Array of String is parts: dir:split(delimiter: '/');
			local String is baseName: parts:get(index: parts:length() - 1, default: '');
			local String is namedPath: "{{dir}}/{{baseName}}.json";
			local String is manifestPath: if({ baseName != '' && fileExists(path: namedPath) }, { namedPath }, { "{{dir}}/specbuild.json" });
			if { fileExists(path: manifestPath) } then {
				local String is raw: fileRead(path: manifestPath, default: '');
				if { raw != '' } then {
					match Json:parseMapResult(text: raw) when [
						Result:Ok: local Function(Map is parsed){
							local Array is srcDirs: Json:getArray(obj: parsed, key: 'sourceDirs');
							if { srcDirs:length() == 0 } then {
								srcDirs: Json:getArray(obj: parsed, key: 'source_dirs');
							}
							times srcDirs:length() { (Int is i)
								local String is sd: Json:getStringAt(arr: srcDirs, index: i, default: '');
								if { sd != '' } then { addDirIfExists(loader: loader, dirPath: "{{dir}}/{{sd}}"); }
							}
						},
						Result:Err: local Function(SpecError of JsonError is _e){}
					]
				}
				return false;
			}
			if { workspaceRoot != '' && dir == workspaceRoot } then { return false; }
			local String is up: Uri:fromFilePath(filePath: Uri:fromFilePath(filePath: dir):dirPath()):toFilePath();
			if { up == '' || up == dir } then { return false; }
			dir: up;
			return true;
		}
	}

	## Configures [loader] with project manifest source directories, standard SDK/repo
	## source roots, and default compiler plugins starting from [startPath].
	Function is configureLoader(Loader is loader, String is startPath, String is workspaceRoot: ''){
		loader:setPlugins(plugins: defaultPlugins());
		local String is baseDir: '';
		if { startPath != '' } then {
			if { Dir:isDir(path: startPath) } then {
				baseDir: startPath;
			} else {
				baseDir: Uri:fromFilePath(filePath: Uri:fromFilePath(filePath: startPath):dirPath()):toFilePath();
			}
		}
		if { baseDir != '' } then {
			loader:addSourceDir(dir: baseDir);
		}
		if { workspaceRoot != '' } then {
			loader:addSourceDir(dir: workspaceRoot);
		}
		if { baseDir != '' } then {
			addManifestSourceDirs(loader: loader, startDir: baseDir, workspaceRoot: workspaceRoot);
		}
		addStandardRootsUnder(loader: loader, root: workspaceRoot);
		addStandardRootsUnder(loader: loader, root: '.');
		local String is exeDir: Dir:exeDir();
		if { exeDir != '' } then {
			addStandardRootsUnder(loader: loader, root: "{{exeDir}}/..");
		}
	}
}
