#! Package pluginlib:miniaudio
#! Pure-Spec [MediaBackend] calling upstream `miniaudio` directly via `DynLib`
#! using `specbind`-generated struct layouts in [MiniaudioAbi].

Class of MediaBackend is MiniaudioBackend{
	replace [String] is namespace: ['pluginlib', 'miniaudio'];

	merge [[String]] is using: [
		['base', 'fabric', PixelCanvas],
		['base', 'media', [
			MediaAudioChunk, MediaBackend, MediaCapabilities, MediaCodecKind,
			MediaDecodedImage, MediaFrameStatus, MediaRegistry, MediaStreamInfo, MediaVideoResult
		]],
		['base', 'struct', List],
		['base', 'sys', [CStructBuf, as DynLib(), as Mem()]],
		['pluginlib', 'miniaudio', [MiniaudioAbi, MiniaudioState, MiniaudioStreamSlot]]
	];

	held ||MiniaudioState|| is state: MiniaudioState();

	local Function of String is resolveLibsDir(){
		return MediaRegistry:shared:libsDir();
	}

	local Function of CStructBuf is buildDecoderConfig(){
		local CStructBuf is cfg: (bytes: MiniaudioAbi:SIZE_MA_DECODER_CONFIG);
		if { cfg:addr() != 0 } then {
			cfg:setI32(offset: MiniaudioAbi:OFF_MA_DECODER_CONFIG_FORMAT, val: MiniaudioAbi:ma_format_s16);
			cfg:setI32(offset: MiniaudioAbi:OFF_MA_DECODER_CONFIG_CHANNELS, val: 2);
			cfg:setI32(offset: MiniaudioAbi:OFF_MA_DECODER_CONFIG_SAMPLERATE, val: 0);
			# MA_DEFAULT_RESAMPLER_LPF_ORDER = 4
			cfg:setI32(offset: MiniaudioAbi:OFF_MA_DECODER_CONFIG_RESAMPLING_LINEAR_LPFORDER, val: 4);
		}
		return cfg;
	}

	replace Function of String is backendName(){
		return 'miniaudio';
	}

	replace Function of [String] is listCodecs(MediaCodecKind is kind){
		if { kind == MediaCodecKind:AUDIO } then {
			return ['wav', 'mp3', 'flac', 'ogg'];
		}
		return [];
	}

	replace Function of MediaCapabilities is probeFile(String is path){
		if { path == '' } then { return MediaCapabilities(); }
		local String is dir: resolveLibsDir();
		local Int is pInit: 0;
		local Int is pUninit: 0;
		MiniaudioBackend:state:with(action: { (MiniaudioState is st)
			if { st:ensureLoaded(libsDir: dir) } then {
				pInit: st:fnInitFile;
				pUninit: st:fnUninit;
			}
		});
		if { pInit == 0 || pUninit == 0 } then { return MediaCapabilities(); }
		local Int is pathPtr: CStructBuf:allocCStr(s: path);
		local CStructBuf is cfg: buildDecoderConfig();
		local CStructBuf is dec: (bytes: MiniaudioAbi:SIZE_MA_DECODER);
		local Boolean is canDecode: false;
		if { pathPtr != 0 && cfg:addr() != 0 && dec:addr() != 0 } then {
			local Int is rc: DynLib:callI32(pInit, pathPtr as RawPtr, cfg:addr() as RawPtr, dec:addr() as RawPtr);
			if { rc == MiniaudioAbi:MA_SUCCESS } then {
				DynLib:callI32(pUninit, dec:addr() as RawPtr);
				canDecode: true;
			}
		}
		if { pathPtr != 0 } then { Mem:free(ptr: pathPtr); }
		cfg:free();
		dec:free();
		return MediaCapabilities(audio: canDecode);
	}

	replace Function of MediaDecodedImage is decodeImage(String is path){
		return MediaDecodedImage();
	}

	replace Function of MediaStreamInfo is streamOpen(String is path){
		local MediaStreamInfo is info: ();
		if { path == '' } then { return info; }
		local String is dir: resolveLibsDir();
		local Int is pInit: 0;
		local Int is pUninit: 0;
		local Int is pLen: 0;
		MiniaudioBackend:state:with(action: { (MiniaudioState is st)
			if { st:ensureLoaded(libsDir: dir) } then {
				pInit: st:fnInitFile;
				pUninit: st:fnUninit;
				pLen: st:fnGetLen;
			}
		});
		if { pInit == 0 || pUninit == 0 || pLen == 0 } then { return info; }

		local Int is pathPtr: CStructBuf:allocCStr(s: path);
		local CStructBuf is cfg: buildDecoderConfig();
		local Int is decPtr: Mem:alloc(bytes: MiniaudioAbi:SIZE_MA_DECODER);
		local Boolean is ok: false;
		local Int is sr: 44100;
		local Int is ch: 2;
		local Int is durMs: 0;
		if { pathPtr != 0 && cfg:addr() != 0 && decPtr != 0 } then {
			local Int is zi: 0;
			while { zi < MiniaudioAbi:SIZE_MA_DECODER } {
				Mem:storeByte(ptr: decPtr, byteOffset: zi, val: 0);
				zi++;
			}
			local Int is rc: DynLib:callI32(pInit, pathPtr as RawPtr, cfg:addr() as RawPtr, decPtr as RawPtr);
			if { rc == MiniaudioAbi:MA_SUCCESS } then {
				sr: Mem:loadS32(ptr: decPtr, byteOffset: MiniaudioAbi:OFF_MA_DECODER_OUTPUTSAMPLERATE);
				ch: Mem:loadS32(ptr: decPtr, byteOffset: MiniaudioAbi:OFF_MA_DECODER_OUTPUTCHANNELS);
				if { sr <= 0 } then { sr: 44100; }
				if { ch <= 0 } then { ch: 2; }
				local CStructBuf is lenBuf: (bytes: 8);
				if { lenBuf:addr() != 0 } then {
					local Int is lrc: DynLib:callI32(pLen, decPtr as RawPtr, lenBuf:addr() as RawPtr);
					local Int is totalFrames: lenBuf:getI64(offset: 0);
					if { lrc == MiniaudioAbi:MA_SUCCESS && totalFrames > 0 } then {
						durMs: (totalFrames * 1000) / sr;
					}
					lenBuf:free();
				}
				ok: true;
			}
		}
		if { pathPtr != 0 } then { Mem:free(ptr: pathPtr); }
		cfg:free();
		if { !ok } then {
			if { decPtr != 0 } then { Mem:free(ptr: decPtr); }
			return info;
		}
		local MiniaudioStreamSlot is slot: (decoderPtr: decPtr, sampleRate: sr, channels: ch, cursorFrames: 0);
		local Int is h: 0;
		MiniaudioBackend:state:with(action: { (MiniaudioState is st)
			h: st:allocHandle(slot: slot);
		});
		info:handle: h;
		info:hasAudio: true;
		info:sampleRate: sr;
		info:channels: ch;
		info:durationMs: durMs;
		return info;
	}

	replace Function of Boolean is streamSeek(Int is handle, Int is posMs){
		local Int is idx: handle - 1;
		if { idx < 0 } then { return false; }
		local Int is safePos: if({ posMs < 0 }, { 0 }, { posMs });
		local Boolean is ok: false;
		MiniaudioBackend:state:with(action: { (MiniaudioState is st)
			if { idx < st:slots:length() && st:fnSeek != 0 } then {
				local MiniaudioStreamSlot is slot: st:slots:get(index: idx);
				if { slot:decoderPtr != 0 } then {
					local Int is target: (safePos * slot:sampleRate) / 1000;
					local Int is rc: DynLib:callI32(st:fnSeek, slot:decoderPtr as RawPtr, target);
					if { rc == MiniaudioAbi:MA_SUCCESS } then {
						slot:cursorFrames: target;
						ok: true;
					}
				}
			}
		});
		return ok;
	}

	replace Function of MediaAudioChunk is streamReadAudio(Int is handle, List of Byte is outPcm, Int is maxBytes){
		local MediaAudioChunk is chunk: ();
		local Int is idx: handle - 1;
		if { idx < 0 || maxBytes <= 0 } then { return chunk; }
		MiniaudioBackend:state:with(action: { (MiniaudioState is st)
			if { idx < st:slots:length() && st:fnRead != 0 } then {
				chunk: st:slots:get(index: idx):readPcm(fnRead: st:fnRead, outPcm: outPcm, maxBytes: maxBytes);
			}
		});
		return chunk;
	}

	replace Function of MediaVideoResult is streamReadVideo(Int is handle, PixelCanvas is dstCanvas){
		return MediaVideoResult(status: MediaFrameStatus:ERROR, ptsMs: 0);
	}

	replace Function is streamClose(Int is handle){
		local Int is idx: handle - 1;
		if { idx < 0 } then { return; }
		MiniaudioBackend:state:with(action: { (MiniaudioState is st)
			if { idx < st:slots:length() } then {
				local MiniaudioStreamSlot is slot: st:slots:get(index: idx);
				if { slot:decoderPtr != 0 } then {
					if { st:fnUninit != 0 } then {
						DynLib:callI32(st:fnUninit, slot:decoderPtr as RawPtr);
					}
					Mem:free(ptr: slot:decoderPtr);
					slot:decoderPtr: 0;
				}
				if { slot:pcmScratch != 0 } then {
					Mem:free(ptr: slot:pcmScratch);
					slot:pcmScratch: 0;
					slot:pcmScratchCap: 0;
				}
			}
		});
	}
}
