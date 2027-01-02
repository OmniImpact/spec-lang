#! Package base:tooling:analysis
#! Shared project source-directory discovery and per-package plugin scope
#! resolution for [WorkspaceIndex], `speclint`, `speclsp`, and IDE tooling.

Class is ProjectSourceResolver{
	replace [String] is namespace: ['base', 'tooling', 'analysis'];

	merge [[String]] is using: [
		['base', 'compiler', 'loader', Loader],
		['base', 'compiler', 'plugin', [PluginRegistry, PluginScopeMap]],
		['base', 'plugin', 'specobj', SpecObjPlugin],
		['base', 'plugin', 'specstruct', SpecStructPlugin],
		['base', 'core', [Result, SpecError]],
		['base', 'data', JsonError],
		['base', 'data', as Json()],
		['base', 'struct', [Array, Map]],
		['base', 'sys', [as Dir(), as File(), as Path(), as Uri()]],
		['base', 'tooling', 'build', [ManifestPluginResolver, ResolvedManifestGraph]]
	];

	## Returns a [PluginRegistry] pre-loaded with Spec's default `specobj` and `specstruct` plugins.
	Function of PluginRegistry is defaultPlugins(){
		local PluginRegistry is reg: PluginRegistry:coreOnly();
		reg:register(plugin: SpecObjPlugin());
		reg:register(plugin: SpecStructPlugin());
		return reg;
	}

	local Function of PluginRegistry is registryForNames(Array of String is names){
		local PluginRegistry is reg: PluginRegistry:coreOnly();
		times names:length() { (Int is ni)
			local String is nm: names:get(index: ni, default: ''):trim();
			if { nm == 'specobj' } then { reg:register(plugin: SpecObjPlugin()); }
			else if { nm == 'specstruct' } then { reg:register(plugin: SpecStructPlugin()); }
		}
		return reg;
	}

	local Function of PluginRegistry is registryForCsv(String is csv){
		local Array of String is names: Array();
		if { csv:trim() != '' } then {
			csv:split(delimiter: ','):each(action: local Function(String is item){
				local String is t: item:trim();
				if { t != '' } then { names:add(item: t); }
			});
		}
		return registryForNames(names: names);
	}

	local Function is addDirIfExists(Loader is loader, String is dirPath){
		if { dirPath != '' && Dir:isDir(path: dirPath) } then {
			loader:addSourceDir(dir: dirPath);
		}
	}

	local Function is addScopedRootIfExists(Loader is loader, PluginScopeMap is scopes, String is dirPath, PluginRegistry is reg){
		if { dirPath != '' && Dir:isDir(path: dirPath) } then {
			loader:addSourceDir(dir: dirPath);
			scopes:addRoot(dir: dirPath, reg: reg);
		}
	}

	local Function is addStandardRootsUnder(Loader is loader, PluginScopeMap is scopes, String is root){
		if { root == '' } then { return; }
		local PluginRegistry is defReg: defaultPlugins();
		addScopedRootIfExists(loader: loader, scopes: scopes, dirPath: "{{root}}/stdlib/src", reg: defReg);
		addScopedRootIfExists(loader: loader, scopes: scopes, dirPath: "{{root}}/compiler/src", reg: defReg);
		addScopedRootIfExists(loader: loader, scopes: scopes, dirPath: "{{root}}/plugins/specobj/src", reg: defReg);
		addScopedRootIfExists(loader: loader, scopes: scopes, dirPath: "{{root}}/plugins/specstruct/src", reg: defReg);
		addScopedRootIfExists(loader: loader, scopes: scopes, dirPath: "{{root}}/plugins/specllvm/src", reg: defReg);
		addScopedRootIfExists(loader: loader, scopes: scopes, dirPath: "{{root}}/plugins/specnative/src", reg: defReg);
		addScopedRootIfExists(loader: loader, scopes: scopes, dirPath: "{{root}}/tooling/src", reg: defReg);
		addScopedRootIfExists(loader: loader, scopes: scopes, dirPath: "{{root}}/utilities/specunit/src", reg: defReg);
	}

	local Function of String is findNearestManifest(String is startDir, String is workspaceRoot){
		local String is dir: startDir;
		while { dir != '' } {
			local Array of String is parts: dir:split(delimiter: '/');
			local String is baseName: parts:get(index: parts:length() - 1, default: '');
			local String is namedPath: "{{dir}}/{{baseName}}.json";
			local String is manifestPath: if({ baseName != '' && fileExists(path: namedPath) }, { namedPath }, { "{{dir}}/specbuild.json" });
			if { fileExists(path: manifestPath) } then { return manifestPath; }
			if { workspaceRoot != '' && dir == workspaceRoot } then { return ''; }
			local String is up: Uri:fromFilePath(filePath: Uri:fromFilePath(filePath: dir):dirPath()):toFilePath();
			if { up == '' || up == dir } then { return ''; }
			dir: up;
		}
		return '';
	}

	local Function is applyManifest(String is manifestPath, Loader is loader, PluginScopeMap is scopes, Boolean is populateLoader){
		local String is raw: fileRead(path: manifestPath, default: '');
		if { raw == '' } then { return; }
		local String is configDir: Path:dirname(path: manifestPath);
		match Json:parseMapResult(text: raw) when [
			Result:Ok: local Function(Map is parsed){
				local Array of String is srcDirs: Array();
				local Array is rawSd: Json:getArray(obj: parsed, key: 'sourceDirs');
				if { rawSd:length() == 0 } then { rawSd: Json:getArray(obj: parsed, key: 'source_dirs'); }
				times rawSd:length() { (Int is i)
					local String is s: Json:getStringAt(arr: rawSd, index: i, default: '');
					if { s != '' } then { srcDirs:add(item: s); }
				}
				local Array of String is libDirs: Array();
				local Array is rawLibDirs: Json:getArray(obj: parsed, key: 'libDirs');
				times rawLibDirs:length() { (Int is i)
					local String is ld: Json:getStringAt(arr: rawLibDirs, index: i, default: '');
					if { ld != '' } then { libDirs:add(item: ld); }
				}
				local Array of String is libraries: Array();
				local Array is rawLibs: Json:getArray(obj: parsed, key: 'libraries');
				times rawLibs:length() { (Int is i)
					local String is l: Json:getStringAt(arr: rawLibs, index: i, default: '');
					if { l != '' } then { libraries:add(item: l); }
				}
				local Array of String is plugins: Array();
				local Array is rawPl: Json:getArray(obj: parsed, key: 'plugins');
				times rawPl:length() { (Int is i)
					local String is p: Json:getStringAt(arr: rawPl, index: i, default: '');
					if { p != '' } then { plugins:add(item: p); }
				}
				local Map of Any is srcPlugins: Json:getObject(obj: parsed, key: 'sourcePlugins');
				local Boolean is incDef: Json:getBool(obj: parsed, key: 'includeDefaultPlugins', default: false);
				local ResolvedManifestGraph is graph: ManifestPluginResolver():resolve(
					configDir: configDir, sourceDirs: srcDirs, libraries: libraries,
					plugins: plugins, sourcePlugins: srcPlugins, includeDefaultPlugins: incDef,
					libDirs: libDirs
				);
				scopes:setDefault(reg: registryForNames(names: graph:builtinPlugins));
				if { populateLoader } then {
					times graph:sourceDirs:length() { (Int is si)
						addDirIfExists(loader: loader, dirPath: graph:sourceDirs:get(index: si, default: ''));
					}
					times graph:libDirs:length() { (Int is li)
						addDirIfExists(loader: loader, dirPath: graph:libDirs:get(index: li, default: ''));
					}
				}
				times graph:dirPluginSpecs:length() { (Int is di)
					local String is spec: graph:dirPluginSpecs:get(index: di, default: '');
					local Int is eqIdx: spec:indexOf(search: '=', default: -1);
					if { eqIdx > 0 } then {
						local String is dPath: spec:substring(start: 0, end: eqIdx):trim();
						local String is csv: spec:substring(start: eqIdx + 1, end: spec:length()):trim();
						scopes:addRoot(dir: dPath, reg: registryForCsv(csv: csv));
					}
				}
			},
			Result:Err: local Function(SpecError of JsonError is _e){}
		]
	}

	local Function of String is resolveBaseDir(String is startPath){
		if { startPath == '' } then { return ''; }
		if { Dir:isDir(path: startPath) } then { return startPath; }
		return Uri:fromFilePath(filePath: Uri:fromFilePath(filePath: startPath):dirPath()):toFilePath();
	}

	## Resolves the [PluginRegistry] applicable to [filePath] from its nearest project manifest.
	Function of PluginRegistry is pluginsForFile(String is filePath, String is workspaceRoot: ''){
		local PluginScopeMap is scopes: ();
		scopes:setDefault(reg: defaultPlugins());
		local String is baseDir: resolveBaseDir(startPath: filePath);
		if { baseDir != '' } then {
			local String is manifestPath: findNearestManifest(startDir: baseDir, workspaceRoot: workspaceRoot);
			if { manifestPath != '' } then {
				local Loader is dummy: ();
				applyManifest(manifestPath: manifestPath, loader: dummy, scopes: scopes, populateLoader: false);
			}
		}
		return scopes:forFile(filePath: filePath);
	}

	## Configures [loader] with project manifest source directories, standard SDK/repo
	## source roots, and per-directory [PluginScopeMap] starting from [startPath].
	Function of PluginScopeMap is configureLoader(Loader is loader, String is startPath, String is workspaceRoot: ''){
		local PluginScopeMap is scopes: ();
		scopes:setDefault(reg: defaultPlugins());
		local String is baseDir: resolveBaseDir(startPath: startPath);
		if { baseDir != '' } then {
			loader:addSourceDir(dir: baseDir);
		}
		if { workspaceRoot != '' } then {
			loader:addSourceDir(dir: workspaceRoot);
		}
		addStandardRootsUnder(loader: loader, scopes: scopes, root: workspaceRoot);
		addStandardRootsUnder(loader: loader, scopes: scopes, root: '.');
		local String is exeDir: Dir:exeDir();
		if { exeDir != '' } then {
			addStandardRootsUnder(loader: loader, scopes: scopes, root: "{{exeDir}}/..");
		}
		if { baseDir != '' } then {
			local String is manifestPath: findNearestManifest(startDir: baseDir, workspaceRoot: workspaceRoot);
			if { manifestPath != '' } then {
				applyManifest(manifestPath: manifestPath, loader: loader, scopes: scopes, populateLoader: true);
			}
		}
		loader:setPluginScopes(scopes: scopes);
		return scopes;
	}
}
