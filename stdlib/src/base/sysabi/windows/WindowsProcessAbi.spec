#! Package base:sysabi:windows
#! Pure-Spec Windows [ProcessAbi] backed by Win32 `CreateProcessW`, `GetProcessTimes`,
#! `GetProcessMemoryInfo`, `CreateToolhelp32Snapshot`, and UCRT `system`/`getenv`.

Class of ProcessAbi is WindowsProcessAbi{
	replace [String] is namespace: ['base', 'sysabi', 'windows'];

	merge [[String]] is using: [
		['base', 'sys', [CStructBuf, as DynLib(), as Mem()]],
		['base', 'sysabi', 'interfaces', ProcessAbi],
		['base', 'sysabi', 'windows', [Win32Process, WindowsProcessLayout]]
	];

	replace Function of Int is execute(Int is cmdCstr, Int is argvAddr, Int is nargs){
		if { cmdCstr == 0 || Mem:loadByte(ptr: cmdCstr, byteOffset: 0) == 0 } then { return -1; }
		local Int is cmdLine: Win32Process:buildCmdLine(cmdCstr: cmdCstr, argvAddr: argvAddr, nargs: nargs);
		if { cmdLine == 0 } then { return -1; }
		local Int is wcmd: Win32Process:utf8ToWide(utf8Cstr: cmdLine);
		local CStructBuf is si: (bytes: WindowsProcessLayout:SIZE_STARTUPINFOW);
		local CStructBuf is pi: (bytes: WindowsProcessLayout:SIZE_PROCESS_INFORMATION);
		if { wcmd != 0 && si:addr() != 0 && pi:addr() != 0 } then {
			Mem:storeI32(ptr: si:addr(), byteOffset: WindowsProcessLayout:OFF_STARTUPINFOW_CB, val: WindowsProcessLayout:SIZE_STARTUPINFOW);
			local Int32 is ok: Win32Process:CreateProcessW(
				lpApplicationName: 0 as RawPtr,
				lpCommandLine: wcmd as RawPtr,
				lpProcessAttributes: 0 as RawPtr,
				lpThreadAttributes: 0 as RawPtr,
				bInheritHandles: 1 as Int32,
				dwCreationFlags: 0 as UInt32,
				lpEnvironment: 0 as RawPtr,
				lpCurrentDirectory: 0 as RawPtr,
				lpStartupInfo: si:addr() as RawPtr,
				lpProcessInformation: pi:addr() as RawPtr
			);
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
				Mem:storeI32(ptr: si:addr(), byteOffset: WindowsProcessLayout:OFF_STARTUPINFOW_CB, val: WindowsProcessLayout:SIZE_STARTUPINFOW);
				Win32Process:QueryPerformanceFrequency(lpFrequency: qpc:addr() as RawPtr);
				Win32Process:QueryPerformanceCounter(lpPerformanceCount: (qpc:addr() + 8) as RawPtr);
				local Int32 is ok: Win32Process:CreateProcessW(
					lpApplicationName: 0 as RawPtr,
					lpCommandLine: wcmd as RawPtr,
					lpProcessAttributes: 0 as RawPtr,
					lpThreadAttributes: 0 as RawPtr,
					bInheritHandles: 1 as Int32,
					dwCreationFlags: 0 as UInt32,
					lpEnvironment: 0 as RawPtr,
					lpCurrentDirectory: 0 as RawPtr,
					lpStartupInfo: si:addr() as RawPtr,
					lpProcessInformation: pi:addr() as RawPtr
				);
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

	held Int is procFnTable: WindowsProcessAbi():buildProcFnTable();

	Function of Int is buildProcFnTable(){
		local Int is k32: DynLib:open(path: 'kernel32.dll');
		if { k32 == 0 } then { return 0; }
		local Int is t: Mem:alloc(bytes: 48);
		if { t == 0 } then { return 0; }
		Mem:storeI64(ptr: t, byteOffset: 0, val: DynLib:sym(handle: k32, name: 'GetCurrentProcessId'));
		Mem:storeI64(ptr: t, byteOffset: 8, val: DynLib:sym(handle: k32, name: 'ExitProcess'));
		Mem:storeI64(ptr: t, byteOffset: 16, val: DynLib:sym(handle: k32, name: 'GetSystemInfo'));
		Mem:storeI64(ptr: t, byteOffset: 24, val: DynLib:sym(handle: k32, name: 'GetCurrentProcess'));
		Mem:storeI64(ptr: t, byteOffset: 32, val: DynLib:sym(handle: k32, name: 'GetProcessTimes'));
		Mem:storeI64(ptr: t, byteOffset: 40, val: DynLib:sym(handle: k32, name: 'K32GetProcessMemoryInfo'));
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
}
