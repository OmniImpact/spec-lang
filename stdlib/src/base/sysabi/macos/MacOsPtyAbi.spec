#! Package base:sysabi:macos
#! Pure-Spec macOS [PtyAbi] calling `libSystem.B.dylib` directly via `DynLib`
#! (`posix_openpt`, `grantpt`, `unlockpt`, `ptsname`, `ioctl`, `fork`, `setsid`, `execvp`).

Class of PtyAbi is MacOsPtyAbi{
	replace [String] is namespace: ['base', 'sysabi', 'macos'];

	merge [[String]] is using: [
		['base', 'sys', [CStructBuf, as DynLib(), as Mem(), as Time()]],
		['base', 'sysabi', 'interfaces', PtyAbi],
		['base', 'sysabi', 'macos', [MacOsLibcProcess, MacOsProcessLayout]]
	];

	# Opaque native handle layout (16 bytes):
	# 0: master_fd (i32), 4: child_pid (i32), 8: alive (i32), 12: exit_code (i32)

	replace Function of Int is spawn(Int is cmdCstr, Int is argvAddr, Int is nargs, Int is cwdCstr, Int is cols, Int is rows){
		if { cmdCstr == 0 || Mem:loadByte(ptr: cmdCstr, byteOffset: 0) == 0 } then { return 0; }
		local MacOsLibcProcess is lc: ();
		if { !lc:load() || lc:fnPosixOpenpt == 0 || lc:fnGrantpt == 0 ||
			lc:fnUnlockpt == 0 || lc:fnPtsname == 0 || lc:fnFork == 0 ||
			lc:fnClose == 0 || lc:fnSetsid == 0 || lc:fnOpen == 0 ||
			lc:fnDup2 == 0 || lc:fnIoctl == 0 || lc:fnChdir == 0 ||
			lc:fnExecvp == 0 || lc:fnExit == 0 } then {
			return 0;
		}
		local Int is safeCols: if({ cols > 0 }, { cols }, { 80 });
		local Int is safeRows: if({ rows > 0 }, { rows }, { 24 });

		local Int is masterFd: DynLib:callI32(lc:fnPosixOpenpt, MacOsProcessLayout:O_RDWR | MacOsProcessLayout:O_NOCTTY);
		if { masterFd < 0 } then { return 0; }
		if { DynLib:callI32(lc:fnGrantpt, masterFd) != 0 || DynLib:callI32(lc:fnUnlockpt, masterFd) != 0 } then {
			DynLib:callI32(lc:fnClose, masterFd);
			return 0;
		}
		local Int is slaveNamePtr: DynLib:callPtr(lc:fnPtsname, masterFd) as Int;
		if { slaveNamePtr == 0 } then {
			DynLib:callI32(lc:fnClose, masterFd);
			return 0;
		}
		local Int is sLen: Mem:cstrLen(cstrAddr: slaveNamePtr);
		local Int is slaveCopy: Mem:alloc(bytes: sLen + 1);
		if { slaveCopy == 0 } then {
			DynLib:callI32(lc:fnClose, masterFd);
			return 0;
		}
		Mem:copy(dst: slaveCopy, src: slaveNamePtr, bytes: sLen);
		Mem:storeByte(ptr: slaveCopy, byteOffset: sLen, val: 0);

		local CStructBuf is ws: (bytes: MacOsProcessLayout:SIZE_WINSIZE);
		if { ws:addr() != 0 } then {
			lc:storeWinsize(bufAddr: ws:addr(), rows: safeRows, cols: safeCols);
			DynLib:callVarI32(lc:fnIoctl, 2, masterFd, MacOsProcessLayout:TIOCSWINSZ, ws:addr() as RawPtr);
		}

		local Int is argvExec: lc:buildExecArgv(cmdCstr: cmdCstr, argvAddr: argvAddr, nargs: nargs);
		local Int is termEntry: CStructBuf:allocCStr(s: 'TERM=xterm-256color');
		local Int is colorEntry: CStructBuf:allocCStr(s: 'COLORTERM=truecolor');
		local Int is childEnvp: if({ termEntry != 0 && colorEntry != 0 }, { lc:buildPtyEnvp(termEntry: termEntry, colorEntry: colorEntry) }, { 0 });
		local Int is envSlot: lc:environSlotAddr();
		if { argvExec == 0 || termEntry == 0 || colorEntry == 0 || childEnvp == 0 } then {
			if { argvExec != 0 } then { Mem:free(ptr: argvExec); }
			if { termEntry != 0 } then { Mem:free(ptr: termEntry); }
			if { colorEntry != 0 } then { Mem:free(ptr: colorEntry); }
			if { childEnvp != 0 } then { Mem:free(ptr: childEnvp); }
			Mem:free(ptr: slaveCopy);
			ws:free();
			DynLib:callI32(lc:fnClose, masterFd);
			return 0;
		}

		local Int is wsAddr: ws:addr();
		local Int is pid: DynLib:callI32(lc:fnFork);
		if { pid == 0 } then {
			# Child process: strictly async-signal-safe raw libSystem calls only (zero malloc/setenv).
			DynLib:callI32(lc:fnClose, masterFd);
			DynLib:callI32(lc:fnSetsid);
			local Int is slaveFd: DynLib:callI32(lc:fnOpen, slaveCopy as RawPtr, MacOsProcessLayout:O_RDWR);
			if { slaveFd < 0 } then { DynLib:callVoid(lc:fnExit, 126); }
			DynLib:callVarI32(lc:fnIoctl, 2, slaveFd, MacOsProcessLayout:TIOCSCTTY, 0);
			if { wsAddr != 0 } then {
				DynLib:callVarI32(lc:fnIoctl, 2, slaveFd, MacOsProcessLayout:TIOCSWINSZ, wsAddr as RawPtr);
			}
			DynLib:callI32(lc:fnDup2, slaveFd, 0);
			DynLib:callI32(lc:fnDup2, slaveFd, 1);
			DynLib:callI32(lc:fnDup2, slaveFd, 2);
			if { slaveFd > 2 } then { DynLib:callI32(lc:fnClose, slaveFd); }
			if { cwdCstr != 0 && Mem:loadByte(ptr: cwdCstr, byteOffset: 0) != 0 } then {
				DynLib:callI32(lc:fnChdir, cwdCstr as RawPtr);
			}
			if { envSlot != 0 } then {
				Mem:storeI64(ptr: envSlot, byteOffset: 0, val: childEnvp);
			}
			DynLib:callI32(lc:fnExecvp, cmdCstr as RawPtr, argvExec as RawPtr);
			DynLib:callVoid(lc:fnExit, 127);
		}

		Mem:free(ptr: argvExec);
		Mem:free(ptr: childEnvp);
		Mem:free(ptr: termEntry);
		Mem:free(ptr: colorEntry);
		Mem:free(ptr: slaveCopy);
		ws:free();

		if { pid < 0 } then {
			DynLib:callI32(lc:fnClose, masterFd);
			return 0;
		}
		local Int is fl: DynLib:callVarI32(lc:fnFcntl, 2, masterFd, MacOsProcessLayout:F_GETFL, 0);
		if { fl >= 0 } then {
			DynLib:callVarI32(lc:fnFcntl, 2, masterFd, MacOsProcessLayout:F_SETFL, fl | MacOsProcessLayout:O_NONBLOCK);
		}

		local Int is h: Mem:alloc(bytes: 16);
		if { h == 0 } then {
			DynLib:callI32(lc:fnClose, masterFd);
			DynLib:callI32(lc:fnKill, pid, MacOsProcessLayout:SIGHUP);
			return 0;
		}
		Mem:storeI32(ptr: h, byteOffset: 0, val: masterFd);
		Mem:storeI32(ptr: h, byteOffset: 4, val: pid);
		Mem:storeI32(ptr: h, byteOffset: 8, val: 1);
		Mem:storeI32(ptr: h, byteOffset: 12, val: -1);
		return h;
	}

	replace Function of Int is read(Int is handle, Int is bufAddr, Int is maxLen){
		if { handle == 0 || bufAddr == 0 || maxLen <= 0 } then { return -1; }
		local Int is fd: Mem:loadS32(ptr: handle, byteOffset: 0);
		if { fd < 0 } then { return -1; }
		local MacOsLibcProcess is lc: ();
		if { !lc:load() || lc:fnRead == 0 } then { return -1; }
		local Int is n: DynLib:callI64(lc:fnRead, fd, bufAddr as RawPtr, maxLen);
		if { n > 0 } then { return n; }
		if { n == 0 } then {
			return -1;
		}
		local Int is e: lc:errno();
		if { e == MacOsProcessLayout:EAGAIN || e == MacOsProcessLayout:EWOULDBLOCK || e == MacOsProcessLayout:EINTR } then {
			return 0;
		}
		return -1;
	}

	replace Function of Int is write(Int is handle, Int is bufAddr, Int is len){
		if { handle == 0 || bufAddr == 0 || len <= 0 } then { return -1; }
		local Int is fd: Mem:loadS32(ptr: handle, byteOffset: 0);
		if { fd < 0 } then { return -1; }
		local MacOsLibcProcess is lc: ();
		if { !lc:load() || lc:fnWrite == 0 } then { return -1; }
		local Int is n: DynLib:callI64(lc:fnWrite, fd, bufAddr as RawPtr, len);
		if { n >= 0 } then { return n; }
		local Int is e: lc:errno();
		if { e == MacOsProcessLayout:EAGAIN || e == MacOsProcessLayout:EWOULDBLOCK || e == MacOsProcessLayout:EINTR } then {
			return 0;
		}
		return -1;
	}

	replace Function of Int is resize(Int is handle, Int is cols, Int is rows){
		if { handle == 0 || cols <= 0 || rows <= 0 } then { return -1; }
		local Int is fd: Mem:loadS32(ptr: handle, byteOffset: 0);
		if { fd < 0 } then { return -1; }
		local MacOsLibcProcess is lc: ();
		if { !lc:load() || lc:fnIoctl == 0 } then { return -1; }
		local CStructBuf is ws: (bytes: MacOsProcessLayout:SIZE_WINSIZE);
		if { ws:addr() == 0 } then { return -1; }
		lc:storeWinsize(bufAddr: ws:addr(), rows: rows, cols: cols);
		local Int is rc: DynLib:callVarI32(lc:fnIoctl, 2, fd, MacOsProcessLayout:TIOCSWINSZ, ws:addr() as RawPtr);
		ws:free();
		if { rc != 0 } then { return -1; }
		local Int is childPid: Mem:loadS32(ptr: handle, byteOffset: 4);
		local Int is alive: Mem:loadS32(ptr: handle, byteOffset: 8);
		if { childPid > 0 && alive != 0 && lc:fnKill != 0 } then {
			DynLib:callI32(lc:fnKill, -childPid, MacOsProcessLayout:SIGWINCH);
		}
		return 0;
	}

	replace Function of Int is isAlive(Int is handle){
		if { handle == 0 } then { return 0; }
		local Int is alive: Mem:loadS32(ptr: handle, byteOffset: 8);
		local Int is childPid: Mem:loadS32(ptr: handle, byteOffset: 4);
		if { alive == 0 || childPid <= 0 } then { return 0; }
		local MacOsLibcProcess is lc: ();
		if { !lc:load() || lc:fnWaitpid == 0 } then { return 0; }
		local CStructBuf is stBox: (bytes: 8);
		if { stBox:addr() == 0 } then { return 0; }
		local Int is res: DynLib:callI32(lc:fnWaitpid, childPid, stBox:addr() as RawPtr, MacOsProcessLayout:WNOHANG);
		local Int is status: stBox:getS32(offset: 0);
		stBox:free();
		if { res == 0 } then { return 1; }
		if { res > 0 } then {
			Mem:storeI32(ptr: handle, byteOffset: 12, val: lc:decodeWaitStatus(status: status));
		}
		Mem:storeI32(ptr: handle, byteOffset: 8, val: 0);
		return 0;
	}

	replace Function of Int is pid(Int is handle){
		if { handle == 0 } then { return 0; }
		local Int is p: Mem:loadS32(ptr: handle, byteOffset: 4);
		return if({ p > 0 }, { p }, { 0 });
	}

	replace Function of Int is exitCode(Int is handle){
		if { handle == 0 } then { return -1; }
		local Int is code: Mem:loadS32(ptr: handle, byteOffset: 12);
		local Int is childPid: Mem:loadS32(ptr: handle, byteOffset: 4);
		if { code < 0 && childPid > 0 } then {
			local MacOsLibcProcess is lc: ();
			if { lc:load() && lc:fnWaitpid != 0 } then {
				local CStructBuf is stBox: (bytes: 8);
				if { stBox:addr() != 0 } then {
					local Int is res: DynLib:callI32(lc:fnWaitpid, childPid, stBox:addr() as RawPtr, MacOsProcessLayout:WNOHANG);
					if { res > 0 } then {
						code: lc:decodeWaitStatus(status: stBox:getS32(offset: 0));
						Mem:storeI32(ptr: handle, byteOffset: 12, val: code);
						Mem:storeI32(ptr: handle, byteOffset: 8, val: 0);
					}
					stBox:free();
				}
			}
		}
		return code;
	}

	local Function is reapBlocking(MacOsLibcProcess is lc, Int is childPid, CStructBuf is stBox){
		local Boolean is waiting: true;
		while { waiting } {
			local Int is wr: DynLib:callI32(lc:fnWaitpid, childPid, stBox:addr() as RawPtr, 0);
			if { wr == -1 && lc:errno() == MacOsProcessLayout:EINTR } then {
				waiting: true;
			} else {
				waiting: false;
			}
		}
	}

	replace Function is close(Int is handle){
		if { handle == 0 } then { return; }
		local MacOsLibcProcess is lc: ();
		if { lc:load() } then {
			local Int is fd: Mem:loadS32(ptr: handle, byteOffset: 0);
			if { fd >= 0 && lc:fnClose != 0 } then {
				DynLib:callI32(lc:fnClose, fd);
				Mem:storeI32(ptr: handle, byteOffset: 0, val: -1);
			}
			local Int is childPid: Mem:loadS32(ptr: handle, byteOffset: 4);
			local Int is alive: Mem:loadS32(ptr: handle, byteOffset: 8);
			if { childPid > 0 && alive != 0 && lc:fnKill != 0 && lc:fnWaitpid != 0 } then {
				DynLib:callI32(lc:fnKill, childPid, MacOsProcessLayout:SIGHUP);
				local CStructBuf is stBox: (bytes: 8);
				if { stBox:addr() != 0 } then {
					if { DynLib:callI32(lc:fnWaitpid, childPid, stBox:addr() as RawPtr, MacOsProcessLayout:WNOHANG) == 0 } then {
						Time:sleepMs(ms: 20);
						if { DynLib:callI32(lc:fnWaitpid, childPid, stBox:addr() as RawPtr, MacOsProcessLayout:WNOHANG) == 0 } then {
							DynLib:callI32(lc:fnKill, childPid, MacOsProcessLayout:SIGKILL);
							reapBlocking(lc: lc, childPid: childPid, stBox: stBox);
						}
					}
					stBox:free();
				}
				Mem:storeI32(ptr: handle, byteOffset: 8, val: 0);
			}
		}
		Mem:free(ptr: handle);
	}
}
