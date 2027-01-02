#! Package base:tooling:build
#! Resolves library manifest dependencies, source directories, and per-directory
#! plugin scopes shared by [BuildRunner], `specbuild`, and analysis tooling.

Class is ResolvedManifestGraph{
	replace [String] is namespace: ['base', 'tooling', 'build'];

	merge [[String]] is using: [
		['base', 'struct', Array]
	];

	Array of String is sourceDirs: Array();
	Array of String is libDirs: Array();
	Array of String is builtinPlugins: Array();
	Array of String is externalPlugins: Array();
	Array of String is dirPluginSpecs: Array();
}

Class is ManifestPluginResolver{
	replace [String] is namespace: ['base', 'tooling', 'build'];

	merge [[String]] is using: [
		['base', 'core', Result],
		['base', 'data', as Json()],
		['base', 'struct', [Array, Map]],
		['base', 'sys', [as Dir(), as File(), as Path(), as Uri()]],
		['base', 'tooling', 'build', ResolvedManifestGraph]
	];

	## True when [name] is a compiler built-in plugin handled directly by `bin/spec`.
	held Function of Boolean is isBuiltinPlugin(String is name){
		return name == 'specobj' || name == 'specstruct';
	}

	local Function of String is resolveRel(String is baseDir, String is relPath){
		if { relPath == '' } then { return ''; }
		if { relPath:startsWith(prefix: '/') || (relPath:length() >= 2 && relPath:substring(start: 1, end: 2) == ':') } then {
			return Path:normalize(path: relPath);
		}
		if { baseDir == '' || baseDir == '.' } then {
			return Path:normalize(path: relPath);
		}
		return Path:normalize(path: "{{baseDir}}/{{relPath}}");
	}

	local Function of String is resolveLibraryManifest(String is baseDir, String is entry){
		local String is full: resolveRel(baseDir: baseDir, relPath: entry);
		if { full == '' } then { return ''; }
		if { full:endsWith(suffix: '.json') && File:fileExists(path: full) && !Dir:isDir(path: full) } then {
			return full;
		}
		if { Dir:isDir(path: full) } then {
			local String is bn: Path:basename(path: full);
			local String is named: "{{full}}/{{bn}}.json";
			if { File:fileExists(path: named) } then { return named; }
			local String is defJson: "{{full}}/specbuild.json";
			if { File:fileExists(path: defJson) } then { return defJson; }
		}
		return '';
	}

	local Function is appendUnique(Array of String is dst, Map of Boolean is seen, String is val){
		if { val == '' || seen:has(key: val) } then { return; }
		seen:set(key: val, value: true);
		dst:add(item: val);
	}

	local Function is visitLibraryManifest(
		String is manifestPath,
		ResolvedManifestGraph is out,
		Map of Boolean is visitedManifests,
		Map of Boolean is seenDirs,
		Map of Boolean is seenExt
	){
		local String is normPath: Path:normalize(path: manifestPath);
		if { normPath == '' || visitedManifests:has(key: normPath) || !File:fileExists(path: normPath) } then {
			return;
		}
		visitedManifests:set(key: normPath, value: true);
		local String is libDir: Path:dirname(path: normPath);
		local String is raw: File:fileReadResult(path: normPath):unwrapOr(default: '');
		if { raw == '' } then { return; }
		match Json:parseMapResult(text: raw) when [
			Result:Ok: local Function(Map is parsed){
				local Array of String is libBuiltins: Array();
				local Array is pArr: Json:getArray(obj: parsed, key: 'plugins');
				times pArr:length() { (Int is pi)
					local String is pn: Json:getStringAt(arr: pArr, index: pi, default: ''):trim();
					if { pn != '' } then {
						if { ManifestPluginResolver:isBuiltinPlugin(name: pn) } then {
							libBuiltins:add(item: pn);
						} else {
							appendUnique(dst: out:externalPlugins, seen: seenExt, val: resolveRel(baseDir: libDir, relPath: pn));
						}
					}
				}
				local String is pluginCsv: libBuiltins:join(separator: ',');
				local Array is sds: Json:getArray(obj: parsed, key: 'sourceDirs');
				times sds:length() { (Int is si)
					local String is sd: Json:getStringAt(arr: sds, index: si, default: ''):trim();
					if { sd != '' } then {
						if { sd:endsWith(suffix: '.json') } then {
							local String is nested: resolveLibraryManifest(baseDir: libDir, entry: sd);
							if { nested != '' } then {
								visitLibraryManifest(
									manifestPath: nested, out: out, visitedManifests: visitedManifests,
									seenDirs: seenDirs, seenExt: seenExt
								);
							}
						} else {
							local String is fullSd: resolveRel(baseDir: libDir, relPath: sd);
							appendUnique(dst: out:libDirs, seen: seenDirs, val: fullSd);
							if { fullSd != '' && libBuiltins:length() > 0 } then {
								out:dirPluginSpecs:add(item: "{{fullSd}}={{pluginCsv}}");
							}
						}
					}
				}
				local Array is lds: Json:getArray(obj: parsed, key: 'libDirs');
				times lds:length() { (Int is ldi)
					local String is ld: Json:getStringAt(arr: lds, index: ldi, default: ''):trim();
					if { ld != '' } then {
						if { ld:endsWith(suffix: '.json') } then {
							local String is nestedL: resolveLibraryManifest(baseDir: libDir, entry: ld);
							if { nestedL != '' } then {
								visitLibraryManifest(
									manifestPath: nestedL, out: out, visitedManifests: visitedManifests,
									seenDirs: seenDirs, seenExt: seenExt
								);
							}
						} else {
							local String is fullLd: resolveRel(baseDir: libDir, relPath: ld);
							appendUnique(dst: out:libDirs, seen: seenDirs, val: fullLd);
							if { fullLd != '' && libBuiltins:length() > 0 } then {
								out:dirPluginSpecs:add(item: "{{fullLd}}={{pluginCsv}}");
							}
						}
					}
				}
				local Array is nestedLibs: Json:getArray(obj: parsed, key: 'libraries');
				times nestedLibs:length() { (Int is li)
					local String is le: Json:getStringAt(arr: nestedLibs, index: li, default: ''):trim();
					if { le != '' } then {
						local String is lm: resolveLibraryManifest(baseDir: libDir, entry: le);
						if { lm != '' } then {
							visitLibraryManifest(
								manifestPath: lm, out: out, visitedManifests: visitedManifests,
								seenDirs: seenDirs, seenExt: seenExt
							);
						}
					}
				}
			},
			else: { }
		]
	}

	## Resolves [sourceDirs], [libDirs], [libraries], [plugins], and [sourcePlugins] for a project manifest at [configDir].
	Function of ResolvedManifestGraph is resolve(
		String is configDir,
		Array of String is sourceDirs,
		Array of String is libraries,
		Array of String is plugins,
		Map of Any is sourcePlugins,
		Boolean is includeDefaultPlugins,
		Array of String is libDirs: Array()
	){
		local ResolvedManifestGraph is out: ();
		local Map of Boolean is visitedManifests: Map();
		local Map of Boolean is seenDirs: Map();
		local Map of Boolean is seenBuiltins: Map();
		local Map of Boolean is seenExt: Map();

		if { plugins:length() == 0 && includeDefaultPlugins } then {
			appendUnique(dst: out:builtinPlugins, seen: seenBuiltins, val: 'specobj');
			appendUnique(dst: out:builtinPlugins, seen: seenBuiltins, val: 'specstruct');
		}
		times plugins:length() { (Int is pi)
			local String is pn: plugins:get(index: pi, default: ''):trim();
			if { pn != '' } then {
				if { ManifestPluginResolver:isBuiltinPlugin(name: pn) } then {
					appendUnique(dst: out:builtinPlugins, seen: seenBuiltins, val: pn);
				} else {
					appendUnique(dst: out:externalPlugins, seen: seenExt, val: pn);
				}
			}
		}

		times sourceDirs:length() { (Int is si)
			local String is sd: sourceDirs:get(index: si, default: ''):trim();
			if { sd != '' } then {
				if { sd:endsWith(suffix: '.json') } then {
					local String is lm: resolveLibraryManifest(baseDir: configDir, entry: sd);
					if { lm != '' } then {
						visitLibraryManifest(
							manifestPath: lm, out: out, visitedManifests: visitedManifests,
							seenDirs: seenDirs, seenExt: seenExt
						);
					}
				} else {
					appendUnique(dst: out:sourceDirs, seen: seenDirs, val: resolveRel(baseDir: configDir, relPath: sd));
				}
			}
		}

		times libDirs:length() { (Int is ldi)
			local String is ld: libDirs:get(index: ldi, default: ''):trim();
			if { ld != '' } then {
				if { ld:endsWith(suffix: '.json') } then {
					local String is lm: resolveLibraryManifest(baseDir: configDir, entry: ld);
					if { lm != '' } then {
						visitLibraryManifest(
							manifestPath: lm, out: out, visitedManifests: visitedManifests,
							seenDirs: seenDirs, seenExt: seenExt
						);
					}
				} else {
					appendUnique(dst: out:libDirs, seen: seenDirs, val: resolveRel(baseDir: configDir, relPath: ld));
				}
			}
		}

		times libraries:length() { (Int is li)
			local String is le: libraries:get(index: li, default: ''):trim();
			if { le != '' } then {
				local String is lm: resolveLibraryManifest(baseDir: configDir, entry: le);
				if { lm != '' } then {
					visitLibraryManifest(
						manifestPath: lm, out: out, visitedManifests: visitedManifests,
						seenDirs: seenDirs, seenExt: seenExt
					);
				}
			}
		}

		local Array of String is spKeys: sourcePlugins:keys();
		times spKeys:length() { (Int is ki)
			local String is rawDir: spKeys:get(index: ki, default: '');
			local String is fullDir: resolveRel(baseDir: configDir, relPath: rawDir);
			local Array is pArr: Json:getArray(obj: sourcePlugins, key: rawDir);
			local Array of String is dirBuiltins: Array();
			times pArr:length() { (Int is pi)
				local String is pn: Json:getStringAt(arr: pArr, index: pi, default: ''):trim();
				if { pn != '' && ManifestPluginResolver:isBuiltinPlugin(name: pn) } then {
					dirBuiltins:add(item: pn);
				}
			}
			if { fullDir != '' } then {
				out:dirPluginSpecs:add(item: "{{fullDir}}={{dirBuiltins:join(separator: ',')}}");
			}
		}

		return out;
	}
}
