#! Package base:tooling:build
#! Programmatic build/clean runner for `specbuild` manifests usable by both CLI and IDE frontends.

Class is BuildRunner{
	replace [String] is namespace: ['base', 'tooling', 'build'];

	merge [[String]] is using: [
		['base', 'data', as Json()],
		['base', 'struct', [Array, Map]],
		['base', 'sys', Bundle],
		['base', 'sys', as Dir()],
		['base', 'sys', as File()],
		['base', 'sys', as Process()],
		['base', 'tooling', 'build', [BuildManifest, BuildResult]]
	];

	local Function of String is resolveCompiler(BuildManifest is m, String is compilerOverride){
		if({ compilerOverride != '' }, { return compilerOverride; });
		if({ m:compiler != '' }, { return m:resolvePath(relPath: m:compiler); });
		if({ File:fileExists(path: 'bin/spec') }, { return 'bin/spec'; });
		return 'spec';
	}

	local Function is collectBundleEntry(String is srcPath, String is destPath, Array of String is dests, Array of String is payloads){
		if({ Dir:isDirectory(path: srcPath) }, {
			local Array of String is entries: Dir:list(path: srcPath);
			times(count: entries:length(), worker: local Function(Int is i){
				local String is name: entries:get(index: i);
				if({ name != '.' && name != '..' }, {
					collectBundleEntry(srcPath: "{{srcPath}}/{{name}}", destPath: "{{destPath}}/{{name}}", dests: dests, payloads: payloads);
				});
			});
			return;
		});
		if({ File:fileExists(path: srcPath) }, {
			dests:add(item: destPath);
			payloads:add(item: File:fileRead(path: srcPath, default: '', onSuccess: {}, onError: {}));
		});
	}

	## Compiles and bundles the project described by [manifestPath], returning a [BuildResult].
	Function of BuildResult is build(
		String is manifestPath,
		String is compilerOverride: '',
		Boolean is debug: false,
		Boolean is quiet: false
	){
		local BuildResult is res: BuildResult();
		local BuildManifest is m: BuildManifest():load(path: manifestPath);
		res:manifest: m;
		if({ !m:ok }, {
			res:exitCode: 1;
			res:errorMessage: m:errorMessage;
			return res;
		});

		local String is resolvedSource: m:resolvePath(relPath: m:source);
		local String is outPath: m:resolvePath(relPath: m:output);
		res:outputPath: outPath;

		local Array of String is args: Array();
		if({ quiet }, { args:add(item: '--quiet'); });
		if({ debug }, { args:add(item: '--debug'); });
		times(count: m:flags:length(), worker: local Function(Int is i){
			args:add(item: m:flags:get(index: i));
		});
		times(count: m:sourceDirs:length(), worker: local Function(Int is i){
			args:add(item: '-s');
			args:add(item: m:resolvePath(relPath: m:sourceDirs:get(index: i)));
		});
		args:add(item: '-i');
		args:add(item: resolvedSource);
		args:add(item: '-o');
		args:add(item: outPath);

		local String is compilerBin: resolveCompiler(m: m, compilerOverride: compilerOverride);
		local Int is code: Process:execute(command: compilerBin, args: args);
		res:exitCode: code;
		if({ code != 0 }, {
			res:errorMessage: "Compiler exited with code {{code}}";
			return res;
		});

		local Array of String is dests: Array();
		local Array of String is payloads: Array();
		times(count: m:bundled:length(), worker: local Function(Int is i){
			local Map of String to Any is entry: Json:getObjectAt(arr: m:bundled, index: i);
			local String is src: Json:getString(obj: entry, key: 'src', default: Json:getString(obj: entry, key: 'source', default: ''));
			local String is dest: Json:getString(obj: entry, key: 'dest', default: Json:getString(obj: entry, key: 'destination', default: src));
			if({ src != '' }, {
				collectBundleEntry(srcPath: m:resolvePath(relPath: src), destPath: dest, dests: dests, payloads: payloads);
			});
		});
		if({ m:physicalPixelDimensions }, {
			dests:add(item: '.specbuild/config.json');
			payloads:add(item: '{"physicalPixelDimensions":true}');
		});
		if({ dests:length() > 0 }, {
			local String is blob: Bundle(autoLoad: false):pack(destPaths: dests, payloads: payloads);
			if({ !File:fileAppend(path: outPath, content: blob, onSuccess: {}, onError: {}) }, {
				res:exitCode: 1;
				res:errorMessage: "Failed to append SPECBNDL to '{{outPath}}'";
				return res;
			});
			res:bundledCount: dests:length();
		});

		res:ok: true;
		return res;
	}

	## Removes the built output binary for [manifestPath]. Returns `true` if a file was removed.
	Function of Boolean is clean(String is manifestPath){
		local BuildManifest is m: BuildManifest():load(path: manifestPath);
		if({ !m:ok }, { return false; });
		local String is outPath: m:resolvePath(relPath: m:output);
		if({ File:fileExists(path: outPath) }, {
			return File:fileDelete(path: outPath, onSuccess: {}, onError: {});
		});
		return false;
	}
}
