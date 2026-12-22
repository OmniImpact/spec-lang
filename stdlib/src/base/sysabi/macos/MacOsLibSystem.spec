#! Package base:sysabi:macos
#! Shared `libSystem.B.dylib` handle cache, C-string helpers, and Darwin `errno` helpers for macOS ABIs.

Class is MacOsLibSystem{
	replace [String] is namespace: ['base', 'sysabi', 'macos'];

	merge [[String]] is using: [
		['base', 'sys', [as DynLib(), as Mem(), SpinLock]]
	];

	## Shared process-wide singleton instance.
	held MacOsLibSystem is shared: ();

	local SpinLock is initLock: ();
	local Int is libHandle: 0;
	local Int is fnErrorPtr: 0;
	local Int is fnStrerror: 0;
	local Boolean is initialized: false;

	local Function is ensureInit(){
		initLock:lock();
		if { !initialized } then {
			local Int is h: DynLib:open(path: '/usr/lib/libSystem.B.dylib');
			libHandle: h;
			if { h != 0 } then {
				fnErrorPtr: DynLib:sym(handle: h, name: '__error');
				fnStrerror: DynLib:sym(handle: h, name: 'strerror');
			}
			initialized: true;
		}
		initLock:unlock();
	}

	## Returns the cached `libSystem.B.dylib` handle (or `0` on failure).
	Function of Int is handle(){
		ensureInit();
		return libHandle;
	}

	## Resolves [name] from `libSystem.B.dylib`, returning `0` if unavailable.
	Function of Int is sym(String is name){
		local Int is h: handle();
		if { h == 0 } then { return 0; }
		return DynLib:sym(handle: h, name: name);
	}

	## Resolves `"{{name}}$INODE64"` first (for Intel macOS 64-bit inode ABI), falling back to [name].
	Function of Int is symInode64(String is name){
		local Int is h: handle();
		if { h == 0 } then { return 0; }
		local Int is p: DynLib:sym(handle: h, name: "{{name}}$INODE64");
		if { p != 0 } then { return p; }
		return DynLib:sym(handle: h, name: name);
	}

	## Returns the underlying C-string address of [s], or `0` if null.
	Function of Int is cstrOf(String is s){
		local Int is a: Mem:objToAddr(obj: s);
		return if({ a != 0 }, { Mem:loadI64(ptr: a, byteOffset: 0) }, { 0 });
	}

	## Copies a NUL-terminated C string at [addr] into an owned (non-interned) [String].
	Function of String is cstrToOwnedStr(Int is addr){
		if { addr == 0 } then { return ''; }
		local Int is len: Mem:cstrLen(cstrAddr: addr);
		return if({ len > 0 }, { Mem:strFromBytes(srcAddr: addr, len: len) }, { '' });
	}

	## Returns the calling thread's current Darwin `errno` value.
	Function of Int is currentErrno(){
		ensureInit();
		if { fnErrorPtr == 0 } then { return 0; }
		local Int is ep: DynLib:callPtr(fnErrorPtr) as Int;
		return if({ ep != 0 }, { Mem:loadS32(ptr: ep, byteOffset: 0) }, { 0 });
	}

	## Sets the calling thread's Darwin `errno` to [val].
	Function is setErrno(Int is val){
		ensureInit();
		if { fnErrorPtr == 0 } then { return; }
		local Int is ep: DynLib:callPtr(fnErrorPtr) as Int;
		if { ep != 0 } then { Mem:storeI32(ptr: ep, byteOffset: 0, val: val); }
	}

	## Returns `strerror(errno)` C-string pointer for the current thread, or `0` if `errno == 0`.
	Function of Int is lastErrnoCstr(){
		ensureInit();
		if { fnErrorPtr == 0 || fnStrerror == 0 } then { return 0; }
		local Int is err: currentErrno();
		if { err == 0 } then { return 0; }
		return DynLib:callPtr(fnStrerror, err) as Int;
	}
}
