#! Package specbuild:coordinator
#! Resolves opt-in `libs` entries from `third_party/<name>.json` recipes, runs cached builds,
#! compiles C bridges to `.o`, and stages shared libraries for SPECBNDL bundling.

Class is ThirdPartyLibsBuilder{
	replace [String] is namespace: ['specbuild', 'coordinator'];

	merge [[String]] is using: [
		['base', 'core', Result],
		['base', 'data', [JsonError, as Json()]],
		['base', 'struct', [Array, Map]],
		['base', 'sys', [as Dir(), as File(), as Output(), as Path(), as Process(), as Uri()]],
		['specbuild', 'model', BundledAsset]
	];

	String is errorMessage: '';
	Array of String is linkObjs: Array();
	Array of String is linkArgs: Array();
	Array of BundledAsset is bundledAssets: Array();
	Array of String is externalLibDirs: Array();
	Map of Array of String is libIncludeDirs: Map();
	Map of String is libMarkerPaths: Map();

	local Function of String is findThirdPartyDir(String is startDir){
		local String is cur: Uri:cleanPath(rawPath: startDir);
		local Int is depth: 0;
		while { depth < 8 } {
			local String is cand: if({ cur == '' || cur == '.' }, { 'third_party' }, { "{{cur}}/third_party" });
			if { Dir:isDir(path: cand) } then { return cand; }
			local String is parent: Uri:cleanPath(rawPath: "{{cur}}/..");
			if { parent == cur || parent == '' } then { return ''; }
			cur: parent;
			depth: depth + 1;
		}
		if { Dir:isDir(path: 'third_party') } then { return 'third_party'; }
		return '';
	}

	local Function of String is expandVars(String is text, String is tpDir, String is subDir, String is cacheDir){
		local String is out: text:split(delimiter: '{THIRD_PARTY}'):join(separator: tpDir);
		out: out:split(delimiter: '{SUBMODULE}'):join(separator: subDir);
		out: out:split(delimiter: '{CACHE}'):join(separator: cacheDir);
		out: out:split(delimiter: '{OS}'):join(separator: Process:osName());
		return out;
	}

	local Function of Int is runShell(String is cmd){
		if { Process:osName() == 'windows' } then {
			return Process:execute(command: 'sh', args: Array(['-c', cmd]));
		}
		return Process:execute(command: '/bin/sh', args: Array(['-c', cmd]));
	}

	local Function of Boolean is runBuildSteps(
		Map of Any is recipe,
		String is osName,
		String is tpDir,
		String is subDir,
		String is cacheDir
	){
		local String is markerRel: Json:getString(obj: recipe, key: 'markerFile');
		if { markerRel != '' } then {
			local String is markerPath: "{{cacheDir}}/{{markerRel}}";
			if { File:fileExists(path: markerPath) } then { return true; }
		}
		local Map of Any is stepsObj: Json:getObject(obj: recipe, key: 'buildSteps');
		local Array is steps: Json:getArray(obj: stepsObj, key: osName);
		if { steps:length() == 0 } then {
			steps: Json:getArray(obj: stepsObj, key: 'all');
		}
		local Int is i: 0;
		while { i < steps:length() } {
			local String is rawCmd: Json:getStringAt(arr: steps, index: i);
			if { rawCmd != '' } then {
				local String is cmd: expandVars(text: rawCmd, tpDir: tpDir, subDir: subDir, cacheDir: cacheDir);
				local Int is rc: runShell(cmd: cmd);
				if { rc != 0 } then {
					errorMessage: "Recipe build step failed (exit {{rc}}): {{cmd}}";
					return false;
				}
			}
			i: i + 1;
		}
		return true;
	}

	local Function of Boolean is compileBridge(
		String is libName,
		Map of Any is recipe,
		String is osName,
		String is tpDir,
		String is subDir,
		String is cacheDir
	){
		local String is bridgeRel: Json:getString(obj: recipe, key: 'bridgeSource');
		local Map of Any is osBridgeObj: Json:getObject(obj: recipe, key: 'osBridgeSource');
		if { osBridgeObj:has(key: osName) } then {
			bridgeRel: Json:getString(obj: osBridgeObj, key: osName);
		}
		if { bridgeRel == '' } then { return true; }
		local String is bridgePath: "{{tpDir}}/{{bridgeRel}}";
		if { !File:fileExists(path: bridgePath) } then {
			errorMessage: "Bridge source not found for '{{libName}}': {{bridgePath}}";
			return false;
		}
		local String is objPath: "{{cacheDir}}/{{libName}}_bridge.o";
		local Array of String is ccArgs: Array(['-O2', '-c', bridgePath, '-o', objPath]);
		local Array is commonFlags: Json:getArray(obj: recipe, key: 'compileFlags');
		local Int is fi: 0;
		while { fi < commonFlags:length() } {
			local String is f: Json:getStringAt(arr: commonFlags, index: fi);
			if { f != '' } then { ccArgs:add(item: expandVars(text: f, tpDir: tpDir, subDir: subDir, cacheDir: cacheDir)); }
			fi: fi + 1;
		}
		local Map of Any is osFlagsObj: Json:getObject(obj: recipe, key: 'osCompileFlags');
		local Array is osFlags: Json:getArray(obj: osFlagsObj, key: osName);
		fi: 0;
		while { fi < osFlags:length() } {
			local String is f: Json:getStringAt(arr: osFlags, index: fi);
			if { f != '' } then { ccArgs:add(item: expandVars(text: f, tpDir: tpDir, subDir: subDir, cacheDir: cacheDir)); }
			fi: fi + 1;
		}
		local Int is rc: Process:execute(command: 'clang', args: ccArgs);
		if { rc != 0 } then {
			errorMessage: "Failed to compile C bridge for '{{libName}}' (exit {{rc}}).";
			return false;
		}
		linkObjs:add(item: objPath);
		return true;
	}

	local Function of Boolean is isSkippedLib(String is libName, Array of String is skipList){
		local Boolean is skipped: false;
		each skipList { (String is s)
			if { s:trim() == libName } then { skipped: true; }
		}
		return skipped;
	}

	## Extracts the library name from [libs] at [index] (accepts `"name"` or `{"name": "...", "external": true}`).
	Function of String is libNameAt(Array is libs, Int is index){
		local String is rawName: Json:getStringAt(arr: libs, index: index, default: '');
		if { rawName != '' } then { return rawName; }
		local Map is obj: Json:getObjectAt(arr: libs, index: index);
		return Json:getString(obj: obj, key: 'name');
	}

	## Returns `true` when the [libs] entry at [index] requests sidecar placement (`"external": true`).
	Function of Boolean is libExternalAt(Array is libs, Int is index){
		if { Json:getStringAt(arr: libs, index: index, default: '') != '' } then { return false; }
		local Map is obj: Json:getObjectAt(arr: libs, index: index);
		return Json:getBool(obj: obj, key: 'external', default: false);
	}

	local Function of Int is copyFileIfChanged(String is srcPath, String is dstPath){
		if { Dir:isDir(path: srcPath) } then { return 0; }
		local Int is srcSz: Dir:fileSize(path: srcPath);
		if { File:fileExists(path: dstPath) && Dir:fileSize(path: dstPath) == srcSz } then { return 0; }
		local String is payload: File:fileReadResult(path: srcPath):unwrapOr(default: '');
		if { payload:byteLength() <= 0 } then { return 0; }
		File:fileWrite(path: dstPath, content: payload);
		return 1;
	}

	## Stages any external (`"external": true`) library directories into `<dirOf(targetOut)>/libs`.
	Function of Int is stageExternalLibs(String is targetOut){
		if { externalLibDirs:length() == 0 } then { return 0; }
		local String is outDir: Path:dirname(path: targetOut);
		local String is dstDir: if({ outDir == '' || outDir == '.' }, { 'libs' }, { "{{outDir}}/libs" });
		Dir:makeDirAll(path: dstDir);
		local Int is copied: 0;
		times externalLibDirs:length() { (Int is di)
			local String is srcDir: externalLibDirs:get(index: di);
			local Array of String is entries: Dir:dirList(path: srcDir);
			each entries { (String is name)
				if { name != '.' && name != '..' && !name:startsWith(prefix: '.') } then {
					copied: copied + copyFileIfChanged(srcPath: "{{srcDir}}/{{name}}", dstPath: "{{dstDir}}/{{name}}");
				}
			}
		}
		return copied;
	}

	## Prepares all requested [libs] from `third_party/<name>.json` recipes relative to [configDir].
	Function of Boolean is prepare(String is configDir, Array is libs){
		errorMessage: '';
		linkObjs: Array();
		linkArgs: Array();
		bundledAssets: Array();
		externalLibDirs: Array();
		libIncludeDirs: Map();
		libMarkerPaths: Map();
		if { libs:length() == 0 } then { return true; }

		local String is tpDir: findThirdPartyDir(startDir: configDir);
		if { tpDir == '' } then {
			errorMessage: 'Could not locate third_party directory for libs.';
			return false;
		}
		if { !tpDir:startsWith(prefix: '/') && !(tpDir:length() >= 2 && tpDir:byteAt(index: 1) == 58) } then {
			local String is pwd: Process:getEnv(key: 'PWD', default: '');
			if { pwd != '' } then {
				tpDir: Uri:cleanPath(rawPath: "{{pwd}}/{{tpDir}}");
			}
		}
		local Array of String is skipList: Process:getEnv(key: 'SPEC_SKIP_LIBS', default: ''):split(delimiter: ',');
		local String is osName: Process:osName();
		local Int is li: 0;
		while { li < libs:length() } {
			local String is libName: libNameAt(libs: libs, index: li);
			local Boolean is isExternal: libExternalAt(libs: libs, index: li);
			if { libName == '' } then {
				errorMessage: "Invalid third-party library entry at index {{li}} (expected string or object with 'name').";
				return false;
			}
			if { isSkippedLib(libName: libName, skipList: skipList) } then {
				Output:line(text: "[specbuild] Notice: Skipping third-party library '{{libName}}' (SPEC_SKIP_LIBS).");
			} else {
				local String is recipePath: "{{tpDir}}/{{libName}}.json";
				if { !File:fileExists(path: recipePath) } then {
					errorMessage: "Unknown third-party library '{{libName}}' (missing {{recipePath}}).";
					return false;
				}
				local String is raw: File:fileReadResult(path: recipePath):unwrapOr(default: '');
				local Result[Map of Any, JsonError] is parsed: Json:parseMapResult(text: raw);
				if { !parsed:isOk() } then {
					errorMessage: "Invalid JSON in recipe: {{recipePath}}";
					return false;
				}
				local Map of Any is recipe: parsed:unwrapOr(default: Map());
				local String is subName: Json:getString(obj: recipe, key: 'submodule');
				local String is subDir: if({ subName != '' }, { "{{tpDir}}/{{subName}}" }, { tpDir });
				local String is checkRel: Json:getString(obj: recipe, key: 'checkFile');
				if { checkRel != '' && !File:fileExists(path: "{{subDir}}/{{checkRel}}") } then {
					errorMessage: "Submodule '{{libName}}' is not initialized. Run: git submodule update --init --recursive {{subDir}}";
					return false;
				}
				local String is cacheDir: "{{tpDir}}/.cache/{{osName}}/{{libName}}";
				Dir:makeDirAll(path: cacheDir);

				if { !runBuildSteps(recipe: recipe, osName: osName, tpDir: tpDir, subDir: subDir, cacheDir: cacheDir) } then {
					return false;
				}
				local String is markerRel2: Json:getString(obj: recipe, key: 'markerFile');
				if { markerRel2 != '' } then {
					libMarkerPaths:set(key: libName, value: "{{cacheDir}}/{{markerRel2}}");
				}
				local Array is incArr: Json:getArray(obj: recipe, key: 'includeDirs');
				if { incArr:length() > 0 } then {
					local Array of String is resolvedIncs: Array();
					times incArr:length() { (Int is ii)
						local String is rawInc: Json:getStringAt(arr: incArr, index: ii);
						if { rawInc != '' } then {
							resolvedIncs:add(item: expandVars(text: rawInc, tpDir: tpDir, subDir: subDir, cacheDir: cacheDir));
						}
					}
					libIncludeDirs:set(key: libName, value: resolvedIncs);
				}
				if { !compileBridge(libName: libName, recipe: recipe, osName: osName, tpDir: tpDir, subDir: subDir, cacheDir: cacheDir) } then {
					return false;
				}

				local Map of Any is lfObj: Json:getObject(obj: recipe, key: 'linkFlags');
				local Array is lfArr: Json:getArray(obj: lfObj, key: osName);
				if { lfArr:length() == 0 } then { lfArr: Json:getArray(obj: lfObj, key: 'all'); }
				local Int is lfi: 0;
				while { lfi < lfArr:length() } {
					local String is lf: Json:getStringAt(arr: lfArr, index: lfi);
					if { lf != '' } then { linkArgs:add(item: expandVars(text: lf, tpDir: tpDir, subDir: subDir, cacheDir: cacheDir)); }
					lfi: lfi + 1;
				}

				local String is bundleDirRaw: Json:getString(obj: recipe, key: 'bundleDir');
				if { bundleDirRaw != '' } then {
					local String is bDir: expandVars(text: bundleDirRaw, tpDir: tpDir, subDir: subDir, cacheDir: cacheDir);
					if { Dir:isDir(path: bDir) } then {
						if { isExternal } then {
							externalLibDirs:add(item: bDir);
						} else {
							bundledAssets:add(item: BundledAsset(src: bDir, dest: 'libs'));
						}
					}
				}
			}
			li: li + 1;
		}
		return true;
	}
}
