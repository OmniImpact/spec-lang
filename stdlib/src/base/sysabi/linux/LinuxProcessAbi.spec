#! Package base:sysabi:linux
#! Pure-Spec Linux [ProcessAbi] calling `libc.so.6` directly via `DynLib`
#! (`system`, `posix_spawnp`, `wait4`, `getenv`, `/proc/<pid>/{statm,stat}`).

Class of ProcessAbi is LinuxProcessAbi{
	replace [String] is namespace: ['base', 'sysabi', 'linux'];

	merge [[String]] is using: [
		['base', 'struct', Map],
		['base', 'sys', [CStructBuf, as DynLib(), as Mem(), as Time()]],
		['base', 'sysabi', 'interfaces', ProcessAbi],
		['base', 'sysabi', 'linux', [LinuxDirAbi, LinuxLibcProcess, LinuxProcessLayout]]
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

	local Function of Int is parsePositiveIntPtr(Int is namePtr){
		local Int is val: 0;
		local Int is i: 0;
		local Int is b: Mem:loadByte(ptr: namePtr, byteOffset: i);
		if { b == 0 } then { return 0; }
		while { b != 0 } {
			if { b < 48 || b > 57 } then { return 0; }
			val: val * 10 + (b - 48);
			i++;
			b: Mem:loadByte(ptr: namePtr, byteOffset: i);
		}
		return val;
	}

	local Function of Int is findFirstOpenParen(Int is buf, Int is len){
		local Int is i: 0;
		while { i < len } {
			if { Mem:loadByte(ptr: buf, byteOffset: i) == 40 } then { return i; }
			i++;
		}
		return -1;
	}

	local Function of Int is findLastCloseParen(Int is buf, Int is len){
		local Int is i: len - 1;
		while { i >= 0 } {
			if { Mem:loadByte(ptr: buf, byteOffset: i) == 41 } then { return i; }
			i--;
		}
		return -1;
	}

	local Function of Int is writeIntAscii(Int is dst, Int is pos, Int is cap, Int is val){
		local Int is v: if({ val < 0 }, { 0 }, { val });
		local [Int] is digits: [];
		if { v == 0 } then {
			digits:push(item: 48);
		} else {
			while { v > 0 } {
				digits:push(item: 48 + (v % 10));
				v: v / 10;
			}
		}
		local Int is p: pos;
		local Int is i: digits:length() - 1;
		while { i >= 0 } {
			if { dst != 0 && p < cap - 1 } then {
				Mem:storeByte(ptr: dst, byteOffset: p, val: digits:get(index: i, default: 48));
			}
			p++;
			i--;
		}
		return p;
	}

	local Function of Int is parseStatusId(Int is buf, Int is len, String is key){
		local Int is kLen: key:length();
		local Int is i: 0;
		while { i + kLen < len } {
			local Boolean is atLineStart: i == 0 || Mem:loadByte(ptr: buf, byteOffset: i - 1) == 10;
			if { atLineStart } then {
				local Boolean is matched: true;
				local Int is j: 0;
				while { j < kLen && matched } {
					if { Mem:loadByte(ptr: buf, byteOffset: i + j) != key:byteAt(index: j, default: -1) } then {
						matched: false;
					}
					j++;
				}
				if { matched } then {
					return parseNthUnsigned(buf: buf, startOff: i + kLen, len: len, fieldIdx: 0);
				}
			}
			i++;
		}
		return -1;
	}

	local Function of String is resolveCachedUser(LinuxDirAbi is dirAbi, Map[String, String] is cache, Int is uid, Int is nameBuf){
		if { uid < 0 } then { return ''; }
		local String is key: uid as String;
		if { cache:has(key: key) } then { return cache:getString(key: key, default: key); }
		local Int is n: dirAbi:uidName(uid: uid, outBufAddr: nameBuf, cap: 128);
		local String is resolved: if({ n > 0 }, { Mem:strFromBytes(srcAddr: nameBuf, len: n) }, { key });
		cache:set(key: key, value: resolved);
		return resolved;
	}

	local Function of String is resolveCachedGroup(LinuxDirAbi is dirAbi, Map[String, String] is cache, Int is gid, Int is nameBuf){
		if { gid < 0 } then { return ''; }
		local String is key: gid as String;
		if { cache:has(key: key) } then { return cache:getString(key: key, default: key); }
		local Int is n: dirAbi:gidName(gid: gid, outBufAddr: nameBuf, cap: 128);
		local String is resolved: if({ n > 0 }, { Mem:strFromBytes(srcAddr: nameBuf, len: n) }, { key });
		cache:set(key: key, value: resolved);
		return resolved;
	}

	local Function of Int is appendSanitizedString(Int is dst, Int is pos, Int is cap, String is s){
		local Int is p: pos;
		local Int is n: s:byteLength();
		local Int is i: 0;
		while { i < n } {
			local Int is b: s:byteAt(index: i, default: 32);
			if { b == 9 || b == 10 || b == 13 } then { b: 32; }
			if { dst != 0 && p < cap - 1 } then { Mem:storeByte(ptr: dst, byteOffset: p, val: b); }
			p++;
			i++;
		}
		return p;
	}

	local Function of Int is appendProcLine(
		Int is outBuf,
		Int is outCap,
		Int is pos,
		Int is pid,
		Int is ppid,
		Int is statBuf,
		Int is nameStart,
		Int is nameLen,
		String is user,
		String is group
	){
		local Int is p: writeIntAscii(dst: outBuf, pos: pos, cap: outCap, val: pid);
		if { outBuf != 0 && p < outCap - 1 } then { Mem:storeByte(ptr: outBuf, byteOffset: p, val: 9); }
		p++;
		p: writeIntAscii(dst: outBuf, pos: p, cap: outCap, val: ppid);
		if { outBuf != 0 && p < outCap - 1 } then { Mem:storeByte(ptr: outBuf, byteOffset: p, val: 9); }
		p++;
		local Int is i: 0;
		while { i < nameLen } {
			local Int is b: Mem:loadByte(ptr: statBuf, byteOffset: nameStart + i);
			if { b == 9 || b == 10 || b == 13 } then { b: 32; }
			if { outBuf != 0 && p < outCap - 1 } then { Mem:storeByte(ptr: outBuf, byteOffset: p, val: b); }
			p++;
			i++;
		}
		if { outBuf != 0 && p < outCap - 1 } then { Mem:storeByte(ptr: outBuf, byteOffset: p, val: 9); }
		p++;
		p: appendSanitizedString(dst: outBuf, pos: p, cap: outCap, s: user);
		if { outBuf != 0 && p < outCap - 1 } then { Mem:storeByte(ptr: outBuf, byteOffset: p, val: 9); }
		p++;
		p: appendSanitizedString(dst: outBuf, pos: p, cap: outCap, s: group);
		if { outBuf != 0 && p < outCap - 1 } then { Mem:storeByte(ptr: outBuf, byteOffset: p, val: 10); }
		p++;
		return p;
	}

	replace Function of Int is listProcesses(Int is outBuf, Int is outCap){
		local LinuxLibcProcess is lc: ();
		if { !lc:load() } then { return 0; }
		local LinuxDirAbi is dirAbi: ();
		local Int is procPath: CStructBuf:allocCStr(s: '/proc');
		if { procPath == 0 } then { return 0; }
		local Int is dh: dirAbi:dirOpen(pathCstr: procPath);
		Mem:free(ptr: procPath);
		if { dh == 0 } then { return 0; }

		local Int is statBuf: Mem:alloc(bytes: 1024);
		local Int is statusBuf: Mem:alloc(bytes: 2048);
		local Int is nameBuf: Mem:alloc(bytes: 128);
		if { statBuf == 0 || statusBuf == 0 || nameBuf == 0 } then {
			if { statBuf != 0 } then { Mem:free(ptr: statBuf); }
			if { statusBuf != 0 } then { Mem:free(ptr: statusBuf); }
			if { nameBuf != 0 } then { Mem:free(ptr: nameBuf); }
			dirAbi:dirClose(handle: dh);
			return 0;
		}
		local Map[String, String] is uidCache: Map();
		local Map[String, String] is gidCache: Map();
		local Int is pos: 0;
		local Int is namePtr: dirAbi:dirNext(handle: dh);
		while { namePtr != 0 } {
			local Int is pid: parsePositiveIntPtr(namePtr: namePtr);
			if { pid > 0 } then {
				local Int is n: readProcFile(lc: lc, path: "/proc/{{pid}}/stat", buf: statBuf, cap: 1024);
				if { n > 0 } then {
					local Int is openP: findFirstOpenParen(buf: statBuf, len: n);
					local Int is closeP: findLastCloseParen(buf: statBuf, len: n);
					if { openP >= 0 && closeP > openP } then {
						local Int is afterOff: if({ closeP + 2 < n }, { closeP + 2 }, { -1 });
						# After ') ': field 0=state, field 1=ppid
						local Int is ppid: if({ afterOff >= 0 }, {
							parseNthUnsigned(buf: statBuf, startOff: afterOff, len: n, fieldIdx: 1)
						}, { 0 });
						if { ppid < 0 } then { ppid: 0; }
						local String is user: '';
						local String is group: '';
						local Int is sn: readProcFile(lc: lc, path: "/proc/{{pid}}/status", buf: statusBuf, cap: 2048);
						if { sn > 0 } then {
							local Int is uid: parseStatusId(buf: statusBuf, len: sn, key: 'Uid:');
							local Int is gid: parseStatusId(buf: statusBuf, len: sn, key: 'Gid:');
							user: resolveCachedUser(dirAbi: dirAbi, cache: uidCache, uid: uid, nameBuf: nameBuf);
							group: resolveCachedGroup(dirAbi: dirAbi, cache: gidCache, gid: gid, nameBuf: nameBuf);
						}
						pos: appendProcLine(
							outBuf: outBuf,
							outCap: outCap,
							pos: pos,
							pid: pid,
							ppid: ppid,
							statBuf: statBuf,
							nameStart: openP + 1,
							nameLen: closeP - openP - 1,
							user: user,
							group: group
						);
					}
				}
			}
			namePtr: dirAbi:dirNext(handle: dh);
		}
		Mem:free(ptr: nameBuf);
		Mem:free(ptr: statusBuf);
		Mem:free(ptr: statBuf);
		dirAbi:dirClose(handle: dh);
		if { outBuf != 0 && outCap > 0 } then {
			local Int is termIdx: if({ pos < outCap }, { pos }, { outCap - 1 });
			Mem:storeByte(ptr: outBuf, byteOffset: termIdx, val: 0);
		}
		if { pos >= outCap } then { return -(pos + 1); }
		return pos;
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

	replace Function of Int is supportedActions(){
		local LinuxLibcProcess is lc: ();
		if { !lc:load() || lc:fnKill == 0 } then { return 0; }
		return 63;
	}

	replace Function of Boolean is sendAction(Int is pid, Int is action){
		if { pid <= 0 } then { return false; }
		local LinuxLibcProcess is lc: ();
		if { !lc:load() || lc:fnKill == 0 } then { return false; }
		local Int is sig: 0;
		if { action == 1 } then { sig: LinuxProcessLayout:SIGTERM; }
		else if { action == 2 } then { sig: LinuxProcessLayout:SIGKILL; }
		else if { action == 4 } then { sig: LinuxProcessLayout:SIGSTOP; }
		else if { action == 8 } then { sig: LinuxProcessLayout:SIGCONT; }
		else if { action == 16 } then { sig: LinuxProcessLayout:SIGINT; }
		else if { action == 32 } then { sig: LinuxProcessLayout:SIGHUP; }
		if { sig == 0 } then { return false; }
		return DynLib:callI32(lc:fnKill, pid, sig) == 0;
	}

	replace Function of Boolean is canInspectPid(Int is pid){
		if { pid <= 0 } then { return false; }
		local LinuxLibcProcess is lc: ();
		if { !lc:load() || lc:fnOpen == 0 || lc:fnClose == 0 } then { return false; }
		local Int is pCstr: CStructBuf:allocCStr(s: "/proc/{{pid}}/stat");
		if { pCstr == 0 } then { return false; }
		local Int is fd: DynLib:callI32(lc:fnOpen, pCstr as RawPtr, LinuxProcessLayout:O_RDONLY);
		Mem:free(ptr: pCstr);
		if { fd < 0 } then { return false; }
		DynLib:callI32(lc:fnClose, fd);
		return true;
	}

	replace Function of Int is supportedPidMetrics(){
		return 1 | 8;
	}

	local Function of Int is writeOutStr(String is text, Int is outBuf, Int is outCap){
		local Int is len: text:byteLength();
		if { outCap < len + 1 || outBuf == 0 } then { return -(len + 1); }
		times len { (Int is i)
			Mem:storeByte(ptr: outBuf, byteOffset: i, val: text:byteAt(index: i, default: 0));
		}
		Mem:storeByte(ptr: outBuf, byteOffset: len, val: 0);
		return len;
	}

	local Function of String is readSmallProc(LinuxLibcProcess is lc, String is path){
		if { lc:fnOpen == 0 || lc:fnRead == 0 || lc:fnClose == 0 } then { return ''; }
		local Int is pCstr: CStructBuf:allocCStr(s: path);
		if { pCstr == 0 } then { return ''; }
		local Int is fd: DynLib:callI32(lc:fnOpen, pCstr as RawPtr, LinuxProcessLayout:O_RDONLY);
		Mem:free(ptr: pCstr);
		if { fd < 0 } then { return ''; }
		local Int is buf: Mem:alloc(bytes: 4096);
		local String is out: '';
		if { buf != 0 } then {
			local Int is n: DynLib:callI64(lc:fnRead, fd, buf as RawPtr, 4095);
			if { n > 0 } then { out: Mem:strFromBytes(srcAddr: buf, len: n); }
			Mem:free(ptr: buf);
		}
		DynLib:callI32(lc:fnClose, fd);
		return out;
	}

	local Function of Int is parseProcUint(String is s){
		local Int is val: 0;
		times s:length() { (Int is i)
			local Int is b: s:byteAt(index: i, default: 0);
			if { b >= 48 && b <= 57 } then { val: val * 10 + (b - 48); }
		}
		return val;
	}

	replace Function of Int is pidIoBytes(Int is pid, Int is outBuf, Int is outCap){
		if { pid <= 0 } then { return 0; }
		local LinuxLibcProcess is lc: ();
		if { !lc:load() } then { return 0; }
		local String is raw: readSmallProc(lc: lc, path: "/proc/{{pid}}/io");
		if { raw:length() == 0 } then { return 0; }
		local Int is rBytes: 0;
		local Int is wBytes: 0;
		local Array of String is lines: raw:split(delimiter: "\n");
		times lines:length() { (Int is i)
			local String is ln: lines:get(index: i, default: '');
			if { ln:startsWith(prefix: 'read_bytes:') } then { rBytes: parseProcUint(s: ln:substring(start: 11, end: ln:length())); }
			if { ln:startsWith(prefix: 'write_bytes:') } then { wBytes: parseProcUint(s: ln:substring(start: 12, end: ln:length())); }
		}
		return writeOutStr(text: "{{rBytes}}\t{{wBytes}}", outBuf: outBuf, outCap: outCap);
	}

	replace Function of Int is pidGpuPct(Int is _pid){
		return -1;
	}

	replace Function of Int is pidDetails(Int is pid, Int is outBuf, Int is outCap){
		if { pid <= 0 } then { return 0; }
		local LinuxLibcProcess is lc: ();
		if { !lc:load() } then { return 0; }
		local String is cmdRaw: readSmallProc(lc: lc, path: "/proc/{{pid}}/cmdline"):trim();
		return writeOutStr(text: "{{cmdRaw}}\t0\t0\t0", outBuf: outBuf, outCap: outCap);
	}
}
