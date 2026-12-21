#! Package pluginlib:ffmpeg
#! Resolved FFmpeg C symbol addresses shared across [FfmpegBackend] and [FfmpegStreamSlot].

Class is FfmpegFuncs{
	replace [String] is namespace: ['pluginlib', 'ffmpeg'];

	merge [[String]] is using: [
		['base', 'sys', [CStructBuf, as DynLib()]]
	];

	Int is fnCodecIterate: 0;
	Int is fnCodecIsDecoder: 0;
	Int is fnFormatOpenInput: 0;
	Int is fnFormatFindStreamInfo: 0;
	Int is fnFormatCloseInput: 0;
	Int is fnFindBestStream: 0;
	Int is fnReadFrame: 0;
	Int is fnSeekFrame: 0;
	Int is fnCodecAllocContext3: 0;
	Int is fnCodecParametersToContext: 0;
	Int is fnCodecOpen2: 0;
	Int is fnCodecFreeContext: 0;
	Int is fnCodecSendPacket: 0;
	Int is fnCodecReceiveFrame: 0;
	Int is fnCodecFlushBuffers: 0;
	Int is fnCodecGetHwConfig: 0;
	Int is fnPacketAlloc: 0;
	Int is fnPacketFree: 0;
	Int is fnPacketUnref: 0;
	Int is fnPacketMoveRef: 0;
	Int is fnFrameAlloc: 0;
	Int is fnFrameFree: 0;
	Int is fnFrameUnref: 0;
	Int is fnChannelLayoutDefault: 0;
	Int is fnHwDeviceCtxCreate: 0;
	Int is fnHwFrameTransferData: 0;
	Int is fnBufferRef: 0;
	Int is fnBufferUnref: 0;
	Int is fnSwrAllocSetOpts2: 0;
	Int is fnSwrInit: 0;
	Int is fnSwrConvert: 0;
	Int is fnSwrFree: 0;
	Int is fnSwsGetContext: 0;
	Int is fnSwsScale: 0;
	Int is fnSwsFreeContext: 0;

	## Returns `true` when every required FFmpeg symbol is resolved.
	Function of Boolean is isReady(){
		return fnCodecIterate != 0 && fnCodecIsDecoder != 0 &&
			fnFormatOpenInput != 0 && fnFormatFindStreamInfo != 0 && fnFormatCloseInput != 0 &&
			fnFindBestStream != 0 && fnReadFrame != 0 && fnSeekFrame != 0 &&
			fnCodecAllocContext3 != 0 && fnCodecParametersToContext != 0 && fnCodecOpen2 != 0 &&
			fnCodecFreeContext != 0 && fnCodecSendPacket != 0 && fnCodecReceiveFrame != 0 &&
			fnCodecFlushBuffers != 0 && fnPacketAlloc != 0 && fnPacketFree != 0 &&
			fnPacketUnref != 0 && fnPacketMoveRef != 0 && fnFrameAlloc != 0 &&
			fnFrameFree != 0 && fnFrameUnref != 0 && fnChannelLayoutDefault != 0 &&
			fnSwrAllocSetOpts2 != 0 && fnSwrInit != 0 && fnSwrConvert != 0 && fnSwrFree != 0 &&
			fnSwsGetContext != 0 && fnSwsScale != 0 && fnSwsFreeContext != 0;
	}

	## Returns `true` when optional FFmpeg hardware-acceleration symbols are resolved.
	Function of Boolean is hasHwAccel(){
		return fnCodecGetHwConfig != 0 && fnHwDeviceCtxCreate != 0 &&
			fnHwFrameTransferData != 0 && fnBufferRef != 0 && fnBufferUnref != 0;
	}

	## Copies all resolved function pointers into [dst].
	Function is copyInto(FfmpegFuncs is dst){
		dst:fnCodecIterate: fnCodecIterate;
		dst:fnCodecIsDecoder: fnCodecIsDecoder;
		dst:fnFormatOpenInput: fnFormatOpenInput;
		dst:fnFormatFindStreamInfo: fnFormatFindStreamInfo;
		dst:fnFormatCloseInput: fnFormatCloseInput;
		dst:fnFindBestStream: fnFindBestStream;
		dst:fnReadFrame: fnReadFrame;
		dst:fnSeekFrame: fnSeekFrame;
		dst:fnCodecAllocContext3: fnCodecAllocContext3;
		dst:fnCodecParametersToContext: fnCodecParametersToContext;
		dst:fnCodecOpen2: fnCodecOpen2;
		dst:fnCodecFreeContext: fnCodecFreeContext;
		dst:fnCodecSendPacket: fnCodecSendPacket;
		dst:fnCodecReceiveFrame: fnCodecReceiveFrame;
		dst:fnCodecFlushBuffers: fnCodecFlushBuffers;
		dst:fnCodecGetHwConfig: fnCodecGetHwConfig;
		dst:fnPacketAlloc: fnPacketAlloc;
		dst:fnPacketFree: fnPacketFree;
		dst:fnPacketUnref: fnPacketUnref;
		dst:fnPacketMoveRef: fnPacketMoveRef;
		dst:fnFrameAlloc: fnFrameAlloc;
		dst:fnFrameFree: fnFrameFree;
		dst:fnFrameUnref: fnFrameUnref;
		dst:fnChannelLayoutDefault: fnChannelLayoutDefault;
		dst:fnHwDeviceCtxCreate: fnHwDeviceCtxCreate;
		dst:fnHwFrameTransferData: fnHwFrameTransferData;
		dst:fnBufferRef: fnBufferRef;
		dst:fnBufferUnref: fnBufferUnref;
		dst:fnSwrAllocSetOpts2: fnSwrAllocSetOpts2;
		dst:fnSwrInit: fnSwrInit;
		dst:fnSwrConvert: fnSwrConvert;
		dst:fnSwrFree: fnSwrFree;
		dst:fnSwsGetContext: fnSwsGetContext;
		dst:fnSwsScale: fnSwsScale;
		dst:fnSwsFreeContext: fnSwsFreeContext;
	}

	## Calls an FFmpeg `void fn(T **ptr)` destructor on [ptr] if non-zero.
	held Function is freeViaIndirect(Int is fnPtr, Int is ptr){
		if { fnPtr == 0 || ptr == 0 } then { return; }
		local CStructBuf is slot: (bytes: 8);
		if { slot:addr() != 0 } then {
			slot:setI64(offset: 0, val: ptr);
			DynLib:callVoid(fnPtr, slot:addr() as RawPtr);
			slot:free();
		}
	}
}
