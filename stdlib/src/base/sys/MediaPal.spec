#! Package base:sys
#! Pure-Spec `base:sys` dispatcher over registered third-party media backends using `DynLib`.

Class is MediaPal{
	replace [String] is namespace: ['base', 'sys'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'sys', [CStructBuf, as DynLib(), as Mem()]],
		['base', 'sysinternal', Media]
	];

	# SpecMediaBackend struct layout (10 x 8-byte pointers = 80 bytes):
	# 0: name, 8: codecs_fn, 16: supports_fn, 24: decode_image_fn, 32: free_fn,
	# 40: stream_open_fn, 48: stream_seek_fn, 56: stream_read_audio_fn,
	# 64: stream_read_video_fn, 72: stream_close_fn

	local Function of Int is findBackend(String is lib){
		local Int is count: base:sysinternal:Media:pal_media_backend_count();
		if { count <= 0 || lib == '' } then { return 0; }
		local Int is basePtr: base:sysinternal:Media:pal_media_backends_ptr();
		if { basePtr == 0 } then { return 0; }
		local Int is i: 0;
		while { i < count } {
			local Int is entry: basePtr + i * 80;
			local Int is nmPtr: Mem:loadI64(ptr: entry, byteOffset: 0);
			if { nmPtr != 0 } then {
				local Int is nmLen: Mem:cstrLen(cstrAddr: nmPtr);
				if { Mem:strFromBytes(srcAddr: nmPtr, len: nmLen) == lib } then {
					return entry;
				}
			}
			i++;
		}
		return 0;
	}

	## Sets the extracted shared-library directory path for dynamic media backends.
	Function is setLibsDir(String is dir){
		local Int is dirPtr: CStructBuf:allocCStr(s: dir);
		if { dirPtr != 0 } then {
			base:sysinternal:Media:pal_media_set_libs_dir(dir_ptr: dirPtr);
			Mem:free(ptr: dirPtr);
		}
	}

	## Returns newline-separated names of registered third-party media libraries.
	Function of String is loadedLibsRaw(){
		local Int is count: base:sysinternal:Media:pal_media_backend_count();
		if { count <= 0 } then { return ''; }
		local Int is basePtr: base:sysinternal:Media:pal_media_backends_ptr();
		if { basePtr == 0 } then { return ''; }
		local Array of String is names: Array();
		times count { (Int is i)
			local Int is nmPtr: Mem:loadI64(ptr: basePtr + i * 80, byteOffset: 0);
			if { nmPtr != 0 } then {
				names:add(item: Mem:strFromBytes(srcAddr: nmPtr, len: Mem:cstrLen(cstrAddr: nmPtr)));
			}
		}
		return names:join(separator: "\n");
	}

	## Returns newline-separated codec names for [lib] and [kind].
	Function of String is codecsRaw(String is lib, String is kind){
		local Int is entry: findBackend(lib: lib);
		if { entry == 0 } then { return ''; }
		local Int is fnPtr: Mem:loadI64(ptr: entry, byteOffset: 8);
		if { fnPtr == 0 } then { return ''; }
		local Int is kindPtr: CStructBuf:allocCStr(s: kind);
		if { kindPtr == 0 } then { return ''; }
		local Int is resPtr: DynLib:callI64_1(fnPtr: fnPtr, a0: kindPtr);
		Mem:free(ptr: kindPtr);
		if { resPtr == 0 } then { return ''; }
		return Mem:strFromBytes(srcAddr: resPtr, len: Mem:cstrLen(cstrAddr: resPtr));
	}

	## Returns bitmask (`1`=image, `2`=audio, `4`=video) if [lib] can decode [path].
	Function of Int is supportsFile(String is lib, String is path){
		local Int is entry: findBackend(lib: lib);
		if { entry == 0 } then { return 0; }
		local Int is fnPtr: Mem:loadI64(ptr: entry, byteOffset: 16);
		if { fnPtr == 0 } then { return 0; }
		local Int is pathPtr: CStructBuf:allocCStr(s: path);
		if { pathPtr == 0 } then { return 0; }
		local Int is res: DynLib:callI32_1(fnPtr: fnPtr, a0: pathPtr);
		Mem:free(ptr: pathPtr);
		return res;
	}

	## Decodes image at [path] via [lib], returning `[argbPtr, width, height]` or empty `Array()`.
	Function of Array of Int is decodeImage(String is lib, String is path){
		local Array of Int is out: Array();
		local Int is entry: findBackend(lib: lib);
		if { entry == 0 } then { return out; }
		local Int is fnPtr: Mem:loadI64(ptr: entry, byteOffset: 24);
		if { fnPtr == 0 } then { return out; }
		local Int is pathPtr: CStructBuf:allocCStr(s: path);
		local CStructBuf is tmp: (bytes: 16);
		if { pathPtr != 0 && tmp:addr() != 0 } then {
			local Int is baseAddr: tmp:addr();
			local Int is ok: DynLib:callI32_4(fnPtr: fnPtr, a0: pathPtr, a1: baseAddr, a2: baseAddr + 8, a3: baseAddr + 12);
			local Int is argb: tmp:getI64(offset: 0);
			local Int is w: tmp:getS32(offset: 8);
			local Int is h: tmp:getS32(offset: 12);
			if { ok != 0 && argb != 0 && w > 0 && h > 0 } then {
				out:add(item: argb);
				out:add(item: w);
				out:add(item: h);
			}
		}
		if { pathPtr != 0 } then { Mem:free(ptr: pathPtr); }
		tmp:free();
		return out;
	}

	## Frees native buffer [ptr] allocated by [lib].
	Function is freeNative(String is lib, Int is ptr){
		if { ptr == 0 } then { return; }
		local Int is entry: findBackend(lib: lib);
		local Int is fnPtr: if({ entry != 0 }, { Mem:loadI64(ptr: entry, byteOffset: 32) }, { 0 });
		if { fnPtr != 0 } then {
			DynLib:callVoid_1(fnPtr: fnPtr, a0: ptr);
		} else {
			Mem:free(ptr: ptr);
		}
	}

	## Opens a stream at [path] via [lib], returning `[handle, hasAudio, hasVideo, sr, ch, w, h, durMs]` or empty `Array()`.
	Function of Array of Int is streamOpen(String is lib, String is path){
		local Array of Int is out: Array();
		local Int is entry: findBackend(lib: lib);
		if { entry == 0 } then { return out; }
		local Int is fnPtr: Mem:loadI64(ptr: entry, byteOffset: 40);
		if { fnPtr == 0 } then { return out; }
		local Int is pathPtr: CStructBuf:allocCStr(s: path);
		local CStructBuf is tmp: (bytes: 32);
		if { pathPtr != 0 && tmp:addr() != 0 } then {
			local Int is b: tmp:addr();
			local Int is h: DynLib:callI64_8(
				fnPtr: fnPtr, a0: pathPtr, a1: b, a2: b + 4, a3: b + 8, a4: b + 12, a5: b + 16, a6: b + 20, a7: b + 24
			);
			if { h != 0 } then {
				out:add(item: h);
				out:add(item: tmp:getS32(offset: 0));
				out:add(item: tmp:getS32(offset: 4));
				out:add(item: tmp:getS32(offset: 8));
				out:add(item: tmp:getS32(offset: 12));
				out:add(item: tmp:getS32(offset: 16));
				out:add(item: tmp:getS32(offset: 20));
				out:add(item: tmp:getI64(offset: 24));
			}
		}
		if { pathPtr != 0 } then { Mem:free(ptr: pathPtr); }
		tmp:free();
		return out;
	}

	## Seeks stream [handle] in [lib] to [posMs].
	Function of Boolean is streamSeek(String is lib, Int is handle, Int is posMs){
		if { handle == 0 } then { return false; }
		local Int is entry: findBackend(lib: lib);
		if { entry == 0 } then { return false; }
		local Int is fnPtr: Mem:loadI64(ptr: entry, byteOffset: 48);
		if { fnPtr == 0 } then { return false; }
		return DynLib:callI32_2(fnPtr: fnPtr, a0: handle, a1: posMs) != 0;
	}

	## Reads up to [maxBytes] S16LE PCM into [pcmPtr] from [handle] in [lib].
	Function of Int is streamReadAudio(String is lib, Int is handle, Int is pcmPtr, Int is maxBytes, Int is ptsOutPtr){
		if { handle == 0 || pcmPtr == 0 || maxBytes <= 0 } then { return -1; }
		local Int is entry: findBackend(lib: lib);
		if { entry == 0 } then { return -1; }
		local Int is fnPtr: Mem:loadI64(ptr: entry, byteOffset: 56);
		if { fnPtr == 0 } then { return -1; }
		return DynLib:callI32_4(fnPtr: fnPtr, a0: handle, a1: pcmPtr, a2: maxBytes, a3: ptsOutPtr);
	}

	## Reads the next ARGB32 video frame into [argbPtr] ([w] x [h]) from [handle] in [lib].
	Function of Int is streamReadVideo(String is lib, Int is handle, Int is argbPtr, Int is w, Int is h, Int is ptsOutPtr){
		if { handle == 0 || argbPtr == 0 || w <= 0 || h <= 0 } then { return -1; }
		local Int is entry: findBackend(lib: lib);
		if { entry == 0 } then { return -1; }
		local Int is fnPtr: Mem:loadI64(ptr: entry, byteOffset: 64);
		if { fnPtr == 0 } then { return -1; }
		return DynLib:callI32_5(fnPtr: fnPtr, a0: handle, a1: argbPtr, a2: w, a3: h, a4: ptsOutPtr);
	}

	## Closes stream [handle] in [lib].
	Function is streamClose(String is lib, Int is handle){
		if { handle == 0 } then { return; }
		local Int is entry: findBackend(lib: lib);
		if { entry == 0 } then { return; }
		local Int is fnPtr: Mem:loadI64(ptr: entry, byteOffset: 72);
		if { fnPtr != 0 } then {
			DynLib:callVoid_1(fnPtr: fnPtr, a0: handle);
		}
	}
}
