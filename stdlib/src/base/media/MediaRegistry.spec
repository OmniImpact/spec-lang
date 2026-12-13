#! Package base:media
#! Discovers opt-in third-party media libraries linked at build time and extracts bundled native libs.

Class is MediaRegistry{
	replace [String] is namespace: ['base', 'media'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'sys', [Bundle, MediaPal, as Dir(), as File(), as Uri()]]
	];

	held MediaRegistry is shared: ();

	local Boolean is libsExtracted: false;

	local Function of Array of String is splitNonEmptyLines(String is raw){
		local Array of String is out: Array();
		if { raw == '' } then { return out; }
		local Array of String is lines: raw:split(delimiter: "\n");
		local Int is i: 0;
		while { i < lines:length() } {
			local String is line: lines:get(index: i):trim();
			if { line != '' } then { out:add(item: line); }
			i: i + 1;
		}
		return out;
	}

	## Extracts any bundled shared libraries from `SPECBNDL` `libs/` into the app config directory.
	Function is ensureBundledLibsExtracted(String is appName: 'specmedia'){
		if { libsExtracted } then { return; }
		libsExtracted: true;
		local Bundle is b: ();
		if { !b:isBundled() } then { return; }
		local Array of String is entries: b:list(prefix: 'libs/');
		if { entries:length() == 0 } then { return; }

		local String is cfgDir: Uri:appConfigDir(appName: appName);
		if { cfgDir == '' } then { return; }
		local String is libsDir: "{{cfgDir}}/libs";
		Dir:makeDirAll(path: libsDir);

		local Int is i: 0;
		while { i < entries:length() } {
			local String is key: entries:get(index: i);
			local String is rel: key:substring(start: 5, end: key:length());
			if { rel != '' && !rel:startsWith(prefix: '.') } then {
				local String is dstPath: "{{libsDir}}/{{rel}}";
				local String is payload: b:readText(path: key, default: '');
				if { payload:byteLength() > 0 } then {
					if { !File:fileExists(path: dstPath) || Dir:fileSize(path: dstPath) != payload:byteLength() } then {
						File:fileWrite(path: dstPath, content: payload);
					}
				}
			}
			i: i + 1;
		}
		MediaPal():setLibsDir(dir: libsDir);
	}

	## Returns the names of opt-in third-party media libraries linked into this binary.
	Function of Array of String is loadedLibraries(String is appName: 'specmedia'){
		ensureBundledLibsExtracted(appName: appName);
		return splitNonEmptyLines(raw: MediaPal():loadedLibsRaw());
	}

	## Returns supported codec names for [lib] and [kind] (`'audio'`, `'video'`, or `'image'`).
	Function of Array of String is supportedCodecs(String is lib, String is kind, String is appName: 'specmedia'){
		ensureBundledLibsExtracted(appName: appName);
		return splitNonEmptyLines(raw: MediaPal():codecsRaw(lib: lib, kind: kind));
	}

	## Returns bitmask (`1`=image, `2`=audio, `4`=video) if [lib] can decode [path].
	Function of Int is supportsFile(String is lib, String is path, String is appName: 'specmedia'){
		ensureBundledLibsExtracted(appName: appName);
		return MediaPal():supportsFile(lib: lib, path: path);
	}
}
