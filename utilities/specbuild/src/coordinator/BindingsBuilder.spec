#! Package specbuild:coordinator
#! Runs `bin/specbind` for declarative `"bindings"` in project and plugin manifests,
#! generating host-accurate C-ABI `.spec` layouts into a per-OS/arch build-cache
#! source directory so `git status` stays clean across platforms.

Class is BindingsBuilder{
	replace [String] is namespace: ['specbuild', 'coordinator'];

	merge [[String]] is using: [
		['base', 'core', Result],
		['base', 'data', [JsonError, as Json()]],
		['base', 'struct', [Array, Map]],
		['base', 'sys', [as Dir(), as File(), as Path(), as Process(), ProcessPipe, as Uri()]],
		['specbuild', 'coordinator', ThirdPartyLibsBuilder],
		['specbuild', 'model', [BindingSpec, BuildManifest]],
		['specbuild', 'util', BuildPaths]
	];

	String is errorMessage: '';
	Array of String is generatedSourceDirs: Array();
	Int is generatedCount: 0;
	Int is cachedCount: 0;

	local Function of String is detectHostArch(){
		local String is os: Process:osName();
		if { os == 'windows' } then {
			local String is pa: Process:getEnv(key: 'PROCESSOR_ARCHITECTURE', default: 'AMD64'):toUpper();
			if { pa:contains(needle: 'ARM64') || pa:contains(needle: 'AARCH64') } then { return 'arm64'; }
			return 'x86_64';
		}
		local ProcessPipe is pp: ();
		if { pp:spawn(command: 'uname', args: Array(['-m'])) } then {
			local String is out: '';
			local Int is tries: 0;
			while { tries < 50 && (pp:isAlive() || out == '') } {
				local String is ch: pp:readChunk(maxBytes: 128);
				if { ch != '' } then { out: "{{out}}{{ch}}"; }
				else { Process:sleep(milliseconds: 5); }
				tries++;
			}
			pp:close();
			local String is m: out:trim():toLower();
			if { m == 'arm64' || m == 'aarch64' } then { return 'arm64'; }
		}
		return 'x86_64';
	}

	local Function of String is bindingsCacheRoot(String is os, String is arch){
		local String is home: Process:getEnv(key: 'HOME', default: '');
		if { home == '' } then { home: Process:getEnv(key: 'USERPROFILE', default: ''); }
		if { home != '' } then {
			return "{{home}}/.cache/spec/bindings/{{os}}-{{arch}}";
		}
		return "{{Uri:systemTempDir()}}/spec_bindings/{{os}}-{{arch}}";
	}

	local Function of String is sanitizeKey(String is raw){
		local String is s: raw:sReplaceAll(search: '/', replacement: '_'):sReplaceAll(search: '\\', replacement: '_');
		s: s:sReplaceAll(search: ':', replacement: '_'):sReplaceAll(search: ' ', replacement: '_');
		if { s == '' } then { return 'default'; }
		return s;
	}

	local Function of Boolean is isLibSkipped(String is libName){
		if { libName == '' } then { return false; }
		local String is target: libName:trim():toLower();
		local Array of String is skipList: Process:getEnv(key: 'SPEC_SKIP_LIBS', default: ''):split(delimiter: ',');
		local Boolean is hit: false;
		each skipList { (String is entry)
			if { entry:trim():toLower() == target } then { hit: true; }
		}
		return hit;
	}

	local Function of Boolean is matchesOs(Array of String is osList, String is curOs){
		if { osList:length() == 0 } then { return true; }
		local Boolean is hit: false;
		each osList { (String is entry)
			if { entry:trim():toLower() == curOs } then { hit: true; }
		}
		return hit;
	}

	local Function of Array of BindingSpec is loadPluginBindings(String is manifestPath){
		local Array of BindingSpec is out: Array();
		if { !File:fileExists(path: manifestPath) } then { return out; }
		local String is raw: File:fileReadResult(path: manifestPath):unwrapOr(default: '');
		if { !raw:contains(needle: '"bindings"') } then { return out; }
		local Result[Map of Any, JsonError] is parsed: Json:parseMapResult(text: raw);
		if { !parsed:isOk() } then { return out; }
		local Map of Any is obj: parsed:unwrapOr(default: Map());
		local Array is arr: Json:getArray(obj: obj, key: 'bindings');
		times arr:length() { (Int is i)
			local Map of Any is bObj: Json:getObjectAt(arr: arr, index: i);
			local BindingSpec is bs: ();
			bs:spec: Json:getString(obj: bObj, key: 'spec');
			bs:template: Json:getString(obj: bObj, key: 'template');
			bs:output: Json:getString(obj: bObj, key: 'output');
			bs:lib: Json:getString(obj: bObj, key: 'lib');
			local Array is incs: Json:getArray(obj: bObj, key: 'includeDirs');
			times incs:length() { (Int is ii)
				local String is iv: Json:getStringAt(arr: incs, index: ii);
				if { iv != '' } then { bs:includeDirs:add(item: iv); }
			}
			local Array is osArr: Json:getArray(obj: bObj, key: 'os');
			times osArr:length() { (Int is oi)
				local String is ov: Json:getStringAt(arr: osArr, index: oi);
				if { ov != '' } then { bs:os:add(item: ov); }
			}
			if { bs:spec != '' && bs:template != '' && bs:output != '' } then {
				out:add(item: bs);
			}
		}
		return out;
	}

	local Function of Boolean is runOneBinding(
		String is specBindBin,
		String is baseDir,
		String is ownerKey,
		BindingSpec is bs,
		ThirdPartyLibsBuilder is libsBuilder,
		BuildPaths is paths,
		String is cacheRoot,
		String is os,
		String is arch,
		Boolean is noCache,
		Map of Boolean is seenDirs
	){
		if { !matchesOs(osList: bs:os, curOs: os) } then { return true; }
		local String is specPath: paths:resolvePath(baseDir: baseDir, relPath: bs:spec);
		local String is tplPath: paths:resolvePath(baseDir: baseDir, relPath: bs:template);
		if { !File:fileExists(path: specPath) } then {
			errorMessage: "Binding spec not found: {{specPath}}";
			return false;
		}
		if { !File:fileExists(path: tplPath) } then {
			errorMessage: "Binding template not found: {{tplPath}}";
			return false;
		}

		local String is genRoot: "{{cacheRoot}}/{{sanitizeKey(raw: ownerKey)}}";
		local String is genSrcDir: "{{genRoot}}/src";
		local String is outPath: "{{genSrcDir}}/{{bs:output}}";
		local String is outParent: Path:dirname(path: outPath);
		Dir:makeDirAll(path: outParent);
		if { !seenDirs:has(key: genSrcDir) } then {
			seenDirs:set(key: genSrcDir, value: true);
			generatedSourceDirs:add(item: genSrcDir);
		}

		local Array of String is incDirs: Array();
		if { bs:lib != '' && libsBuilder:libIncludeDirs:has(key: bs:lib) } then {
			local Array of String is libIncs: libsBuilder:libIncludeDirs:get(key: bs:lib, default: Array());
			times libIncs:length() { (Int is li)
				incDirs:add(item: libIncs:get(index: li));
			}
		}
		times bs:includeDirs:length() { (Int is ii)
			local String is incRaw: bs:includeDirs:get(index: ii);
			if { incRaw != '' } then {
				incDirs:add(item: paths:resolvePath(baseDir: baseDir, relPath: incRaw));
			}
		}

		local String is markerSig: '';
		if { bs:lib != '' && libsBuilder:libMarkerPaths:has(key: bs:lib) } then {
			local String is mp: libsBuilder:libMarkerPaths:get(key: bs:lib, default: '');
			if { mp != '' && File:fileExists(path: mp) } then {
				markerSig: "{{mp}}:{{Dir:fileSize(path: mp)}}";
			}
		}
		local Boolean is stubMode: isLibSkipped(libName: bs:lib);
		local String is stubFlag: if({ stubMode }, { '1' }, { '0' });
		local String is specContent: File:fileReadResult(path: specPath):unwrapOr(default: '');
		local String is tplContent: File:fileReadResult(path: tplPath):unwrapOr(default: '');
		local String is stamp: "os={{os}}\narch={{arch}}\nstub={{stubFlag}}\nincs={{incDirs:join(separator: ';')}}\nmarker={{markerSig}}\n---SPEC---\n{{specContent}}\n---TPL---\n{{tplContent}}";
		local String is stampPath: "{{genRoot}}/.{{sanitizeKey(raw: bs:output)}}.stamp";
		if { !noCache && File:fileExists(path: outPath) && File:fileExists(path: stampPath) } then {
			local String is prevStamp: File:fileReadResult(path: stampPath):unwrapOr(default: '');
			if { prevStamp == stamp } then {
				cachedCount++;
				return true;
			}
		}

		local Array of String is args: Array(['-b', specPath, '-t', tplPath, '-o', outPath]);
		if { stubMode } then {
			args:add(item: '--stub');
		} else {
			times incDirs:length() { (Int is ai)
				args:add(item: '-I');
				args:add(item: incDirs:get(index: ai));
			}
		}
		local Int is rc: Process:execute(command: specBindBin, args: args);
		if { rc != 0 } then {
			errorMessage: "specbind failed (exit {{rc}}) for {{specPath}} -> {{outPath}}";
			return false;
		}
		File:fileWrite(path: stampPath, content: stamp);
		generatedCount++;
		return true;
	}

	local Function of Boolean is preparePluginBindings(
		String is specBindBin,
		String is pluginDir,
		String is pluginName,
		ThirdPartyLibsBuilder is libsBuilder,
		BuildPaths is paths,
		String is cacheRoot,
		String is os,
		String is arch,
		Boolean is noCache,
		Map of Boolean is seenDirs,
		Map of Boolean is seenBindings
	){
		local String is pluginManifest: "{{pluginDir}}/{{pluginName}}.json";
		local Array of BindingSpec is pBindings: loadPluginBindings(manifestPath: pluginManifest);
		local Int is pbi: 0;
		while { pbi < pBindings:length() } {
			local BindingSpec is pbs: pBindings:get(index: pbi);
			local String is bKey: "{{pluginDir}}|{{pbs:spec}}|{{pbs:output}}";
			if { !seenBindings:has(key: bKey) } then {
				seenBindings:set(key: bKey, value: true);
				if { !runOneBinding(
					specBindBin: specBindBin, baseDir: pluginDir, ownerKey: pluginName,
					bs: pbs, libsBuilder: libsBuilder, paths: paths,
					cacheRoot: cacheRoot, os: os, arch: arch, noCache: noCache, seenDirs: seenDirs
				) } then { return false; }
			}
			pbi++;
		}
		return true;
	}

	## Prepares all project and auto-discovered plugin `"bindings"` into build-cache source directories.
	Function of Boolean is prepare(
		String is configDir,
		BuildManifest is manifest,
		ThirdPartyLibsBuilder is libsBuilder,
		BuildPaths is paths,
		Boolean is noCache
	){
		errorMessage: '';
		generatedSourceDirs: Array();
		generatedCount: 0;
		cachedCount: 0;

		local String is os: Process:osName();
		local String is arch: detectHostArch();
		local String is cacheRoot: bindingsCacheRoot(os: os, arch: arch);
		local String is specBindBin: paths:resolveSpecBind();
		local Map of Boolean is seenDirs: Map();
		local Map of Boolean is seenBindings: Map();

		# 1. Direct project bindings
		local Int is bi: 0;
		while { bi < manifest:bindings:length() } {
			local BindingSpec is bs: manifest:bindings:get(index: bi);
			local String is bKey: "{{configDir}}|{{bs:spec}}|{{bs:output}}";
			if { !seenBindings:has(key: bKey) } then {
				seenBindings:set(key: bKey, value: true);
				if { !runOneBinding(
					specBindBin: specBindBin, baseDir: configDir, ownerKey: manifest:name,
					bs: bs, libsBuilder: libsBuilder, paths: paths,
					cacheRoot: cacheRoot, os: os, arch: arch, noCache: noCache, seenDirs: seenDirs
				) } then { return false; }
			}
			bi++;
		}

		# 2. Auto-discovered plugin manifests for sourceDirs and libDirs entries (`<pluginDir>/<pluginName>.json`)
		local Array of String is scanDirs: Array();
		times manifest:sourceDirs:length() { (Int is sdi)
			scanDirs:add(item: manifest:sourceDirs:get(index: sdi));
		}
		times manifest:libDirs:length() { (Int is ldi)
			scanDirs:add(item: manifest:libDirs:get(index: ldi));
		}
		local Int is si: 0;
		while { si < scanDirs:length() } {
			local String is sdRaw: scanDirs:get(index: si);
			local String is sdPath: paths:resolvePath(baseDir: configDir, relPath: sdRaw);
			if { sdPath != '' && (sdPath:endsWith(suffix: '/src') || sdPath:endsWith(suffix: '\\src')) } then {
				local String is pluginDir: Path:dirname(path: sdPath);
				local String is pluginName: Path:basename(path: pluginDir);
				if { pluginName != '' } then {
					if { !preparePluginBindings(
						specBindBin: specBindBin, pluginDir: pluginDir, pluginName: pluginName,
						libsBuilder: libsBuilder, paths: paths, cacheRoot: cacheRoot,
						os: os, arch: arch, noCache: noCache, seenDirs: seenDirs, seenBindings: seenBindings
					) } then { return false; }
				}
			}
			si++;
		}

		return true;
	}
}
