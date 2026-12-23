#! Package pluginlib:ffmpeg
#! Mutex-guarded dynamic library handles, cached codec lists, and open stream table for [FfmpegBackend].

Class is FfmpegState{
	replace [String] is namespace: ['pluginlib', 'ffmpeg'];

	merge [[String]] is using: [
		['base', 'media', MediaCodecKind],
		['base', 'struct', [Array, Map]],
		['base', 'sys', [CStructBuf, as Dir(), as DynLib(), as Mem(), as Process(), as Stderr()]],
		['pluginlib', 'ffmpeg', [FfmpegAbi, FfmpegFuncs, FfmpegStreamSlot]]
	];

	Int is hAvUtil: 0;
	Int is hSwResample: 0;
	Int is hSwScale: 0;
	Int is hAvCodec: 0;
	Int is hAvFormat: 0;
	Boolean is loaded: false;
	Boolean is tried: false;
	FfmpegFuncs is funcs: ();
	[FfmpegStreamSlot] is slots: [];

	Boolean is codecsCached: false;
	[String] is audioCodecs: [];
	[String] is videoCodecs: [];
	[String] is imageCodecs: [];

	local Function of String is matchLibInDir(Array of String is entries, String is baseName, String is os){
		local String is prefix: match [
			{ os == 'windows' }: { "{{baseName}}-" },
			{ os == 'macos' }: { "lib{{baseName}}." },
			else: { "lib{{baseName}}.so" }
		];
		local String is suffix: match [
			{ os == 'windows' }: { '.dll' },
			{ os == 'macos' }: { '.dylib' },
			else: { '' }
		];
		local Int is i: 0;
		while { i < entries:length() } {
			local String is name: entries:get(index: i, default: '');
			if { name:startsWith(prefix: prefix) } then {
				if { suffix == '' || name:endsWith(suffix: suffix) } then {
					return name;
				}
			}
			i++;
		}
		return '';
	}

	local Function of String is fallbackLibName(String is baseName, String is os){
		return match [
			{ os == 'windows' }: { "{{baseName}}.dll" },
			{ os == 'macos' }: { "lib{{baseName}}.dylib" },
			else: { "lib{{baseName}}.so" }
		];
	}

	local Function of Int is openOneLib(
		String is libsDir, Array of String is entries,
		String is exeLibsDir, Array of String is exeEntries,
		String is baseName, String is os
	){
		if { libsDir != '' } then {
			local String is found: matchLibInDir(entries: entries, baseName: baseName, os: os);
			if { found != '' } then {
				local Int is h: DynLib:open(path: "{{libsDir}}/{{found}}");
				if { h != 0 } then { return h; }
			}
		}
		if { exeLibsDir != '' && exeLibsDir != libsDir } then {
			local String is foundExe: matchLibInDir(entries: exeEntries, baseName: baseName, os: os);
			if { foundExe != '' } then {
				local Int is hExe: DynLib:open(path: "{{exeLibsDir}}/{{foundExe}}");
				if { hExe != 0 } then { return hExe; }
			}
		}
		return DynLib:open(path: fallbackLibName(baseName: baseName, os: os));
	}

	local Function is closeHandles(){
		if { hAvFormat != 0 } then { DynLib:close(handle: hAvFormat); hAvFormat: 0; }
		if { hAvCodec != 0 } then { DynLib:close(handle: hAvCodec); hAvCodec: 0; }
		if { hSwScale != 0 } then { DynLib:close(handle: hSwScale); hSwScale: 0; }
		if { hSwResample != 0 } then { DynLib:close(handle: hSwResample); hSwResample: 0; }
		if { hAvUtil != 0 } then { DynLib:close(handle: hAvUtil); hAvUtil: 0; }
	}

	local Function is resolveSymbols(){
		funcs:fnCodecIterate: DynLib:sym(handle: hAvCodec, name: FfmpegAbi:SYM_AV_CODEC_ITERATE);
		funcs:fnCodecIsDecoder: DynLib:sym(handle: hAvCodec, name: FfmpegAbi:SYM_AV_CODEC_IS_DECODER);
		funcs:fnFormatOpenInput: DynLib:sym(handle: hAvFormat, name: FfmpegAbi:SYM_AVFORMAT_OPEN_INPUT);
		funcs:fnFormatFindStreamInfo: DynLib:sym(handle: hAvFormat, name: FfmpegAbi:SYM_AVFORMAT_FIND_STREAM_INFO);
		funcs:fnFormatCloseInput: DynLib:sym(handle: hAvFormat, name: FfmpegAbi:SYM_AVFORMAT_CLOSE_INPUT);
		funcs:fnFindBestStream: DynLib:sym(handle: hAvFormat, name: FfmpegAbi:SYM_AV_FIND_BEST_STREAM);
		funcs:fnReadFrame: DynLib:sym(handle: hAvFormat, name: FfmpegAbi:SYM_AV_READ_FRAME);
		funcs:fnSeekFrame: DynLib:sym(handle: hAvFormat, name: FfmpegAbi:SYM_AV_SEEK_FRAME);
		funcs:fnCodecAllocContext3: DynLib:sym(handle: hAvCodec, name: FfmpegAbi:SYM_AVCODEC_ALLOC_CONTEXT3);
		funcs:fnCodecParametersToContext: DynLib:sym(handle: hAvCodec, name: FfmpegAbi:SYM_AVCODEC_PARAMETERS_TO_CONTEXT);
		funcs:fnCodecOpen2: DynLib:sym(handle: hAvCodec, name: FfmpegAbi:SYM_AVCODEC_OPEN2);
		funcs:fnCodecFreeContext: DynLib:sym(handle: hAvCodec, name: FfmpegAbi:SYM_AVCODEC_FREE_CONTEXT);
		funcs:fnCodecSendPacket: DynLib:sym(handle: hAvCodec, name: FfmpegAbi:SYM_AVCODEC_SEND_PACKET);
		funcs:fnCodecReceiveFrame: DynLib:sym(handle: hAvCodec, name: FfmpegAbi:SYM_AVCODEC_RECEIVE_FRAME);
		funcs:fnCodecFlushBuffers: DynLib:sym(handle: hAvCodec, name: FfmpegAbi:SYM_AVCODEC_FLUSH_BUFFERS);
		funcs:fnCodecGetHwConfig: DynLib:sym(handle: hAvCodec, name: FfmpegAbi:SYM_AVCODEC_GET_HW_CONFIG);
		funcs:fnPacketAlloc: DynLib:sym(handle: hAvCodec, name: FfmpegAbi:SYM_AV_PACKET_ALLOC);
		funcs:fnPacketFree: DynLib:sym(handle: hAvCodec, name: FfmpegAbi:SYM_AV_PACKET_FREE);
		funcs:fnPacketUnref: DynLib:sym(handle: hAvCodec, name: FfmpegAbi:SYM_AV_PACKET_UNREF);
		funcs:fnPacketMoveRef: DynLib:sym(handle: hAvCodec, name: FfmpegAbi:SYM_AV_PACKET_MOVE_REF);
		funcs:fnFrameAlloc: DynLib:sym(handle: hAvUtil, name: FfmpegAbi:SYM_AV_FRAME_ALLOC);
		funcs:fnFrameFree: DynLib:sym(handle: hAvUtil, name: FfmpegAbi:SYM_AV_FRAME_FREE);
		funcs:fnFrameUnref: DynLib:sym(handle: hAvUtil, name: FfmpegAbi:SYM_AV_FRAME_UNREF);
		funcs:fnChannelLayoutDefault: DynLib:sym(handle: hAvUtil, name: FfmpegAbi:SYM_AV_CHANNEL_LAYOUT_DEFAULT);
		funcs:fnHwDeviceCtxCreate: DynLib:sym(handle: hAvUtil, name: FfmpegAbi:SYM_AV_HWDEVICE_CTX_CREATE);
		funcs:fnHwFrameTransferData: DynLib:sym(handle: hAvUtil, name: FfmpegAbi:SYM_AV_HWFRAME_TRANSFER_DATA);
		funcs:fnBufferRef: DynLib:sym(handle: hAvUtil, name: FfmpegAbi:SYM_AV_BUFFER_REF);
		funcs:fnBufferUnref: DynLib:sym(handle: hAvUtil, name: FfmpegAbi:SYM_AV_BUFFER_UNREF);
		funcs:fnSwrAllocSetOpts2: DynLib:sym(handle: hSwResample, name: FfmpegAbi:SYM_SWR_ALLOC_SET_OPTS2);
		funcs:fnSwrInit: DynLib:sym(handle: hSwResample, name: FfmpegAbi:SYM_SWR_INIT);
		funcs:fnSwrConvert: DynLib:sym(handle: hSwResample, name: FfmpegAbi:SYM_SWR_CONVERT);
		funcs:fnSwrFree: DynLib:sym(handle: hSwResample, name: FfmpegAbi:SYM_SWR_FREE);
		funcs:fnSwsGetContext: DynLib:sym(handle: hSwScale, name: FfmpegAbi:SYM_SWS_GETCONTEXT);
		funcs:fnSwsScale: DynLib:sym(handle: hSwScale, name: FfmpegAbi:SYM_SWS_SCALE);
		funcs:fnSwsFreeContext: DynLib:sym(handle: hSwScale, name: FfmpegAbi:SYM_SWS_FREECONTEXT);
	}

	local Function of Boolean is checkOneAbiMajor(Int is libHandle, String is symName, String is libLabel, Int is expectedMajor){
		local Int is fnVer: DynLib:sym(handle: libHandle, name: symName);
		if { fnVer == 0 } then { return true; }
		local Int is runtimeMajor: (DynLib:callU32(fnPtr: fnVer) >> 16) & 65535;
		if { runtimeMajor != expectedMajor } then {
			Stderr:line("[FfmpegBackend] ABI version mismatch for {{libLabel}}: expected major {{expectedMajor}}, loaded {{runtimeMajor}}.");
			return false;
		}
		return true;
	}

	local Function of Boolean is verifyAbiVersions(){
		local Boolean is okFmt: checkOneAbiMajor(
			libHandle: hAvFormat, symName: FfmpegAbi:SYM_AVFORMAT_VERSION,
			libLabel: 'libavformat', expectedMajor: FfmpegAbi:LIBAVFORMAT_VERSION_MAJOR
		);
		local Boolean is okCod: checkOneAbiMajor(
			libHandle: hAvCodec, symName: FfmpegAbi:SYM_AVCODEC_VERSION,
			libLabel: 'libavcodec', expectedMajor: FfmpegAbi:LIBAVCODEC_VERSION_MAJOR
		);
		local Boolean is okUtl: checkOneAbiMajor(
			libHandle: hAvUtil, symName: FfmpegAbi:SYM_AVUTIL_VERSION,
			libLabel: 'libavutil', expectedMajor: FfmpegAbi:LIBAVUTIL_VERSION_MAJOR
		);
		local Boolean is okSws: checkOneAbiMajor(
			libHandle: hSwScale, symName: FfmpegAbi:SYM_SWSCALE_VERSION,
			libLabel: 'libswscale', expectedMajor: FfmpegAbi:LIBSWSCALE_VERSION_MAJOR
		);
		local Boolean is okSwr: checkOneAbiMajor(
			libHandle: hSwResample, symName: FfmpegAbi:SYM_SWRESAMPLE_VERSION,
			libLabel: 'libswresample', expectedMajor: FfmpegAbi:LIBSWRESAMPLE_VERSION_MAJOR
		);
		return okFmt && okCod && okUtl && okSws && okSwr;
	}

	## Lazily loads FFmpeg shared libraries from [libsDir] or `<exeDir>/libs` in dependency order.
	Function of Boolean is ensureLoaded(String is libsDir){
		if { loaded } then { return true; }
		if { FfmpegAbi:LIBAVFORMAT_VERSION_MAJOR == 0 } then {
			tried: true;
			return false;
		}
		if { tried && libsDir == '' } then { return false; }
		tried: true;
		local String is os: Process:osName();
		local Array of String is entries: if({ libsDir != '' }, { Dir:dirList(path: libsDir) }, { Array() });
		local String is exeDir: Dir:exeDir();
		local String is exeLibsDir: if({ exeDir != '' }, { "{{exeDir}}/libs" }, { '' });
		local Array of String is exeEntries: if({ exeLibsDir != '' && exeLibsDir != libsDir }, {
			Dir:dirList(path: exeLibsDir)
		}, { Array() });

		# Load in strict dependency order so SONAME references resolve cleanly.
		hAvUtil: openOneLib(libsDir: libsDir, entries: entries, exeLibsDir: exeLibsDir, exeEntries: exeEntries, baseName: 'avutil', os: os);
		if { hAvUtil == 0 } then { closeHandles(); return false; }
		hSwResample: openOneLib(libsDir: libsDir, entries: entries, exeLibsDir: exeLibsDir, exeEntries: exeEntries, baseName: 'swresample', os: os);
		if { hSwResample == 0 } then { closeHandles(); return false; }
		hSwScale: openOneLib(libsDir: libsDir, entries: entries, exeLibsDir: exeLibsDir, exeEntries: exeEntries, baseName: 'swscale', os: os);
		if { hSwScale == 0 } then { closeHandles(); return false; }
		hAvCodec: openOneLib(libsDir: libsDir, entries: entries, exeLibsDir: exeLibsDir, exeEntries: exeEntries, baseName: 'avcodec', os: os);
		if { hAvCodec == 0 } then { closeHandles(); return false; }
		hAvFormat: openOneLib(libsDir: libsDir, entries: entries, exeLibsDir: exeLibsDir, exeEntries: exeEntries, baseName: 'avformat', os: os);
		if { hAvFormat == 0 } then { closeHandles(); return false; }

		resolveSymbols();
		if { !funcs:isReady() || !verifyAbiVersions() } then {
			closeHandles();
			return false;
		}
		loaded: true;
		return true;
	}

	## Copies resolved function pointers into [dst].
	Function is copyFuncs(FfmpegFuncs is dst){
		funcs:copyInto(dst: dst);
	}

	local Function of Boolean is isImageCodecId(Int is id){
		return id == FfmpegAbi:AV_CODEC_ID_PNG ||
			id == FfmpegAbi:AV_CODEC_ID_MJPEG ||
			id == FfmpegAbi:AV_CODEC_ID_MJPEGB ||
			id == FfmpegAbi:AV_CODEC_ID_GIF ||
			id == FfmpegAbi:AV_CODEC_ID_BMP ||
			id == FfmpegAbi:AV_CODEC_ID_TIFF ||
			id == FfmpegAbi:AV_CODEC_ID_WEBP ||
			id == FfmpegAbi:AV_CODEC_ID_PPM ||
			id == FfmpegAbi:AV_CODEC_ID_PGM ||
			id == FfmpegAbi:AV_CODEC_ID_PBM ||
			id == FfmpegAbi:AV_CODEC_ID_PAM ||
			id == FfmpegAbi:AV_CODEC_ID_TARGA ||
			id == FfmpegAbi:AV_CODEC_ID_PSD ||
			id == FfmpegAbi:AV_CODEC_ID_EXR ||
			id == FfmpegAbi:AV_CODEC_ID_QOI;
	}

	local Function is recordCodec(
		Int is codec, Map of Boolean is seenAudio, Map of Boolean is seenVideo, Map of Boolean is seenImage
	){
		if { DynLib:callI32(funcs:fnCodecIsDecoder, codec as RawPtr) == 0 } then { return; }
		local Int is namePtr: Mem:loadI64(ptr: codec, byteOffset: FfmpegAbi:OFF_AVCODEC_NAME);
		if { namePtr == 0 } then { return; }
		local String is name: Mem:cstrToStr(cstrAddr: namePtr);
		local Int is ctype: Mem:loadS32(ptr: codec, byteOffset: FfmpegAbi:OFF_AVCODEC_TYPE);
		if { ctype == FfmpegAbi:AVMEDIA_TYPE_AUDIO } then {
			if { !seenAudio:has(key: name) } then {
				seenAudio:set(key: name, value: true);
				audioCodecs:push(item: name);
			}
			return;
		}
		if { ctype != FfmpegAbi:AVMEDIA_TYPE_VIDEO } then { return; }
		local Int is cid: Mem:loadS32(ptr: codec, byteOffset: FfmpegAbi:OFF_AVCODEC_ID);
		if { isImageCodecId(id: cid) } then {
			if { !seenImage:has(key: name) } then {
				seenImage:set(key: name, value: true);
				imageCodecs:push(item: name);
			}
		} else if { !seenVideo:has(key: name) } then {
			seenVideo:set(key: name, value: true);
			videoCodecs:push(item: name);
		}
	}

	local Function is buildCodecCache(){
		if { codecsCached || !loaded } then { return; }
		codecsCached: true;
		local Map of Boolean is seenAudio: ();
		local Map of Boolean is seenVideo: ();
		local Map of Boolean is seenImage: ();
		local CStructBuf is iter: (bytes: 8);
		if { iter:addr() == 0 } then { return; }
		local Int is codec: DynLib:callPtr(funcs:fnCodecIterate, iter:addr() as RawPtr) as Int;
		while { codec != 0 } {
			recordCodec(codec: codec, seenAudio: seenAudio, seenVideo: seenVideo, seenImage: seenImage);
			codec: DynLib:callPtr(funcs:fnCodecIterate, iter:addr() as RawPtr) as Int;
		}
		iter:free();
	}

	## Appends cached decoder names for [kind] into [out].
	Function is copyCodecs(MediaCodecKind is kind, [String] is out){
		buildCodecCache();
		local [String] is src: match [
			{ kind == MediaCodecKind:AUDIO }: { audioCodecs },
			{ kind == MediaCodecKind:VIDEO }: { videoCodecs },
			{ kind == MediaCodecKind:IMAGE }: { imageCodecs },
			else: { [] }
		];
		local Int is i: 0;
		while { i < src:length() } {
			out:push(item: src:get(index: i));
			i++;
		}
	}

	## Allocates a 1-based stream handle for [slot].
	Function of Int is allocHandle(FfmpegStreamSlot is slot){
		local Int is i: 0;
		while { i < slots:length() } {
			if { slots:get(index: i):fmt == 0 } then {
				slots:set(index: i, item: slot);
				return i + 1;
			}
			i++;
		}
		slots:push(item: slot);
		return slots:length();
	}
}
