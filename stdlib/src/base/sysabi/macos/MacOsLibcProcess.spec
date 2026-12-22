#! Package base:sysabi:macos
#! Lazily resolved `libSystem.B.dylib` function pointers and POSIX helpers shared by
#! [MacOsProcessAbi], [MacOsProcessPipeAbi], and [MacOsPtyAbi].

Class is MacOsLibcProcess{
	replace [String] is namespace: ['base', 'sysabi', 'macos'];

	merge [[String]] is using: [
		['base', 'sys', [as DynLib(), as Mem()]],
		['base', 'sysabi', 'macos', MacOsProcessLayout]
	];

	Int is hLibc: 0;
	Boolean is loaded: false;
	Int is pageSize: 16384;
	Int is clkTck: 100;

	Int is symEnviron: 0;
	Int is fnSystem: 0;
	Int is fnGetEnv: 0;
	Int is fnSetEnv: 0;
	Int is fnSysconf: 0;
	Int is fnOpen: 0;
	Int is fnRead: 0;
	Int is fnWrite: 0;
	Int is fnClose: 0;
	Int is fnPipe: 0;
	Int is fnDup2: 0;
	Int is fnChdir: 0;
	Int is fnFcntl: 0;
	Int is fnIoctl: 0;
	Int is fnKill: 0;
	Int is fnSignal: 0;
	Int is fnGetpid: 0;
	Int is fnGetrusage: 0;
	Int is fnWait4: 0;
	Int is fnWaitpid: 0;
	Int is fnFork: 0;
	Int is fnSetsid: 0;
	Int is fnExecvp: 0;
	Int is fnStdExit: 0;
	Int is fnExit: 0;
	Int is fnPosixOpenpt: 0;
	Int is fnGrantpt: 0;
	Int is fnUnlockpt: 0;
	Int is fnPtsname: 0;
	Int is fnPosixSpawnp: 0;
	Int is fnFaInit: 0;
	Int is fnFaDestroy: 0;
	Int is fnFaAddClose: 0;
	Int is fnFaAddDup2: 0;
	Int is fnFaAddChdirNp: 0;
	Int is fnProcPidinfo: 0;
	Int is fnMachTimebaseInfo: 0;
	Int is fnNSGetEnviron: 0;
	Int is fnError: 0;

	held ||MacOsLibcProcess|| is shared: MacOsLibcProcess();

	## Lazily opens `libSystem.B.dylib` and resolves all Darwin process/pipe/PTY symbols.
	Function of Boolean is ensureLoaded(){
		if { loaded } then { return true; }
		local Int is h: DynLib:open(path: 'libSystem.B.dylib');
		if { h == 0 } then { return false; }
		hLibc: h;
		symEnviron: DynLib:sym(handle: h, name: MacOsProcessLayout:SYM_ENVIRON);
		fnSystem: DynLib:sym(handle: h, name: MacOsProcessLayout:SYM_SYSTEM);
		fnGetEnv: DynLib:sym(handle: h, name: MacOsProcessLayout:SYM_GETENV);
		fnSetEnv: DynLib:sym(handle: h, name: MacOsProcessLayout:SYM_SETENV);
		fnSysconf: DynLib:sym(handle: h, name: MacOsProcessLayout:SYM_SYSCONF);
		fnOpen: DynLib:sym(handle: h, name: MacOsProcessLayout:SYM_OPEN);
		fnRead: DynLib:sym(handle: h, name: MacOsProcessLayout:SYM_READ);
		fnWrite: DynLib:sym(handle: h, name: MacOsProcessLayout:SYM_WRITE);
		fnClose: DynLib:sym(handle: h, name: MacOsProcessLayout:SYM_CLOSE);
		fnPipe: DynLib:sym(handle: h, name: MacOsProcessLayout:SYM_PIPE);
		fnDup2: DynLib:sym(handle: h, name: MacOsProcessLayout:SYM_DUP2);
		fnChdir: DynLib:sym(handle: h, name: MacOsProcessLayout:SYM_CHDIR);
		fnFcntl: DynLib:sym(handle: h, name: MacOsProcessLayout:SYM_FCNTL);
		fnIoctl: DynLib:sym(handle: h, name: MacOsProcessLayout:SYM_IOCTL);
		fnKill: DynLib:sym(handle: h, name: MacOsProcessLayout:SYM_KILL);
		fnSignal: DynLib:sym(handle: h, name: MacOsProcessLayout:SYM_SIGNAL);
		fnGetpid: DynLib:sym(handle: h, name: MacOsProcessLayout:SYM_GETPID);
		fnGetrusage: DynLib:sym(handle: h, name: MacOsProcessLayout:SYM_GETRUSAGE);
		fnWait4: DynLib:sym(handle: h, name: MacOsProcessLayout:SYM_WAIT4);
		fnWaitpid: DynLib:sym(handle: h, name: MacOsProcessLayout:SYM_WAITPID);
		fnFork: DynLib:sym(handle: h, name: MacOsProcessLayout:SYM_FORK);
		fnSetsid: DynLib:sym(handle: h, name: MacOsProcessLayout:SYM_SETSID);
		fnExecvp: DynLib:sym(handle: h, name: MacOsProcessLayout:SYM_EXECVP);
		fnStdExit: DynLib:sym(handle: h, name: MacOsProcessLayout:SYM_EXIT);
		fnExit: DynLib:sym(handle: h, name: MacOsProcessLayout:SYM__EXIT);
		fnPosixOpenpt: DynLib:sym(handle: h, name: MacOsProcessLayout:SYM_POSIX_OPENPT);
		fnGrantpt: DynLib:sym(handle: h, name: MacOsProcessLayout:SYM_GRANTPT);
		fnUnlockpt: DynLib:sym(handle: h, name: MacOsProcessLayout:SYM_UNLOCKPT);
		fnPtsname: DynLib:sym(handle: h, name: MacOsProcessLayout:SYM_PTSNAME);
		fnPosixSpawnp: DynLib:sym(handle: h, name: MacOsProcessLayout:SYM_POSIX_SPAWNP);
		fnFaInit: DynLib:sym(handle: h, name: MacOsProcessLayout:SYM_POSIX_SPAWN_FILE_ACTIONS_INIT);
		fnFaDestroy: DynLib:sym(handle: h, name: MacOsProcessLayout:SYM_POSIX_SPAWN_FILE_ACTIONS_DESTROY);
		fnFaAddClose: DynLib:sym(handle: h, name: MacOsProcessLayout:SYM_POSIX_SPAWN_FILE_ACTIONS_ADDCLOSE);
		fnFaAddDup2: DynLib:sym(handle: h, name: MacOsProcessLayout:SYM_POSIX_SPAWN_FILE_ACTIONS_ADDDUP2);
		fnFaAddChdirNp: DynLib:sym(handle: h, name: MacOsProcessLayout:SYM_POSIX_SPAWN_FILE_ACTIONS_ADDCHDIR_NP);
		fnProcPidinfo: DynLib:sym(handle: h, name: MacOsProcessLayout:SYM_PROC_PIDINFO);
		fnMachTimebaseInfo: DynLib:sym(handle: h, name: MacOsProcessLayout:SYM_MACH_TIMEBASE_INFO);
		fnNSGetEnviron: DynLib:sym(handle: h, name: MacOsProcessLayout:SYM__NSGETENVIRON);
		fnError: DynLib:sym(handle: h, name: MacOsProcessLayout:SYM___ERROR);

		if { fnSysconf != 0 } then {
			local Int is pg: DynLib:callI64(fnSysconf, MacOsProcessLayout:_SC_PAGESIZE);
			if { pg > 0 } then { pageSize: pg; }
			local Int is hz: DynLib:callI64(fnSysconf, MacOsProcessLayout:_SC_CLK_TCK);
			if { hz > 0 } then { clkTck: hz; }
		}
		loaded: true;
		return true;
	}

	## Copies resolved libSystem function pointers into [dst].
	Function is copyInto(MacOsLibcProcess is dst){
		dst:hLibc: hLibc;
		dst:loaded: loaded;
		dst:pageSize: pageSize;
		dst:clkTck: clkTck;
		dst:symEnviron: symEnviron;
		dst:fnSystem: fnSystem;
		dst:fnGetEnv: fnGetEnv;
		dst:fnSetEnv: fnSetEnv;
		dst:fnSysconf: fnSysconf;
		dst:fnOpen: fnOpen;
		dst:fnRead: fnRead;
		dst:fnWrite: fnWrite;
		dst:fnClose: fnClose;
		dst:fnPipe: fnPipe;
		dst:fnDup2: fnDup2;
		dst:fnChdir: fnChdir;
		dst:fnFcntl: fnFcntl;
		dst:fnIoctl: fnIoctl;
		dst:fnKill: fnKill;
		dst:fnSignal: fnSignal;
		dst:fnGetpid: fnGetpid;
		dst:fnGetrusage: fnGetrusage;
		dst:fnWait4: fnWait4;
		dst:fnWaitpid: fnWaitpid;
		dst:fnFork: fnFork;
		dst:fnSetsid: fnSetsid;
		dst:fnExecvp: fnExecvp;
		dst:fnStdExit: fnStdExit;
		dst:fnExit: fnExit;
		dst:fnPosixOpenpt: fnPosixOpenpt;
		dst:fnGrantpt: fnGrantpt;
		dst:fnUnlockpt: fnUnlockpt;
		dst:fnPtsname: fnPtsname;
		dst:fnPosixSpawnp: fnPosixSpawnp;
		dst:fnFaInit: fnFaInit;
		dst:fnFaDestroy: fnFaDestroy;
		dst:fnFaAddClose: fnFaAddClose;
		dst:fnFaAddDup2: fnFaAddDup2;
		dst:fnFaAddChdirNp: fnFaAddChdirNp;
		dst:fnProcPidinfo: fnProcPidinfo;
		dst:fnMachTimebaseInfo: fnMachTimebaseInfo;
		dst:fnNSGetEnviron: fnNSGetEnviron;
		dst:fnError: fnError;
	}

	## Loads a snapshot of resolved libSystem function pointers into this instance.
	Function of Boolean is load(){
		local MacOsLibcProcess is dst: :;
		local Boolean is ok: false;
		MacOsLibcProcess:shared:with(action: { (MacOsLibcProcess is st)
			if { st:ensureLoaded() } then {
				st:copyInto(dst: dst);
				ok: true;
			}
		});
		return ok;
	}

	## Reads thread-local `errno` via Darwin `__error()`.
	Function of Int is errno(){
		if { fnError == 0 } then { return 0; }
		local Int is p: DynLib:callPtr(fnError) as Int;
		if { p == 0 } then { return 0; }
		return Mem:loadS32(ptr: p, byteOffset: 0);
	}

	## Returns the address of the `char** environ` slot (preferring Darwin `_NSGetEnviron()`).
	Function of Int is environSlotAddr(){
		if { fnNSGetEnviron != 0 } then {
			local Int is slot: DynLib:callPtr(fnNSGetEnviron) as Int;
			if { slot != 0 } then { return slot; }
		}
		return symEnviron;
	}

	## Returns the current `char** environ` pointer.
	Function of Int is environPtr(){
		local Int is slot: environSlotAddr();
		if { slot == 0 } then { return 0; }
		return Mem:loadI64(ptr: slot, byteOffset: 0);
	}

	## Decodes a POSIX `waitpid`/`wait4` [status] word into an exit code (`128 + sig` on signal).
	Function of Int is decodeWaitStatus(Int is status){
		local Int is sig: status & 127;
		if { sig == 0 } then {
			return (status >> 8) & 255;
		}
		if { sig != 127 } then {
			return 128 + sig;
		}
		return -1;
	}

	## Writes 16-bit `ws_row` and `ws_col` into a zeroed `struct winsize` buffer at [bufAddr].
	Function is storeWinsize(Int is bufAddr, Int is rows, Int is cols){
		local Int is offRow: MacOsProcessLayout:OFF_WINSIZE_WS_ROW;
		local Int is offCol: MacOsProcessLayout:OFF_WINSIZE_WS_COL;
		Mem:storeByte(ptr: bufAddr, byteOffset: offRow, val: rows & 255);
		Mem:storeByte(ptr: bufAddr, byteOffset: offRow + 1, val: (rows >> 8) & 255);
		Mem:storeByte(ptr: bufAddr, byteOffset: offCol, val: cols & 255);
		Mem:storeByte(ptr: bufAddr, byteOffset: offCol + 1, val: (cols >> 8) & 255);
	}

	## Builds a NUL-terminated `char* argv[nargs + 2]` array `[cmdCstr, args..., NULL]`.
	Function of Int is buildExecArgv(Int is cmdCstr, Int is argvAddr, Int is nargs){
		local Int is n: if({ nargs > 0 && argvAddr != 0 }, { nargs }, { 0 });
		local Int is out: Mem:alloc(bytes: (n + 2) * 8);
		if { out == 0 } then { return 0; }
		Mem:storeI64(ptr: out, byteOffset: 0, val: cmdCstr);
		times n { (Int is i)
			local Int is a: Mem:loadI64(ptr: argvAddr, byteOffset: i * 8);
			Mem:storeI64(ptr: out, byteOffset: (i + 1) * 8, val: a);
		}
		Mem:storeI64(ptr: out, byteOffset: (n + 1) * 8, val: 0);
		return out;
	}

	local Function of Boolean is entryMatchesKey(Int is entry, String is keyPrefix){
		if { entry == 0 } then { return false; }
		local Int is pLen: keyPrefix:length();
		local Int is eLen: Mem:cstrLen(cstrAddr: entry);
		if { eLen < pLen } then { return false; }
		local Int is i: 0;
		while { i < pLen } {
			if { Mem:loadByte(ptr: entry, byteOffset: i) != keyPrefix:charCodeAt(index: i) } then {
				return false;
			}
			i++;
		}
		return true;
	}

	## Builds a new `char**` envp copying the current environment with `TERM` and `COLORTERM` overridden.
	## Intended to be called in the parent before `fork()` so the child stays async-signal-safe.
	Function of Int is buildPtyEnvp(Int is termEntry, Int is colorEntry){
		local Int is env: environPtr();
		local Int is count: 0;
		if { env != 0 } then {
			local Int is i: 0;
			while { Mem:loadI64(ptr: env, byteOffset: i * 8) != 0 } {
				local Int is entry: Mem:loadI64(ptr: env, byteOffset: i * 8);
				if { !entryMatchesKey(entry: entry, keyPrefix: 'TERM=') &&
					!entryMatchesKey(entry: entry, keyPrefix: 'COLORTERM=') } then {
					count++;
				}
				i++;
			}
		}
		local Int is out: Mem:alloc(bytes: (count + 3) * 8);
		if { out == 0 } then { return 0; }
		local Int is w: 0;
		if { env != 0 } then {
			local Int is i: 0;
			while { w < count && Mem:loadI64(ptr: env, byteOffset: i * 8) != 0 } {
				local Int is entry: Mem:loadI64(ptr: env, byteOffset: i * 8);
				if { !entryMatchesKey(entry: entry, keyPrefix: 'TERM=') &&
					!entryMatchesKey(entry: entry, keyPrefix: 'COLORTERM=') } then {
					Mem:storeI64(ptr: out, byteOffset: w * 8, val: entry);
					w++;
				}
				i++;
			}
		}
		Mem:storeI64(ptr: out, byteOffset: w * 8, val: termEntry);
		Mem:storeI64(ptr: out, byteOffset: (w + 1) * 8, val: colorEntry);
		Mem:storeI64(ptr: out, byteOffset: (w + 2) * 8, val: 0);
		return out;
	}
}
