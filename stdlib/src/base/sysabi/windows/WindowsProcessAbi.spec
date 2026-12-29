#! Package base:sysabi:windows
#! Pure-Spec Windows [ProcessAbi] backed by Win32 `CreateProcessW`, `GetProcessTimes`,
#! `GetProcessMemoryInfo`, `CreateToolhelp32Snapshot`, and UCRT `system`/`getenv`.

Class of ProcessAbi is WindowsProcessAbi{
	replace [String] is namespace: ['base', 'sysabi', 'windows'];

	merge [[String]] is using: [
		['base', 'sys', [CStructBuf, as DynLib(), as Mem()]],
		['base', 'sysabi', 'interfaces', ProcessAbi],
		['base', 'sysabi', 'windows', [Win32Process, WindowsConsoleLayout, WindowsProcessLayout]]
	];

	local Function of Int32 is spawnChildProcess(Int is wcmd, CStructBuf is si, CStructBuf is pi){
		Mem:storeI32(ptr: si:addr(), byteOffset: WindowsProcessLayout:OFF_STARTUPINFOW_CB, val: WindowsProcessLayout:SIZE_STARTUPINFOW);
		local Boolean is hasConsole: (Win32Process:GetConsoleWindow() as Int) != 0;
		local UInt32 is creationFlags: 0 as UInt32;
		local Int32 is inheritHandles: 1 as Int32;
		if { !hasConsole } then {
			creationFlags: (WindowsProcessLayout:CREATE_NO_WINDOW & 4294967295) as UInt32;
			local Int is hIn: Win32Process:GetStdHandle(nStdHandle: (WindowsConsoleLayout:STD_INPUT_HANDLE & 4294967295) as UInt32) as Int;
			local Int is hOut: Win32Process:GetStdHandle(nStdHandle: (WindowsConsoleLayout:STD_OUTPUT_HANDLE & 4294967295) as UInt32) as Int;
			local Int is hErr: Win32Process:GetStdHandle(nStdHandle: (WindowsConsoleLayout:STD_ERROR_HANDLE & 4294967295) as UInt32) as Int;
			if { Win32Process:isValidHandle(h: hIn) || Win32Process:isValidHandle(h: hOut) || Win32Process:isValidHandle(h: hErr) } then {
				Mem:storeI32(ptr: si:addr(), byteOffset: WindowsProcessLayout:OFF_STARTUPINFOW_DWFLAGS, val: WindowsProcessLayout:STARTF_USESTDHANDLES);
				Mem:storeI64(ptr: si:addr(), byteOffset: WindowsProcessLayout:OFF_STARTUPINFOW_HSTDINPUT, val: hIn);
				Mem:storeI64(ptr: si:addr(), byteOffset: WindowsProcessLayout:OFF_STARTUPINFOW_HSTDOUTPUT, val: hOut);
				Mem:storeI64(ptr: si:addr(), byteOffset: WindowsProcessLayout:OFF_STARTUPINFOW_HSTDERROR, val: hErr);
			} else {
				inheritHandles: 0 as Int32;
			}
		}
		return Win32Process:CreateProcessW(
			lpApplicationName: 0 as RawPtr,
			lpCommandLine: wcmd as RawPtr,
			lpProcessAttributes: 0 as RawPtr,
			lpThreadAttributes: 0 as RawPtr,
			bInheritHandles: inheritHandles,
			dwCreationFlags: creationFlags,
			lpEnvironment: 0 as RawPtr,
			lpCurrentDirectory: 0 as RawPtr,
			lpStartupInfo: si:addr() as RawPtr,
			lpProcessInformation: pi:addr() as RawPtr
		);
	}

	replace Function of Int is execute(Int is cmdCstr, Int is argvAddr, Int is nargs){
		if { cmdCstr == 0 || Mem:loadByte(ptr: cmdCstr, byteOffset: 0) == 0 } then { return -1; }
		local Int is cmdLine: Win32Process:buildCmdLine(cmdCstr: cmdCstr, argvAddr: argvAddr, nargs: nargs);
		if { cmdLine == 0 } then { return -1; }
		local Int is wcmd: Win32Process:utf8ToWide(utf8Cstr: cmdLine);
		local CStructBuf is si: (bytes: WindowsProcessLayout:SIZE_STARTUPINFOW);
		local CStructBuf is pi: (bytes: WindowsProcessLayout:SIZE_PROCESS_INFORMATION);
		if { wcmd != 0 && si:addr() != 0 && pi:addr() != 0 } then {
			local Int32 is ok: spawnChildProcess(wcmd: wcmd, si: si, pi: pi);
			Mem:free(ptr: wcmd);
			if { (ok as Int) != 0 } then {
				local Int is hProc: Mem:loadI64(ptr: pi:addr(), byteOffset: WindowsProcessLayout:OFF_PROCESS_INFORMATION_HPROCESS);
				local Int is hThr: Mem:loadI64(ptr: pi:addr(), byteOffset: WindowsProcessLayout:OFF_PROCESS_INFORMATION_HTHREAD);
				Win32Process:WaitForSingleObject(hHandle: hProc as RawPtr, dwMilliseconds: WindowsProcessLayout:INFINITE as UInt32);
				local CStructBuf is exitBox: (bytes: 8);
				local Int is exitCode: 1;
				if { exitBox:addr() != 0 } then {
					Mem:storeI32(ptr: exitBox:addr(), byteOffset: 0, val: 1);
					Win32Process:GetExitCodeProcess(hProcess: hProc as RawPtr, lpExitCode: exitBox:addr() as RawPtr);
					exitCode: Mem:loadU32(ptr: exitBox:addr(), byteOffset: 0);
				}
				Win32Process:closeIfValid(h: hProc);
				Win32Process:closeIfValid(h: hThr);
				Mem:free(ptr: cmdLine);
				return exitCode;
			}
		} else {
			if { wcmd != 0 } then { Mem:free(ptr: wcmd); }
		}
		local Int is status: Win32Process:system(command: cmdLine as RawPtr) as Int;
		Mem:free(ptr: cmdLine);
		return status;
	}

	replace Function is measure(Int is cmdCstr, Int is argvAddr, Int is nargs, Int is outAddr){
		local Int is exitCode: -1;
		local Int is wallUs: 0;
		local Int is cpuUs: 0;
		local Int is rssKb: 0;
		if { cmdCstr != 0 && Mem:loadByte(ptr: cmdCstr, byteOffset: 0) != 0 } then {
			local Int is cmdLine: Win32Process:buildCmdLine(cmdCstr: cmdCstr, argvAddr: argvAddr, nargs: nargs);
			local Int is wcmd: Win32Process:utf8ToWide(utf8Cstr: cmdLine);
			local CStructBuf is si: (bytes: WindowsProcessLayout:SIZE_STARTUPINFOW);
			local CStructBuf is pi: (bytes: WindowsProcessLayout:SIZE_PROCESS_INFORMATION);
			local CStructBuf is qpc: (bytes: 24);
			if { wcmd != 0 && si:addr() != 0 && pi:addr() != 0 && qpc:addr() != 0 } then {
				Win32Process:QueryPerformanceFrequency(lpFrequency: qpc:addr() as RawPtr);
				Win32Process:QueryPerformanceCounter(lpPerformanceCount: (qpc:addr() + 8) as RawPtr);
				local Int32 is ok: spawnChildProcess(wcmd: wcmd, si: si, pi: pi);
				if { (ok as Int) != 0 } then {
					local Int is hProc: Mem:loadI64(ptr: pi:addr(), byteOffset: WindowsProcessLayout:OFF_PROCESS_INFORMATION_HPROCESS);
					local Int is hThr: Mem:loadI64(ptr: pi:addr(), byteOffset: WindowsProcessLayout:OFF_PROCESS_INFORMATION_HTHREAD);
					Win32Process:WaitForSingleObject(hHandle: hProc as RawPtr, dwMilliseconds: WindowsProcessLayout:INFINITE as UInt32);
					Win32Process:QueryPerformanceCounter(lpPerformanceCount: (qpc:addr() + 16) as RawPtr);
					local CStructBuf is exitBox: (bytes: 8);
					if { exitBox:addr() != 0 } then {
						Mem:storeI32(ptr: exitBox:addr(), byteOffset: 0, val: 1);
						if { (Win32Process:GetExitCodeProcess(hProcess: hProc as RawPtr, lpExitCode: exitBox:addr() as RawPtr) as Int) != 0 } then {
							exitCode: Mem:loadU32(ptr: exitBox:addr(), byteOffset: 0);
						}
					}
					local Int is ftSz: WindowsProcessLayout:SIZE_FILETIME;
					local CStructBuf is fts: (bytes: ftSz * 4);
					if { fts:addr() != 0 } then {
						local Int32 is tOk: Win32Process:GetProcessTimes(
							hProcess: hProc as RawPtr,
							lpCreationTime: fts:addr() as RawPtr,
							lpExitTime: (fts:addr() + ftSz) as RawPtr,
							lpKernelTime: (fts:addr() + ftSz * 2) as RawPtr,
							lpUserTime: (fts:addr() + ftSz * 3) as RawPtr
						);
						if { (tOk as Int) != 0 } then {
							local Int is kTicks: Win32Process:filetimeTicks(ftAddr: fts:addr() + ftSz * 2);
							local Int is uTicks: Win32Process:filetimeTicks(ftAddr: fts:addr() + ftSz * 3);
							cpuUs: (kTicks + uTicks) / 10;
						}
					}
					local CStructBuf is pmc: (bytes: WindowsProcessLayout:SIZE_PROCESS_MEMORY_COUNTERS);
					if { pmc:addr() != 0 } then {
						local Int is pmcSz: WindowsProcessLayout:SIZE_PROCESS_MEMORY_COUNTERS;
						Mem:storeI32(ptr: pmc:addr(), byteOffset: WindowsProcessLayout:OFF_PROCESS_MEMORY_COUNTERS_CB, val: pmcSz);
						local Int is okMem: Win32Process:GetProcessMemoryInfo(
							hProcess: hProc as RawPtr,
							ppsmemCounters: pmc:addr() as RawPtr,
							cb: (pmcSz & 4294967295) as UInt32
						) as Int;
						if { okMem != 0 } then {
							rssKb: Mem:loadI64(ptr: pmc:addr(), byteOffset: WindowsProcessLayout:OFF_PROCESS_MEMORY_COUNTERS_PEAKWORKINGSETSIZE) / 1024;
						}
					}
					Win32Process:closeIfValid(h: hProc);
					Win32Process:closeIfValid(h: hThr);
					local Int is freq: Mem:loadI64(ptr: qpc:addr(), byteOffset: 0);
					local Int is q0: Mem:loadI64(ptr: qpc:addr(), byteOffset: 8);
					local Int is q1: Mem:loadI64(ptr: qpc:addr(), byteOffset: 16);
					if { freq > 0 && q1 >= q0 } then {
						wallUs: ((q1 - q0) * 1000000) / freq;
					}
				}
			}
			if { wcmd != 0 } then { Mem:free(ptr: wcmd); }
			if { cmdLine != 0 } then { Mem:free(ptr: cmdLine); }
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
		return Win32Process:getenv(name: keyCstr as RawPtr) as Int;
	}

	replace Function of Int is pidRssKb(Int is pid){
		if { pid <= 0 } then { return 0; }
		local Int is access: WindowsProcessLayout:PROCESS_QUERY_LIMITED_INFORMATION | WindowsProcessLayout:PROCESS_VM_READ;
		local Int is hp: Win32Process:OpenProcess(dwDesiredAccess: access as UInt32, bInheritHandle: 0 as Int32, dwProcessId: pid as UInt32) as Int;
		if { !Win32Process:isValidHandle(h: hp) } then { return 0; }
		local Int is kb: 0;
		local CStructBuf is pmc: (bytes: WindowsProcessLayout:SIZE_PROCESS_MEMORY_COUNTERS);
		if { pmc:addr() != 0 } then {
			local Int is pmcSz: WindowsProcessLayout:SIZE_PROCESS_MEMORY_COUNTERS;
			Mem:storeI32(ptr: pmc:addr(), byteOffset: WindowsProcessLayout:OFF_PROCESS_MEMORY_COUNTERS_CB, val: pmcSz);
			local Int is okMem: Win32Process:GetProcessMemoryInfo(
				hProcess: hp as RawPtr,
				ppsmemCounters: pmc:addr() as RawPtr,
				cb: (pmcSz & 4294967295) as UInt32
			) as Int;
			if { okMem != 0 } then {
				kb: Mem:loadI64(ptr: pmc:addr(), byteOffset: WindowsProcessLayout:OFF_PROCESS_MEMORY_COUNTERS_WORKINGSETSIZE) / 1024;
			}
		}
		Win32Process:CloseHandle(hObject: hp as RawPtr);
		return kb;
	}

	replace Function of Int is pidCpuUs(Int is pid){
		if { pid <= 0 } then { return 0; }
		local Int is hp: Win32Process:OpenProcess(
			dwDesiredAccess: WindowsProcessLayout:PROCESS_QUERY_LIMITED_INFORMATION as UInt32,
			bInheritHandle: 0 as Int32,
			dwProcessId: pid as UInt32
		) as Int;
		if { !Win32Process:isValidHandle(h: hp) } then { return 0; }
		local Int is us: 0;
		local Int is ftSz: WindowsProcessLayout:SIZE_FILETIME;
		local CStructBuf is fts: (bytes: ftSz * 4);
		if { fts:addr() != 0 } then {
			local Int32 is tOk: Win32Process:GetProcessTimes(
				hProcess: hp as RawPtr,
				lpCreationTime: fts:addr() as RawPtr,
				lpExitTime: (fts:addr() + ftSz) as RawPtr,
				lpKernelTime: (fts:addr() + ftSz * 2) as RawPtr,
				lpUserTime: (fts:addr() + ftSz * 3) as RawPtr
			);
			if { (tOk as Int) != 0 } then {
				local Int is kTicks: Win32Process:filetimeTicks(ftAddr: fts:addr() + ftSz * 2);
				local Int is uTicks: Win32Process:filetimeTicks(ftAddr: fts:addr() + ftSz * 3);
				us: (kTicks + uTicks) / 10;
			}
		}
		Win32Process:CloseHandle(hObject: hp as RawPtr);
		return us;
	}

	replace Function of Int is pidThreads(Int is pid){
		if { pid <= 0 } then { return 0; }
		local Int is snap: Win32Process:CreateToolhelp32Snapshot(
			dwFlags: WindowsProcessLayout:TH32CS_SNAPPROCESS as UInt32,
			th32ProcessID: 0 as UInt32
		) as Int;
		if { !Win32Process:isValidHandle(h: snap) } then { return 0; }
		local Int is count: 0;
		local CStructBuf is pe: (bytes: WindowsProcessLayout:SIZE_PROCESSENTRY32W);
		if { pe:addr() != 0 } then {
			Mem:storeI32(ptr: pe:addr(), byteOffset: WindowsProcessLayout:OFF_PROCESSENTRY32W_DWSIZE, val: WindowsProcessLayout:SIZE_PROCESSENTRY32W);
			local Int is ok: Win32Process:Process32FirstW(hSnapshot: snap as RawPtr, lppe: pe:addr() as RawPtr) as Int;
			while { ok != 0 } {
				local Int is entryPid: Mem:loadU32(ptr: pe:addr(), byteOffset: WindowsProcessLayout:OFF_PROCESSENTRY32W_TH32PROCESSID);
				if { entryPid == pid } then {
					count: Mem:loadU32(ptr: pe:addr(), byteOffset: WindowsProcessLayout:OFF_PROCESSENTRY32W_CNTTHREADS);
					ok: 0;
				} else {
					ok: Win32Process:Process32NextW(hSnapshot: snap as RawPtr, lppe: pe:addr() as RawPtr) as Int;
				}
			}
		}
		Win32Process:CloseHandle(hObject: snap as RawPtr);
		return count;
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

	local Function of Int is appendUtf16Name(Int is dst, Int is pos, Int is cap, Int is wPtr, Int is maxChars){
		local Int is p: pos;
		local Int is i: 0;
		while { i < maxChars } {
			local Int is lo: Mem:loadByte(ptr: wPtr, byteOffset: i * 2);
			local Int is hi: Mem:loadByte(ptr: wPtr, byteOffset: i * 2 + 1);
			local Int is ch: lo | (hi << 8);
			if { ch == 0 } then { breakLoop(); }
			if { ch == 9 || ch == 10 || ch == 13 } then { ch: 32; }
			if { ch < 128 } then {
				if { dst != 0 && p < cap - 1 } then { Mem:storeByte(ptr: dst, byteOffset: p, val: ch); }
				p++;
			} else if { ch < 2048 } then {
				if { dst != 0 && p < cap - 1 } then { Mem:storeByte(ptr: dst, byteOffset: p, val: 192 | (ch >> 6)); }
				p++;
				if { dst != 0 && p < cap - 1 } then { Mem:storeByte(ptr: dst, byteOffset: p, val: 128 | (ch & 63)); }
				p++;
			} else {
				if { dst != 0 && p < cap - 1 } then { Mem:storeByte(ptr: dst, byteOffset: p, val: 224 | (ch >> 12)); }
				p++;
				if { dst != 0 && p < cap - 1 } then { Mem:storeByte(ptr: dst, byteOffset: p, val: 128 | ((ch >> 6) & 63)); }
				p++;
				if { dst != 0 && p < cap - 1 } then { Mem:storeByte(ptr: dst, byteOffset: p, val: 128 | (ch & 63)); }
				p++;
			}
			i++;
		}
		return p;
	}

	local Function of Int is appendTokenAccount(
		Int is hToken,
		Int is infoClass,
		Int is dst,
		Int is pos,
		Int is cap,
		Int is tokBuf,
		Int is nameBuf,
		Int is domBuf,
		Int is szBox
	){
		local Int is fnInfo: pfnAt(slot: 9);
		local Int is fnLookup: pfnAt(slot: 10);
		if { fnInfo == 0 || fnLookup == 0 } then { return pos; }
		Mem:storeI32(ptr: szBox, byteOffset: 0, val: 0);
		local Int is ok: DynLib:callI32(fnInfo, hToken as RawPtr, infoClass, tokBuf as RawPtr, 256, szBox as RawPtr);
		if { ok == 0 } then { return pos; }
		local Int is sid: Mem:loadI64(ptr: tokBuf, byteOffset: 0);
		if { sid == 0 } then { return pos; }
		Mem:storeI32(ptr: szBox, byteOffset: 0, val: 128);
		Mem:storeI32(ptr: szBox, byteOffset: 4, val: 128);
		Mem:storeI32(ptr: szBox, byteOffset: 8, val: 0);
		local Int is lok: DynLib:callI32(
			fnLookup,
			0 as RawPtr,
			sid as RawPtr,
			nameBuf as RawPtr,
			szBox as RawPtr,
			domBuf as RawPtr,
			(szBox + 4) as RawPtr,
			(szBox + 8) as RawPtr
		);
		if { lok == 0 } then { return pos; }
		return appendUtf16Name(dst: dst, pos: pos, cap: cap, wPtr: nameBuf, maxChars: 128);
	}

	local Function of Int is appendProcOwner(
		Int is pid,
		Int is dst,
		Int is pos,
		Int is cap,
		Int is tokBuf,
		Int is nameBuf,
		Int is domBuf,
		Int is hTokBox,
		Int is szBox
	){
		local Int is p: pos;
		local Int is fnOpenTok: pfnAt(slot: 8);
		local Int is hTok: 0;
		local Int is hp: 0;
		if { pid > 0 && fnOpenTok != 0 && tokBuf != 0 && nameBuf != 0 && domBuf != 0 && hTokBox != 0 && szBox != 0 } then {
			hp: Win32Process:OpenProcess(
				dwDesiredAccess: WindowsProcessLayout:PROCESS_QUERY_LIMITED_INFORMATION as UInt32,
				bInheritHandle: 0 as Int32,
				dwProcessId: pid as UInt32
			) as Int;
			if { Win32Process:isValidHandle(h: hp) } then {
				Mem:storeI64(ptr: hTokBox, byteOffset: 0, val: 0);
				# TOKEN_QUERY = 0x0008
				if { DynLib:callI32(fnOpenTok, hp as RawPtr, 8, hTokBox as RawPtr) != 0 } then {
					hTok: Mem:loadI64(ptr: hTokBox, byteOffset: 0);
				}
			}
		}
		if { dst != 0 && p < cap - 1 } then { Mem:storeByte(ptr: dst, byteOffset: p, val: 9); }
		p++;
		if { hTok != 0 } then {
			# TokenUser = 1
			p: appendTokenAccount(hToken: hTok, infoClass: 1, dst: dst, pos: p, cap: cap, tokBuf: tokBuf, nameBuf: nameBuf, domBuf: domBuf, szBox: szBox);
		}
		if { dst != 0 && p < cap - 1 } then { Mem:storeByte(ptr: dst, byteOffset: p, val: 9); }
		p++;
		if { hTok != 0 } then {
			# TokenPrimaryGroup = 5
			p: appendTokenAccount(hToken: hTok, infoClass: 5, dst: dst, pos: p, cap: cap, tokBuf: tokBuf, nameBuf: nameBuf, domBuf: domBuf, szBox: szBox);
			Win32Process:CloseHandle(hObject: hTok as RawPtr);
		}
		if { Win32Process:isValidHandle(h: hp) } then {
			Win32Process:CloseHandle(hObject: hp as RawPtr);
		}
		return p;
	}

	## Windows process snapshot via `CreateToolhelp32Snapshot` + `Process32FirstW`/`Process32NextW`,
	## with owner user and primary group resolved via `OpenProcessToken` + `LookupAccountSidW`.
	replace Function of Int is listProcesses(Int is outBuf, Int is outCap){
		local Int is snap: Win32Process:CreateToolhelp32Snapshot(
			dwFlags: WindowsProcessLayout:TH32CS_SNAPPROCESS as UInt32,
			th32ProcessID: 0 as UInt32
		) as Int;
		if { !Win32Process:isValidHandle(h: snap) } then { return 0; }
		local Int is tokBuf: Mem:alloc(bytes: 256);
		local Int is nameBuf: Mem:alloc(bytes: 256);
		local Int is domBuf: Mem:alloc(bytes: 256);
		local Int is hTokBox: Mem:alloc(bytes: 8);
		local Int is szBox: Mem:alloc(bytes: 16);
		local Int is pos: 0;
		local CStructBuf is pe: (bytes: WindowsProcessLayout:SIZE_PROCESSENTRY32W);
		if { pe:addr() != 0 } then {
			Mem:storeI32(ptr: pe:addr(), byteOffset: WindowsProcessLayout:OFF_PROCESSENTRY32W_DWSIZE, val: WindowsProcessLayout:SIZE_PROCESSENTRY32W);
			local Int is ok: Win32Process:Process32FirstW(hSnapshot: snap as RawPtr, lppe: pe:addr() as RawPtr) as Int;
			while { ok != 0 } {
				local Int is pid: Mem:loadU32(ptr: pe:addr(), byteOffset: WindowsProcessLayout:OFF_PROCESSENTRY32W_TH32PROCESSID);
				local Int is ppid: Mem:loadU32(ptr: pe:addr(), byteOffset: 32);
				pos: writeIntAscii(dst: outBuf, pos: pos, cap: outCap, val: pid);
				if { outBuf != 0 && pos < outCap - 1 } then { Mem:storeByte(ptr: outBuf, byteOffset: pos, val: 9); }
				pos++;
				pos: writeIntAscii(dst: outBuf, pos: pos, cap: outCap, val: ppid);
				if { outBuf != 0 && pos < outCap - 1 } then { Mem:storeByte(ptr: outBuf, byteOffset: pos, val: 9); }
				pos++;
				pos: appendUtf16Name(dst: outBuf, pos: pos, cap: outCap, wPtr: pe:addr() + 44, maxChars: 260);
				pos: appendProcOwner(pid: pid, dst: outBuf, pos: pos, cap: outCap, tokBuf: tokBuf, nameBuf: nameBuf, domBuf: domBuf, hTokBox: hTokBox, szBox: szBox);
				if { outBuf != 0 && pos < outCap - 1 } then { Mem:storeByte(ptr: outBuf, byteOffset: pos, val: 10); }
				pos++;
				ok: Win32Process:Process32NextW(hSnapshot: snap as RawPtr, lppe: pe:addr() as RawPtr) as Int;
			}
		}
		pe:free();
		if { szBox != 0 } then { Mem:free(ptr: szBox); }
		if { hTokBox != 0 } then { Mem:free(ptr: hTokBox); }
		if { domBuf != 0 } then { Mem:free(ptr: domBuf); }
		if { nameBuf != 0 } then { Mem:free(ptr: nameBuf); }
		if { tokBuf != 0 } then { Mem:free(ptr: tokBuf); }
		Win32Process:CloseHandle(hObject: snap as RawPtr);
		if { outBuf != 0 && outCap > 0 } then {
			local Int is termIdx: if({ pos < outCap }, { pos }, { outCap - 1 });
			Mem:storeByte(ptr: outBuf, byteOffset: termIdx, val: 0);
		}
		if { pos >= outCap } then { return -(pos + 1); }
		return pos;
	}

	held Int is procFnTable: WindowsProcessAbi():buildProcFnTable();

	Function of Int is buildProcFnTable(){
		local Int is k32: DynLib:open(path: 'kernel32.dll');
		if { k32 == 0 } then { return 0; }
		local Int is t: Mem:alloc(bytes: 176);
		if { t == 0 } then { return 0; }
		Mem:storeI64(ptr: t, byteOffset: 0, val: DynLib:sym(handle: k32, name: 'GetCurrentProcessId'));
		Mem:storeI64(ptr: t, byteOffset: 8, val: DynLib:sym(handle: k32, name: 'ExitProcess'));
		Mem:storeI64(ptr: t, byteOffset: 16, val: DynLib:sym(handle: k32, name: 'GetSystemInfo'));
		Mem:storeI64(ptr: t, byteOffset: 24, val: DynLib:sym(handle: k32, name: 'GetCurrentProcess'));
		Mem:storeI64(ptr: t, byteOffset: 32, val: DynLib:sym(handle: k32, name: 'GetProcessTimes'));
		Mem:storeI64(ptr: t, byteOffset: 40, val: DynLib:sym(handle: k32, name: 'K32GetProcessMemoryInfo'));
		local Int is ntdll: DynLib:open(path: 'ntdll.dll');
		local Int is fnSuspend: if({ ntdll != 0 }, { DynLib:sym(handle: ntdll, name: 'NtSuspendProcess') }, { 0 });
		local Int is fnResume: if({ ntdll != 0 }, { DynLib:sym(handle: ntdll, name: 'NtResumeProcess') }, { 0 });
		Mem:storeI64(ptr: t, byteOffset: 48, val: fnSuspend);
		Mem:storeI64(ptr: t, byteOffset: 56, val: fnResume);
		local Int is adv: DynLib:open(path: 'advapi32.dll');
		Mem:storeI64(ptr: t, byteOffset: 64, val: if({ adv != 0 }, { DynLib:sym(handle: adv, name: 'OpenProcessToken') }, { 0 }));
		Mem:storeI64(ptr: t, byteOffset: 72, val: if({ adv != 0 }, { DynLib:sym(handle: adv, name: 'GetTokenInformation') }, { 0 }));
		Mem:storeI64(ptr: t, byteOffset: 80, val: if({ adv != 0 }, { DynLib:sym(handle: adv, name: 'LookupAccountSidW') }, { 0 }));
		Mem:storeI64(ptr: t, byteOffset: 88, val: DynLib:sym(handle: k32, name: 'GetProcessIoCounters'));
		Mem:storeI64(ptr: t, byteOffset: 96, val: DynLib:sym(handle: k32, name: 'QueryFullProcessImageNameW'));
		Mem:storeI64(ptr: t, byteOffset: 104, val: DynLib:sym(handle: k32, name: 'GetProcessHandleCount'));
		Mem:storeI64(ptr: t, byteOffset: 112, val: DynLib:sym(handle: k32, name: 'GetPriorityClass'));
		local Int is pdh: DynLib:open(path: 'pdh.dll');
		Mem:storeI64(ptr: t, byteOffset: 120, val: if({ pdh != 0 }, { DynLib:sym(handle: pdh, name: 'PdhOpenQueryW') }, { 0 }));
		Mem:storeI64(ptr: t, byteOffset: 128, val: if({ pdh != 0 }, { DynLib:sym(handle: pdh, name: 'PdhAddEnglishCounterW') }, { 0 }));
		Mem:storeI64(ptr: t, byteOffset: 136, val: if({ pdh != 0 }, { DynLib:sym(handle: pdh, name: 'PdhCollectQueryData') }, { 0 }));
		Mem:storeI64(ptr: t, byteOffset: 144, val: if({ pdh != 0 }, { DynLib:sym(handle: pdh, name: 'PdhGetFormattedCounterArrayW') }, { 0 }));
		Mem:storeI64(ptr: t, byteOffset: 152, val: 0);
		Mem:storeI64(ptr: t, byteOffset: 160, val: 0);
		Mem:storeI64(ptr: t, byteOffset: 168, val: 0);
		return t;
	}

	local Function of Int is pfnAt(Int is slot){
		local Int is t: WindowsProcessAbi:procFnTable;
		if { t == 0 } then { return 0; }
		return Mem:loadI64(ptr: t, byteOffset: slot * 8);
	}

	## Returns the calling process ID.
	Function of Int is getPid(){
		local Int is f: pfnAt(slot: 0);
		if { f == 0 } then { return 0; }
		return DynLib:callU32(f) & 4294967295;
	}

	## Terminates the calling process with [status].
	Function is exit(Int is status){
		local Int is f: pfnAt(slot: 1);
		if { f != 0 } then { DynLib:callVoid(f, status & 4294967295); }
	}

	## Returns cumulative CPU time (user + kernel) for the current process in microseconds.
	Function of Int is cpuTimeUs(){
		local Int is fCur: pfnAt(slot: 3);
		local Int is fTimes: pfnAt(slot: 4);
		if { fCur == 0 || fTimes == 0 } then { return 0; }
		local CStructBuf is buf: (bytes: 32);
		local Int is us: 0;
		if { buf:addr() != 0 } then {
			local RawPtr is h: DynLib:callPtr(fCur);
			local Int is p: buf:addr();
			if { DynLib:callI32(fTimes, h, p as RawPtr, (p + 8) as RawPtr, (p + 16) as RawPtr, (p + 24) as RawPtr) != 0 } then {
				local Int is kt: Mem:loadI64(ptr: p, byteOffset: 16);
				local Int is ut: Mem:loadI64(ptr: p, byteOffset: 24);
				us: (kt + ut) / 10;
			}
		}
		buf:free();
		return us;
	}

	## Returns current working set memory (KB) for the calling process.
	Function of Int is currentMemoryKb(){
		local Int is fCur: pfnAt(slot: 3);
		local Int is fMem: pfnAt(slot: 5);
		if { fCur == 0 || fMem == 0 } then { return 0; }
		local CStructBuf is pmc: (bytes: WindowsProcessLayout:SIZE_PROCESS_MEMORY_COUNTERS);
		local Int is kb: 0;
		if { pmc:addr() != 0 } then {
			pmc:setI32(offset: WindowsProcessLayout:OFF_PROCESS_MEMORY_COUNTERS_CB, val: WindowsProcessLayout:SIZE_PROCESS_MEMORY_COUNTERS);
			local RawPtr is h: DynLib:callPtr(fCur);
			if { DynLib:callI32(fMem, h, pmc:addr() as RawPtr, WindowsProcessLayout:SIZE_PROCESS_MEMORY_COUNTERS) != 0 } then {
				kb: Mem:loadI64(ptr: pmc:addr(), byteOffset: WindowsProcessLayout:OFF_PROCESS_MEMORY_COUNTERS_WORKINGSETSIZE) / 1024;
			}
		}
		pmc:free();
		return kb;
	}

	## Returns peak working set memory (KB) for the calling process.
	Function of Int is peakMemoryKb(){
		local Int is fCur: pfnAt(slot: 3);
		local Int is fMem: pfnAt(slot: 5);
		if { fCur == 0 || fMem == 0 } then { return 0; }
		local CStructBuf is pmc: (bytes: WindowsProcessLayout:SIZE_PROCESS_MEMORY_COUNTERS);
		local Int is kb: 0;
		if { pmc:addr() != 0 } then {
			pmc:setI32(offset: WindowsProcessLayout:OFF_PROCESS_MEMORY_COUNTERS_CB, val: WindowsProcessLayout:SIZE_PROCESS_MEMORY_COUNTERS);
			local RawPtr is h: DynLib:callPtr(fCur);
			if { DynLib:callI32(fMem, h, pmc:addr() as RawPtr, WindowsProcessLayout:SIZE_PROCESS_MEMORY_COUNTERS) != 0 } then {
				kb: Mem:loadI64(ptr: pmc:addr(), byteOffset: WindowsProcessLayout:OFF_PROCESS_MEMORY_COUNTERS_PEAKWORKINGSETSIZE) / 1024;
			}
		}
		pmc:free();
		return kb;
	}

	## Returns logical hardware thread count via `GetSystemInfo`.
	Function of Int is threadCount(){
		local Int is fSys: pfnAt(slot: 2);
		if { fSys == 0 } then { return 1; }
		local CStructBuf is si: (bytes: 64);
		local Int is n: 1;
		if { si:addr() != 0 } then {
			DynLib:callVoid(fSys, si:addr() as RawPtr);
			# SYSTEM_INFO.dwNumberOfProcessors is at offset 32 on x86_64.
			local Int is procs: si:getU32(offset: 32);
			if { procs > 0 } then { n: procs; }
		}
		si:free();
		return n;
	}

	replace Function of Int is supportedActions(){
		local Int is mask: 2;
		if { pfnAt(slot: 6) != 0 } then { mask: mask | 4; }
		if { pfnAt(slot: 7) != 0 } then { mask: mask | 8; }
		return mask;
	}

	## Best-effort Windows process control: `KILL` via `TerminateProcess`,
	## `PAUSE`/`RESUME` via `ntdll!NtSuspendProcess`/`NtResumeProcess`.
	replace Function of Boolean is sendAction(Int is pid, Int is action){
		if { pid <= 0 } then { return false; }
		if { action == 2 } then {
			local Int is hp: Win32Process:OpenProcess(
				dwDesiredAccess: 1 as UInt32,
				bInheritHandle: 0 as Int32,
				dwProcessId: pid as UInt32
			) as Int;
			if { !Win32Process:isValidHandle(h: hp) } then { return false; }
			local Int is ok: Win32Process:TerminateProcess(hProcess: hp as RawPtr, uExitCode: 1 as UInt32) as Int;
			Win32Process:CloseHandle(hObject: hp as RawPtr);
			return ok != 0;
		}
		if { action == 4 || action == 8 } then {
			local Int is fn: if({ action == 4 }, { pfnAt(slot: 6) }, { pfnAt(slot: 7) });
			if { fn == 0 } then { return false; }
			# PROCESS_SUSPEND_RESUME = 0x0800
			local Int is hp: Win32Process:OpenProcess(
				dwDesiredAccess: 2048 as UInt32,
				bInheritHandle: 0 as Int32,
				dwProcessId: pid as UInt32
			) as Int;
			if { !Win32Process:isValidHandle(h: hp) } then { return false; }
			local Int is status: DynLib:callI32(fn, hp as RawPtr);
			Win32Process:CloseHandle(hObject: hp as RawPtr);
			return status >= 0;
		}
		return false;
	}

	replace Function of Boolean is canInspectPid(Int is pid){
		if { pid <= 0 } then { return false; }
		local Int is hp: Win32Process:OpenProcess(
			dwDesiredAccess: WindowsProcessLayout:PROCESS_QUERY_LIMITED_INFORMATION as UInt32,
			bInheritHandle: 0 as Int32,
			dwProcessId: pid as UInt32
		) as Int;
		if { !Win32Process:isValidHandle(h: hp) } then { return false; }
		Win32Process:CloseHandle(hObject: hp as RawPtr);
		return true;
	}

	replace Function of Int is supportedPidMetrics(){
		local Int is mask: 0;
		if { pfnAt(slot: 11) != 0 } then { mask: mask | 1; }
		if { pfnAt(slot: 15) != 0 && pfnAt(slot: 18) != 0 } then { mask: mask | 2; }
		if { pfnAt(slot: 12) != 0 } then { mask: mask | 8; }
		return mask;
	}

	local Function of Int is writeOutBytes(Int is outBuf, Int is outCap, String is text){
		local Int is len: text:byteLength();
		if { outCap < len + 1 || outBuf == 0 } then { return -(len + 1); }
		times len { (Int is i)
			Mem:storeByte(ptr: outBuf, byteOffset: i, val: text:byteAt(index: i, default: 0));
		}
		Mem:storeByte(ptr: outBuf, byteOffset: len, val: 0);
		return len;
	}

	replace Function of Int is pidIoBytes(Int is pid, Int is outBuf, Int is outCap){
		local Int is fnIo: pfnAt(slot: 11);
		if { pid <= 0 || fnIo == 0 } then { return 0; }
		local Int is hp: Win32Process:OpenProcess(
			dwDesiredAccess: WindowsProcessLayout:PROCESS_QUERY_LIMITED_INFORMATION as UInt32,
			bInheritHandle: 0 as Int32,
			dwProcessId: pid as UInt32
		) as Int;
		if { !Win32Process:isValidHandle(h: hp) } then { return 0; }
		local CStructBuf is io: (bytes: 48);
		local Int is rBytes: 0;
		local Int is wBytes: 0;
		local Boolean is ok: false;
		if { io:addr() != 0 } then {
			if { DynLib:callI32(fnIo, hp as RawPtr, io:addr() as RawPtr) != 0 } then {
				rBytes: io:getI64(offset: 24);
				wBytes: io:getI64(offset: 32);
				ok: true;
			}
		}
		io:free();
		Win32Process:CloseHandle(hObject: hp as RawPtr);
		if { !ok } then { return 0; }
		return writeOutBytes(outBuf: outBuf, outCap: outCap, text: "{{rBytes}}\t{{wBytes}}");
	}

	local Function is setPfnAt(Int is slot, Int is val){
		local Int is t: WindowsProcessAbi:procFnTable;
		if { t != 0 } then { Mem:storeI64(ptr: t, byteOffset: slot * 8, val: val); }
	}

	local Function of Int is allocWideAscii(String is s){
		local Int is n: s:byteLength();
		local Int is buf: Mem:alloc(bytes: (n + 1) * 2);
		if { buf == 0 } then { return 0; }
		times n { (Int is i)
			Mem:storeByte(ptr: buf, byteOffset: i * 2, val: s:byteAt(index: i, default: 0));
			Mem:storeByte(ptr: buf, byteOffset: i * 2 + 1, val: 0);
		}
		Mem:storeByte(ptr: buf, byteOffset: n * 2, val: 0);
		Mem:storeByte(ptr: buf, byteOffset: n * 2 + 1, val: 0);
		return buf;
	}

	local Function of Boolean is ensurePidGpuQuery(){
		if { pfnAt(slot: 19) != 0 } then { return true; }
		local Int is fnOpen: pfnAt(slot: 15);
		local Int is fnAdd: pfnAt(slot: 16);
		local Int is fnCollect: pfnAt(slot: 17);
		if { fnOpen == 0 || fnAdd == 0 || fnCollect == 0 } then { return false; }
		local CStructBuf is qBox: (bytes: 8);
		local CStructBuf is cBox: (bytes: 8);
		local Int is wPath: allocWideAscii(s: "\\GPU Engine(*)\\Utilization Percentage");
		local Int is qHandle: 0;
		local Int is cHandle: 0;
		if { qBox:addr() != 0 && cBox:addr() != 0 && wPath != 0 } then {
			if { DynLib:callI32(fnOpen, 0 as RawPtr, 0, qBox:addr() as RawPtr) == 0 } then {
				qHandle: qBox:getI64(offset: 0);
				if { qHandle != 0 && DynLib:callI32(fnAdd, qHandle as RawPtr, wPath as RawPtr, 0, cBox:addr() as RawPtr) == 0 } then {
					cHandle: cBox:getI64(offset: 0);
				}
			}
		}
		if { wPath != 0 } then { Mem:free(ptr: wPath); }
		cBox:free();
		qBox:free();
		if { qHandle == 0 || cHandle == 0 } then { return false; }
		setPfnAt(slot: 19, val: qHandle);
		setPfnAt(slot: 20, val: cHandle);
		setPfnAt(slot: 21, val: 0);
		return true;
	}

	local Function of Boolean is utf16StartsWithAscii(Int is wPtr, String is prefix){
		if { wPtr == 0 } then { return false; }
		local Int is n: prefix:byteLength();
		times n { (Int is i)
			local Int is lo: Mem:loadByte(ptr: wPtr, byteOffset: i * 2);
			local Int is hi: Mem:loadByte(ptr: wPtr, byteOffset: i * 2 + 1);
			if { hi != 0 || lo != prefix:byteAt(index: i, default: 0) } then { return false; }
		}
		return true;
	}

	local Function of Int is sumGpuPctForPid(Int is buf, Int is count, String is prefix){
		local Float is sum: 0.0;
		times count { (Int is i)
			local Int is item: buf + i * 24;
			if { Mem:loadU32(ptr: item, byteOffset: 8) == 0 } then {
				local Int is namePtr: Mem:loadI64(ptr: item, byteOffset: 0);
				if { utf16StartsWithAscii(wPtr: namePtr, prefix: prefix) } then {
					local Float is v: Mem:loadF64(ptr: item, byteOffset: 16);
					if { v > 0.0 } then { sum: sum + v; }
				}
			}
		}
		local Int is pct: (sum + 0.5) as Int;
		if { pct < 0 } then { return 0; }
		if { pct > 100 } then { return 100; }
		return pct;
	}

	replace Function of Int is pidGpuPct(Int is pid){
		if { pid <= 0 || !ensurePidGpuQuery() } then { return -1; }
		local Int is fnCollect: pfnAt(slot: 17);
		local Int is fnGet: pfnAt(slot: 18);
		local Int is qHandle: pfnAt(slot: 19);
		local Int is cHandle: pfnAt(slot: 20);
		if { fnCollect == 0 || fnGet == 0 || qHandle == 0 || cHandle == 0 } then { return -1; }
		if { DynLib:callI32(fnCollect, qHandle as RawPtr) != 0 } then { return -1; }
		if { pfnAt(slot: 21) == 0 } then {
			setPfnAt(slot: 21, val: 1);
			return 0;
		}
		local CStructBuf is szBox: (bytes: 8);
		local CStructBuf is cntBox: (bytes: 8);
		local Int is pct: 0;
		if { szBox:addr() != 0 && cntBox:addr() != 0 } then {
			DynLib:callI32(fnGet, cHandle as RawPtr, 512, szBox:addr() as RawPtr, cntBox:addr() as RawPtr, 0 as RawPtr);
			local Int is sz: szBox:getU32(offset: 0);
			if { sz >= 24 && sz <= 262144 } then {
				local Int is buf: Mem:alloc(bytes: sz);
				if { buf != 0 } then {
					if { DynLib:callI32(fnGet, cHandle as RawPtr, 512, szBox:addr() as RawPtr, cntBox:addr() as RawPtr, buf as RawPtr) == 0 } then {
						pct: sumGpuPctForPid(buf: buf, count: cntBox:getU32(offset: 0), prefix: "pid_{{pid}}_");
					}
					Mem:free(ptr: buf);
				}
			}
		}
		cntBox:free();
		szBox:free();
		return pct;
	}

	replace Function of Int is pidDetails(Int is pid, Int is outBuf, Int is outCap){
		if { pid <= 0 } then { return 0; }
		local Int is hp: Win32Process:OpenProcess(
			dwDesiredAccess: WindowsProcessLayout:PROCESS_QUERY_LIMITED_INFORMATION as UInt32,
			bInheritHandle: 0 as Int32,
			dwProcessId: pid as UInt32
		) as Int;
		if { !Win32Process:isValidHandle(h: hp) } then { return 0; }
		local Int is exeBufChars: 512;
		local Int is exeBuf: Mem:alloc(bytes: exeBufChars * 2);
		local CStructBuf is szBox: (bytes: 8);
		local Int is fnPath: pfnAt(slot: 12);
		local Int is fnHandles: pfnAt(slot: 13);
		local Int is fnPrio: pfnAt(slot: 14);
		local Int is pathLen: 0;
		if { fnPath != 0 && exeBuf != 0 && szBox:addr() != 0 } then {
			szBox:setI32(offset: 0, val: exeBufChars);
			if { DynLib:callI32(fnPath, hp as RawPtr, 0, exeBuf as RawPtr, szBox:addr() as RawPtr) != 0 } then {
				pathLen: szBox:getU32(offset: 0);
			}
		}
		local Int is handles: 0;
		if { fnHandles != 0 && szBox:addr() != 0 } then {
			szBox:setI32(offset: 0, val: 0);
			if { DynLib:callI32(fnHandles, hp as RawPtr, szBox:addr() as RawPtr) != 0 } then {
				handles: szBox:getU32(offset: 0);
			}
		}
		local Int is prio: 0;
		if { fnPrio != 0 } then { prio: DynLib:callU32(fnPrio, hp as RawPtr); }
		local Int is startEpochMs: 0;
		local CStructBuf is fts: (bytes: 32);
		if { fts:addr() != 0 } then {
			local Int32 is tOk: Win32Process:GetProcessTimes(
				hProcess: hp as RawPtr,
				lpCreationTime: fts:addr() as RawPtr,
				lpExitTime: (fts:addr() + 8) as RawPtr,
				lpKernelTime: (fts:addr() + 16) as RawPtr,
				lpUserTime: (fts:addr() + 24) as RawPtr
			);
			if { (tOk as Int) != 0 } then {
				local Int is ticks: Win32Process:filetimeTicks(ftAddr: fts:addr());
				# FILETIME epoch (1601-01-01) -> Unix epoch (1970-01-01) delta = 11644473600s
				local Int is unixMs: (ticks / 10000) - 11644473600000;
				if { unixMs > 0 } then { startEpochMs: unixMs; }
			}
		}
		fts:free();
		szBox:free();
		Win32Process:CloseHandle(hObject: hp as RawPtr);
		local Int is pos: 0;
		if { exeBuf != 0 && pathLen > 0 } then {
			pos: appendUtf16Name(dst: outBuf, pos: pos, cap: outCap, wPtr: exeBuf, maxChars: pathLen);
		}
		if { exeBuf != 0 } then { Mem:free(ptr: exeBuf); }
		local String is tail: "\t{{startEpochMs}}\t{{prio}}\t{{handles}}";
		local Int is tLen: tail:byteLength();
		if { pos + tLen >= outCap } then { return -(pos + tLen + 1); }
		if { outBuf != 0 } then {
			times tLen { (Int is i)
				Mem:storeByte(ptr: outBuf, byteOffset: pos + i, val: tail:byteAt(index: i, default: 0));
			}
			Mem:storeByte(ptr: outBuf, byteOffset: pos + tLen, val: 0);
		}
		return pos + tLen;
	}
}
