#! Package pluginlib:miniaudio
#! Mutex-guarded dynamic library and open stream table for [MiniaudioBackend].

Class is MiniaudioState{
	replace [String] is namespace: ['pluginlib', 'miniaudio'];

	merge [[String]] is using: [
		['base', 'sys', [as DynLib(), as Process()]],
		['pluginlib', 'miniaudio', [MiniaudioAbi, MiniaudioStreamSlot]]
	];

	Int is libHandle: 0;
	Int is fnInitFile: 0;
	Int is fnUninit: 0;
	Int is fnGetLen: 0;
	Int is fnSeek: 0;
	Int is fnRead: 0;
	Boolean is tried: false;
	[MiniaudioStreamSlot] is slots: [];

	local Function of String is libFileName(){
		local String is os: Process:osName();
		if { os == 'windows' } then { return 'miniaudio.dll'; }
		if { os == 'macos' } then { return 'libminiaudio.dylib'; }
		return 'libminiaudio.so';
	}

	## Lazily loads `libminiaudio` from [libsDir] and resolves `ma_decoder_*` symbols.
	Function of Boolean is ensureLoaded(String is libsDir){
		if { libHandle != 0 } then { return true; }
		if { tried && libsDir == '' } then { return false; }
		tried: true;
		local String is fn: libFileName();
		local String is fullPath: if({ libsDir != '' }, { "{{libsDir}}/{{fn}}" }, { fn });
		local Int is h: DynLib:open(path: fullPath);
		if { h == 0 && libsDir != '' } then {
			h: DynLib:open(path: fn);
		}
		if { h == 0 } then { return false; }
		local Int is pInit: DynLib:sym(handle: h, name: MiniaudioAbi:SYM_MA_DECODER_INIT_FILE);
		local Int is pUninit: DynLib:sym(handle: h, name: MiniaudioAbi:SYM_MA_DECODER_UNINIT);
		local Int is pLen: DynLib:sym(handle: h, name: MiniaudioAbi:SYM_MA_DECODER_GET_LENGTH_IN_PCM_FRAMES);
		local Int is pSeek: DynLib:sym(handle: h, name: MiniaudioAbi:SYM_MA_DECODER_SEEK_TO_PCM_FRAME);
		local Int is pRead: DynLib:sym(handle: h, name: MiniaudioAbi:SYM_MA_DECODER_READ_PCM_FRAMES);
		if { pInit == 0 || pUninit == 0 || pLen == 0 || pSeek == 0 || pRead == 0 } then {
			DynLib:close(handle: h);
			return false;
		}
		libHandle: h;
		fnInitFile: pInit;
		fnUninit: pUninit;
		fnGetLen: pLen;
		fnSeek: pSeek;
		fnRead: pRead;
		return true;
	}

	## Allocates a 1-based stream handle for [slot].
	Function of Int is allocHandle(MiniaudioStreamSlot is slot){
		local Int is i: 0;
		while { i < slots:length() } {
			if { slots:get(index: i):decoderPtr == 0 } then {
				slots:set(index: i, item: slot);
				return i + 1;
			}
			i++;
		}
		slots:push(item: slot);
		return slots:length();
	}
}
