#! Package base:sysabi:macos
#! Pure-Spec macOS [ProcessAbi] calling `libSystem.B.dylib` directly via `DynLib`
#! (`system`, `posix_spawnp`, `wait4`, `getenv`, `proc_pidinfo`, `mach_timebase_info`).

Class of ProcessAbi is MacOsProcessAbi{
	replace [String] is namespace: ['base', 'sysabi', 'macos'];

	merge [[String]] is using: [
		['base', 'struct', Map],
		['base', 'sys', [CStructBuf, as DynLib(), as Mem(), as Time()]],
		['base', 'sysabi', 'interfaces', ProcessAbi],
		['base', 'sysabi', 'macos', [MacOsLibcProcess, MacOsProcessLayout]]
	];

	replace Function of Int is execute(Int is cmdCstr, Int is argvAddr, Int is nargs){
		if { cmdCstr == 0 || Mem:loadByte(ptr: cmdCstr, byteOffset: 0) == 0 } then { return -1; }
		local MacOsLibcProcess is lc: ();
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
		local MacOsLibcProcess is lc: ();
		if { cmdCstr != 0 && Mem:loadByte(ptr: cmdCstr, byteOffset: 0) != 0 &&
			lc:load() && lc:fnPosixSpawnp != 0 && lc:fnWait4 != 0 } then {
			local Int is argvExec: lc:buildExecArgv(cmdCstr: cmdCstr, argvAddr: argvAddr, nargs: nargs);
			local CStructBuf is pidBox: (bytes: 8);
			local CStructBuf is statusBox: (bytes: 8);
			local CStructBuf is ruBox: (bytes: MacOsProcessLayout:SIZE_RUSAGE);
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
						if { wres == -1 && lc:errno() == MacOsProcessLayout:EINTR } then {
							waiting: true;
						} else {
							waiting: false;
						}
					}
					local Int is t1: Time:monotonicUs();
					wallUs: t1 - t0;
					if { wallUs < 0 } then { wallUs: 0; }
					if { wres > 0 } then {
						local Int is uSec: ruBox:getI64(offset: MacOsProcessLayout:OFF_RUSAGE_RU_UTIME_TV_SEC);
						local Int is uUsec: ruBox:getS32(offset: MacOsProcessLayout:OFF_RUSAGE_RU_UTIME_TV_USEC);
						local Int is sSec: ruBox:getI64(offset: MacOsProcessLayout:OFF_RUSAGE_RU_STIME_TV_SEC);
						local Int is sUsec: ruBox:getS32(offset: MacOsProcessLayout:OFF_RUSAGE_RU_STIME_TV_USEC);
						cpuUs: (uSec + sSec) * 1000000 + (uUsec + sUsec);
						# Darwin ru_maxrss is reported in bytes (unlike Linux KiB).
						rssKb: ruBox:getI64(offset: MacOsProcessLayout:OFF_RUSAGE_RU_MAXRSS) / 1024;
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
		local MacOsLibcProcess is lc: ();
		if { !lc:load() || lc:fnGetEnv == 0 } then { return 0; }
		return DynLib:callPtr(lc:fnGetEnv, keyCstr as RawPtr) as Int;
	}

	local Function of Boolean is readTaskInfo(MacOsLibcProcess is lc, Int is pid, CStructBuf is tiBox){
		if { lc:fnProcPidinfo == 0 || tiBox:addr() == 0 } then { return false; }
		local Int is r: DynLib:callI32(
			lc:fnProcPidinfo,
			pid,
			MacOsProcessLayout:PROC_PIDTASKINFO,
			0,
			tiBox:addr() as RawPtr,
			MacOsProcessLayout:SIZE_PROC_TASKINFO
		);
		return r >= MacOsProcessLayout:SIZE_PROC_TASKINFO;
	}

	replace Function of Int is pidRssKb(Int is pid){
		if { pid <= 0 } then { return 0; }
		local MacOsLibcProcess is lc: ();
		if { !lc:load() } then { return 0; }
		local CStructBuf is tiBox: (bytes: MacOsProcessLayout:SIZE_PROC_TASKINFO);
		local Int is kb: 0;
		if { readTaskInfo(lc: lc, pid: pid, tiBox: tiBox) } then {
			kb: tiBox:getI64(offset: MacOsProcessLayout:OFF_PROC_TASKINFO_PTI_RESIDENT_SIZE) / 1024;
		}
		tiBox:free();
		return kb;
	}

	replace Function of Int is pidCpuUs(Int is pid){
		if { pid <= 0 } then { return 0; }
		local MacOsLibcProcess is lc: ();
		if { !lc:load() } then { return 0; }
		local CStructBuf is tiBox: (bytes: MacOsProcessLayout:SIZE_PROC_TASKINFO);
		local Int is us: 0;
		if { readTaskInfo(lc: lc, pid: pid, tiBox: tiBox) } then {
			local Int is ticks: tiBox:getI64(offset: MacOsProcessLayout:OFF_PROC_TASKINFO_PTI_TOTAL_USER) +
				tiBox:getI64(offset: MacOsProcessLayout:OFF_PROC_TASKINFO_PTI_TOTAL_SYSTEM);
			if { lc:fnMachTimebaseInfo != 0 } then {
				local CStructBuf is tbBox: (bytes: MacOsProcessLayout:SIZE_MACH_TIMEBASE_INFO_DATA_T);
				if { tbBox:addr() != 0 } then {
					local Int is trc: DynLib:callI32(lc:fnMachTimebaseInfo, tbBox:addr() as RawPtr);
					local Int is numer: tbBox:getU32(offset: MacOsProcessLayout:OFF_MACH_TIMEBASE_INFO_DATA_T_NUMER);
					local Int is denom: tbBox:getU32(offset: MacOsProcessLayout:OFF_MACH_TIMEBASE_INFO_DATA_T_DENOM);
					if { trc == 0 && denom > 0 } then {
						local Int is ns: (ticks / denom) * numer + ((ticks % denom) * numer) / denom;
						us: ns / 1000;
					} else {
						us: ticks / 1000;
					}
					tbBox:free();
				} else {
					us: ticks / 1000;
				}
			} else {
				us: ticks / 1000;
			}
		}
		tiBox:free();
		return us;
	}

	replace Function of Int is pidThreads(Int is pid){
		if { pid <= 0 } then { return 0; }
		local MacOsLibcProcess is lc: ();
		if { !lc:load() } then { return 0; }
		local CStructBuf is tiBox: (bytes: MacOsProcessLayout:SIZE_PROC_TASKINFO);
		local Int is threads: 0;
		if { readTaskInfo(lc: lc, pid: pid, tiBox: tiBox) } then {
			threads: tiBox:getS32(offset: MacOsProcessLayout:OFF_PROC_TASKINFO_PTI_THREADNUM);
		}
		tiBox:free();
		return threads;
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

	local Function of Int is writeStrAscii(Int is dst, Int is pos, Int is cap, String is text){
		local Int is p: pos;
		local Int is n: text:byteLength();
		times n { (Int is i)
			local Int is b: text:byteAt(index: i, default: 0);
			if { b == 9 || b == 10 || b == 13 } then { b: 32; }
			if { dst != 0 && p < cap - 1 } then {
				Mem:storeByte(ptr: dst, byteOffset: p, val: b);
			}
			p++;
		}
		return p;
	}

	local Function of String is resolveNameById(Int is fnLookupR, Int is structBytes, Int is id, Map of String is cache){
		local String is key: "{{id}}";
		if { cache:has(key: key) } then {
			return cache:get(key: key, default: key);
		}
		local String is resolved: key;
		if { fnLookupR != 0 } then {
			local CStructBuf is stBox: (bytes: structBytes);
			local CStructBuf is resBox: (bytes: 8);
			local Int is strBuf: Mem:alloc(bytes: 4096);
			if { stBox:addr() != 0 && resBox:addr() != 0 && strBuf != 0 } then {
				resBox:setI64(offset: 0, val: 0);
				local Int is rc: DynLib:callI32(fnLookupR, id, stBox:addr() as RawPtr, strBuf as RawPtr, 4096, resBox:addr() as RawPtr);
				local Int is resPtr: resBox:getI64(offset: 0);
				if { rc == 0 && resPtr != 0 } then {
					local Int is namePtr: Mem:loadI64(ptr: resPtr, byteOffset: 0);
					if { namePtr != 0 } then {
						local Int is len: Mem:cstrLen(cstrAddr: namePtr);
						if { len > 0 } then {
							resolved: Mem:strFromBytes(srcAddr: namePtr, len: len);
						}
					}
				}
			}
			if { strBuf != 0 } then { Mem:free(ptr: strBuf); }
			resBox:free();
			stBox:free();
		}
		cache:set(key: key, value: resolved);
		return resolved;
	}

	local Function of Int is appendMacProcLine(
		Int is outBuf,
		Int is outCap,
		Int is pos,
		Int is pid,
		Int is ppid,
		Int is namePtr,
		Int is maxNameLen,
		String is userName,
		String is groupName
	){
		local Int is p: writeIntAscii(dst: outBuf, pos: pos, cap: outCap, val: pid);
		if { outBuf != 0 && p < outCap - 1 } then { Mem:storeByte(ptr: outBuf, byteOffset: p, val: 9); }
		p++;
		p: writeIntAscii(dst: outBuf, pos: p, cap: outCap, val: ppid);
		if { outBuf != 0 && p < outCap - 1 } then { Mem:storeByte(ptr: outBuf, byteOffset: p, val: 9); }
		p++;
		local Int is i: 0;
		while { i < maxNameLen } {
			local Int is b: Mem:loadByte(ptr: namePtr, byteOffset: i);
			if { b == 0 } then { breakLoop(); }
			if { b == 9 || b == 10 || b == 13 } then { b: 32; }
			if { outBuf != 0 && p < outCap - 1 } then { Mem:storeByte(ptr: outBuf, byteOffset: p, val: b); }
			p++;
			i++;
		}
		if { outBuf != 0 && p < outCap - 1 } then { Mem:storeByte(ptr: outBuf, byteOffset: p, val: 9); }
		p++;
		p: writeStrAscii(dst: outBuf, pos: p, cap: outCap, text: userName);
		if { outBuf != 0 && p < outCap - 1 } then { Mem:storeByte(ptr: outBuf, byteOffset: p, val: 9); }
		p++;
		p: writeStrAscii(dst: outBuf, pos: p, cap: outCap, text: groupName);
		if { outBuf != 0 && p < outCap - 1 } then { Mem:storeByte(ptr: outBuf, byteOffset: p, val: 10); }
		p++;
		return p;
	}

	## Enumerates macOS processes via `proc_listallpids` + `proc_pidinfo(PROC_PIDTBSDINFO)`.
	## Resolves UID/GID to account/group names via `getpwuid_r` / `getgrgid_r` with per-snapshot caching.
	replace Function of Int is listProcesses(Int is outBuf, Int is outCap){
		local MacOsLibcProcess is lc: ();
		if { !lc:load() || lc:fnProcPidinfo == 0 || lc:hLibc == 0 } then { return 0; }
		local Int is fnListAll: DynLib:sym(handle: lc:hLibc, name: 'proc_listallpids');
		if { fnListAll == 0 } then { return 0; }
		local Int is fnGetpwuidR: DynLib:sym(handle: lc:hLibc, name: 'getpwuid_r');
		local Int is fnGetgrgidR: DynLib:sym(handle: lc:hLibc, name: 'getgrgid_r');
		local Map of String is userCache: ();
		local Map of String is groupCache: ();

		# Query process count first, then allocate with headroom for newly spawned PIDs.
		local Int is estBytes: DynLib:callI32(fnListAll, 0 as RawPtr, 0);
		if { estBytes <= 0 } then { return 0; }
		local Int is pidCapBytes: estBytes + 1024;
		local Int is pidsBuf: Mem:alloc(bytes: pidCapBytes);
		if { pidsBuf == 0 } then { return 0; }
		local Int is filledBytes: DynLib:callI32(fnListAll, pidsBuf as RawPtr, pidCapBytes);
		local Int is count: if({ filledBytes > 0 }, { filledBytes / 4 }, { 0 });

		# Darwin PROC_PIDTBSDINFO = 3, sizeof(struct proc_bsdinfo) = 136 (verified on arm64 macOS 27.2):
		# pbi_ppid @ 16, pbi_uid @ 20, pbi_gid @ 24, pbi_comm @ 48 (char[16]), pbi_name @ 64 (char[32]).
		local Int is bsdInfoSize: 136;
		local CStructBuf is bsdBox: (bytes: bsdInfoSize);
		local Int is pos: 0;
		if { bsdBox:addr() != 0 } then {
			times count { (Int is i)
				local Int is pid: Mem:loadU32(ptr: pidsBuf, byteOffset: i * 4);
				if { pid > 0 } then {
					local Int is got: DynLib:callI32(lc:fnProcPidinfo, pid, 3, 0, bsdBox:addr() as RawPtr, bsdInfoSize);
					if { got >= bsdInfoSize } then {
						local Int is ppid: bsdBox:getU32(offset: 16);
						local Int is uid: bsdBox:getU32(offset: 20);
						local Int is gid: bsdBox:getU32(offset: 24);
						local Int is nameOff: 64;
						local Int is maxLen: 32;
						if { Mem:loadByte(ptr: bsdBox:addr() + 64, byteOffset: 0) == 0 } then {
							nameOff: 48;
							maxLen: 16;
						}
						# Darwin struct passwd = 72 bytes (pw_name @ 0), struct group = 32 bytes (gr_name @ 0).
						local String is uName: resolveNameById(fnLookupR: fnGetpwuidR, structBytes: 72, id: uid, cache: userCache);
						local String is gName: resolveNameById(fnLookupR: fnGetgrgidR, structBytes: 32, id: gid, cache: groupCache);
						pos: appendMacProcLine(
							outBuf: outBuf,
							outCap: outCap,
							pos: pos,
							pid: pid,
							ppid: ppid,
							namePtr: bsdBox:addr() + nameOff,
							maxNameLen: maxLen,
							userName: uName,
							groupName: gName
						);
					}
				}
			}
		}
		bsdBox:free();
		Mem:free(ptr: pidsBuf);
		if { outBuf != 0 && outCap > 0 } then {
			local Int is termIdx: if({ pos < outCap }, { pos }, { outCap - 1 });
			Mem:storeByte(ptr: outBuf, byteOffset: termIdx, val: 0);
		}
		if { pos >= outCap } then { return -(pos + 1); }
		return pos;
	}

	Function of Int is getPid(){
		local MacOsLibcProcess is lc: ();
		if { !lc:load() || lc:fnGetpid == 0 } then { return 0; }
		return DynLib:callI32(lc:fnGetpid);
	}

	Function is exit(Int is status){
		local MacOsLibcProcess is lc: ();
		if { lc:load() && lc:fnStdExit != 0 } then {
			DynLib:callVoid(lc:fnStdExit, status);
		}
	}

	Function of Int is cpuTimeUs(){
		return pidCpuUs(pid: getPid());
	}

	Function of Int is currentMemoryKb(){
		return pidRssKb(pid: getPid());
	}

	Function of Int is peakMemoryKb(){
		local MacOsLibcProcess is lc: ();
		if { !lc:load() || lc:fnGetrusage == 0 } then { return 0; }
		local CStructBuf is ruBox: (bytes: MacOsProcessLayout:SIZE_RUSAGE);
		local Int is kb: 0;
		if { ruBox:addr() != 0 && DynLib:callI32(lc:fnGetrusage, MacOsProcessLayout:RUSAGE_SELF, ruBox:addr() as RawPtr) == 0 } then {
			# Darwin ru_maxrss is reported in bytes (unlike Linux KiB).
			kb: ruBox:getI64(offset: MacOsProcessLayout:OFF_RUSAGE_RU_MAXRSS) / 1024;
		}
		ruBox:free();
		return kb;
	}

	Function of Int is threadCount(){
		local MacOsLibcProcess is lc: ();
		if { !lc:load() || lc:fnSysconf == 0 } then { return 1; }
		local Int is n: DynLib:callI64(lc:fnSysconf, MacOsProcessLayout:_SC_NPROCESSORS_ONLN);
		return if({ n > 0 }, { n }, { 1 });
	}

	replace Function of Int is supportedActions(){
		local MacOsLibcProcess is lc: ();
		if { !lc:load() || lc:fnKill == 0 } then { return 0; }
		return 63;
	}

	replace Function of Boolean is sendAction(Int is pid, Int is action){
		if { pid <= 0 } then { return false; }
		local MacOsLibcProcess is lc: ();
		if { !lc:load() || lc:fnKill == 0 } then { return false; }
		local Int is sig: 0;
		if { action == 1 } then { sig: MacOsProcessLayout:SIGTERM; }
		else if { action == 2 } then { sig: MacOsProcessLayout:SIGKILL; }
		else if { action == 4 } then { sig: MacOsProcessLayout:SIGSTOP; }
		else if { action == 8 } then { sig: MacOsProcessLayout:SIGCONT; }
		else if { action == 16 } then { sig: MacOsProcessLayout:SIGINT; }
		else if { action == 32 } then { sig: MacOsProcessLayout:SIGHUP; }
		if { sig == 0 } then { return false; }
		return DynLib:callI32(lc:fnKill, pid, sig) == 0;
	}

	replace Function of Boolean is canInspectPid(Int is pid){
		if { pid <= 0 } then { return false; }
		local MacOsLibcProcess is lc: ();
		if { !lc:load() || lc:fnProcPidinfo == 0 } then { return false; }
		local CStructBuf is bsdBox: (bytes: 136);
		local Boolean is ok: false;
		if { bsdBox:addr() != 0 } then {
			ok: DynLib:callI32(lc:fnProcPidinfo, pid, 3, 0, bsdBox:addr() as RawPtr, 136) >= 136;
		}
		bsdBox:free();
		return ok;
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

	replace Function of Int is supportedPidMetrics(){
		local MacOsLibcProcess is lc: ();
		if { !lc:load() || lc:hLibc == 0 } then { return 0; }
		local Int is caps: 0;
		if { DynLib:sym(handle: lc:hLibc, name: 'proc_pid_rusage') != 0 } then {
			caps: caps | 1;
		}
		if { lc:fnProcPidinfo != 0 || DynLib:sym(handle: lc:hLibc, name: 'proc_pidpath') != 0 } then {
			caps: caps | 8;
		}
		return caps;
	}

	## Reads cumulative disk I/O transfer bytes via `proc_pid_rusage(pid, RUSAGE_INFO_V2, ...)`.
	## Darwin arm64 `struct rusage_info_v2` (sizeof = 160): ri_diskio_bytesread @ 144, ri_diskio_byteswritten @ 152.
	replace Function of Int is pidIoBytes(Int is pid, Int is outBuf, Int is outCap){
		if { pid <= 0 } then { return writeOutStr(text: '', outBuf: outBuf, outCap: outCap); }
		local MacOsLibcProcess is lc: ();
		if { !lc:load() || lc:hLibc == 0 } then { return writeOutStr(text: '', outBuf: outBuf, outCap: outCap); }
		local Int is fnRusage: DynLib:sym(handle: lc:hLibc, name: 'proc_pid_rusage');
		if { fnRusage == 0 } then { return writeOutStr(text: '', outBuf: outBuf, outCap: outCap); }
		local CStructBuf is riBox: (bytes: 160);
		local String is out: '';
		if { riBox:addr() != 0 } then {
			local Int is rc: DynLib:callI32(fnRusage, pid, 2, riBox:addr() as RawPtr);
			if { rc == 0 } then {
				local Int is rBytes: riBox:getI64(offset: 144);
				local Int is wBytes: riBox:getI64(offset: 152);
				out: "{{rBytes}}\t{{wBytes}}";
			}
		}
		riBox:free();
		return writeOutStr(text: out, outBuf: outBuf, outCap: outCap);
	}

	replace Function of Int is pidGpuPct(Int is _pid){
		return -1;
	}

	## Reads extended per-PID details: `<exePath>\t<startTimeMs>\t<priority>\t<handles>`.
	## Uses `proc_pidpath`, `PROC_PIDTBSDINFO` (pbi_nice @ 116, pbi_start_tvsec @ 120, pbi_start_tvusec @ 128),
	## and `PROC_PIDLISTFDS` (1, sizeof(proc_fdinfo) = 8).
	replace Function of Int is pidDetails(Int is pid, Int is outBuf, Int is outCap){
		if { pid <= 0 } then { return writeOutStr(text: '', outBuf: outBuf, outCap: outCap); }
		local MacOsLibcProcess is lc: ();
		if { !lc:load() || lc:hLibc == 0 } then { return writeOutStr(text: '', outBuf: outBuf, outCap: outCap); }

		local String is exePath: '';
		local Int is fnPidPath: DynLib:sym(handle: lc:hLibc, name: 'proc_pidpath');
		if { fnPidPath != 0 } then {
			local Int is pBuf: Mem:alloc(bytes: 4096);
			if { pBuf != 0 } then {
				local Int is pLen: DynLib:callI32(fnPidPath, pid, pBuf as RawPtr, 4096);
				if { pLen > 0 && pLen <= 4096 } then {
					exePath: Mem:strFromBytes(srcAddr: pBuf, len: pLen);
				}
				Mem:free(ptr: pBuf);
			}
		}

		local Int is startMs: 0;
		local Int is priority: 0;
		local Int is handles: 0;
		local Boolean is gotBsd: false;
		if { lc:fnProcPidinfo != 0 } then {
			local CStructBuf is bsdBox: (bytes: 136);
			if { bsdBox:addr() != 0 } then {
				if { DynLib:callI32(lc:fnProcPidinfo, pid, 3, 0, bsdBox:addr() as RawPtr, 136) >= 136 } then {
					gotBsd: true;
					priority: bsdBox:getS32(offset: 116);
					local Int is sec: bsdBox:getI64(offset: 120);
					local Int is usec: bsdBox:getI64(offset: 128);
					startMs: sec * 1000 + usec / 1000;
				}
			}
			bsdBox:free();
			local Int is fdBytes: DynLib:callI32(lc:fnProcPidinfo, pid, 1, 0, 0 as RawPtr, 0);
			if { fdBytes > 0 } then {
				handles: fdBytes / 8;
			}
		}
		if { exePath == '' && !gotBsd } then {
			return writeOutStr(text: '', outBuf: outBuf, outCap: outCap);
		}
		return writeOutStr(text: "{{exePath}}\t{{startMs}}\t{{priority}}\t{{handles}}", outBuf: outBuf, outCap: outCap);
	}
}
