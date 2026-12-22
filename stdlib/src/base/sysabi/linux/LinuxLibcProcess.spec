#! Package base:sysabi:linux
#! Lazily resolved `libc.so.6` function pointers and POSIX helpers shared by
#! [LinuxProcessAbi], [LinuxProcessPipeAbi], and [LinuxPtyAbi].

Class is LinuxLibcProcess{
	replace [String] is namespace: ['base', 'sysabi', 'linux'];

	merge [[String]] is using: [
		['base', 'sys', [as DynLib(), as Mem()]],
		['base', 'sysabi', 'linux', LinuxProcessLayout]
	];

	Int is hLibc: 0;
	Boolean is loaded: false;
	Int is pageSize: 4096;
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
	Int is fnWait4: 0;
	Int is fnWaitpid: 0;
	Int is fnFork: 0;
	Int is fnSetsid: 0;
	Int is fnExecvp: 0;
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
	Int is fnErrnoLoc: 0;
	Int is fnGetpid: 0;
	Int is fnLibcExit: 0;
	Int is fnGetrusage: 0;

	held ||LinuxLibcProcess|| is shared: LinuxLibcProcess();

	## Lazily opens `libc.so.6` and resolves all POSIX process/pipe/PTY symbols.
	Function of Boolean is ensureLoaded(){
		if { loaded } then { return true; }
		local Int is h: DynLib:open(path: 'libc.so.6');
		if { h == 0 } then { return false; }
		hLibc: h;
		symEnviron: DynLib:sym(handle: h, name: LinuxProcessLayout:SYM_ENVIRON);
		fnSystem: DynLib:sym(handle: h, name: LinuxProcessLayout:SYM_SYSTEM);
		fnGetEnv: DynLib:sym(handle: h, name: LinuxProcessLayout:SYM_GETENV);
		fnSetEnv: DynLib:sym(handle: h, name: LinuxProcessLayout:SYM_SETENV);
		fnSysconf: DynLib:sym(handle: h, name: LinuxProcessLayout:SYM_SYSCONF);
		fnOpen: DynLib:sym(handle: h, name: LinuxProcessLayout:SYM_OPEN);
		fnRead: DynLib:sym(handle: h, name: LinuxProcessLayout:SYM_READ);
		fnWrite: DynLib:sym(handle: h, name: LinuxProcessLayout:SYM_WRITE);
		fnClose: DynLib:sym(handle: h, name: LinuxProcessLayout:SYM_CLOSE);
		fnPipe: DynLib:sym(handle: h, name: LinuxProcessLayout:SYM_PIPE);
		fnDup2: DynLib:sym(handle: h, name: LinuxProcessLayout:SYM_DUP2);
		fnChdir: DynLib:sym(handle: h, name: LinuxProcessLayout:SYM_CHDIR);
		fnFcntl: DynLib:sym(handle: h, name: LinuxProcessLayout:SYM_FCNTL);
		fnIoctl: DynLib:sym(handle: h, name: LinuxProcessLayout:SYM_IOCTL);
		fnKill: DynLib:sym(handle: h, name: LinuxProcessLayout:SYM_KILL);
		fnSignal: DynLib:sym(handle: h, name: LinuxProcessLayout:SYM_SIGNAL);
		fnWait4: DynLib:sym(handle: h, name: LinuxProcessLayout:SYM_WAIT4);
		fnWaitpid: DynLib:sym(handle: h, name: LinuxProcessLayout:SYM_WAITPID);
		fnFork: DynLib:sym(handle: h, name: LinuxProcessLayout:SYM_FORK);
		fnSetsid: DynLib:sym(handle: h, name: LinuxProcessLayout:SYM_SETSID);
		fnExecvp: DynLib:sym(handle: h, name: LinuxProcessLayout:SYM_EXECVP);
		fnExit: DynLib:sym(handle: h, name: LinuxProcessLayout:SYM__EXIT);
		fnPosixOpenpt: DynLib:sym(handle: h, name: LinuxProcessLayout:SYM_POSIX_OPENPT);
		fnGrantpt: DynLib:sym(handle: h, name: LinuxProcessLayout:SYM_GRANTPT);
		fnUnlockpt: DynLib:sym(handle: h, name: LinuxProcessLayout:SYM_UNLOCKPT);
		fnPtsname: DynLib:sym(handle: h, name: LinuxProcessLayout:SYM_PTSNAME);
		fnPosixSpawnp: DynLib:sym(handle: h, name: LinuxProcessLayout:SYM_POSIX_SPAWNP);
		fnFaInit: DynLib:sym(handle: h, name: LinuxProcessLayout:SYM_POSIX_SPAWN_FILE_ACTIONS_INIT);
		fnFaDestroy: DynLib:sym(handle: h, name: LinuxProcessLayout:SYM_POSIX_SPAWN_FILE_ACTIONS_DESTROY);
		fnFaAddClose: DynLib:sym(handle: h, name: LinuxProcessLayout:SYM_POSIX_SPAWN_FILE_ACTIONS_ADDCLOSE);
		fnFaAddDup2: DynLib:sym(handle: h, name: LinuxProcessLayout:SYM_POSIX_SPAWN_FILE_ACTIONS_ADDDUP2);
		fnFaAddChdirNp: DynLib:sym(handle: h, name: LinuxProcessLayout:SYM_POSIX_SPAWN_FILE_ACTIONS_ADDCHDIR_NP);
		fnErrnoLoc: DynLib:sym(handle: h, name: LinuxProcessLayout:SYM___ERRNO_LOCATION);
		fnGetpid: DynLib:sym(handle: h, name: LinuxProcessLayout:SYM_GETPID);
		fnLibcExit: DynLib:sym(handle: h, name: LinuxProcessLayout:SYM_EXIT);
		fnGetrusage: DynLib:sym(handle: h, name: LinuxProcessLayout:SYM_GETRUSAGE);

		if { fnSysconf != 0 } then {
			local Int is pg: DynLib:callI64(fnSysconf, LinuxProcessLayout:_SC_PAGESIZE);
			if { pg > 0 } then { pageSize: pg; }
			local Int is hz: DynLib:callI64(fnSysconf, LinuxProcessLayout:_SC_CLK_TCK);
			if { hz > 0 } then { clkTck: hz; }
		}
		loaded: true;
		return true;
	}

	## Copies resolved libc function pointers into [dst].
	Function is copyInto(LinuxLibcProcess is dst){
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
		dst:fnWait4: fnWait4;
		dst:fnWaitpid: fnWaitpid;
		dst:fnFork: fnFork;
		dst:fnSetsid: fnSetsid;
		dst:fnExecvp: fnExecvp;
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
		dst:fnErrnoLoc: fnErrnoLoc;
		dst:fnGetpid: fnGetpid;
		dst:fnLibcExit: fnLibcExit;
		dst:fnGetrusage: fnGetrusage;
	}

	## Loads a snapshot of resolved libc function pointers into this instance.
	Function of Boolean is load(){
		local LinuxLibcProcess is dst: :;
		local Boolean is ok: false;
		LinuxLibcProcess:shared:with(action: { (LinuxLibcProcess is st)
			if { st:ensureLoaded() } then {
				st:copyInto(dst: dst);
				ok: true;
			}
		});
		return ok;
	}

	## Reads thread-local `errno` via `__errno_location()`.
	Function of Int is errno(){
		if { fnErrnoLoc == 0 } then { return 0; }
		local Int is p: DynLib:callPtr(fnErrnoLoc) as Int;
		if { p == 0 } then { return 0; }
		return Mem:loadS32(ptr: p, byteOffset: 0);
	}

	## Returns the current `char** environ` pointer.
	Function of Int is environPtr(){
		if { symEnviron == 0 } then { return 0; }
		return Mem:loadI64(ptr: symEnviron, byteOffset: 0);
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
		local Int is offRow: LinuxProcessLayout:OFF_WINSIZE_WS_ROW;
		local Int is offCol: LinuxProcessLayout:OFF_WINSIZE_WS_COL;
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
		local Int is i: 0;
		while { i < n } {
			local Int is a: Mem:loadI64(ptr: argvAddr, byteOffset: i * 8);
			Mem:storeI64(ptr: out, byteOffset: (i + 1) * 8, val: a);
			i++;
		}
		Mem:storeI64(ptr: out, byteOffset: (n + 1) * 8, val: 0);
		return out;
	}
}
