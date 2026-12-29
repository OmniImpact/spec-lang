#! Package pluginlib:miniaudio
#! Per-stream state for an open `ma_decoder` instance in [MiniaudioBackend].

Class is MiniaudioStreamSlot{
	replace [String] is namespace: ['pluginlib', 'miniaudio'];

	merge [[String]] is using: [
		['base', 'media', MediaAudioChunk],
		['base', 'struct', List],
		['base', 'sys', [CStructBuf, as DynLib(), as Mem()]],
		['pluginlib', 'miniaudio', MiniaudioAbi]
	];

	Int is decoderPtr: 0;
	Int is sampleRate: 44100;
	Int is channels: 2;
	Int is cursorFrames: 0;
	Int is pcmScratch: 0;
	Int is pcmScratchCap: 0;

	## Reads up to [maxBytes] of S16LE PCM into [outPcm] using [fnRead].
	Function of MediaAudioChunk is readPcm(Int is fnRead, List of Byte is outPcm, Int is maxBytes){
		if { decoderPtr == 0 } then { return MediaAudioChunk(); }
		local Int is bpf: channels * 2;
		if { bpf <= 0 } then { bpf: 4; }
		local Int is framesReq: maxBytes / bpf;
		if { framesReq <= 0 } then {
			return MediaAudioChunk(bytesRead: 0, ptsMs: 0);
		}
		if { pcmScratch == 0 || pcmScratchCap < maxBytes } then {
			if { pcmScratch != 0 } then { Mem:free(ptr: pcmScratch); }
			pcmScratch: Mem:alloc(bytes: maxBytes);
			pcmScratchCap: maxBytes;
		}
		if { pcmScratch == 0 } then { return MediaAudioChunk(); }
		local CStructBuf is readBuf: (bytes: 8);
		local Int is rc: DynLib:callI32(
			fnRead,
			decoderPtr as RawPtr,
			pcmScratch as RawPtr,
			framesReq,
			readBuf:addr() as RawPtr
		);
		local Int is framesRead: readBuf:getI64(offset: 0);
		readBuf:free();
		local Int is ptsMs: (cursorFrames * 1000) / sampleRate;
		cursorFrames: cursorFrames + framesRead;
		if { framesRead == 0 && rc == MiniaudioAbi:MA_AT_END } then {
			return MediaAudioChunk(bytesRead: 0, ptsMs: ptsMs);
		}
		local Int is nBytes: framesRead * bpf;
		local Int is bi: 0;
		while { bi < nBytes } {
			outPcm:push(item: Mem:loadByte(ptr: pcmScratch, byteOffset: bi) as Byte);
			bi++;
		}
		return MediaAudioChunk(bytesRead: nBytes, ptsMs: ptsMs);
	}
}
