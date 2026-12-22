#! Package base:sysabi:macos
#! Pure-Spec macOS [ProcessPipeAbi] calling `libSystem.B.dylib` (`pipe`, `posix_spawnp`,
#! `posix_spawn_file_actions_*`, `fcntl`, `read`, `write`, `waitpid`, `kill`).

Class of ProcessPipeAbi is MacOsProcessPipeAbi{
	replace [String] is namespace: ['base', 'sysabi', 'macos'];

	merge [[String]] is using: [
		['base', 'sys', [CStructBuf, as DynLib(), as Mem(), as Time()]],
		['base', 'sysabi', 'interfaces', ProcessPipeAbi],
		['base', 'sysabi', 'macos', [MacOsLibcProcess, MacOsProcessLayout]]
	];

	# Opaque native handle layout (24 bytes):
	# 0: in_fd (i32), 4: out_fd (i32), 8: err_fd (i32), 12: child_pid (i32), 16: alive (i32), 20: exit_code (i32)

	local Function is setNonBlock(MacOsLibcProcess is lc, Int is fd){
		if { fd < 0 || lc:fnFcntl == 0 } then { return; }
		local Int is fl: DynLib:callVarI32(lc:fnFcntl, 2, fd, MacOsProcessLayout:F_GETFL, 0);
		if { fl >= 0 } then {
			DynLib:callVarI32(lc:fnFcntl, 2, fd, MacOsProcessLayout:F_SETFL, fl | MacOsProcessLayout:O_NONBLOCK);
		}
	}

	local Function is closeFd(MacOsLibcProcess is lc, Int is fd){
		if { fd >= 0 && lc:fnClose != 0 } then {
			DynLib:callI32(lc:fnClose, fd);
		}
	}

	replace Function of Int is spawn(Int is cmdCstr, Int is argvAddr, Int is nargs, Int is cwdCstr){
		if { cmdCstr == 0 || Mem:loadByte(ptr: cmdCstr, byteOffset: 0) == 0 } then { return 0; }
		local MacOsLibcProcess is lc: ();
		if { !lc:load() || lc:fnPipe == 0 || lc:fnPosixSpawnp == 0 ||
			lc:fnFaInit == 0 || lc:fnFaDestroy == 0 || lc:fnFaAddClose == 0 || lc:fnFaAddDup2 == 0 } then {
			return 0;
		}

		local CStructBuf is pIn: (bytes: 8);
		local CStructBuf is pOut: (bytes: 8);
		local CStructBuf is pErr: (bytes: 8);
		if { pIn:addr() != 0 } then { pIn:setI32(offset: 0, val: -1); pIn:setI32(offset: 4, val: -1); }
		if { pOut:addr() != 0 } then { pOut:setI32(offset: 0, val: -1); pOut:setI32(offset: 4, val: -1); }
		if { pErr:addr() != 0 } then { pErr:setI32(offset: 0, val: -1); pErr:setI32(offset: 4, val: -1); }
		local Boolean is pipesOk: pIn:addr() != 0 && pOut:addr() != 0 && pErr:addr() != 0 &&
			DynLib:callI32(lc:fnPipe, pIn:addr() as RawPtr) == 0 &&
			DynLib:callI32(lc:fnPipe, pOut:addr() as RawPtr) == 0 &&
			DynLib:callI32(lc:fnPipe, pErr:addr() as RawPtr) == 0;
		if { !pipesOk } then {
			if { pIn:addr() != 0 } then { closeFd(lc: lc, fd: pIn:getS32(offset: 0)); closeFd(lc: lc, fd: pIn:getS32(offset: 4)); }
			if { pOut:addr() != 0 } then { closeFd(lc: lc, fd: pOut:getS32(offset: 0)); closeFd(lc: lc, fd: pOut:getS32(offset: 4)); }
			if { pErr:addr() != 0 } then { closeFd(lc: lc, fd: pErr:getS32(offset: 0)); closeFd(lc: lc, fd: pErr:getS32(offset: 4)); }
			pIn:free();
			pOut:free();
			pErr:free();
			return 0;
		}

		local Int is inR: pIn:getS32(offset: 0);
		local Int is inW: pIn:getS32(offset: 4);
		local Int is outR: pOut:getS32(offset: 0);
		local Int is outW: pOut:getS32(offset: 4);
		local Int is errR: pErr:getS32(offset: 0);
		local Int is errW: pErr:getS32(offset: 4);
		pIn:free();
		pOut:free();
		pErr:free();

		local Int is argvExec: lc:buildExecArgv(cmdCstr: cmdCstr, argvAddr: argvAddr, nargs: nargs);
		local CStructBuf is fa: (bytes: MacOsProcessLayout:SIZE_POSIX_SPAWN_FILE_ACTIONS_T);
		local CStructBuf is pidBox: (bytes: 8);
		local Int is pid: 0;
		local Boolean is spawned: false;

		local Boolean is hasCwd: cwdCstr != 0 && Mem:loadByte(ptr: cwdCstr, byteOffset: 0) != 0;
		if { argvExec != 0 && fa:addr() != 0 && pidBox:addr() != 0 &&
			(!hasCwd || lc:fnFaAddChdirNp != 0) &&
			DynLib:callI32(lc:fnFaInit, fa:addr() as RawPtr) == 0 } then {
			local Boolean is faOk: DynLib:callI32(lc:fnFaAddClose, fa:addr() as RawPtr, inW) == 0 &&
				DynLib:callI32(lc:fnFaAddClose, fa:addr() as RawPtr, outR) == 0 &&
				DynLib:callI32(lc:fnFaAddClose, fa:addr() as RawPtr, errR) == 0 &&
				DynLib:callI32(lc:fnFaAddDup2, fa:addr() as RawPtr, inR, 0) == 0 &&
				DynLib:callI32(lc:fnFaAddDup2, fa:addr() as RawPtr, outW, 1) == 0 &&
				DynLib:callI32(lc:fnFaAddDup2, fa:addr() as RawPtr, errW, 2) == 0 &&
				(inR <= 2 || DynLib:callI32(lc:fnFaAddClose, fa:addr() as RawPtr, inR) == 0) &&
				(outW <= 2 || DynLib:callI32(lc:fnFaAddClose, fa:addr() as RawPtr, outW) == 0) &&
				(errW <= 2 || DynLib:callI32(lc:fnFaAddClose, fa:addr() as RawPtr, errW) == 0);
			if { faOk && hasCwd } then {
				faOk: DynLib:callI32(lc:fnFaAddChdirNp, fa:addr() as RawPtr, cwdCstr as RawPtr) == 0;
			}
			local Int is rc: -1;
			if { faOk } then {
				rc: DynLib:callI32(
					lc:fnPosixSpawnp,
					pidBox:addr() as RawPtr,
					cmdCstr as RawPtr,
					fa:addr() as RawPtr,
					0 as RawPtr,
					argvExec as RawPtr,
					lc:environPtr() as RawPtr
				);
			}
			DynLib:callI32(lc:fnFaDestroy, fa:addr() as RawPtr);
			if { rc == 0 } then {
				pid: pidBox:getS32(offset: 0);
				if { pid > 0 } then { spawned: true; }
			}
		}

		if { argvExec != 0 } then { Mem:free(ptr: argvExec); }
		fa:free();
		pidBox:free();
		closeFd(lc: lc, fd: inR);
		closeFd(lc: lc, fd: outW);
		closeFd(lc: lc, fd: errW);

		if { !spawned } then {
			closeFd(lc: lc, fd: inW);
			closeFd(lc: lc, fd: outR);
			closeFd(lc: lc, fd: errR);
			return 0;
		}

		setNonBlock(lc: lc, fd: outR);
		setNonBlock(lc: lc, fd: errR);

		local Int is h: Mem:alloc(bytes: 24);
		if { h == 0 } then {
			closeFd(lc: lc, fd: inW);
			closeFd(lc: lc, fd: outR);
			closeFd(lc: lc, fd: errR);
			if { lc:fnKill != 0 } then { DynLib:callI32(lc:fnKill, pid, MacOsProcessLayout:SIGTERM); }
			if { lc:fnWaitpid != 0 } then {
				local CStructBuf is stFail: (bytes: 8);
				if { stFail:addr() != 0 } then {
					reapBlocking(lc: lc, childPid: pid, stBox: stFail);
					stFail:free();
				}
			}
			return 0;
		}
		Mem:storeI32(ptr: h, byteOffset: 0, val: inW);
		Mem:storeI32(ptr: h, byteOffset: 4, val: outR);
		Mem:storeI32(ptr: h, byteOffset: 8, val: errR);
		Mem:storeI32(ptr: h, byteOffset: 12, val: pid);
		Mem:storeI32(ptr: h, byteOffset: 16, val: 1);
		Mem:storeI32(ptr: h, byteOffset: 20, val: -1);
		return h;
	}

	local Function of Int is readFd(Int is fd, Int is bufAddr, Int is maxLen){
		if { fd < 0 || bufAddr == 0 || maxLen <= 0 } then { return -1; }
		local MacOsLibcProcess is lc: ();
		if { !lc:load() || lc:fnRead == 0 } then { return -1; }
		local Int is n: DynLib:callI64(lc:fnRead, fd, bufAddr as RawPtr, maxLen);
		if { n > 0 } then { return n; }
		if { n == 0 } then { return -1; }
		local Int is e: lc:errno();
		if { e == MacOsProcessLayout:EAGAIN || e == MacOsProcessLayout:EWOULDBLOCK || e == MacOsProcessLayout:EINTR } then {
			return 0;
		}
		return -1;
	}

	replace Function of Int is read(Int is handle, Int is bufAddr, Int is maxLen){
		if { handle == 0 } then { return -1; }
		return readFd(fd: Mem:loadS32(ptr: handle, byteOffset: 4), bufAddr: bufAddr, maxLen: maxLen);
	}

	replace Function of Int is readErr(Int is handle, Int is bufAddr, Int is maxLen){
		if { handle == 0 } then { return -1; }
		return readFd(fd: Mem:loadS32(ptr: handle, byteOffset: 8), bufAddr: bufAddr, maxLen: maxLen);
	}

	replace Function of Int is write(Int is handle, Int is bufAddr, Int is len){
		if { handle == 0 || bufAddr == 0 || len <= 0 } then { return -1; }
		local Int is inFd: Mem:loadS32(ptr: handle, byteOffset: 0);
		if { inFd < 0 } then { return -1; }
		local MacOsLibcProcess is lc: ();
		if { !lc:load() || lc:fnWrite == 0 } then { return -1; }
		if { lc:fnSignal != 0 } then {
			# SIG_IGN = (void*)1
			DynLib:callPtr(lc:fnSignal, MacOsProcessLayout:SIGPIPE, 1 as RawPtr);
		}
		local Int is total: 0;
		while { total < len } {
			local Int is n: DynLib:callI64(lc:fnWrite, inFd, (bufAddr + total) as RawPtr, len - total);
			if { n > 0 } then {
				total: total + n;
			} else if { n < 0 && lc:errno() == MacOsProcessLayout:EINTR } then {
				# retry
			} else {
				return if({ total > 0 }, { total }, { -1 });
			}
		}
		return total;
	}

	replace Function of Int is isAlive(Int is handle){
		if { handle == 0 } then { return 0; }
		local Int is alive: Mem:loadS32(ptr: handle, byteOffset: 16);
		local Int is pid: Mem:loadS32(ptr: handle, byteOffset: 12);
		if { alive == 0 || pid <= 0 } then { return 0; }
		local MacOsLibcProcess is lc: ();
		if { !lc:load() || lc:fnWaitpid == 0 } then { return 0; }
		local CStructBuf is stBox: (bytes: 8);
		if { stBox:addr() == 0 } then { return 0; }
		local Int is res: DynLib:callI32(lc:fnWaitpid, pid, stBox:addr() as RawPtr, MacOsProcessLayout:WNOHANG);
		local Int is status: stBox:getS32(offset: 0);
		stBox:free();
		if { res == 0 } then { return 1; }
		if { res > 0 } then {
			Mem:storeI32(ptr: handle, byteOffset: 20, val: lc:decodeWaitStatus(status: status));
		}
		Mem:storeI32(ptr: handle, byteOffset: 16, val: 0);
		return 0;
	}

	replace Function of Int is pid(Int is handle){
		if { handle == 0 } then { return 0; }
		local Int is p: Mem:loadS32(ptr: handle, byteOffset: 12);
		return if({ p > 0 }, { p }, { 0 });
	}

	replace Function of Int is exitCode(Int is handle){
		if { handle == 0 } then { return -1; }
		local Int is code: Mem:loadS32(ptr: handle, byteOffset: 20);
		local Int is childPid: Mem:loadS32(ptr: handle, byteOffset: 12);
		if { code < 0 && childPid > 0 } then {
			local MacOsLibcProcess is lc: ();
			if { lc:load() && lc:fnWaitpid != 0 } then {
				local CStructBuf is stBox: (bytes: 8);
				if { stBox:addr() != 0 } then {
					local Int is res: DynLib:callI32(lc:fnWaitpid, childPid, stBox:addr() as RawPtr, MacOsProcessLayout:WNOHANG);
					if { res > 0 } then {
						code: lc:decodeWaitStatus(status: stBox:getS32(offset: 0));
						Mem:storeI32(ptr: handle, byteOffset: 20, val: code);
						Mem:storeI32(ptr: handle, byteOffset: 16, val: 0);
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
			closeFd(lc: lc, fd: Mem:loadS32(ptr: handle, byteOffset: 0));
			closeFd(lc: lc, fd: Mem:loadS32(ptr: handle, byteOffset: 4));
			closeFd(lc: lc, fd: Mem:loadS32(ptr: handle, byteOffset: 8));
			Mem:storeI32(ptr: handle, byteOffset: 0, val: -1);
			Mem:storeI32(ptr: handle, byteOffset: 4, val: -1);
			Mem:storeI32(ptr: handle, byteOffset: 8, val: -1);
			local Int is childPid: Mem:loadS32(ptr: handle, byteOffset: 12);
			local Int is alive: Mem:loadS32(ptr: handle, byteOffset: 16);
			if { childPid > 0 && alive != 0 && lc:fnKill != 0 && lc:fnWaitpid != 0 } then {
				DynLib:callI32(lc:fnKill, childPid, MacOsProcessLayout:SIGTERM);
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
				Mem:storeI32(ptr: handle, byteOffset: 16, val: 0);
			}
		}
		Mem:free(ptr: handle);
	}
}
