#! Package specbuild:coordinator
#! Packs SPECBNDL binary asset bundles and injects build manifest metadata into `cli.json`.

Class is AssetBundler{
	replace [String] is namespace: ['specbuild', 'coordinator'];

	merge [[String]] is using: [
		['base', 'data', [JsonMapOptions, JsonMapper]],
		['base', 'struct', Array],
		['base', 'sys', [Bundle, DateTime]],
		['base', 'sys', as Dir()],
		['base', 'sys', as File()],
		['base', 'sys', as Process()],
		['specbuild', 'model', BundledAsset],
		['specbuild', 'util', [BuildPaths, IBuildReporter]]
	];

	BuildPaths is paths: ();
	String is errorMessage: '';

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

	local Function of String is injectCliMetadata(String is rawJson, String is appName, String is appVersion, String is appDescription, String is appBackend: ''){
		if { rawJson:trim() == '' } then { return rawJson; }
		local CliMetaDoc is doc: ();
		local JsonMapper is mapper: ();
		if { !mapper:deserializeInto(text: rawJson, target: doc, options: JsonMapOptions(strict: false)):isOk() } then {
			return rawJson;
		}
		if { appName != '' } then { doc:name: appName; }
		if { appVersion != '' } then { doc:version: appVersion; }
		if { appDescription != '' } then { doc:description: appDescription; }
		if { appBackend != '' } then { doc:backend: appBackend; }
		return mapper:serialize(source: doc);
	}

	## Packs configured assets, auto-discovered `cli.json`, build metadata (`.specbuild/config.json`),
	## and app icon (`.specbuild/app-icon.svg`) into a SPECBNDL blob.
	Function of String is buildBundleBlob(
		String is configDir,
		Array of BundledAsset is bundledCfg,
		String is appName,
		String is appDisplayName: '',
		String is appVersion: '',
		String is appDescription: '',
		String is appCategory: '',
		String is appIcon: '',
		Boolean is physicalPixelDimensions: false,
		String is appBackend: '',
		IBuildReporter is reporter
	){
		errorMessage: '';
		local Array of String is dests: Array();
		local Array of String is payloads: Array();
		local Boolean is hasCliJson: false;
		times bundledCfg:length() { (Int is i)
			local BundledAsset is entry: bundledCfg:get(index: i);
			local String is src: entry:src;
			local String is dest: if({ entry:dest != '' }, { entry:dest }, { src });
			if { src != '' } then {
				local String is resolvedSrc: paths:resolvePath(baseDir: configDir, relPath: src);
				if { !File:fileExists(path: resolvedSrc) && !Dir:isDir(path: resolvedSrc) && (File:fileExists(path: src) || Dir:isDir(path: src)) } then {
					resolvedSrc: src;
				}
				local Int is before: dests:length();
				collectBundleEntry(srcPath: resolvedSrc, destPath: dest, dests: dests, payloads: payloads);
				if { dests:length() == before } then {
					errorMessage: "Bundle path not found: {{resolvedSrc}}";
					return '';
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
		if { appIcon != '' && appIcon:toLower():endsWith(suffix: '.svg') } then {
			local String is resolvedIcon: paths:resolvePath(baseDir: configDir, relPath: appIcon);
			if { !File:fileExists(path: resolvedIcon) && File:fileExists(path: appIcon) } then {
				resolvedIcon: appIcon;
			}
			if { File:fileExists(path: resolvedIcon) } then {
				dests:add(item: '.specbuild/app-icon.svg');
				payloads:add(item: File:fileReadResult(path: resolvedIcon):unwrapOr(default: ''));
			}
		}
		local BuildConfigDoc is cfgDoc: (
			name: appName,
			displayName: appDisplayName,
			version: appVersion,
			description: appDescription,
			category: appCategory,
			icon: appIcon,
			physicalPixelDimensions: physicalPixelDimensions,
			buildTimestamp: DateTime():utcNow():getEpochSec(),
			backend: appBackend
		);
		dests:add(item: '.specbuild/config.json');
		payloads:add(item: JsonMapper():serialize(source: cfgDoc));
		if { dests:length() == 0 } then { return ''; }
		times dests:length() { (Int is pi)
			local String is dPath: dests:get(index: pi, default: '');
			if { dPath == 'cli.json' || dPath:endsWith(suffix: '/cli.json') } then {
				local String is updated: injectCliMetadata(
					rawJson: payloads:get(index: pi, default: ''),
					appName: appName,
					appVersion: appVersion,
					appDescription: appDescription,
					appBackend: appBackend
				);
				payloads:set(index: pi, item: updated);
			}
		}
		local Int is totalAssets: dests:length();
		times totalAssets { (Int is ai)
			local String is d: dests:get(index: ai, default: '');
			local String is p: payloads:get(index: ai, default: '');
			reporter:assetBundled(src: d, dest: d, bytes: p:length(), index: ai + 1, total: totalAssets);
		}
		local String is blob: Bundle(autoLoad: false):pack(destPaths: dests, payloads: payloads);
		reporter:substep(label: "Bundled {{totalAssets}} asset(s)", detail: 'SPECBNDL');
		return blob;
	}

	## Appends [blob] onto the compiled binary at [output]. Returns `true` on success.
	Function of Boolean is appendBundleBlob(String is output, String is blob, IBuildReporter is reporter){
		if { blob == '' } then { return true; }
		if { !File:fileAppendResult(path: output, content: blob):isOk() } then {
			errorMessage: "Failed to append bundle to {{output}}";
			return false;
		}
		Bundle:stampElfHeader(path: output);
		return true;
	}
}

Class of JsonModel is CliMetaOption{
	replace [String] is namespace: ['specbuild', 'coordinator'];

	merge [[String]] is using: [
		['base', 'data', JsonModel],
		['base', 'struct', Map]
	];

	String is shortFlag: '';
	String is longFlag: '';
	String is type: 'string';
	String is defaultVal: '';
	String is arg: '';
	String is description: '';
	Boolean is required: false;

	replace Function of Map of String is jsonFieldNames(){
		local Map of String is m: Map();
		m:set(key: 'shortFlag', value: 'short');
		m:set(key: 'longFlag', value: 'long');
		m:set(key: 'defaultVal', value: 'default');
		return m;
	}
}

Class is CliMetaDoc{
	replace [String] is namespace: ['specbuild', 'coordinator'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['specbuild', 'coordinator', CliMetaOption]
	];

	String is name: '';
	String is version: '';
	String is description: '';
	String is backend: '';
	String is usage: '';
	Array of CliMetaOption is options: Array();
}

Class of JsonModel is BuildConfigDoc{
	replace [String] is namespace: ['specbuild', 'coordinator'];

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
