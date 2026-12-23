#! Package pluginlib:stb
#! Pure-Spec [MediaBackend] calling upstream `stb_image` directly via `DynLib`
#! and returning Spec-native [PixelCanvas] images.

Class of MediaBackend is StbImageBackend{
	replace [String] is namespace: ['pluginlib', 'stb'];

	merge [[String]] is using: [
		['base', 'fabric', PixelCanvas],
		['base', 'media', [
			MediaAudioChunk, MediaBackend, MediaCapabilities, MediaCodecKind,
			MediaDecodedImage, MediaFrameStatus, MediaRegistry, MediaStreamInfo, MediaVideoResult
		]],
		['base', 'struct', List],
		['base', 'sys', [CStructBuf, as DynLib(), as Mem()]],
		['pluginlib', 'stb', StbImageState]
	];

	held ||StbImageState|| is state: StbImageState();

	local Function of String is resolveLibsDir(){
		return MediaRegistry:shared:libsDir();
	}

	replace Function of String is backendName(){
		return 'stb_image';
	}

	replace Function of [String] is listCodecs(MediaCodecKind is kind){
		if { kind == MediaCodecKind:IMAGE } then {
			return ['jpeg', 'png', 'gif', 'bmp', 'tga', 'psd', 'hdr', 'pic', 'pnm'];
		}
		return [];
	}

	replace Function of MediaCapabilities is probeFile(String is path){
		if { path == '' } then { return MediaCapabilities(); }
		local String is dir: resolveLibsDir();
		local Int is pInfo: 0;
		StbImageBackend:state:with(action: { (StbImageState is st)
			if { st:ensureLoaded(libsDir: dir) } then {
				pInfo: st:fnInfo;
			}
		});
		if { pInfo == 0 } then { return MediaCapabilities(); }
		local Int is pathPtr: CStructBuf:allocCStr(s: path);
		local CStructBuf is outBuf: (bytes: 12);
		local Boolean is canDecode: false;
		if { pathPtr != 0 && outBuf:addr() != 0 } then {
			local Int is base: outBuf:addr();
			local Int is ok: DynLib:callI32(
				pInfo,
				pathPtr as RawPtr,
				base as RawPtr,
				(base + 4) as RawPtr,
				(base + 8) as RawPtr
			);
			canDecode: ok != 0;
		}
		if { pathPtr != 0 } then { Mem:free(ptr: pathPtr); }
		outBuf:free();
		return MediaCapabilities(image: canDecode);
	}

	replace Function of MediaDecodedImage is decodeImage(String is path){
		if { path == '' } then { return MediaDecodedImage(); }
		local String is dir: resolveLibsDir();
		local Int is pLoad: 0;
		local Int is pFree: 0;
		StbImageBackend:state:with(action: { (StbImageState is st)
			if { st:ensureLoaded(libsDir: dir) } then {
				pLoad: st:fnLoad;
				pFree: st:fnFree;
			}
		});
		if { pLoad == 0 } then { return MediaDecodedImage(); }
		local Int is pathPtr: CStructBuf:allocCStr(s: path);
		local CStructBuf is outBuf: (bytes: 12);
		local MediaDecodedImage is img: ();
		if { pathPtr != 0 && outBuf:addr() != 0 } then {
			local Int is base: outBuf:addr();
			local RawPtr is rgbaPtr: DynLib:callPtr(
				pLoad,
				pathPtr as RawPtr,
				base as RawPtr,
				(base + 4) as RawPtr,
				(base + 8) as RawPtr,
				4 as Int32
			);
			local Int is rgba: rgbaPtr as Int;
			local Int is w: outBuf:getS32(offset: 0);
			local Int is h: outBuf:getS32(offset: 4);
			if { rgba != 0 && w > 0 && h > 0 } then {
				local PixelCanvas is c: (width: w, height: h);
				local Int is dstAddr: c:pixelsAddr();
				if { dstAddr != 0 } then {
					# Transform RGBA8 -> ARGB32 directly into PixelCanvas.
					local Int is count: w * h;
					local Int is i: 0;
					while { i < count } {
						local Int is o: i * 4;
						local Int is r: Mem:loadByte(ptr: rgba, byteOffset: o) & 255;
						local Int is g: Mem:loadByte(ptr: rgba, byteOffset: o + 1) & 255;
						local Int is b: Mem:loadByte(ptr: rgba, byteOffset: o + 2) & 255;
						local Int is a: Mem:loadByte(ptr: rgba, byteOffset: o + 3) & 255;
						local Int is argb: (a << 24) | (r << 16) | (g << 8) | b;
						Mem:storeI32(ptr: dstAddr, byteOffset: o, val: argb);
						i++;
					}
					img:canvas: c;
					img:width: w;
					img:height: h;
					img:valid: true;
				} else {
					c:dispose();
				}
			}
			if { rgba != 0 && pFree != 0 } then {
				DynLib:callVoid(pFree, rgbaPtr);
			}
		}
		if { pathPtr != 0 } then { Mem:free(ptr: pathPtr); }
		outBuf:free();
		return img;
	}

	replace Function of MediaStreamInfo is streamOpen(String is path){
		return MediaStreamInfo();
	}

	replace Function of Boolean is streamSeek(Int is handle, Int is posMs){
		return false;
	}

	replace Function of MediaAudioChunk is streamReadAudio(Int is handle, List of Byte is outPcm, Int is maxBytes){
		return MediaAudioChunk(bytesRead: -1, ptsMs: 0);
	}

	replace Function of MediaVideoResult is streamReadVideo(Int is handle, PixelCanvas is dstCanvas){
		return MediaVideoResult(status: MediaFrameStatus:ERROR, ptsMs: 0);
	}

	replace Function is streamClose(Int is handle){
	}
}
