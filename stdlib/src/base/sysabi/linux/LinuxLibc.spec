#! Package base:sysabi:linux
#! Shared `libc.so.6` handle cache, C-string helpers, and glibc `errno` helpers for Linux ABIs.

Class is LinuxLibc{
	replace [String] is namespace: ['base', 'sysabi', 'linux'];

	merge [[String]] is using: [
		['base', 'sys', [as DynLib(), as Mem(), SpinLock]]
	];

	## Shared process-wide singleton instance.
	held LinuxLibc is shared: ();

	local SpinLock is initLock: ();
	local Int is libHandle: 0;
	local Int is fnErrnoLoc: 0;
	local Int is fnStrerror: 0;
	local Boolean is initialized: false;

	local Function is ensureInit(){
		initLock:lock();
		if { !initialized } then {
			local Int is h: DynLib:open(path: 'libc.so.6');
			libHandle: h;
			if { h != 0 } then {
				fnErrnoLoc: DynLib:sym(handle: h, name: '__errno_location');
				fnStrerror: DynLib:sym(handle: h, name: 'strerror');
			}
			initialized: true;
		}
		initLock:unlock();
	}

	## Returns the cached `libc.so.6` handle (or `0` on failure).
	Function of Int is handle(){
		ensureInit();
		return libHandle;
	}

	## Resolves [name] from `libc.so.6`, returning `0` if unavailable.
	Function of Int is sym(String is name){
		local Int is h: handle();
		if { h == 0 } then { return 0; }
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

	## Returns the calling thread's current glibc `errno` value.
	Function of Int is currentErrno(){
		ensureInit();
		if { fnErrnoLoc == 0 } then { return 0; }
		local Int is ep: DynLib:callPtr(fnErrnoLoc) as Int;
		return if({ ep != 0 }, { Mem:loadS32(ptr: ep, byteOffset: 0) }, { 0 });
	}

	## Sets the calling thread's glibc `errno` to [val].
	Function is setErrno(Int is val){
		ensureInit();
		if { fnErrnoLoc == 0 } then { return; }
		local Int is ep: DynLib:callPtr(fnErrnoLoc) as Int;
		if { ep != 0 } then { Mem:storeI32(ptr: ep, byteOffset: 0, val: val); }
	}

	## Returns `strerror(errno)` C-string pointer for the current thread, or `0` if `errno == 0`.
	Function of Int is lastErrnoCstr(){
		ensureInit();
		if { fnErrnoLoc == 0 || fnStrerror == 0 } then { return 0; }
		local Int is err: currentErrno();
		if { err == 0 } then { return 0; }
		return DynLib:callPtr(fnStrerror, err) as Int;
	}
}
