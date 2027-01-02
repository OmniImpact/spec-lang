#! Package base:tooling:build
#! Programmatic build/clean runner for `specbuild` manifests usable by both CLI and IDE frontends.

Class is BuildRunner{
	replace [String] is namespace: ['base', 'tooling', 'build'];

	merge [[String]] is using: [
		['base', 'data', [JsonMapper, as Json()]],
		['base', 'struct', [Array, Map]],
		['base', 'sys', [Bundle, DateTime]],
		['base', 'sys', as Dir()],
		['base', 'sys', as File()],
		['base', 'sys', as Process()],
		['base', 'tooling', 'build', [BuildManifest, BuildResult, ManifestPluginResolver, PluginDriverBuilder, ResolvedManifestGraph]]
	];

	local Function of String is resolveCompiler(BuildManifest is m, String is compilerOverride){
		if { compilerOverride != '' } then { return compilerOverride; }
		if { m:compiler != '' } then { return m:resolvePath(relPath: m:compiler); }
		if { File:fileExists(path: 'bin/spec') } then { return 'bin/spec'; }
		return 'spec';
	}

	local Function is collectBundleEntry(String is srcPath, String is destPath, Array of String is dests, Array of String is payloads){
		if { Dir:isDir(path: srcPath) } then {
			local Array of String is entries: Dir:dirList(path: srcPath);
			times entries:length() { (Int is i)
				local String is name: entries:get(index: i);
				if { name != '.' && name != '..' } then {
					collectBundleEntry(srcPath: "{{srcPath}}/{{name}}", destPath: "{{destPath}}/{{name}}", dests: dests, payloads: payloads);
				}
			}
			return;
		}
		if { File:fileExists(path: srcPath) } then {
			dests:add(item: destPath);
			payloads:add(item: File:fileReadResult(path: srcPath):unwrapOr(default: ''));
		}
	}

	## Compiles and bundles the project described by [manifestPath], returning a [BuildResult].
	Function of BuildResult is build(
		String is manifestPath,
		String is compilerOverride: '',
		Boolean is debug: false,
		Boolean is quiet: false
	){
		local BuildResult is res: ();
		local BuildManifest is m: BuildManifest():load(path: manifestPath);
		res:manifest: m;
		if { !m:ok } then {
			res:exitCode: 1;
			res:errorMessage: m:errorMessage;
			return res;
		}

		local String is resolvedSource: m:resolvePath(relPath: m:source);
		local String is outPath: m:resolvePath(relPath: m:output);
		res:outputPath: outPath;

		local ResolvedManifestGraph is graph: ManifestPluginResolver():resolve(
			configDir: m:configDir,
			sourceDirs: m:sourceDirs,
			libraries: m:libraries,
			plugins: m:plugins,
			sourcePlugins: m:sourcePlugins,
			includeDefaultPlugins: m:includeDefaultPlugins,
			libDirs: m:libDirs
		);
		local Array of String is args: Array();
		if { quiet } then { args:add(item: '--quiet'); }
		if { debug } then { args:add(item: '--debug'); }
		local Array of String is effBackends: if({ m:backends:length() > 0 }, { m:backends }, {
			if({ m:backend != '' }, { Array([m:backend]) }, { Array(['specllvm']) })
		});
		times effBackends:length() { (Int is bki)
			local String is bn: effBackends:get(index: bki, default: ''):trim();
			if { bn != '' } then {
				args:add(item: '--backend');
				args:add(item: bn);
			}
		}
		args:add(item: '--build-mode');
		args:add(item: if({ debug }, { 'debug' }, { 'dev' }));
		times graph:builtinPlugins:length() { (Int is bi)
			args:add(item: '--plugin');
			args:add(item: graph:builtinPlugins:get(index: bi));
		}
		times graph:dirPluginSpecs:length() { (Int is di)
			args:add(item: '--dir-plugin');
			args:add(item: graph:dirPluginSpecs:get(index: di));
		}
		times m:flags:length() { (Int is i)
			args:add(item: m:flags:get(index: i));
		}
		times graph:sourceDirs:length() { (Int is i)
			args:add(item: '-s');
			args:add(item: graph:sourceDirs:get(index: i));
		}
		times graph:libDirs:length() { (Int is i)
			args:add(item: '--lib-dir');
			args:add(item: graph:libDirs:get(index: i));
		}
		args:add(item: '-i');
		args:add(item: resolvedSource);
		args:add(item: '-o');
		args:add(item: outPath);

		local String is compilerBin: resolveCompiler(m: m, compilerOverride: compilerOverride);
		if { graph:externalPlugins:length() > 0 } then {
			local PluginDriverBuilder is pdb: ();
			local String is customBin: pdb:buildForPlugins(
				configDir: m:configDir,
				plugins: graph:externalPlugins,
				includeDefaultPlugins: m:includeDefaultPlugins,
				baseCompiler: compilerBin
			);
			if { customBin == '' } then {
				res:exitCode: 1;
				res:errorMessage: pdb:errorMessage;
				return res;
			}
			compilerBin: customBin;
		}
		local String is buildInfoPath: "{{outPath}}.specbuild_info.tmp";
		args:add(item: '--emit-build-info');
		args:add(item: buildInfoPath);
		local Int is code: Process:execute(command: compilerBin, args: args);
		local String is usedBackend: '';
		if { File:fileExists(path: buildInfoPath) } then {
			local String is biRaw: File:fileReadResult(path: buildInfoPath):unwrapOr(default: '');
			File:fileRemove(path: buildInfoPath);
			if { biRaw != '' } then {
				local Map of Any is biObj: Json:parseObjectText(text: biRaw);
				usedBackend: Json:getString(obj: biObj, key: 'backend');
			}
		}
		res:exitCode: code;
		if { code != 0 } then {
			res:errorMessage: "Compiler exited with code {{code}}";
			return res;
		}

		if { !appendBundleTrailer(m: m, outPath: outPath, usedBackend: usedBackend, res: res) } then {
			return res;
		}
		res:ok: true;
		return res;
	}

	local Function of Boolean is appendBundleTrailer(BuildManifest is m, String is outPath, String is usedBackend, BuildResult is res){
		local Array of String is dests: Array();
		local Array of String is payloads: Array();
		times m:bundled:length() { (Int is i)
			local Map of Any is entry: Json:getObjectAt(arr: m:bundled, index: i);
			local String is src: Json:getString(obj: entry, key: 'src', default: Json:getString(obj: entry, key: 'source'));
			local String is dest: Json:getString(obj: entry, key: 'dest', default: Json:getString(obj: entry, key: 'destination', default: src));
			if { src != '' } then {
				collectBundleEntry(srcPath: m:resolvePath(relPath: src), destPath: dest, dests: dests, payloads: payloads);
			}
		}
		if { m:icon != '' && m:icon:toLower():endsWith(suffix: '.svg') } then {
			local String is iconPath: m:resolvePath(relPath: m:icon);
			if { File:fileExists(path: iconPath) } then {
				dests:add(item: '.specbuild/app-icon.svg');
				payloads:add(item: File:fileReadResult(path: iconPath):unwrapOr(default: ''));
			}
		}
		local RunnerBuildConfigDoc is cfgDoc: (
			name: m:name,
			displayName: m:displayName,
			version: m:version,
			description: m:description,
			category: m:category,
			icon: m:icon,
			physicalPixelDimensions: m:physicalPixelDimensions,
			buildTimestamp: DateTime():utcNow():getEpochSec(),
			backend: usedBackend
		);
		dests:add(item: '.specbuild/config.json');
		payloads:add(item: JsonMapper():serialize(source: cfgDoc));
		if { dests:length() > 0 } then {
			local String is blob: Bundle(autoLoad: false):pack(destPaths: dests, payloads: payloads);
			if { !File:fileAppendResult(path: outPath, content: blob):isOk() } then {
				res:exitCode: 1;
				res:errorMessage: "Failed to append SPECBNDL to '{{outPath}}'";
				return false;
			}
			Bundle:stampElfHeader(path: outPath);
			res:bundledCount: dests:length();
		}
		return true;
	}

	## Removes the built output binary for [manifestPath]. Returns `true` if a file was removed.
	Function of Boolean is clean(String is manifestPath){
		local BuildManifest is m: BuildManifest():load(path: manifestPath);
		if { !m:ok } then { return false; }
		local String is outPath: m:resolvePath(relPath: m:output);
		if { File:fileExists(path: outPath) } then {
			return File:fileRemove(path: outPath);
		}
		return false;
	}
}

Class of JsonModel is RunnerBuildConfigDoc{
	replace [String] is namespace: ['base', 'tooling', 'build'];

	merge [[String]] is using: [
		['base', 'data', JsonModel]
	];

	String is name: '';
	String is displayName: '';
	String is version: '';
	String is description: '';
	String is category: '';
	String is icon: '';
	Boolean is physicalPixelDimensions: false;
	Int is buildTimestamp: 0;
	String is backend: '';
}
