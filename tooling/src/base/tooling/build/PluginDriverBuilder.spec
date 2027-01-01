#! Package base:tooling:build
#! Generates, compiles, and caches a statically linked custom compiler driver
#! when a `specbuild` manifest declares `"plugins": [...]`.

Class is PluginDriverBuilder{
	replace [String] is namespace: ['base', 'tooling', 'build'];

	merge [[String]] is using: [
		['base', 'core', Result],
		['base', 'data', as Json()],
		['base', 'math', 'crypto', as Sha256()],
		['base', 'struct', [Array, Map]],
		['base', 'sys', as Dir()],
		['base', 'sys', as File()],
		['base', 'sys', as Path()],
		['base', 'sys', as Process()],
		['base', 'sys', as Uri()],
		['base', 'tooling', 'build', BuildManifest]
	];

	String is errorMessage: '';

	local Function of String is resolvePluginManifest(String is configDir, String is entry){
		local String is p: Path:normalize(path: if({ entry:startsWith(prefix: '/') }, { entry }, { "{{configDir}}/{{entry}}" }));
		if { File:fileExists(path: p) && !Dir:isDir(path: p) } then {
			return p;
		}
		if { Dir:isDir(path: p) } then {
			local String is base: Path:basename(path: p);
			local String is namedJson: "{{p}}/{{base}}.json";
			if { File:fileExists(path: namedJson) } then { return namedJson; }
			local String is fallbackJson: "{{p}}/plugin.json";
			if { File:fileExists(path: fallbackJson) } then { return fallbackJson; }
		}
		return '';
	}

	local Function of String is formatUsingEntry(String is qname){
		local Array of String is parts: qname:split(delimiter: ':');
		if { parts:length() < 2 } then { return ''; }
		local String is clsName: parts:get(index: parts:length() - 1);
		local Array of String is segs: Array();
		times parts:length() - 1 { (Int is i)
			segs:add(item: "'{{parts:get(index: i)}}'");
		}
		segs:add(item: clsName);
		return "\t\t[{{segs:join(separator: ', ')}}]";
	}

	local Function of String is leafClassName(String is qname){
		local Array of String is parts: qname:split(delimiter: ':');
		return parts:get(index: parts:length() - 1, default: qname);
	}

	local Function is collectSpecSourcesHash(String is dirPath, Array of String is acc){
		if { !Dir:isDir(path: dirPath) } then { return; }
		local Array of String is entries: Dir:dirList(path: dirPath);
		times entries:length() { (Int is i)
			local String is nm: entries:get(index: i);
			if { nm != '.' && nm != '..' } then {
				local String is full: "{{dirPath}}/{{nm}}";
				if { Dir:isDir(path: full) } then {
					collectSpecSourcesHash(dirPath: full, acc: acc);
				} else {
					if { nm:endsWith(suffix: '.spec') } then {
						acc:add(item: "{{full}}={{File:fileReadResult(path: full):unwrapOr(default: '')}}");
					}
				}
			}
		}
	}

	local Function is appendStandardCompilerDirs(String is baseCompiler, Array of String is args){
		local String is repoRoot: Path:normalize(path: "{{Dir:exeDir()}}/..");
		if { File:fileExists(path: baseCompiler) } then {
			local String is compDir: Path:dirname(path: baseCompiler);
			local String is candRoot: Path:normalize(path: "{{compDir}}/..");
			if { File:fileExists(path: "{{candRoot}}/compiler/src/base/compiler/driver/Driver.spec") } then {
				repoRoot: candRoot;
			}
		}
		if { File:fileExists(path: "{{repoRoot}}/compiler/src/base/compiler/driver/Driver.spec") } then {
			args:add(item: '--lib-dir');
			args:add(item: "{{repoRoot}}/compiler/src");
		}
		if { File:fileExists(path: "{{repoRoot}}/stdlib/src/base/core/Any.spec") } then {
			args:add(item: '--lib-dir');
			args:add(item: "{{repoRoot}}/stdlib/src");
		}
		if { File:fileExists(path: "{{repoRoot}}/plugins/specobj/src/base/plugin/specobj/SpecObjPlugin.spec") } then {
			args:add(item: '--lib-dir');
			args:add(item: "{{repoRoot}}/plugins/specobj/src");
		}
		if { File:fileExists(path: "{{repoRoot}}/plugins/specstruct/src/base/plugin/specstruct/SpecStructPlugin.spec") } then {
			args:add(item: '--lib-dir');
			args:add(item: "{{repoRoot}}/plugins/specstruct/src");
		}
		if { File:fileExists(path: "{{repoRoot}}/plugins/specllvm/src/base/plugin/specllvm/SpecLlvmPlugin.spec") } then {
			args:add(item: '--lib-dir');
			args:add(item: "{{repoRoot}}/plugins/specllvm/src");
		}
		if { File:fileExists(path: "{{repoRoot}}/plugins/specnative/src/base/plugin/specnative/SpecNativePlugin.spec") } then {
			args:add(item: '--lib-dir');
			args:add(item: "{{repoRoot}}/plugins/specnative/src");
		}
	}

	## Builds (or reuses from `.specbuild/cache/`) a custom compiler binary linking
	## the plugins declared in [m]. Returns the binary path, or `''` on error.
	Function of String is buildOrReuse(BuildManifest is m, String is baseCompiler){
		return buildForPlugins(
			configDir: m:configDir,
			plugins: m:plugins,
			includeDefaultPlugins: m:includeDefaultPlugins,
			baseCompiler: baseCompiler
		);
	}

	Function of String is buildForPlugins(String is configDir, Array of String is plugins, Boolean is includeDefaultPlugins, String is baseCompiler){
		errorMessage: '';
		local Array of String is pluginClasses: Array();
		local Array of String is pluginSrcDirs: Array();
		local Array of String is hashParts: Array();
		hashParts:add(item: if({ includeDefaultPlugins }, { 'default=1' }, { 'default=0' }));

		local Int is pi: 0;
		while { pi < plugins:length() } {
			local String is rawEntry: plugins:get(index: pi);
			local String is pManifest: resolvePluginManifest(configDir: configDir, entry: rawEntry);
			if { pManifest == '' } then {
				errorMessage: "Plugin manifest not found for '{{rawEntry}}'";
				return '';
			}
			local String is pRaw: File:fileReadResult(path: pManifest):unwrapOr(default: '');
			local Map of Any is pCfg: match(on: Json:parseMapResult(text: pRaw), when: [
				Result:Ok: local Function(Map of Any is pm){ pm },
				Result:Err: local Function(Any is _e){ Map() }
			]);
			local String is pCls: Json:getString(obj: pCfg, key: 'pluginClass');
			if { pCls == '' } then {
				errorMessage: "Plugin manifest '{{pManifest}}' is missing 'pluginClass'";
				return '';
			}
			pluginClasses:add(item: pCls);
			hashParts:add(item: "cls={{pCls}}");
			local String is pDir: Path:dirname(path: pManifest);
			local Array is pSds: Json:getArray(obj: pCfg, key: 'sourceDirs');
			if { pSds:length() == 0 } then {
				local String is defSrc: "{{pDir}}/src";
				pluginSrcDirs:add(item: defSrc);
				collectSpecSourcesHash(dirPath: defSrc, acc: hashParts);
			} else {
				times pSds:length() { (Int is si)
					local String is sd: Json:getStringAt(arr: pSds, index: si, default: '');
					if { sd != '' } then {
						local String is resolvedSd: Path:normalize(path: "{{pDir}}/{{sd}}");
						pluginSrcDirs:add(item: resolvedSd);
						collectSpecSourcesHash(dirPath: resolvedSd, acc: hashParts);
					}
				}
			}
			pi++;
		}

		local String is hashInput: hashParts:join(separator: '\n');
		local Array of Int is hashBytes: Array();
		times hashInput:byteLength() { (Int is hi)
			hashBytes:add(item: hashInput:byteAt(index: hi));
		}
		local String is digest: Sha256:toHex(bytes: Sha256:digest(data: hashBytes)):substring(start: 0, end: 16);
		local String is cacheDir: Path:normalize(path: "{{configDir}}/.specbuild/cache/{{digest}}");
		local String is driverSrc: "{{cacheDir}}/PluginDriver.spec";
		local String is driverBin: "{{cacheDir}}/spec-custom{{Uri:exeSuffix()}}";
		if { File:fileExists(path: driverBin) } then {
			return driverBin;
		}
		Dir:makeDirAll(path: cacheDir);

		local Array of String is usingLines: Array([
			"\t\t['base', 'compiler', 'driver', Driver]",
			"\t\t['base', 'compiler', 'plugin', PluginRegistry]",
			"\t\t['base', 'struct', Map]"
		]);
		local Array of String is regLines: Array();
		if { includeDefaultPlugins } then {
			usingLines:add(item: "\t\t['base', 'plugin', 'specobj', SpecObjPlugin]");
			usingLines:add(item: "\t\t['base', 'plugin', 'specstruct', SpecStructPlugin]");
			regLines:add(item: "\t\treg:register(plugin: SpecObjPlugin());");
			regLines:add(item: "\t\treg:register(plugin: SpecStructPlugin());");
		}
		times pluginClasses:length() { (Int is ci)
			local String is qn: pluginClasses:get(index: ci);
			usingLines:add(item: formatUsingEntry(qname: qn));
			regLines:add(item: "\t\treg:register(plugin: {{leafClassName(qname: qn)}}());");
		}

		local String is usingBlock: usingLines:join(separator: ",\n");
		local String is regBlock: regLines:join(separator: "\n");
		local String is src: "Class is PluginDriver{\n\tmerge [[String]] is using: [\n{{usingBlock}}\n\t];\n\n\treplace Function is init(Map[String, String] is args){\n\t\tlocal PluginRegistry is reg: ();\n{{regBlock}}\n\t\tlocal Driver is d: ();\n\t\td:setPlugins(plugins: reg);\n\t\td:run(args: args);\n\t}\n}\n";
		File:fileWrite(path: driverSrc, content: src);

		local Array of String is cArgs: Array(['--quiet', '--plugin', 'specobj', '--plugin', 'specstruct']);
		appendStandardCompilerDirs(baseCompiler: baseCompiler, args: cArgs);
		times pluginSrcDirs:length() { (Int is sdi)
			cArgs:add(item: '-s');
			cArgs:add(item: pluginSrcDirs:get(index: sdi));
		}
		cArgs:add(item: '-i');
		cArgs:add(item: driverSrc);
		cArgs:add(item: '-o');
		cArgs:add(item: driverBin);

		local Int is code: Process:execute(command: baseCompiler, args: cArgs);
		if { code != 0 } then {
			errorMessage: "Failed to build custom plugin compiler (exit {{code}})";
			return '';
		}
		return driverBin;
	}
}
