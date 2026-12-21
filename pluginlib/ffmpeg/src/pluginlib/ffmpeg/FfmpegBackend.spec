#! Package pluginlib:ffmpeg
#! Pure-Spec [MediaBackend] calling upstream FFmpeg (`libavformat`, `libavcodec`,
#! `libavutil`, `libswscale`, `libswresample`) directly via `DynLib` and [FfmpegAbi].

Class of MediaBackend is FfmpegBackend{
	replace [String] is namespace: ['pluginlib', 'ffmpeg'];

	merge [[String]] is using: [
		['base', 'fabric', PixelCanvas],
		['base', 'media', [
			MediaAudioChunk, MediaBackend, MediaCapabilities, MediaCodecKind,
			MediaDecodedImage, MediaFrameStatus, MediaRegistry, MediaStreamInfo, MediaVideoResult
		]],
		['base', 'struct', List],
		['base', 'sys', [CStructBuf, as DynLib(), as Mem(), as Process()]],
		['pluginlib', 'ffmpeg', [FfmpegAbi, FfmpegFuncs, FfmpegState, FfmpegStreamSlot]]
	];

	held ||FfmpegState|| is state: FfmpegState();

	local Function of String is resolveLibsDir(){
		return MediaRegistry:shared:libsDir();
	}

	local Function of Boolean is loadFuncs(FfmpegFuncs is dst){
		local String is dir: resolveLibsDir();
		local Boolean is ok: false;
		FfmpegBackend:state:with(action: { (FfmpegState is st)
			if { st:ensureLoaded(libsDir: dir) } then {
				st:copyFuncs(dst: dst);
				ok: true;
			}
		});
		return ok;
	}

	local Function of Int is openFormat(FfmpegFuncs is f, String is path){
		local Int is pathPtr: CStructBuf:allocCStr(s: path);
		local CStructBuf is fmtBox: (bytes: 8);
		local Int is fmt: 0;
		if { pathPtr != 0 && fmtBox:addr() != 0 } then {
			local Int is rc: DynLib:callI32(
				f:fnFormatOpenInput, fmtBox:addr() as RawPtr, pathPtr as RawPtr, 0 as RawPtr, 0 as RawPtr
			);
			if { rc >= 0 } then {
				fmt: fmtBox:getI64(offset: 0);
				if { fmt != 0 && DynLib:callI32(f:fnFormatFindStreamInfo, fmt as RawPtr, 0 as RawPtr) < 0 } then {
					FfmpegFuncs:freeViaIndirect(fnPtr: f:fnFormatCloseInput, ptr: fmt);
					fmt: 0;
				}
			}
		}
		if { pathPtr != 0 } then { Mem:free(ptr: pathPtr); }
		fmtBox:free();
		return fmt;
	}

	local Function of Int is streamPtrAt(Int is fmt, Int is idx){
		local Int is streamsArr: Mem:loadI64(ptr: fmt, byteOffset: FfmpegAbi:OFF_AVFORMATCONTEXT_STREAMS);
		if { streamsArr == 0 || idx < 0 } then { return 0; }
		return Mem:loadI64(ptr: streamsArr, byteOffset: idx * 8);
	}

	local Function of Boolean is isStillImageFormat(Int is fmt, Int is vIdx, Boolean is hasAudio){
		if { fmt == 0 || vIdx < 0 || hasAudio } then { return false; }
		local Int is st: streamPtrAt(fmt: fmt, idx: vIdx);
		if { st == 0 } then { return false; }
		local Int is ifmt: Mem:loadI64(ptr: fmt, byteOffset: FfmpegAbi:OFF_AVFORMATCONTEXT_IFORMAT);
		if { ifmt != 0 } then {
			local Int is namePtr: Mem:loadI64(ptr: ifmt, byteOffset: FfmpegAbi:OFF_AVINPUTFORMAT_NAME);
			if { namePtr != 0 } then {
				local String is ifmtName: Mem:cstrToStr(cstrAddr: namePtr);
				if { ifmtName:contains(needle: 'image2') || ifmtName:contains(needle: '_pipe') } then {
					return true;
				}
			}
		}
		local Int is disp: Mem:loadS32(ptr: st, byteOffset: FfmpegAbi:OFF_AVSTREAM_DISPOSITION);
		if { (disp & FfmpegAbi:AV_DISPOSITION_ATTACHED_PIC) != 0 } then { return true; }
		local Int is dur: Mem:loadI64(ptr: fmt, byteOffset: FfmpegAbi:OFF_AVFORMATCONTEXT_DURATION);
		local Int is nbFrames: Mem:loadI64(ptr: st, byteOffset: FfmpegAbi:OFF_AVSTREAM_NB_FRAMES);
		if { dur <= 0 && nbFrames <= 1 } then { return true; }
		return false;
	}

	local Function of Int is openCodecContext(FfmpegFuncs is f, Int is fmt, Int is streamIdx, Int is dec){
		if { dec == 0 } then { return 0; }
		local Int is st: streamPtrAt(fmt: fmt, idx: streamIdx);
		if { st == 0 } then { return 0; }
		local Int is codecpar: Mem:loadI64(ptr: st, byteOffset: FfmpegAbi:OFF_AVSTREAM_CODECPAR);
		if { codecpar == 0 } then { return 0; }
		local Int is ctx: DynLib:callPtr(f:fnCodecAllocContext3, dec as RawPtr) as Int;
		if { ctx == 0 } then { return 0; }
		if { DynLib:callI32(f:fnCodecParametersToContext, ctx as RawPtr, codecpar as RawPtr) < 0 ||
			DynLib:callI32(f:fnCodecOpen2, ctx as RawPtr, dec as RawPtr, 0 as RawPtr) < 0 } then {
			FfmpegFuncs:freeViaIndirect(fnPtr: f:fnCodecFreeContext, ptr: ctx);
			return 0;
		}
		return ctx;
	}

	replace Function of String is backendName(){
		return 'ffmpeg';
	}

	replace Function of [String] is listCodecs(MediaCodecKind is kind){
		local [String] is out: [];
		local String is dir: resolveLibsDir();
		FfmpegBackend:state:with(action: { (FfmpegState is st)
			if { st:ensureLoaded(libsDir: dir) } then {
				st:copyCodecs(kind: kind, out: out);
			}
		});
		return out;
	}

	replace Function of MediaCapabilities is probeFile(String is path){
		if { path == '' } then { return MediaCapabilities(); }
		local FfmpegFuncs is f: ();
		if { !loadFuncs(dst: f) } then { return MediaCapabilities(); }
		local Int is fmt: openFormat(f: f, path: path);
		if { fmt == 0 } then { return MediaCapabilities(); }
		local Int is aIdx: DynLib:callI32(
			f:fnFindBestStream, fmt as RawPtr, FfmpegAbi:AVMEDIA_TYPE_AUDIO,
			-1, -1, 0 as RawPtr, 0
		);
		local Int is vIdx: DynLib:callI32(
			f:fnFindBestStream, fmt as RawPtr, FfmpegAbi:AVMEDIA_TYPE_VIDEO,
			-1, -1, 0 as RawPtr, 0
		);
		local Boolean is hasAudio: aIdx >= 0;
		local Boolean is hasImage: false;
		local Boolean is hasVideo: false;
		if { vIdx >= 0 } then {
			if { isStillImageFormat(fmt: fmt, vIdx: vIdx, hasAudio: hasAudio) } then {
				hasImage: true;
			} else {
				hasVideo: true;
			}
		}
		FfmpegFuncs:freeViaIndirect(fnPtr: f:fnFormatCloseInput, ptr: fmt);
		return MediaCapabilities(image: hasImage, audio: hasAudio, video: hasVideo);
	}

	replace Function of MediaDecodedImage is decodeImage(String is path){
		local MediaDecodedImage is out: ();
		if { path == '' } then { return out; }
		local FfmpegFuncs is f: ();
		if { !loadFuncs(dst: f) } then { return out; }
		local Int is fmt: openFormat(f: f, path: path);
		if { fmt == 0 } then { return out; }

		local CStructBuf is decBox: (bytes: 8);
		local Int is vIdx: if({ decBox:addr() != 0 }, {
			DynLib:callI32(
				f:fnFindBestStream, fmt as RawPtr, FfmpegAbi:AVMEDIA_TYPE_VIDEO,
				-1, -1, decBox:addr() as RawPtr, 0
			)
		}, { -1 });
		local Int is dec: if({ vIdx >= 0 }, { decBox:getI64(offset: 0) }, { 0 });
		decBox:free();

		local Int is ctx: if({ vIdx >= 0 && dec != 0 }, {
			openCodecContext(f: f, fmt: fmt, streamIdx: vIdx, dec: dec)
		}, { 0 });
		if { ctx == 0 } then {
			FfmpegFuncs:freeViaIndirect(fnPtr: f:fnFormatCloseInput, ptr: fmt);
			return out;
		}

		local Int is pkt: DynLib:callPtr(f:fnPacketAlloc) as Int;
		local Int is frm: DynLib:callPtr(f:fnFrameAlloc) as Int;
		local Boolean is got: false;
		if { pkt != 0 && frm != 0 } then {
			while { !got && DynLib:callI32(f:fnReadFrame, fmt as RawPtr, pkt as RawPtr) >= 0 } {
				local Int is si: Mem:loadS32(ptr: pkt, byteOffset: FfmpegAbi:OFF_AVPACKET_STREAM_INDEX);
				if { si == vIdx } then {
					if { DynLib:callI32(f:fnCodecSendPacket, ctx as RawPtr, pkt as RawPtr) >= 0 &&
						DynLib:callI32(f:fnCodecReceiveFrame, ctx as RawPtr, frm as RawPtr) >= 0 } then {
						got: true;
					}
				}
				DynLib:callVoid(f:fnPacketUnref, pkt as RawPtr);
			}
			if { !got } then {
				DynLib:callI32(f:fnCodecSendPacket, ctx as RawPtr, 0 as RawPtr);
				if { DynLib:callI32(f:fnCodecReceiveFrame, ctx as RawPtr, frm as RawPtr) >= 0 } then {
					got: true;
				}
			}
		}

		if { got } then {
			local Int is w: Mem:loadS32(ptr: frm, byteOffset: FfmpegAbi:OFF_AVFRAME_WIDTH);
			local Int is h: Mem:loadS32(ptr: frm, byteOffset: FfmpegAbi:OFF_AVFRAME_HEIGHT);
			local Int is pixFmt: Mem:loadS32(ptr: frm, byteOffset: FfmpegAbi:OFF_AVFRAME_FORMAT);
			if { w > 0 && h > 0 && pixFmt >= 0 } then {
				local Int is sws: DynLib:callPtr(
					f:fnSwsGetContext,
					w, h, pixFmt,
					w, h, FfmpegAbi:AV_PIX_FMT_BGRA,
					FfmpegAbi:SWS_BILINEAR,
					0 as RawPtr, 0 as RawPtr, 0 as RawPtr
				) as Int;
				if { sws != 0 } then {
					local PixelCanvas is canvas: (width: w, height: h);
					local CStructBuf is dstPtrs: (bytes: 32);
					local CStructBuf is dstStrides: (bytes: 16);
					if { canvas:pixelsAddr() != 0 && dstPtrs:addr() != 0 && dstStrides:addr() != 0 } then {
						dstPtrs:setI64(offset: 0, val: canvas:pixelsAddr());
						dstStrides:setI32(offset: 0, val: w * 4);
						DynLib:callI32(
							f:fnSwsScale,
							sws as RawPtr,
							(frm + FfmpegAbi:OFF_AVFRAME_DATA) as RawPtr,
							(frm + FfmpegAbi:OFF_AVFRAME_LINESIZE) as RawPtr,
							0,
							h,
							dstPtrs:addr() as RawPtr,
							dstStrides:addr() as RawPtr
						);
						out:canvas: canvas;
						out:width: w;
						out:height: h;
						out:valid: true;
					}
					dstPtrs:free();
					dstStrides:free();
					DynLib:callVoid(f:fnSwsFreeContext, sws as RawPtr);
				}
			}
		}

		FfmpegFuncs:freeViaIndirect(fnPtr: f:fnFrameFree, ptr: frm);
		FfmpegFuncs:freeViaIndirect(fnPtr: f:fnPacketFree, ptr: pkt);
		FfmpegFuncs:freeViaIndirect(fnPtr: f:fnCodecFreeContext, ptr: ctx);
		FfmpegFuncs:freeViaIndirect(fnPtr: f:fnFormatCloseInput, ptr: fmt);
		return out;
	}

	local Function of [Int] is hwDeviceCandidates(){
		local String is os: Process:osName();
		if { os == 'macos' } then {
			return [FfmpegAbi:AV_HWDEVICE_TYPE_VIDEOTOOLBOX, FfmpegAbi:AV_HWDEVICE_TYPE_VULKAN];
		}
		if { os == 'windows' } then {
			return [
				FfmpegAbi:AV_HWDEVICE_TYPE_D3D11VA,
				FfmpegAbi:AV_HWDEVICE_TYPE_DXVA2,
				FfmpegAbi:AV_HWDEVICE_TYPE_VULKAN
			];
		}
		return [
			FfmpegAbi:AV_HWDEVICE_TYPE_VULKAN,
			FfmpegAbi:AV_HWDEVICE_TYPE_VAAPI,
			FfmpegAbi:AV_HWDEVICE_TYPE_VDPAU
		];
	}

	## Attempts to attach a hardware device context to [vCtx]; returns `[hwPixFmt, hwDeviceCtx]`.
	local Function of [Int] is attachHwAccel(FfmpegFuncs is f, Int is vCtx, Int is vDec){
		if { vCtx == 0 || vDec == 0 || !f:hasHwAccel() } then {
			return [FfmpegAbi:AV_PIX_FMT_NONE, 0];
		}
		local [Int] is candidates: hwDeviceCandidates();
		local CStructBuf is devBox: (bytes: 8);
		if { devBox:addr() == 0 } then { return [FfmpegAbi:AV_PIX_FMT_NONE, 0]; }
		local Int is ci: 0;
		while { ci < candidates:length() } {
			local Int is hwType: candidates:get(index: ci);
			local Int is cfgIdx: 0;
			local Int is cfg: DynLib:callPtr(f:fnCodecGetHwConfig, vDec as RawPtr, cfgIdx) as Int;
			while { cfg != 0 } {
				local Int is methods: Mem:loadS32(ptr: cfg, byteOffset: FfmpegAbi:OFF_AVCODECHWCONFIG_METHODS);
				local Int is devType: Mem:loadS32(ptr: cfg, byteOffset: FfmpegAbi:OFF_AVCODECHWCONFIG_DEVICE_TYPE);
				if { (methods & FfmpegAbi:AV_CODEC_HW_CONFIG_METHOD_HW_DEVICE_CTX) != 0 && devType == hwType } then {
					devBox:setI64(offset: 0, val: 0);
					local Int is rc: DynLib:callI32(
						f:fnHwDeviceCtxCreate, devBox:addr() as RawPtr, hwType, 0 as RawPtr, 0 as RawPtr, 0
					);
					local Int is dev: devBox:getI64(offset: 0);
					if { rc >= 0 && dev != 0 } then {
						local Int is pixFmt: Mem:loadS32(ptr: cfg, byteOffset: FfmpegAbi:OFF_AVCODECHWCONFIG_PIX_FMT);
						local Int is devRef: DynLib:callPtr(f:fnBufferRef, dev as RawPtr) as Int;
						Mem:storeI64(ptr: vCtx, byteOffset: FfmpegAbi:OFF_AVCODECCONTEXT_HW_DEVICE_CTX, val: devRef);
						devBox:free();
						return [pixFmt, dev];
					}
				}
				cfgIdx++;
				cfg: DynLib:callPtr(f:fnCodecGetHwConfig, vDec as RawPtr, cfgIdx) as Int;
			}
			ci++;
		}
		devBox:free();
		return [FfmpegAbi:AV_PIX_FMT_NONE, 0];
	}

	## Opens a video codec context with hardware acceleration when supported, falling back to software decode.
	## Returns `[vCtx, hwPixFmt, hwDeviceCtx]`.
	local Function of [Int] is openVideoCodecWithHwAccel(FfmpegFuncs is f, Int is fmt, Int is vIdx, Int is vDec){
		local Int is st: streamPtrAt(fmt: fmt, idx: vIdx);
		if { st == 0 || vDec == 0 } then { return [0, FfmpegAbi:AV_PIX_FMT_NONE, 0]; }
		local Int is codecpar: Mem:loadI64(ptr: st, byteOffset: FfmpegAbi:OFF_AVSTREAM_CODECPAR);
		if { codecpar == 0 } then { return [0, FfmpegAbi:AV_PIX_FMT_NONE, 0]; }

		local Int is ctx: DynLib:callPtr(f:fnCodecAllocContext3, vDec as RawPtr) as Int;
		if { ctx == 0 } then { return [0, FfmpegAbi:AV_PIX_FMT_NONE, 0]; }
		if { DynLib:callI32(f:fnCodecParametersToContext, ctx as RawPtr, codecpar as RawPtr) < 0 } then {
			FfmpegFuncs:freeViaIndirect(fnPtr: f:fnCodecFreeContext, ptr: ctx);
			return [0, FfmpegAbi:AV_PIX_FMT_NONE, 0];
		}

		local [Int] is hw: attachHwAccel(f: f, vCtx: ctx, vDec: vDec);
		local Int is hwPixFmt: hw:get(index: 0);
		local Int is hwDev: hw:get(index: 1);
		if { DynLib:callI32(f:fnCodecOpen2, ctx as RawPtr, vDec as RawPtr, 0 as RawPtr) >= 0 } then {
			return [ctx, hwPixFmt, hwDev];
		}

		# Hardware open failed: clean up and fall back to software decode.
		FfmpegFuncs:freeViaIndirect(fnPtr: f:fnCodecFreeContext, ptr: ctx);
		if { hwDev != 0 } then {
			FfmpegFuncs:freeViaIndirect(fnPtr: f:fnBufferUnref, ptr: hwDev);
		}
		local Int is swCtx: openCodecContext(f: f, fmt: fmt, streamIdx: vIdx, dec: vDec);
		return [swCtx, FfmpegAbi:AV_PIX_FMT_NONE, 0];
	}

	local Function of Int is initResampler(FfmpegFuncs is f, Int is aCtx, Int is sr, Int is ch){
		local Int is inSr: Mem:loadS32(ptr: aCtx, byteOffset: FfmpegAbi:OFF_AVCODECCONTEXT_SAMPLE_RATE);
		local Int is inFmt: Mem:loadS32(ptr: aCtx, byteOffset: FfmpegAbi:OFF_AVCODECCONTEXT_SAMPLE_FMT);
		local CStructBuf is outCh: (bytes: FfmpegAbi:SIZE_AVCHANNELLAYOUT);
		local CStructBuf is swrBox: (bytes: 8);
		local Int is swr: 0;
		if { outCh:addr() != 0 && swrBox:addr() != 0 } then {
			DynLib:callVoid(f:fnChannelLayoutDefault, outCh:addr() as RawPtr, ch);
			DynLib:callI32(
				f:fnSwrAllocSetOpts2,
				swrBox:addr() as RawPtr,
				outCh:addr() as RawPtr,
				FfmpegAbi:AV_SAMPLE_FMT_S16,
				sr,
				(aCtx + FfmpegAbi:OFF_AVCODECCONTEXT_CH_LAYOUT) as RawPtr,
				inFmt,
				inSr,
				0,
				0 as RawPtr
			);
			swr: swrBox:getI64(offset: 0);
			if { swr != 0 && DynLib:callI32(f:fnSwrInit, swr as RawPtr) < 0 } then {
				FfmpegFuncs:freeViaIndirect(fnPtr: f:fnSwrFree, ptr: swr);
				swr: 0;
			}
		}
		outCh:free();
		swrBox:free();
		return swr;
	}

	replace Function of MediaStreamInfo is streamOpen(String is path){
		local MediaStreamInfo is info: ();
		if { path == '' } then { return info; }
		local FfmpegFuncs is f: ();
		if { !loadFuncs(dst: f) } then { return info; }
		local Int is fmt: openFormat(f: f, path: path);
		if { fmt == 0 } then { return info; }

		local CStructBuf is aDecBox: (bytes: 8);
		local CStructBuf is vDecBox: (bytes: 8);
		local Int is aIdx: if({ aDecBox:addr() != 0 }, {
			DynLib:callI32(
				f:fnFindBestStream, fmt as RawPtr, FfmpegAbi:AVMEDIA_TYPE_AUDIO,
				-1, -1, aDecBox:addr() as RawPtr, 0
			)
		}, { -1 });
		local Int is vIdx: if({ vDecBox:addr() != 0 }, {
			DynLib:callI32(
				f:fnFindBestStream, fmt as RawPtr, FfmpegAbi:AVMEDIA_TYPE_VIDEO,
				-1, -1, vDecBox:addr() as RawPtr, 0
			)
		}, { -1 });
		local Int is aDec: if({ aIdx >= 0 }, { aDecBox:getI64(offset: 0) }, { 0 });
		local Int is vDec: if({ vIdx >= 0 }, { vDecBox:getI64(offset: 0) }, { 0 });
		aDecBox:free();
		vDecBox:free();

		local Int is aCtx: 0;
		local Int is swr: 0;
		local Int is sr: 44100;
		local Int is ch: 2;
		if { aIdx >= 0 && aDec != 0 } then {
			aCtx: openCodecContext(f: f, fmt: fmt, streamIdx: aIdx, dec: aDec);
			if { aCtx != 0 } then {
				local Int is inSr: Mem:loadS32(ptr: aCtx, byteOffset: FfmpegAbi:OFF_AVCODECCONTEXT_SAMPLE_RATE);
				local Int is inCh: Mem:loadS32(ptr: aCtx, byteOffset: FfmpegAbi:OFF_AVCODECCONTEXT_CH_LAYOUT_NB_CHANNELS);
				sr: if({ inSr > 0 }, { inSr }, { 44100 });
				ch: if({ inCh > 2 }, { 2 }, { if({ inCh > 0 }, { inCh }, { 2 }) });
				swr: initResampler(f: f, aCtx: aCtx, sr: sr, ch: ch);
				if { swr == 0 } then {
					FfmpegFuncs:freeViaIndirect(fnPtr: f:fnCodecFreeContext, ptr: aCtx);
					aCtx: 0;
					aIdx: -1;
				}
			} else {
				aIdx: -1;
			}
		} else {
			aIdx: -1;
		}

		local Int is vCtx: 0;
		local Int is hwPixFmt: FfmpegAbi:AV_PIX_FMT_NONE;
		local Int is hwDeviceCtx: 0;
		local Int is vw: 0;
		local Int is vh: 0;
		if { vIdx >= 0 && vDec != 0 } then {
			local [Int] is vOpened: openVideoCodecWithHwAccel(f: f, fmt: fmt, vIdx: vIdx, vDec: vDec);
			vCtx: vOpened:get(index: 0);
			hwPixFmt: vOpened:get(index: 1);
			hwDeviceCtx: vOpened:get(index: 2);
			if { vCtx != 0 } then {
				vw: Mem:loadS32(ptr: vCtx, byteOffset: FfmpegAbi:OFF_AVCODECCONTEXT_WIDTH);
				vh: Mem:loadS32(ptr: vCtx, byteOffset: FfmpegAbi:OFF_AVCODECCONTEXT_HEIGHT);
			} else {
				vIdx: -1;
			}
		} else {
			vIdx: -1;
		}

		if { aIdx < 0 && vIdx < 0 } then {
			FfmpegFuncs:freeViaIndirect(fnPtr: f:fnFormatCloseInput, ptr: fmt);
			return info;
		}

		local Int is durUs: Mem:loadI64(ptr: fmt, byteOffset: FfmpegAbi:OFF_AVFORMATCONTEXT_DURATION);
		local Int is durMs: if({ durUs > 0 }, { durUs / 1000 }, { 0 });
		local Boolean is hasHw: hwDeviceCtx != 0 && hwPixFmt != FfmpegAbi:AV_PIX_FMT_NONE;

		local FfmpegStreamSlot is slot: (
			f: f,
			fmt: fmt,
			aIdx: aIdx,
			vIdx: vIdx,
			aCtx: aCtx,
			vCtx: vCtx,
			swr: swr,
			swsSrcFmt: FfmpegAbi:AV_PIX_FMT_NONE,
			hwPixFmt: hwPixFmt,
			hwDeviceCtx: hwDeviceCtx,
			sampleRate: sr,
			channels: ch,
			aFrm: DynLib:callPtr(f:fnFrameAlloc) as Int,
			vFrm: DynLib:callPtr(f:fnFrameAlloc) as Int,
			swFrm: DynLib:callPtr(f:fnFrameAlloc) as Int,
			tmpPkt: DynLib:callPtr(f:fnPacketAlloc) as Int
		);
		local Int is h: 0;
		FfmpegBackend:state:with(action: { (FfmpegState is st)
			h: st:allocHandle(slot: slot);
		});
		info:handle: h;
		info:hasAudio: aIdx >= 0;
		info:hasVideo: vIdx >= 0;
		info:hwAccel: hasHw;
		info:sampleRate: sr;
		info:channels: ch;
		info:width: vw;
		info:height: vh;
		info:durationMs: durMs;
		return info;
	}

	replace Function of Boolean is streamSeek(Int is handle, Int is posMs){
		local Int is idx: handle - 1;
		if { idx < 0 } then { return false; }
		local Boolean is ok: false;
		FfmpegBackend:state:with(action: { (FfmpegState is st)
			if { idx < st:slots:length() } then {
				ok: st:slots:get(index: idx):seek(posMs: posMs);
			}
		});
		return ok;
	}

	replace Function of MediaAudioChunk is streamReadAudio(Int is handle, List of Byte is outPcm, Int is maxBytes){
		local MediaAudioChunk is chunk: ();
		local Int is idx: handle - 1;
		if { idx < 0 || maxBytes <= 0 } then { return chunk; }
		FfmpegBackend:state:with(action: { (FfmpegState is st)
			if { idx < st:slots:length() } then {
				chunk: st:slots:get(index: idx):readAudio(outPcm: outPcm, maxBytes: maxBytes);
			}
		});
		return chunk;
	}

	replace Function of MediaVideoResult is streamReadVideo(Int is handle, PixelCanvas is dstCanvas){
		local MediaVideoResult is res: (status: MediaFrameStatus:ERROR, ptsMs: 0);
		local Int is idx: handle - 1;
		if { idx < 0 } then { return res; }
		FfmpegBackend:state:with(action: { (FfmpegState is st)
			if { idx < st:slots:length() } then {
				res: st:slots:get(index: idx):readVideo(dstCanvas: dstCanvas);
			}
		});
		return res;
	}

	replace Function is streamClose(Int is handle){
		local Int is idx: handle - 1;
		if { idx < 0 } then { return; }
		FfmpegBackend:state:with(action: { (FfmpegState is st)
			if { idx < st:slots:length() } then {
				st:slots:get(index: idx):close();
			}
		});
	}
}
