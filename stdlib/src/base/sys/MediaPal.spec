#! Package base:sys
#! Safe `base:sys` PAL wrapper over `base:sysinternal:Media` for third-party media discovery and decoding.

Class is MediaPal{
	replace [String] is namespace: ['base', 'sys'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'sys', as Mem()],
		['base', 'sysinternal', Media]
	];

	local Function of Int is allocCStr(String is s){
		local Int is len: s:byteLength();
		local Int is ptr: Mem:alloc(bytes: len + 1);
		if { ptr == 0 } then { return 0; }
		local Int is i: 0;
		while { i < len } {
			Mem:storeByte(ptr: ptr, byteOffset: i, val: s:byteAt(index: i, default: 0));
			i: i + 1;
		}
		Mem:storeByte(ptr: ptr, byteOffset: len, val: 0);
		return ptr;
	}

	## Sets the extracted shared-library directory path for dynamic media backends.
	Function is setLibsDir(String is dir){
		local Int is dirPtr: allocCStr(s: dir);
		if { dirPtr != 0 } then {
			base:sysinternal:Media:pal_media_set_libs_dir(dir_ptr: dirPtr);
			Mem:free(ptr: dirPtr);
		}
	}

	## Returns newline-separated names of registered third-party media libraries.
	Function of String is loadedLibsRaw(){
		local Int is cap: 4096;
		local Int is buf: Mem:alloc(bytes: cap);
		if { buf == 0 } then { return ''; }
		local Int is n: base:sysinternal:Media:pal_media_loaded_libs(out_buf: buf, out_cap: cap);
		local String is out: if({ n > 0 }, { Mem:strFromBytes(srcAddr: buf, len: n) }, { '' });
		Mem:free(ptr: buf);
		return out;
	}

	## Returns newline-separated codec names for [lib] and [kind].
	Function of String is codecsRaw(String is lib, String is kind){
		local Int is libPtr: allocCStr(s: lib);
		local Int is kindPtr: allocCStr(s: kind);
		local Int is cap: 32768;
		local Int is buf: Mem:alloc(bytes: cap);
		local String is out: '';
		if { libPtr != 0 && kindPtr != 0 && buf != 0 } then {
			local Int is n: base:sysinternal:Media:pal_media_codecs(lib_ptr: libPtr, kind_ptr: kindPtr, out_buf: buf, out_cap: cap);
			if { n > 0 } then { out: Mem:strFromBytes(srcAddr: buf, len: n); }
		}
		if { libPtr != 0 } then { Mem:free(ptr: libPtr); }
		if { kindPtr != 0 } then { Mem:free(ptr: kindPtr); }
		if { buf != 0 } then { Mem:free(ptr: buf); }
		return out;
	}

	## Returns bitmask (`1`=image, `2`=audio, `4`=video) if [lib] can decode [path].
	Function of Int is supportsFile(String is lib, String is path){
		local Int is libPtr: allocCStr(s: lib);
		local Int is pathPtr: allocCStr(s: path);
		local Int is res: 0;
		if { libPtr != 0 && pathPtr != 0 } then {
			res: base:sysinternal:Media:pal_media_supports_file(lib_ptr: libPtr, path_ptr: pathPtr);
		}
		if { libPtr != 0 } then { Mem:free(ptr: libPtr); }
		if { pathPtr != 0 } then { Mem:free(ptr: pathPtr); }
		return res;
	}

	## Decodes image at [path] via [lib], returning `[argbPtr, width, height]` or empty `Array()`.
	Function of Array of Int is decodeImage(String is lib, String is path){
		local Array of Int is out: Array();
		local Int is libPtr: allocCStr(s: lib);
		local Int is pathPtr: allocCStr(s: path);
		local Int is meta: Mem:alloc(bytes: 24);
		if { libPtr != 0 && pathPtr != 0 && meta != 0 } then {
			local Int is ok: base:sysinternal:Media:pal_media_decode_image(lib_ptr: libPtr, path_ptr: pathPtr, out_meta_i64_ptr: meta);
			if { ok != 0 } then {
				out:add(item: Mem:loadI64(ptr: meta, byteOffset: 0));
				out:add(item: Mem:loadI64(ptr: meta, byteOffset: 8));
				out:add(item: Mem:loadI64(ptr: meta, byteOffset: 16));
			}
		}
		if { libPtr != 0 } then { Mem:free(ptr: libPtr); }
		if { pathPtr != 0 } then { Mem:free(ptr: pathPtr); }
		if { meta != 0 } then { Mem:free(ptr: meta); }
		return out;
	}

	## Frees native buffer [ptr] allocated by [lib].
	Function is freeNative(String is lib, Int is ptr){
		if { ptr == 0 } then { return; }
		local Int is libPtr: allocCStr(s: lib);
		if { libPtr != 0 } then {
			base:sysinternal:Media:pal_media_free(lib_ptr: libPtr, ptr: ptr);
			Mem:free(ptr: libPtr);
		}
	}

	## Opens a stream at [path] via [lib], returning `[handle, hasAudio, hasVideo, sr, ch, w, h, durMs]` or empty `Array()`.
	Function of Array of Int is streamOpen(String is lib, String is path){
		local Array of Int is out: Array();
		local Int is libPtr: allocCStr(s: lib);
		local Int is pathPtr: allocCStr(s: path);
		local Int is meta: Mem:alloc(bytes: 56);
		if { libPtr != 0 && pathPtr != 0 && meta != 0 } then {
			local Int is h: base:sysinternal:Media:pal_media_stream_open(lib_ptr: libPtr, path_ptr: pathPtr, out_meta_i64_ptr: meta);
			if { h != 0 } then {
				out:add(item: h);
				local Int is i: 0;
				while { i < 7 } {
					out:add(item: Mem:loadI64(ptr: meta, byteOffset: i * 8));
					i: i + 1;
				}
			}
		}
		if { libPtr != 0 } then { Mem:free(ptr: libPtr); }
		if { pathPtr != 0 } then { Mem:free(ptr: pathPtr); }
		if { meta != 0 } then { Mem:free(ptr: meta); }
		return out;
	}

	## Seeks stream [handle] in [lib] to [posMs].
	Function of Boolean is streamSeek(String is lib, Int is handle, Int is posMs){
		if { handle == 0 } then { return false; }
		local Int is libPtr: allocCStr(s: lib);
		local Int is ok: 0;
		if { libPtr != 0 } then {
			ok: base:sysinternal:Media:pal_media_stream_seek(lib_ptr: libPtr, handle: handle, pos_ms: posMs);
			Mem:free(ptr: libPtr);
		}
		return ok != 0;
	}

	## Reads up to [maxBytes] S16LE PCM into [pcmPtr] from [handle] in [lib].
	Function of Int is streamReadAudio(String is lib, Int is handle, Int is pcmPtr, Int is maxBytes, Int is ptsOutPtr){
		if { handle == 0 || pcmPtr == 0 } then { return -1; }
		local Int is libPtr: allocCStr(s: lib);
		local Int is n: -1;
		if { libPtr != 0 } then {
			n: base:sysinternal:Media:pal_media_stream_read_audio(lib_ptr: libPtr, handle: handle, out_pcm_ptr: pcmPtr, max_bytes: maxBytes, out_pts_ptr: ptsOutPtr);
			Mem:free(ptr: libPtr);
		}
		return n;
	}

	## Reads the next ARGB32 video frame into [argbPtr] ([w] x [h]) from [handle] in [lib].
	Function of Int is streamReadVideo(String is lib, Int is handle, Int is argbPtr, Int is w, Int is h, Int is ptsOutPtr){
		if { handle == 0 || argbPtr == 0 } then { return -1; }
		local Int is libPtr: allocCStr(s: lib);
		local Int is ok: -1;
		if { libPtr != 0 } then {
			ok: base:sysinternal:Media:pal_media_stream_read_video(lib_ptr: libPtr, handle: handle, out_argb_ptr: argbPtr, dst_w: w, dst_h: h, out_pts_ptr: ptsOutPtr);
			Mem:free(ptr: libPtr);
		}
		return ok;
	}

	## Closes stream [handle] in [lib].
	Function is streamClose(String is lib, Int is handle){
		if { handle == 0 } then { return; }
		local Int is libPtr: allocCStr(s: lib);
		if { libPtr != 0 } then {
			base:sysinternal:Media:pal_media_stream_close(lib_ptr: libPtr, handle: handle);
			Mem:free(ptr: libPtr);
		}
	}
}
