#! Package base:sysabi:linux
#! Pure-Spec Linux [ProcessAbi] calling `libc.so.6` directly via `DynLib`
#! (`system`, `posix_spawnp`, `wait4`, `getenv`, `/proc/<pid>/{statm,stat}`).

Class of ProcessAbi is LinuxProcessAbi{
	replace [String] is namespace: ['base', 'sysabi', 'linux'];

	merge [[String]] is using: [
		['base', 'sys', [CStructBuf, as DynLib(), as Mem(), as Time()]],
		['base', 'sysabi', 'interfaces', ProcessAbi],
		['base', 'sysabi', 'linux', [LinuxLibcProcess, LinuxProcessLayout]]
	];

	replace Function of Int is execute(Int is cmdCstr, Int is argvAddr, Int is nargs){
		if { cmdCstr == 0 || Mem:loadByte(ptr: cmdCstr, byteOffset: 0) == 0 } then { return -1; }
		local LinuxLibcProcess is lc: ();
		if { !lc:load() || lc:fnSystem == 0 } then { return -1; }

		local Int is n: if({ nargs > 0 && argvAddr != 0 }, { nargs }, { 0 });
		local Int is cmdLen: Mem:cstrLen(cstrAddr: cmdCstr);
		local Int is totalLen: cmdLen + 1;
		local Int is i: 0;
		while { i < n } {
			local Int is a: Mem:loadI64(ptr: argvAddr, byteOffset: i * 8);
			local Int is aLen: if({ a != 0 }, { Mem:cstrLen(cstrAddr: a) }, { 0 });
			local Int is quotes: 0;
			local Int is k: 0;
			while { k < aLen } {
				if { Mem:loadByte(ptr: a, byteOffset: k) == 39 } then { quotes++; }
				k++;
			}
			totalLen: totalLen + aLen + 3 * quotes + 3;
			i++;
		}

		local Int is lineBuf: Mem:alloc(bytes: totalLen + 1);
		if { lineBuf == 0 } then { return -1; }
		Mem:copy(dst: lineBuf, src: cmdCstr, bytes: cmdLen);
		local Int is w: cmdLen;
		i: 0;
		while { i < n } {
			local Int is a: Mem:loadI64(ptr: argvAddr, byteOffset: i * 8);
			local Int is aLen: if({ a != 0 }, { Mem:cstrLen(cstrAddr: a) }, { 0 });
			Mem:storeByte(ptr: lineBuf, byteOffset: w, val: 32);
			w++;
			Mem:storeByte(ptr: lineBuf, byteOffset: w, val: 39);
			w++;
			local Int is k: 0;
			while { k < aLen } {
				local Int is ch: Mem:loadByte(ptr: a, byteOffset: k);
				if { ch == 39 } then {
					Mem:storeByte(ptr: lineBuf, byteOffset: w, val: 39);
					Mem:storeByte(ptr: lineBuf, byteOffset: w + 1, val: 92);
					Mem:storeByte(ptr: lineBuf, byteOffset: w + 2, val: 39);
					Mem:storeByte(ptr: lineBuf, byteOffset: w + 3, val: 39);
					w: w + 4;
				} else {
					Mem:storeByte(ptr: lineBuf, byteOffset: w, val: ch);
					w++;
				}
				k++;
			}
			Mem:storeByte(ptr: lineBuf, byteOffset: w, val: 39);
			w++;
			i++;
		}
		Mem:storeByte(ptr: lineBuf, byteOffset: w, val: 0);

		local Int is status: DynLib:callI32(lc:fnSystem, lineBuf as RawPtr);
		Mem:free(ptr: lineBuf);
		if { status == -1 } then { return -1; }
		return lc:decodeWaitStatus(status: status);
	}

	replace Function is measure(Int is cmdCstr, Int is argvAddr, Int is nargs, Int is outAddr){
		local Int is exitCode: -1;
		local Int is wallUs: 0;
		local Int is cpuUs: 0;
		local Int is rssKb: 0;
		local LinuxLibcProcess is lc: ();
		if { cmdCstr != 0 && Mem:loadByte(ptr: cmdCstr, byteOffset: 0) != 0 &&
			lc:load() && lc:fnPosixSpawnp != 0 && lc:fnWait4 != 0 } then {
			local Int is argvExec: lc:buildExecArgv(cmdCstr: cmdCstr, argvAddr: argvAddr, nargs: nargs);
			local CStructBuf is pidBox: (bytes: 8);
			local CStructBuf is statusBox: (bytes: 8);
			local CStructBuf is ruBox: (bytes: LinuxProcessLayout:SIZE_RUSAGE);
			if { argvExec != 0 && pidBox:addr() != 0 && statusBox:addr() != 0 && ruBox:addr() != 0 } then {
				local Int is t0: Time:monotonicUs();
				local Int is rc: DynLib:callI32(
					lc:fnPosixSpawnp,
					pidBox:addr() as RawPtr,
					cmdCstr as RawPtr,
					0 as RawPtr,
					0 as RawPtr,
					argvExec as RawPtr,
					lc:environPtr() as RawPtr
				);
				local Int is pid: pidBox:getS32(offset: 0);
				if { rc == 0 && pid > 0 } then {
					local Int is wres: -1;
					local Boolean is waiting: true;
					while { waiting } {
						wres: DynLib:callI32(lc:fnWait4, pid, statusBox:addr() as RawPtr, 0, ruBox:addr() as RawPtr);
						if { wres == -1 && lc:errno() == LinuxProcessLayout:EINTR } then {
							waiting: true;
						} else {
							waiting: false;
						}
					}
					local Int is t1: Time:monotonicUs();
					wallUs: t1 - t0;
					if { wallUs < 0 } then { wallUs: 0; }
					if { wres > 0 } then {
						local Int is uSec: ruBox:getI64(offset: LinuxProcessLayout:OFF_RUSAGE_RU_UTIME_TV_SEC);
						local Int is uUsec: ruBox:getI64(offset: LinuxProcessLayout:OFF_RUSAGE_RU_UTIME_TV_USEC);
						local Int is sSec: ruBox:getI64(offset: LinuxProcessLayout:OFF_RUSAGE_RU_STIME_TV_SEC);
						local Int is sUsec: ruBox:getI64(offset: LinuxProcessLayout:OFF_RUSAGE_RU_STIME_TV_USEC);
						cpuUs: (uSec + sSec) * 1000000 + (uUsec + sUsec);
						rssKb: ruBox:getI64(offset: LinuxProcessLayout:OFF_RUSAGE_RU_MAXRSS);
						exitCode: lc:decodeWaitStatus(status: statusBox:getS32(offset: 0));
					}
				}
			}
			if { argvExec != 0 } then { Mem:free(ptr: argvExec); }
			pidBox:free();
			statusBox:free();
			ruBox:free();
		}
		if { outAddr != 0 } then {
			Mem:storeI64(ptr: outAddr, byteOffset: 0, val: exitCode);
			Mem:storeI64(ptr: outAddr, byteOffset: 8, val: wallUs);
			Mem:storeI64(ptr: outAddr, byteOffset: 16, val: cpuUs);
			Mem:storeI64(ptr: outAddr, byteOffset: 24, val: rssKb);
		}
	}

	replace Function of Int is getEnv(Int is keyCstr){
		if { keyCstr == 0 || Mem:loadByte(ptr: keyCstr, byteOffset: 0) == 0 } then { return 0; }
		local LinuxLibcProcess is lc: ();
		if { !lc:load() || lc:fnGetEnv == 0 } then { return 0; }
		return DynLib:callPtr(lc:fnGetEnv, keyCstr as RawPtr) as Int;
	}

	local Function of Int is readProcFile(LinuxLibcProcess is lc, String is path, Int is buf, Int is cap){
		if { lc:fnOpen == 0 || lc:fnRead == 0 || lc:fnClose == 0 } then { return 0; }
		local Int is pCstr: CStructBuf:allocCStr(s: path);
		if { pCstr == 0 } then { return 0; }
		local Int is fd: DynLib:callI32(lc:fnOpen, pCstr as RawPtr, LinuxProcessLayout:O_RDONLY);
		Mem:free(ptr: pCstr);
		if { fd < 0 } then { return 0; }
		local Int is n: DynLib:callI64(lc:fnRead, fd, buf as RawPtr, cap - 1);
		DynLib:callI32(lc:fnClose, fd);
		if { n <= 0 } then { return 0; }
		Mem:storeByte(ptr: buf, byteOffset: n, val: 0);
		return n;
	}

	local Function of Int is parseNthUnsigned(Int is buf, Int is startOff, Int is len, Int is fieldIdx){
		local Int is curField: 0;
		local Int is i: startOff;
		while { i < len } {
			while { i < len && Mem:loadByte(ptr: buf, byteOffset: i) <= 32 } { i++; }
			if { i >= len } then { return -1; }
			local Int is val: 0;
			local Boolean is neg: false;
			if { Mem:loadByte(ptr: buf, byteOffset: i) == 45 } then {
				neg: true;
				i++;
			}
			local Boolean is anyDigit: false;
			while { i < len && Mem:loadByte(ptr: buf, byteOffset: i) > 32 } {
				local Int is b: Mem:loadByte(ptr: buf, byteOffset: i);
				if { b >= 48 && b <= 57 } then {
					val: val * 10 + (b - 48);
					anyDigit: true;
				}
				i++;
			}
			if { curField == fieldIdx } then {
				if { !anyDigit } then { return -1; }
				return if({ neg }, { -val }, { val });
			}
			curField++;
		}
		return -1;
	}

	local Function of Int is findAfterComm(Int is buf, Int is len){
		local Int is i: len - 1;
		while { i >= 0 } {
			if { Mem:loadByte(ptr: buf, byteOffset: i) == 41 } then {
				return if({ i + 2 < len }, { i + 2 }, { -1 });
			}
			i--;
		}
		return -1;
	}

	replace Function of Int is pidRssKb(Int is pid){
		if { pid <= 0 } then { return 0; }
		local LinuxLibcProcess is lc: ();
		if { !lc:load() } then { return 0; }
		local Int is buf: Mem:alloc(bytes: 256);
		if { buf == 0 } then { return 0; }
		local Int is n: readProcFile(lc: lc, path: "/proc/{{pid}}/statm", buf: buf, cap: 256);
		local Int is kb: 0;
		if { n > 0 } then {
			local Int is rssPg: parseNthUnsigned(buf: buf, startOff: 0, len: n, fieldIdx: 1);
			if { rssPg > 0 } then {
				kb: (rssPg * lc:pageSize) / 1024;
			}
		}
		Mem:free(ptr: buf);
		return kb;
	}

	replace Function of Int is pidCpuUs(Int is pid){
		if { pid <= 0 } then { return 0; }
		local LinuxLibcProcess is lc: ();
		if { !lc:load() } then { return 0; }
		local Int is buf: Mem:alloc(bytes: 1024);
		if { buf == 0 } then { return 0; }
		local Int is n: readProcFile(lc: lc, path: "/proc/{{pid}}/stat", buf: buf, cap: 1024);
		local Int is us: 0;
		if { n > 0 } then {
			local Int is off: findAfterComm(buf: buf, len: n);
			if { off >= 0 } then {
				# After ') ': field 0=state, ..., 11=utime, 12=stime
				local Int is ut: parseNthUnsigned(buf: buf, startOff: off, len: n, fieldIdx: 11);
				local Int is st: parseNthUnsigned(buf: buf, startOff: off, len: n, fieldIdx: 12);
				if { ut >= 0 && st >= 0 } then {
					us: ((ut + st) * 1000000) / lc:clkTck;
				}
			}
		}
		Mem:free(ptr: buf);
		return us;
	}

	replace Function of Int is pidThreads(Int is pid){
		if { pid <= 0 } then { return 0; }
		local LinuxLibcProcess is lc: ();
		if { !lc:load() } then { return 0; }
		local Int is buf: Mem:alloc(bytes: 1024);
		if { buf == 0 } then { return 0; }
		local Int is n: readProcFile(lc: lc, path: "/proc/{{pid}}/stat", buf: buf, cap: 1024);
		local Int is threads: 0;
		if { n > 0 } then {
			local Int is off: findAfterComm(buf: buf, len: n);
			if { off >= 0 } then {
				# After ') ': field 17 = num_threads
				local Int is nt: parseNthUnsigned(buf: buf, startOff: off, len: n, fieldIdx: 17);
				if { nt > 0 } then { threads: nt; }
			}
		}
		Mem:free(ptr: buf);
		return threads;
	}

	## Returns the current process ID via `getpid()`.
	Function of Int is getPid(){
		local LinuxLibcProcess is lc: ();
		if { !lc:load() || lc:fnGetpid == 0 } then { return 0; }
		return DynLib:callI32(lc:fnGetpid);
	}

	## Terminates the process via `exit(status)`.
	Function is exit(Int is status){
		local LinuxLibcProcess is lc: ();
		if { lc:load() && lc:fnLibcExit != 0 } then {
			DynLib:callVoid(lc:fnLibcExit, status);
		}
	}

	## Returns cumulative process CPU time (user + system) in microseconds via `getrusage(RUSAGE_SELF)`.
	Function of Int is cpuTimeUs(){
		local LinuxLibcProcess is lc: ();
		if { !lc:load() || lc:fnGetrusage == 0 } then { return 0; }
		local CStructBuf is ru: (bytes: LinuxProcessLayout:SIZE_RUSAGE);
		if { ru:addr() == 0 } then { return 0; }
		local Int is rc: DynLib:callI32(lc:fnGetrusage, LinuxProcessLayout:RUSAGE_SELF, ru:addr() as RawPtr);
		local Int is us: 0;
		if { rc == 0 } then {
			local Int is uSec: ru:getI64(offset: LinuxProcessLayout:OFF_RUSAGE_RU_UTIME_TV_SEC);
			local Int is uUsec: ru:getI64(offset: LinuxProcessLayout:OFF_RUSAGE_RU_UTIME_TV_USEC);
			local Int is sSec: ru:getI64(offset: LinuxProcessLayout:OFF_RUSAGE_RU_STIME_TV_SEC);
			local Int is sUsec: ru:getI64(offset: LinuxProcessLayout:OFF_RUSAGE_RU_STIME_TV_USEC);
			us: (uSec + sSec) * 1000000 + (uUsec + sUsec);
		}
		ru:free();
		return us;
	}

	## Returns current resident memory (KB) for this process from `/proc/self/statm`.
	Function of Int is currentMemoryKb(){
		local LinuxLibcProcess is lc: ();
		if { !lc:load() } then { return 0; }
		local Int is buf: Mem:alloc(bytes: 256);
		if { buf == 0 } then { return 0; }
		local Int is n: readProcFile(lc: lc, path: '/proc/self/statm', buf: buf, cap: 256);
		local Int is kb: 0;
		if { n > 0 } then {
			local Int is rssPg: parseNthUnsigned(buf: buf, startOff: 0, len: n, fieldIdx: 1);
			if { rssPg > 0 } then { kb: (rssPg * lc:pageSize) / 1024; }
		}
		Mem:free(ptr: buf);
		return kb;
	}

	## Returns peak resident memory (KB) via `getrusage(RUSAGE_SELF)`.
	Function of Int is peakMemoryKb(){
		local LinuxLibcProcess is lc: ();
		if { !lc:load() || lc:fnGetrusage == 0 } then { return 0; }
		local CStructBuf is ru: (bytes: LinuxProcessLayout:SIZE_RUSAGE);
		if { ru:addr() == 0 } then { return 0; }
		local Int is rc: DynLib:callI32(lc:fnGetrusage, LinuxProcessLayout:RUSAGE_SELF, ru:addr() as RawPtr);
		local Int is kb: if({ rc == 0 }, { ru:getI64(offset: LinuxProcessLayout:OFF_RUSAGE_RU_MAXRSS) }, { 0 });
		ru:free();
		return kb;
	}

	## Returns online hardware thread count via `sysconf(_SC_NPROCESSORS_ONLN)`.
	Function of Int is threadCount(){
		local LinuxLibcProcess is lc: ();
		if { !lc:load() || lc:fnSysconf == 0 } then { return 1; }
		local Int is n: DynLib:callI64(lc:fnSysconf, LinuxProcessLayout:_SC_NPROCESSORS_ONLN);
		return if({ n > 0 }, { n }, { 1 });
	}
}
