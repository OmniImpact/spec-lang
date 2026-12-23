#! Package base:sysabi:linux
#! Mutex-guarded ALSA symbol and stream handle state for [LinuxAudioAbi].

Class is LinuxAlsaState{
	replace [String] is namespace: ['base', 'sysabi', 'linux'];

	merge [[String]] is using: [
		['base', 'sys', as DynLib()]
	];

	# alsaFns slots: 0=lib, 1=open, 2=set_params, 3=writei, 4=drain, 5=close, 6=recover
	[Int] is alsaFns: [0, 0, 0, 0, 0, 0, 0];
	[Int] is alsaHandles: [0, 0, 0, 0, 0, 0, 0, 0];
	[Int] is alsaChannels: [0, 0, 0, 0, 0, 0, 0, 0];
	[Int] is alsaBps: [2, 2, 2, 2, 2, 2, 2, 2];

	## Lazily loads `libasound.so.2` and resolves the ALSA PCM function pointers.
	Function of Boolean is initAlsa(){
		if { alsaFns:get(index: 0, default: 0) != 0 } then { return true; }
		local Int is lib: DynLib:open(path: 'libasound.so.2');
		if { lib == 0 } then { lib: DynLib:open(path: 'libasound.so'); }
		if { lib == 0 } then { return false; }
		local Int is fOpen: DynLib:sym(handle: lib, name: 'snd_pcm_open');
		local Int is fCfg: DynLib:sym(handle: lib, name: 'snd_pcm_set_params');
		local Int is fWrite: DynLib:sym(handle: lib, name: 'snd_pcm_writei');
		if { fOpen == 0 || fCfg == 0 || fWrite == 0 } then {
			DynLib:close(handle: lib);
			return false;
		}
		alsaFns:set(index: 1, item: fOpen);
		alsaFns:set(index: 2, item: fCfg);
		alsaFns:set(index: 3, item: fWrite);
		alsaFns:set(index: 4, item: DynLib:sym(handle: lib, name: 'snd_pcm_drain'));
		alsaFns:set(index: 5, item: DynLib:sym(handle: lib, name: 'snd_pcm_close'));
		alsaFns:set(index: 6, item: DynLib:sym(handle: lib, name: 'snd_pcm_recover'));
		alsaFns:set(index: 0, item: lib);
		return true;
	}
}
