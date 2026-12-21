#! Package pluginlib:stb
#! Mutex-guarded dynamic library state for [StbImageBackend].

Class is StbImageState{
	replace [String] is namespace: ['pluginlib', 'stb'];

	merge [[String]] is using: [
		['base', 'sys', [as DynLib(), as Process()]]
	];

	Int is libHandle: 0;
	Int is fnInfo: 0;
	Int is fnLoad: 0;
	Int is fnFree: 0;
	Boolean is tried: false;

	local Function of String is libFileName(){
		local String is os: Process:osName();
		if { os == 'windows' } then { return 'stb_image.dll'; }
		if { os == 'macos' } then { return 'libstb_image.dylib'; }
		return 'libstb_image.so';
	}

	## Lazily loads `libstb_image` from [libsDir] and resolves `stbi_*` symbols.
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
		local Int is pInfo: DynLib:sym(handle: h, name: 'stbi_info');
		local Int is pLoad: DynLib:sym(handle: h, name: 'stbi_load');
		local Int is pFree: DynLib:sym(handle: h, name: 'stbi_image_free');
		if { pInfo == 0 || pLoad == 0 || pFree == 0 } then {
			DynLib:close(handle: h);
			return false;
		}
		libHandle: h;
		fnInfo: pInfo;
		fnLoad: pLoad;
		fnFree: pFree;
		return true;
	}
}
