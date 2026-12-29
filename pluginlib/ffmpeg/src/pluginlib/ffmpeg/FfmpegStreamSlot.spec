#! Package pluginlib:ffmpeg
#! Active FFmpeg demuxer/decoder slot owned by [FfmpegState].

Class is FfmpegStreamSlot{
	replace [String] is namespace: ['pluginlib', 'ffmpeg'];

	merge [[String]] is using: [
		['base', 'fabric', PixelCanvas],
		['base', 'math', as Math()],
		['base', 'media', [MediaAudioChunk, MediaFrameStatus, MediaVideoResult]],
		['base', 'struct', List],
		['base', 'sys', [as DynLib(), as Mem()]],
		['pluginlib', 'ffmpeg', [FfmpegAbi, FfmpegFuncs]]
	];

	FfmpegFuncs is f: ();
	Int is fmt: 0;
	Int is aIdx: -1;
	Int is vIdx: -1;
	Int is aCtx: 0;
	Int is vCtx: 0;
	Int is swr: 0;
	Int is sws: 0;
	Int is swsDstW: 0;
	Int is swsDstH: 0;
	Int is swsSrcW: 0;
	Int is swsSrcH: 0;
	Int is swsSrcFmt: -1;
	Int is hwPixFmt: -1;
	Int is hwDeviceCtx: 0;
	Int is sampleRate: 44100;
	Int is channels: 2;
	Int is lastAudioPtsMs: 0;
	Int is aFrm: 0;
	Int is vFrm: 0;
	Int is swFrm: 0;
	Int is tmpPkt: 0;
	[Int] is aPkts: [];
	Int is aHead: 0;
	[Int] is vPkts: [];
	Int is vHead: 0;
	Boolean is eof: false;

	# Reusable native scratch buffers to avoid per-frame allocations.
	Int is pcmScratch: 0;
	Int is pcmScratchCap: 0;
	Int is ptrBuf: 0;
	Int is dstPtrsBuf: 0;
	Int is dstStrideBuf: 0;

	local Function is ensureScratchBufs(){
		if { ptrBuf == 0 } then { ptrBuf: Mem:alloc(bytes: 8); }
		if { dstPtrsBuf == 0 } then {
			dstPtrsBuf: Mem:alloc(bytes: 32);
			if { dstPtrsBuf != 0 } then { Mem:set(dst: dstPtrsBuf, byteVal: 0, bytes: 32); }
		}
		if { dstStrideBuf == 0 } then {
			dstStrideBuf: Mem:alloc(bytes: 16);
			if { dstStrideBuf != 0 } then { Mem:set(dst: dstStrideBuf, byteVal: 0, bytes: 16); }
		}
	}

	local Function is freePkt(Int is pkt){
		if { pkt == 0 } then { return; }
		ensureScratchBufs();
		if { ptrBuf != 0 } then {
			Mem:storeI64(ptr: ptrBuf, byteOffset: 0, val: pkt);
			DynLib:callVoid(f:fnPacketFree, ptrBuf as RawPtr);
		}
	}

	local Function is pushAudioPkt(){
		local Int is p: DynLib:callPtr(f:fnPacketAlloc) as Int;
		if { p == 0 } then {
			DynLib:callVoid(f:fnPacketUnref, tmpPkt as RawPtr);
			return;
		}
		DynLib:callVoid(f:fnPacketMoveRef, p as RawPtr, tmpPkt as RawPtr);
		aPkts:push(item: p);
	}

	local Function is pushVideoPkt(){
		local Int is p: DynLib:callPtr(f:fnPacketAlloc) as Int;
		if { p == 0 } then {
			DynLib:callVoid(f:fnPacketUnref, tmpPkt as RawPtr);
			return;
		}
		DynLib:callVoid(f:fnPacketMoveRef, p as RawPtr, tmpPkt as RawPtr);
		vPkts:push(item: p);
	}

	local Function of Int is popAudioPkt(){
		if { aHead >= aPkts:length() } then { return 0; }
		local Int is p: aPkts:get(index: aHead);
		aHead++;
		if { aHead >= aPkts:length() } then {
			aPkts: [];
			aHead: 0;
		} else if { aHead >= 64 } then {
			local [Int] is next: [];
			local Int is i: aHead;
			while { i < aPkts:length() } {
				next:push(item: aPkts:get(index: i));
				i++;
			}
			aPkts: next;
			aHead: 0;
		}
		return p;
	}

	local Function of Int is popVideoPkt(){
		if { vHead >= vPkts:length() } then { return 0; }
		local Int is p: vPkts:get(index: vHead);
		vHead++;
		if { vHead >= vPkts:length() } then {
			vPkts: [];
			vHead: 0;
		} else if { vHead >= 64 } then {
			local [Int] is next: [];
			local Int is i: vHead;
			while { i < vPkts:length() } {
				next:push(item: vPkts:get(index: i));
				i++;
			}
			vPkts: next;
			vHead: 0;
		}
		return p;
	}

	local Function is clearQueues(){
		while { aHead < aPkts:length() } {
			freePkt(pkt: aPkts:get(index: aHead));
			aHead++;
		}
		aPkts: [];
		aHead: 0;
		while { vHead < vPkts:length() } {
			freePkt(pkt: vPkts:get(index: vHead));
			vHead++;
		}
		vPkts: [];
		vHead: 0;
	}

	local Function of Int is streamPtr(Int is idx){
		local Int is streamsArr: Mem:loadI64(ptr: fmt, byteOffset: FfmpegAbi:OFF_AVFORMATCONTEXT_STREAMS);
		if { streamsArr == 0 || idx < 0 } then { return 0; }
		return Mem:loadI64(ptr: streamsArr, byteOffset: idx * 8);
	}

	local Function of Int is framePtsMs(Int is stIdx, Int is frm){
		local Int is pts: Mem:loadI64(ptr: frm, byteOffset: FfmpegAbi:OFF_AVFRAME_BEST_EFFORT_TIMESTAMP);
		if { pts == FfmpegAbi:AV_NOPTS_VALUE } then { return 0; }
		local Int is st: streamPtr(idx: stIdx);
		if { st == 0 } then { return 0; }
		local Int is num: Mem:loadS32(ptr: st, byteOffset: FfmpegAbi:OFF_AVSTREAM_TIME_BASE_NUM);
		local Int is den: Mem:loadS32(ptr: st, byteOffset: FfmpegAbi:OFF_AVSTREAM_TIME_BASE_DEN);
		if { den <= 0 } then { return 0; }
		return Math:toInt(value: ((num as Float) / (den as Float)) * (pts as Float) * 1000.0);
	}

	## Seeks this stream to [posMs] milliseconds, flushing queued packets and decoder buffers.
	Function of Boolean is seek(Int is posMs){
		if { fmt == 0 } then { return false; }
		local Int is safePos: if({ posMs < 0 }, { 0 }, { posMs });
		local Int is ts: safePos * 1000;
		local Int is rc: DynLib:callI32(
			f:fnSeekFrame, fmt as RawPtr, -1, ts, FfmpegAbi:AVSEEK_FLAG_BACKWARD
		);
		if { rc < 0 } then { return false; }
		clearQueues();
		if { aCtx != 0 } then { DynLib:callVoid(f:fnCodecFlushBuffers, aCtx as RawPtr); }
		if { vCtx != 0 } then { DynLib:callVoid(f:fnCodecFlushBuffers, vCtx as RawPtr); }
		if { swr != 0 } then { drainSwrDiscard(); }
		lastAudioPtsMs: safePos;
		eof: false;
		return true;
	}

	local Function is drainSwrDiscard(){
		ensureScratchBufs();
		if { ptrBuf == 0 } then { return; }
		local Int is needBytes: 4096 * channels * 2;
		if { pcmScratchCap < needBytes } then {
			if { pcmScratch != 0 } then { Mem:free(ptr: pcmScratch); }
			pcmScratch: Mem:alloc(bytes: needBytes);
			pcmScratchCap: if({ pcmScratch != 0 }, { needBytes }, { 0 });
		}
		if { pcmScratch == 0 } then { return; }
		local Int is guard: 0;
		while { guard < 16 } {
			Mem:storeI64(ptr: ptrBuf, byteOffset: 0, val: pcmScratch);
			local Int is n: DynLib:callI32(f:fnSwrConvert, swr as RawPtr, ptrBuf as RawPtr, 4096, 0 as RawPtr, 0);
			if { n <= 0 } then { guard: 16; } else { guard++; }
		}
	}

	local Function is copyPcmBytes(List of Byte is outPcm, Int is byteCount){
		local Int is bi: 0;
		while { bi < byteCount } {
			outPcm:push(item: Mem:loadByte(ptr: pcmScratch, byteOffset: bi) as Byte);
			bi++;
		}
	}

	## Decodes and resamples up to [maxBytes] of S16LE PCM into [outPcm].
	Function of MediaAudioChunk is readAudio(List of Byte is outPcm, Int is maxBytes){
		if { fmt == 0 || aCtx == 0 || swr == 0 || aFrm == 0 || maxBytes <= 0 } then { return MediaAudioChunk(); }
		ensureScratchBufs();
		if { ptrBuf == 0 } then { return MediaAudioChunk(); }
		if { pcmScratchCap < maxBytes } then {
			if { pcmScratch != 0 } then { Mem:free(ptr: pcmScratch); }
			pcmScratch: Mem:alloc(bytes: maxBytes);
			if { pcmScratch == 0 } then {
				pcmScratchCap: 0;
				return MediaAudioChunk();
			}
			pcmScratchCap: maxBytes;
		}
		local Int is frameBytes: channels * 2;
		local Int is maxOutSamples: maxBytes / frameBytes;
		if { maxOutSamples <= 0 } then { return MediaAudioChunk(); }

		# Drain any samples already buffered inside SwrContext before decoding more packets.
		Mem:storeI64(ptr: ptrBuf, byteOffset: 0, val: pcmScratch);
		local Int is drained: DynLib:callI32(
			f:fnSwrConvert, swr as RawPtr, ptrBuf as RawPtr, maxOutSamples, 0 as RawPtr, 0
		);
		if { drained > 0 } then {
			local Int is drainedBytes: drained * frameBytes;
			copyPcmBytes(outPcm: outPcm, byteCount: drainedBytes);
			local Int is sr: if({ sampleRate > 0 }, { sampleRate }, { 44100 });
			lastAudioPtsMs: lastAudioPtsMs + (drained * 1000) / sr;
			return MediaAudioChunk(bytesRead: drainedBytes, ptsMs: lastAudioPtsMs);
		}

		while { true } {
			if { DynLib:callI32(f:fnCodecReceiveFrame, aCtx as RawPtr, aFrm as RawPtr) >= 0 } then {
				Mem:storeI64(ptr: ptrBuf, byteOffset: 0, val: pcmScratch);
				local Int is extData: Mem:loadI64(ptr: aFrm, byteOffset: FfmpegAbi:OFF_AVFRAME_EXTENDED_DATA);
				local Int is nbSamples: Mem:loadS32(ptr: aFrm, byteOffset: FfmpegAbi:OFF_AVFRAME_NB_SAMPLES);
				local Int is converted: DynLib:callI32(
					f:fnSwrConvert,
					swr as RawPtr,
					ptrBuf as RawPtr,
					maxOutSamples,
					extData as RawPtr,
					nbSamples
				);
				local Int is ptsMs: framePtsMs(stIdx: aIdx, frm: aFrm);
				DynLib:callVoid(f:fnFrameUnref, aFrm as RawPtr);
				if { converted > 0 } then {
					local Int is byteCount: converted * frameBytes;
					copyPcmBytes(outPcm: outPcm, byteCount: byteCount);
					lastAudioPtsMs: ptsMs;
					return MediaAudioChunk(bytesRead: byteCount, ptsMs: ptsMs);
				}
			} else {
				local Int is qp: popAudioPkt();
				if { qp != 0 } then {
					DynLib:callI32(f:fnCodecSendPacket, aCtx as RawPtr, qp as RawPtr);
					freePkt(pkt: qp);
				} else if { eof } then {
					return MediaAudioChunk(bytesRead: 0, ptsMs: 0);
				} else if { DynLib:callI32(f:fnReadFrame, fmt as RawPtr, tmpPkt as RawPtr) < 0 } then {
					eof: true;
					DynLib:callI32(f:fnCodecSendPacket, aCtx as RawPtr, 0 as RawPtr);
				} else {
					local Int is si: Mem:loadS32(ptr: tmpPkt, byteOffset: FfmpegAbi:OFF_AVPACKET_STREAM_INDEX);
					if { si == aIdx } then {
						DynLib:callI32(f:fnCodecSendPacket, aCtx as RawPtr, tmpPkt as RawPtr);
						DynLib:callVoid(f:fnPacketUnref, tmpPkt as RawPtr);
					} else if { si == vIdx } then {
						pushVideoPkt();
					} else {
						DynLib:callVoid(f:fnPacketUnref, tmpPkt as RawPtr);
					}
				}
			}
		}
		return MediaAudioChunk();
	}

	## Decodes and scales the next video frame directly into [dstCanvas].
	Function of MediaVideoResult is readVideo(PixelCanvas is dstCanvas){
		local Int is dstW: dstCanvas:width;
		local Int is dstH: dstCanvas:height;
		local Int is outArgb: dstCanvas:pixelsAddr();
		if { fmt == 0 || vCtx == 0 || vFrm == 0 || outArgb == 0 || dstW <= 0 || dstH <= 0 } then {
			return MediaVideoResult(status: MediaFrameStatus:ERROR, ptsMs: 0);
		}
		ensureScratchBufs();
		if { dstPtrsBuf == 0 || dstStrideBuf == 0 } then {
			return MediaVideoResult(status: MediaFrameStatus:ERROR, ptsMs: 0);
		}

		while { true } {
			if { DynLib:callI32(f:fnCodecReceiveFrame, vCtx as RawPtr, vFrm as RawPtr) >= 0 } then {
				local Int is srcFrm: vFrm;
				local Int is vFmt: Mem:loadS32(ptr: vFrm, byteOffset: FfmpegAbi:OFF_AVFRAME_FORMAT);
				if { hwPixFmt != FfmpegAbi:AV_PIX_FMT_NONE && vFmt == hwPixFmt && swFrm != 0 && f:fnHwFrameTransferData != 0 } then {
					DynLib:callVoid(f:fnFrameUnref, swFrm as RawPtr);
					if { DynLib:callI32(f:fnHwFrameTransferData, swFrm as RawPtr, vFrm as RawPtr, 0) >= 0 } then {
						srcFrm: swFrm;
					}
				}
				local Int is srcW: Mem:loadS32(ptr: srcFrm, byteOffset: FfmpegAbi:OFF_AVFRAME_WIDTH);
				local Int is srcH: Mem:loadS32(ptr: srcFrm, byteOffset: FfmpegAbi:OFF_AVFRAME_HEIGHT);
				local Int is srcFmt: Mem:loadS32(ptr: srcFrm, byteOffset: FfmpegAbi:OFF_AVFRAME_FORMAT);
				if { srcW > 0 && srcH > 0 && srcFmt >= 0 } then {
					if { sws == 0 || swsDstW != dstW || swsDstH != dstH ||
						swsSrcW != srcW || swsSrcH != srcH || swsSrcFmt != srcFmt } then {
						if { sws != 0 } then { DynLib:callVoid(f:fnSwsFreeContext, sws as RawPtr); }
						sws: DynLib:callPtr(
							f:fnSwsGetContext,
							srcW, srcH, srcFmt,
							dstW, dstH, FfmpegAbi:AV_PIX_FMT_BGRA,
							FfmpegAbi:SWS_BILINEAR,
							0 as RawPtr, 0 as RawPtr, 0 as RawPtr
						) as Int;
						swsDstW: dstW;
						swsDstH: dstH;
						swsSrcW: srcW;
						swsSrcH: srcH;
						swsSrcFmt: srcFmt;
					}
					if { sws != 0 } then {
						Mem:storeI64(ptr: dstPtrsBuf, byteOffset: 0, val: outArgb);
						Mem:storeI32(ptr: dstStrideBuf, byteOffset: 0, val: dstW * 4);
						DynLib:callI32(
							f:fnSwsScale,
							sws as RawPtr,
							(srcFrm + FfmpegAbi:OFF_AVFRAME_DATA) as RawPtr,
							(srcFrm + FfmpegAbi:OFF_AVFRAME_LINESIZE) as RawPtr,
							0,
							srcH,
							dstPtrsBuf as RawPtr,
							dstStrideBuf as RawPtr
						);
					}
				}
				local Int is ptsMs: framePtsMs(stIdx: vIdx, frm: vFrm);
				if { srcFrm == swFrm } then { DynLib:callVoid(f:fnFrameUnref, swFrm as RawPtr); }
				DynLib:callVoid(f:fnFrameUnref, vFrm as RawPtr);
				return MediaVideoResult(status: MediaFrameStatus:FRAME, ptsMs: ptsMs);
			} else {
				local Int is qp: popVideoPkt();
				if { qp != 0 } then {
					DynLib:callI32(f:fnCodecSendPacket, vCtx as RawPtr, qp as RawPtr);
					freePkt(pkt: qp);
				} else if { eof } then {
					return MediaVideoResult(status: MediaFrameStatus:EOF, ptsMs: 0);
				} else if { DynLib:callI32(f:fnReadFrame, fmt as RawPtr, tmpPkt as RawPtr) < 0 } then {
					eof: true;
					DynLib:callI32(f:fnCodecSendPacket, vCtx as RawPtr, 0 as RawPtr);
				} else {
					local Int is si: Mem:loadS32(ptr: tmpPkt, byteOffset: FfmpegAbi:OFF_AVPACKET_STREAM_INDEX);
					if { si == vIdx } then {
						DynLib:callI32(f:fnCodecSendPacket, vCtx as RawPtr, tmpPkt as RawPtr);
						DynLib:callVoid(f:fnPacketUnref, tmpPkt as RawPtr);
					} else if { si == aIdx } then {
						pushAudioPkt();
					} else {
						DynLib:callVoid(f:fnPacketUnref, tmpPkt as RawPtr);
					}
				}
			}
		}
		return MediaVideoResult(status: MediaFrameStatus:ERROR, ptsMs: 0);
	}

	## Releases all FFmpeg contexts, queued packets, and native scratch buffers.
	Function is close(){
		clearQueues();
		if { sws != 0 } then { DynLib:callVoid(f:fnSwsFreeContext, sws as RawPtr); sws: 0; }
		if { swr != 0 } then { FfmpegFuncs:freeViaIndirect(fnPtr: f:fnSwrFree, ptr: swr); swr: 0; }
		if { aFrm != 0 } then { FfmpegFuncs:freeViaIndirect(fnPtr: f:fnFrameFree, ptr: aFrm); aFrm: 0; }
		if { vFrm != 0 } then { FfmpegFuncs:freeViaIndirect(fnPtr: f:fnFrameFree, ptr: vFrm); vFrm: 0; }
		if { swFrm != 0 } then { FfmpegFuncs:freeViaIndirect(fnPtr: f:fnFrameFree, ptr: swFrm); swFrm: 0; }
		if { tmpPkt != 0 } then { FfmpegFuncs:freeViaIndirect(fnPtr: f:fnPacketFree, ptr: tmpPkt); tmpPkt: 0; }
		if { aCtx != 0 } then { FfmpegFuncs:freeViaIndirect(fnPtr: f:fnCodecFreeContext, ptr: aCtx); aCtx: 0; }
		if { vCtx != 0 } then { FfmpegFuncs:freeViaIndirect(fnPtr: f:fnCodecFreeContext, ptr: vCtx); vCtx: 0; }
		if { hwDeviceCtx != 0 } then { FfmpegFuncs:freeViaIndirect(fnPtr: f:fnBufferUnref, ptr: hwDeviceCtx); hwDeviceCtx: 0; }
		hwPixFmt: FfmpegAbi:AV_PIX_FMT_NONE;
		if { fmt != 0 } then { FfmpegFuncs:freeViaIndirect(fnPtr: f:fnFormatCloseInput, ptr: fmt); fmt: 0; }
		if { pcmScratch != 0 } then { Mem:free(ptr: pcmScratch); pcmScratch: 0; pcmScratchCap: 0; }
		if { ptrBuf != 0 } then { Mem:free(ptr: ptrBuf); ptrBuf: 0; }
		if { dstPtrsBuf != 0 } then { Mem:free(ptr: dstPtrsBuf); dstPtrsBuf: 0; }
		if { dstStrideBuf != 0 } then { Mem:free(ptr: dstStrideBuf); dstStrideBuf: 0; }
		aIdx: -1;
		vIdx: -1;
		eof: false;
	}
}
