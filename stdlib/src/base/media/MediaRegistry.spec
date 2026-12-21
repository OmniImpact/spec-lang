#! Package base:media
#! Pure-Spec registry for pluggable [MediaBackend] implementations and bundled native library paths.

Class is MediaRegistry{
	replace [String] is namespace: ['base', 'media'];

	merge [[String]] is using: [
		['base', 'fabric', PixelCanvas],
		['base', 'media', [
			MediaAudioChunk, MediaBackend, MediaCapabilities, MediaCodecKind,
			MediaDecodedImage, MediaFrameStatus, MediaRegistryState, MediaStreamInfo, MediaVideoResult
		]],
		['base', 'struct', [Array, List]],
		['base', 'sys', [Bundle, MediaPal, as Dir(), as File(), as Mem(), as Uri()]]
	];

	held MediaRegistry is shared: ();

	local ||MediaRegistryState|| is state: MediaRegistryState();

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

	local Function of String is kindToLegacyString(MediaCodecKind is kind){
		if { kind == MediaCodecKind:IMAGE } then { return 'image'; }
		if { kind == MediaCodecKind:AUDIO } then { return 'audio'; }
		return 'video';
	}

	local Function of MediaCodecKind is legacyStringToKind(String is kind){
		if { kind == 'image' } then { return MediaCodecKind:IMAGE; }
		if { kind == 'audio' } then { return MediaCodecKind:AUDIO; }
		return MediaCodecKind:VIDEO;
	}

	local Function of String is extractBundledLibs(String is appName){
		local Bundle is b: ();
		if { !b:isBundled() } then { return ''; }
		local Array of String is entries: b:list(prefix: 'libs/');
		if { entries:length() == 0 } then { return ''; }
		local String is cfgDir: Uri:appConfigDir(appName: appName);
		if { cfgDir == '' } then { return ''; }
		local String is dir: "{{cfgDir}}/libs";
		Dir:makeDirAll(path: dir);
		times entries:length() { (Int is i)
			local String is key: entries:get(index: i);
			local String is rel: key:substring(start: 5, end: key:length());
			if { rel != '' && !rel:startsWith(prefix: '.') } then {
				local String is dstPath: "{{dir}}/{{rel}}";
				local String is payload: b:readText(path: key, default: '');
				if { payload:byteLength() > 0 && (!File:fileExists(path: dstPath) || Dir:fileSize(path: dstPath) != payload:byteLength()) } then {
					File:fileWrite(path: dstPath, content: payload);
				}
			}
		}
		return dir;
	}

	## Registers [backend] in this registry, replacing any existing backend with the same name.
	Function is register(MediaBackend is backend){
		local String is name: backend:backendName();
		if { name == '' } then { return; }
		state:with(action: { (MediaRegistryState is st)
			local Int is i: 0;
			local Boolean is replaced: false;
			while { i < st:backends:length() && !replaced } {
				if { st:backends:get(index: i):backendName() == name } then {
					st:backends:set(index: i, item: backend);
					replaced: true;
				}
				i++;
			}
			if { !replaced } then {
				st:backends:push(item: backend);
			}
		});
	}

	## Removes any registered backend named [name].
	Function is unregister(String is name){
		if { name == '' } then { return; }
		state:with(action: { (MediaRegistryState is st)
			local [MediaBackend] is kept: [];
			each st:backends { (MediaBackend is b)
				if { b:backendName() != name } then {
					kept:push(item: b);
				}
			}
			st:backends: kept;
		});
	}

	## Clears all registered [MediaBackend] instances.
	Function is clear(){
		state:with(action: { (MediaRegistryState is st)
			st:backends: [];
		});
	}

	## Returns `true` when a [MediaBackend] named [name] is registered.
	Function of Boolean is hasBackend(String is name){
		if { name == '' } then { return false; }
		local Boolean is found: false;
		state:with(action: { (MediaRegistryState is st)
			each st:backends { (MediaBackend is b)
				if { b:backendName() == name } then { found: true; }
			}
		});
		return found;
	}

	## Returns a snapshot list of all registered [MediaBackend] instances in registration order.
	Function of [MediaBackend] is registeredBackends(){
		local [MediaBackend] is out: [];
		state:with(action: { (MediaRegistryState is st)
			each st:backends { (MediaBackend is b)
				out:push(item: b);
			}
		});
		return out;
	}

	## Sets the native shared-library search directory for dynamic media backends.
	Function is setLibsDir(String is dir){
		state:with(action: { (MediaRegistryState is st)
			st:libsDir: dir;
		});
		if { dir != '' } then {
			MediaPal():setLibsDir(dir: dir);
		}
	}

	## Returns the configured or extracted native shared-library directory path.
	Function of String is libsDir(){
		local String is dir: '';
		state:with(action: { (MediaRegistryState is st)
			dir: st:libsDir;
		});
		return dir;
	}

	## Extracts any bundled shared libraries from `SPECBNDL` `libs/` into the app config directory,
	## or falls back to a sidecar `libs/` directory placed next to the executable.
	Function is ensureBundledLibsExtracted(String is appName: 'specmedia'){
		local Boolean is already: false;
		state:with(action: { (MediaRegistryState is st)
			already: st:libsExtracted;
			st:libsExtracted: true;
		});
		if { already } then { return; }
		local String is dir: extractBundledLibs(appName: appName);
		if { dir != '' } then {
			setLibsDir(dir: dir);
			return;
		}
		local String is exeDir: Dir:exeDir();
		if { exeDir != '' } then {
			local String is sidecarDir: "{{exeDir}}/libs";
			if { Dir:isDir(path: sidecarDir) } then {
				setLibsDir(dir: sidecarDir);
			}
		}
	}

	## Returns the names of registered (and any legacy C-registered) media libraries.
	Function of Array of String is loadedLibraries(String is appName: 'specmedia'){
		ensureBundledLibsExtracted(appName: appName);
		local Array of String is out: Array();
		local [MediaBackend] is reg: registeredBackends();
		each reg { (MediaBackend is b)
			out:add(item: b:backendName());
		}
		local Array of String is legacy: splitNonEmptyLines(raw: MediaPal():loadedLibsRaw());
		each legacy { (String is nm)
			if { !hasBackend(name: nm) } then {
				out:add(item: nm);
			}
		}
		return out;
	}

	## Returns supported codec names for [lib] and typed [kind].
	Function of Array of String is supportedCodecs(String is lib, MediaCodecKind is kind, String is appName: 'specmedia'){
		ensureBundledLibsExtracted(appName: appName);
		local [MediaBackend] is reg: registeredBackends();
		local Int is i: 0;
		while { i < reg:length() } {
			local MediaBackend is b: reg:get(index: i);
			if { b:backendName() == lib } then {
				local Array of String is out: Array();
				local [String] is codecs: b:listCodecs(kind: kind);
				local Int is ci: 0;
				while { ci < codecs:length() } {
					out:add(item: codecs:get(index: ci));
					ci++;
				}
				return out;
			}
			i++;
		}
		return splitNonEmptyLines(raw: MediaPal():codecsRaw(lib: lib, kind: kindToLegacyString(kind: kind)));
	}

	## Legacy overload accepting string [kind] (`'audio'`, `'video'`, or `'image'`).
	Function of Array of String is supportedCodecs(String is lib, String is kind, String is appName: 'specmedia'){
		return supportedCodecs(lib: lib, kind: legacyStringToKind(kind: kind), appName: appName);
	}

	## Probes [path] via [lib] and returns typed [MediaCapabilities].
	Function of MediaCapabilities is probeFile(String is lib, String is path, String is appName: 'specmedia'){
		ensureBundledLibsExtracted(appName: appName);
		local [MediaBackend] is reg: registeredBackends();
		local Int is i: 0;
		while { i < reg:length() } {
			local MediaBackend is b: reg:get(index: i);
			if { b:backendName() == lib } then {
				return b:probeFile(path: path);
			}
			i++;
		}
		local Int is mask: MediaPal():supportsFile(lib: lib, path: path);
		return MediaCapabilities(
			image: (mask & 1) != 0,
			audio: (mask & 2) != 0,
			video: (mask & 4) != 0
		);
	}

	## Legacy bitmask helper (`1`=image, `2`=audio, `4`=video); prefer [probeFile].
	Function of Int is supportsFile(String is lib, String is path, String is appName: 'specmedia'){
		local MediaCapabilities is caps: probeFile(lib: lib, path: path, appName: appName);
		local Int is mask: 0;
		if { caps:image } then { mask: mask | 1; }
		if { caps:audio } then { mask: mask | 2; }
		if { caps:video } then { mask: mask | 4; }
		return mask;
	}

	## Decodes raster image [path] via [lib] into an owned [PixelCanvas] wrapped in [MediaDecodedImage].
	Function of MediaDecodedImage is decodeImage(String is lib, String is path, String is appName: 'specmedia'){
		ensureBundledLibsExtracted(appName: appName);
		local [MediaBackend] is reg: registeredBackends();
		local Int is i: 0;
		while { i < reg:length() } {
			local MediaBackend is b: reg:get(index: i);
			if { b:backendName() == lib } then {
				return b:decodeImage(path: path);
			}
			i++;
		}
		local Array of Int is info: MediaPal():decodeImage(lib: lib, path: path);
		if { info:length() < 3 } then { return MediaDecodedImage(); }
		local Int is argbPtr: info:get(index: 0);
		local Int is w: info:get(index: 1);
		local Int is h: info:get(index: 2);
		local MediaDecodedImage is out: ();
		if { argbPtr != 0 && w > 0 && h > 0 } then {
			local PixelCanvas is c: (width: w, height: h);
			if { c:pixelsAddr() != 0 } then {
				Mem:copy(dst: c:pixelsAddr(), src: argbPtr, bytes: w * h * 4);
				out:canvas: c;
				out:width: w;
				out:height: h;
				out:valid: true;
			} else {
				c:dispose();
			}
			MediaPal():freeNative(lib: lib, ptr: argbPtr);
		}
		return out;
	}

	## Opens an audio/video stream at [path] via [lib].
	Function of MediaStreamInfo is streamOpen(String is lib, String is path, String is appName: 'specmedia'){
		ensureBundledLibsExtracted(appName: appName);
		local [MediaBackend] is reg: registeredBackends();
		local Int is i: 0;
		while { i < reg:length() } {
			local MediaBackend is b: reg:get(index: i);
			if { b:backendName() == lib } then {
				return b:streamOpen(path: path);
			}
			i++;
		}
		local Array of Int is info: MediaPal():streamOpen(lib: lib, path: path);
		if { info:length() < 8 } then { return MediaStreamInfo(); }
		return MediaStreamInfo(
			handle: info:get(index: 0),
			hasAudio: info:get(index: 1) != 0,
			hasVideo: info:get(index: 2) != 0,
			hwAccel: (info:get(index: 2) & 2) != 0,
			sampleRate: info:get(index: 3),
			channels: info:get(index: 4),
			width: info:get(index: 5),
			height: info:get(index: 6),
			durationMs: info:get(index: 7)
		);
	}

	## Seeks stream [handle] in [lib] to [posMs] milliseconds.
	Function of Boolean is streamSeek(String is lib, Int is handle, Int is posMs){
		if { handle == 0 } then { return false; }
		local [MediaBackend] is reg: registeredBackends();
		local Int is i: 0;
		while { i < reg:length() } {
			local MediaBackend is b: reg:get(index: i);
			if { b:backendName() == lib } then {
				return b:streamSeek(handle: handle, posMs: posMs);
			}
			i++;
		}
		return MediaPal():streamSeek(lib: lib, handle: handle, posMs: posMs);
	}

	## Reads up to [maxBytes] of S16LE PCM into [outPcm] from [handle] in [lib].
	Function of MediaAudioChunk is streamReadAudio(String is lib, Int is handle, List of Byte is outPcm, Int is maxBytes){
		if { handle == 0 || maxBytes <= 0 } then { return MediaAudioChunk(); }
		local [MediaBackend] is reg: registeredBackends();
		local Int is i: 0;
		while { i < reg:length() } {
			local MediaBackend is b: reg:get(index: i);
			if { b:backendName() == lib } then {
				return b:streamReadAudio(handle: handle, outPcm: outPcm, maxBytes: maxBytes);
			}
			i++;
		}
		local Int is pcmBuf: Mem:alloc(bytes: maxBytes);
		local Int is ptsBuf: Mem:alloc(bytes: 8);
		local MediaAudioChunk is chunk: ();
		if { pcmBuf != 0 && ptsBuf != 0 } then {
			Mem:storeI64(ptr: ptsBuf, byteOffset: 0, val: 0);
			local Int is n: MediaPal():streamReadAudio(lib: lib, handle: handle, pcmPtr: pcmBuf, maxBytes: maxBytes, ptsOutPtr: ptsBuf);
			chunk:bytesRead: n;
			if { n > 0 } then {
				chunk:ptsMs: Mem:loadI64(ptr: ptsBuf, byteOffset: 0);
				local Int is bi: 0;
				while { bi < n } {
					outPcm:push(item: Mem:loadByte(ptr: pcmBuf, byteOffset: bi) as Byte);
					bi++;
				}
			}
		}
		if { pcmBuf != 0 } then { Mem:free(ptr: pcmBuf); }
		if { ptsBuf != 0 } then { Mem:free(ptr: ptsBuf); }
		return chunk;
	}

	## Reads the next ARGB32 video frame into [dstCanvas] from [handle] in [lib].
	Function of MediaVideoResult is streamReadVideo(String is lib, Int is handle, PixelCanvas is dstCanvas){
		if { handle == 0 || dstCanvas:pixelsAddr() == 0 } then { return MediaVideoResult(); }
		local [MediaBackend] is reg: registeredBackends();
		local Int is i: 0;
		while { i < reg:length() } {
			local MediaBackend is b: reg:get(index: i);
			if { b:backendName() == lib } then {
				return b:streamReadVideo(handle: handle, dstCanvas: dstCanvas);
			}
			i++;
		}
		local Int is ptsBuf: Mem:alloc(bytes: 8);
		local MediaVideoResult is res: ();
		if { ptsBuf != 0 } then {
			Mem:storeI64(ptr: ptsBuf, byteOffset: 0, val: 0);
			local Int is r: MediaPal():streamReadVideo(
				lib: lib, handle: handle, argbPtr: dstCanvas:pixelsAddr(),
				w: dstCanvas:width, h: dstCanvas:height, ptsOutPtr: ptsBuf
			);
			if { r > 0 } then {
				res:status: MediaFrameStatus:FRAME;
				res:ptsMs: Mem:loadI64(ptr: ptsBuf, byteOffset: 0);
			} else if { r == 0 } then {
				res:status: MediaFrameStatus:EOF;
			}
			Mem:free(ptr: ptsBuf);
		}
		return res;
	}

	## Closes stream [handle] in [lib].
	Function is streamClose(String is lib, Int is handle){
		if { handle == 0 } then { return; }
		local [MediaBackend] is reg: registeredBackends();
		local Int is i: 0;
		while { i < reg:length() } {
			local MediaBackend is b: reg:get(index: i);
			if { b:backendName() == lib } then {
				b:streamClose(handle: handle);
				return;
			}
			i++;
		}
		MediaPal():streamClose(lib: lib, handle: handle);
	}
}
