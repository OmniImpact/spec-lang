#! Package specbuild:coordinator
#! Packs SPECBNDL binary asset bundles and injects build manifest metadata into `cli.json`.

Class is AssetBundler{
	replace [String] is namespace: ['specbuild', 'coordinator'];

	merge [[String]] is using: [
		['base', 'cli', 'cleo', [CleoColor, CleoSection]],
		['base', 'cli', 'cleo', as CleoColor()],
		['base', 'data', as Json()],
		['base', 'struct', [Array, Map]],
		['base', 'sys', Bundle],
		['base', 'sys', as Dir()],
		['base', 'sys', as File()],
		['base', 'sys', as Process()],
		['specbuild', 'util', BuildPaths]
	];

	BuildPaths is paths: ();

	local Function is collectBundleEntry(String is srcPath, String is destPath, Array of String is dests, Array of String is payloads){
		if { !Dir:isDir(path: srcPath) && fileExists(path: srcPath) } then {
			dests:add(item: destPath);
			payloads:add(item: File:fileReadResult(path: srcPath):unwrapOr(default: ''));
			return;
		}
		local Array of String is children: Dir:dirList(path: srcPath);
		times children:length() { (Int is i)
			local String is childName: children:get(index: i);
			local String is childSrc: "{{srcPath}}/{{childName}}";
			local String is childDest: if({ destPath == '' }, { childName }, { "{{destPath}}/{{childName}}" });
			collectBundleEntry(srcPath: childSrc, destPath: childDest, dests: dests, payloads: payloads);
		}
	}

	local Function of String is injectCliMetadata(String is rawJson, String is appName, String is appVersion, String is appDescription){
		if { rawJson:trim() == '' } then { return rawJson; }
		local Map of Any is root: Json:parseObjectText(text: rawJson);
		local String is finalName: if({ appName != '' }, { appName }, { Json:getString(obj: root, key: 'name') });
		local String is finalVer: if({ appVersion != '' }, { appVersion }, { Json:getString(obj: root, key: 'version') });
		local String is finalDesc: if({ appDescription != '' }, { appDescription }, { Json:getString(obj: root, key: 'description') });
		local String is usage: Json:getString(obj: root, key: 'usage');
		local Array of Any is optsArr: Json:getArray(obj: root, key: 'options');

		local String is out: '{"name":"' . Json:escapeString(str: finalName) . '"'
			. ',"version":"' . Json:escapeString(str: finalVer) . '"'
			. ',"description":"' . Json:escapeString(str: finalDesc) . '"';
		if { usage != '' } then {
			out: out . ',"usage":"' . Json:escapeString(str: usage) . '"';
		}
		out: out . ',"options":[';
		local Array of String is optParts: Array();
		times optsArr:length() { (Int is oi)
			if { oi > 0 } then { optParts:add(item: ','); }
			local Map of Any is o: Json:getObjectAt(arr: optsArr, index: oi);
			local String is oShort: Json:getString(obj: o, key: 'short');
			local String is oLong: Json:getString(obj: o, key: 'long');
			local String is oType: Json:getString(obj: o, key: 'type', default: 'string');
			local String is oDef: Json:getString(obj: o, key: 'default');
			local String is oArg: Json:getString(obj: o, key: 'arg');
			local String is oDesc: Json:getString(obj: o, key: 'description');
			local Boolean is oReq: Json:getBool(obj: o, key: 'required', default: false);
			optParts:add(item: '{"short":"' . Json:escapeString(str: oShort) . '"'
				. ',"long":"' . Json:escapeString(str: oLong) . '"'
				. ',"type":"' . Json:escapeString(str: oType) . '"'
				. ',"default":"' . Json:escapeString(str: oDef) . '"'
				. ',"arg":"' . Json:escapeString(str: oArg) . '"'
				. ',"description":"' . Json:escapeString(str: oDesc) . '"'
				. ',"required":' . if({ oReq }, { 'true' }, { 'false' }) . '}');
		}
		return out . optParts:join(separator: '') . ']}';
	}

	## Packs configured assets, auto-discovered `cli.json`, and build flags into a SPECBNDL blob.
	Function of String is buildBundleBlob(
		String is configDir,
		Array is bundledCfg,
		String is appName,
		String is appVersion,
		String is appDescription,
		Boolean is physicalPixelDimensions,
		CleoSection is bSec
	){
		local Array of String is dests: Array();
		local Array of String is payloads: Array();
		local Boolean is hasCliJson: false;
		times bundledCfg:length() { (Int is i)
			local Map is entry: Json:getObjectAt(arr: bundledCfg, index: i);
			local String is src: Json:getString(obj: entry, key: 'src', default: Json:getString(obj: entry, key: 'source'));
			local String is dest: Json:getString(obj: entry, key: 'dest', default: Json:getString(obj: entry, key: 'destination', default: src));
			if { src != '' } then {
				local String is resolvedSrc: paths:resolvePath(baseDir: configDir, relPath: src);
				local Int is before: dests:length();
				collectBundleEntry(srcPath: resolvedSrc, destPath: dest, dests: dests, payloads: payloads);
				if { dests:length() == before } then {
					bSec:addLine(text: "Bundle path not found: {{resolvedSrc}}", color: CleoColor:ansi(code: 203), rightText: '✖ FAILED');
					Process:exit(status: 1);
				}
				if { dest == 'cli.json' || dest:endsWith(suffix: '/cli.json') } then { hasCliJson: true; }
			}
		}
		if { !hasCliJson } then {
			local String is autoCli: paths:resolvePath(baseDir: configDir, relPath: 'cli.json');
			if { fileExists(path: autoCli) } then {
				collectBundleEntry(srcPath: autoCli, destPath: 'cli.json', dests: dests, payloads: payloads);
			}
		}
		if { physicalPixelDimensions } then {
			dests:add(item: '.specbuild/config.json');
			payloads:add(item: '{"physicalPixelDimensions":true}');
		}
		if { dests:length() == 0 } then { return ''; }
		times dests:length() { (Int is pi)
			local String is dPath: dests:get(index: pi, default: '');
			if { dPath == 'cli.json' || dPath:endsWith(suffix: '/cli.json') } then {
				local String is updated: injectCliMetadata(
					rawJson: payloads:get(index: pi, default: ''),
					appName: appName,
					appVersion: appVersion,
					appDescription: appDescription
				);
				payloads:set(index: pi, item: updated);
			}
		}
		local String is blob: Bundle(autoLoad: false):pack(destPaths: dests, payloads: payloads);
		bSec:addLine(text: "Bundled {{dests:length()}} asset(s)", color: CleoColor:ansi(code: 250), rightText: 'SPECBNDL');
		return blob;
	}

	## Appends [blob] onto the compiled binary at [output].
	Function is appendBundleBlob(String is output, String is blob, CleoSection is bSec){
		if { blob == '' } then { return; }
		if { !File:fileAppendResult(path: output, content: blob):isOk() } then {
			bSec:addLine(text: "Failed to append bundle to {{output}}", color: CleoColor:ansi(code: 203), rightText: '✖ FAILED');
			Process:exit(status: 1);
		}
	}
}
