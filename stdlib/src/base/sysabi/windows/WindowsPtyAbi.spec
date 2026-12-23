#! Package base:sysabi:windows
#! Pure-Spec Windows [PtyAbi] backed by Win32 ConPTY (`CreatePseudoConsole`,
#! `ResizePseudoConsole`, `ClosePseudoConsole`) loaded dynamically from `kernel32.dll`.

Class of PtyAbi is WindowsPtyAbi{
	replace [String] is namespace: ['base', 'sysabi', 'windows'];

	merge [[String]] is using: [
		['base', 'sys', [CStructBuf, as DynLib(), as Mem()]],
		['base', 'sysabi', 'interfaces', PtyAbi],
		['base', 'sysabi', 'windows', [Win32Process, WindowsProcessLayout]]
	];

	# Handle layout (48 bytes):
	#   0: hpc (i64 HPCON)
	#   8: in_write (i64 HANDLE)
	#  16: out_read (i64 HANDLE)
	#  24: h_process (i64 HANDLE)
	#  32: h_thread (i64 HANDLE)
	#  40: alive (i32)
	#  44: exit_code (i32)
	local Function of Int is packCoord(Int is cols, Int is rows){
		return (cols & 65535) | ((rows & 65535) << 16);
	}

	local Function of Int is loadKernel32(){
		local Int is lib: DynLib:open(path: 'kernel32.dll');
		if { lib != 0 } then { return lib; }
		return DynLib:open(path: 'C:/Windows/System32/kernel32.dll');
	}

	replace Function of Int is spawn(Int is cmdCstr, Int is argvAddr, Int is nargs, Int is cwdCstr, Int is cols, Int is rows){
		if { cmdCstr == 0 || Mem:loadByte(ptr: cmdCstr, byteOffset: 0) == 0 } then { return 0; }
		local Int is k32: loadKernel32();
		if { k32 == 0 } then { return 0; }
		local Int is fnCreatePC: DynLib:sym(handle: k32, name: WindowsProcessLayout:SYM_CREATEPSEUDOCONSOLE);
		local Int is fnInitAttr: DynLib:sym(handle: k32, name: WindowsProcessLayout:SYM_INITIALIZEPROCTHREADATTRIBUTELIST);
		local Int is fnUpdAttr: DynLib:sym(handle: k32, name: WindowsProcessLayout:SYM_UPDATEPROCTHREADATTRIBUTE);
		local Int is fnDelAttr: DynLib:sym(handle: k32, name: WindowsProcessLayout:SYM_DELETEPROCTHREADATTRIBUTELIST);
		local Int is fnClosePC: DynLib:sym(handle: k32, name: WindowsProcessLayout:SYM_CLOSEPSEUDOCONSOLE);
		if { fnCreatePC == 0 || fnInitAttr == 0 || fnUpdAttr == 0 || fnDelAttr == 0 || fnClosePC == 0 } then {
			return 0;
		}

		local CStructBuf is pipes: (bytes: 32);
		local CStructBuf is hpcBox: (bytes: 8);
		if { pipes:addr() == 0 || hpcBox:addr() == 0 } then { return 0; }
		local Int is pAddr: pipes:addr();
		local Int is ok1: Win32Process:CreatePipe(
			hReadPipe: pAddr as RawPtr,
			hWritePipe: (pAddr + 8) as RawPtr,
			lpPipeAttributes: 0 as RawPtr,
			nSize: 0 as UInt32
		) as Int;
		if { ok1 == 0 } then { return 0; }
		local Int is ok2: Win32Process:CreatePipe(
			hReadPipe: (pAddr + 16) as RawPtr,
			hWritePipe: (pAddr + 24) as RawPtr,
			lpPipeAttributes: 0 as RawPtr,
			nSize: 0 as UInt32
		) as Int;
		if { ok2 == 0 } then {
			Win32Process:closeIfValid(h: Mem:loadI64(ptr: pAddr, byteOffset: 0));
			Win32Process:closeIfValid(h: Mem:loadI64(ptr: pAddr, byteOffset: 8));
			return 0;
		}
		local Int is inRead: Mem:loadI64(ptr: pAddr, byteOffset: 0);
		local Int is inWrite: Mem:loadI64(ptr: pAddr, byteOffset: 8);
		local Int is outRead: Mem:loadI64(ptr: pAddr, byteOffset: 16);
		local Int is outWrite: Mem:loadI64(ptr: pAddr, byteOffset: 24);

		local Int is c: if({ cols > 0 }, { cols }, { 80 });
		local Int is r: if({ rows > 0 }, { rows }, { 24 });
		local UInt32 is coordU32: (packCoord(cols: c, rows: r) & 4294967295) as UInt32;
		local Int is hr: DynLib:callI32(fnCreatePC, coordU32, inRead as RawPtr, outWrite as RawPtr, 0 as UInt32, hpcBox:addr() as RawPtr);
		if { hr < 0 } then {
			Win32Process:closeIfValid(h: inRead);
			Win32Process:closeIfValid(h: inWrite);
			Win32Process:closeIfValid(h: outRead);
			Win32Process:closeIfValid(h: outWrite);
			return 0;
		}
		local Int is hpc: Mem:loadI64(ptr: hpcBox:addr(), byteOffset: 0);
		Win32Process:closeIfValid(h: inRead);
		Win32Process:closeIfValid(h: outWrite);

		local Int is attrList: buildPseudoConsoleAttrList(hpc: hpc, fnInitAttr: fnInitAttr, fnUpdAttr: fnUpdAttr, fnDelAttr: fnDelAttr);
		if { attrList == 0 } then {
			DynLib:callVoid(fnClosePC, hpc as RawPtr);
			Win32Process:closeIfValid(h: inWrite);
			Win32Process:closeIfValid(h: outRead);
			return 0;
		}

		local Int is cmdLine: Win32Process:buildCmdLine(cmdCstr: cmdCstr, argvAddr: argvAddr, nargs: nargs);
		local Int is wcmd: Win32Process:utf8ToWide(utf8Cstr: cmdLine);
		local Int is wcwd: if({ cwdCstr != 0 && Mem:loadByte(ptr: cwdCstr, byteOffset: 0) != 0 }, { Win32Process:utf8ToWide(utf8Cstr: cwdCstr) }, { 0 });
		if { cmdLine != 0 } then { Mem:free(ptr: cmdLine); }
		local Int is h: if({ wcmd != 0 }, {
			spawnConPtyChild(hpc: hpc, inWrite: inWrite, outRead: outRead, attrList: attrList, wcmd: wcmd, wcwd: wcwd)
		}, { 0 });
		if { wcmd != 0 } then { Mem:free(ptr: wcmd); }
		if { wcwd != 0 } then { Mem:free(ptr: wcwd); }
		DynLib:callVoid(fnDelAttr, attrList as RawPtr);
		Mem:free(ptr: attrList);
		if { h == 0 } then {
			DynLib:callVoid(fnClosePC, hpc as RawPtr);
			Win32Process:closeIfValid(h: inWrite);
			Win32Process:closeIfValid(h: outRead);
		}
		return h;
	}

	local Function of Int is spawnConPtyChild(Int is hpc, Int is inWrite, Int is outRead, Int is attrList, Int is wcmd, Int is wcwd){
		local CStructBuf is siex: (bytes: WindowsProcessLayout:SIZE_STARTUPINFOEXW);
		local CStructBuf is pi: (bytes: WindowsProcessLayout:SIZE_PROCESS_INFORMATION);
		if { siex:addr() == 0 || pi:addr() == 0 } then { return 0; }
		Mem:storeI32(ptr: siex:addr(), byteOffset: WindowsProcessLayout:OFF_STARTUPINFOW_CB, val: WindowsProcessLayout:SIZE_STARTUPINFOEXW);
		Mem:storeI32(ptr: siex:addr(), byteOffset: WindowsProcessLayout:OFF_STARTUPINFOW_DWFLAGS, val: WindowsProcessLayout:STARTF_USESTDHANDLES);
		Mem:storeI64(ptr: siex:addr(), byteOffset: WindowsProcessLayout:OFF_STARTUPINFOEXW_LPATTRIBUTELIST, val: attrList);
		local Int is ok: Win32Process:CreateProcessW(
			lpApplicationName: 0 as RawPtr,
			lpCommandLine: wcmd as RawPtr,
			lpProcessAttributes: 0 as RawPtr,
			lpThreadAttributes: 0 as RawPtr,
			bInheritHandles: 0 as Int32,
			dwCreationFlags: WindowsProcessLayout:EXTENDED_STARTUPINFO_PRESENT as UInt32,
			lpEnvironment: 0 as RawPtr,
			lpCurrentDirectory: wcwd as RawPtr,
			lpStartupInfo: siex:addr() as RawPtr,
			lpProcessInformation: pi:addr() as RawPtr
		) as Int;
		if { ok == 0 } then { return 0; }
		local Int is hProc: Mem:loadI64(ptr: pi:addr(), byteOffset: WindowsProcessLayout:OFF_PROCESS_INFORMATION_HPROCESS);
		local Int is hThr: Mem:loadI64(ptr: pi:addr(), byteOffset: WindowsProcessLayout:OFF_PROCESS_INFORMATION_HTHREAD);
		local Int is h: Mem:alloc(bytes: 48);
		if { h == 0 } then {
			Win32Process:TerminateProcess(hProcess: hProc as RawPtr, uExitCode: 1 as UInt32);
			Win32Process:closeIfValid(h: hProc);
			Win32Process:closeIfValid(h: hThr);
			return 0;
		}
		Mem:storeI64(ptr: h, byteOffset: 0, val: hpc);
		Mem:storeI64(ptr: h, byteOffset: 8, val: inWrite);
		Mem:storeI64(ptr: h, byteOffset: 16, val: outRead);
		Mem:storeI64(ptr: h, byteOffset: 24, val: hProc);
		Mem:storeI64(ptr: h, byteOffset: 32, val: hThr);
		Mem:storeI32(ptr: h, byteOffset: 40, val: 1);
		Mem:storeI32(ptr: h, byteOffset: 44, val: -1);
		return h;
	}

	local Function of Int is buildPseudoConsoleAttrList(Int is hpc, Int is fnInitAttr, Int is fnUpdAttr, Int is fnDelAttr){
		local CStructBuf is szBox: (bytes: 8);
		if { szBox:addr() == 0 } then { return 0; }
		DynLib:callI32(fnInitAttr, 0 as RawPtr, 1 as UInt32, 0 as UInt32, szBox:addr() as RawPtr);
		local Int is attrSz: Mem:loadI64(ptr: szBox:addr(), byteOffset: 0);
		local Int is attrList: if({ attrSz > 0 }, { Mem:alloc(bytes: attrSz) }, { 0 });
		if { attrList == 0 || DynLib:callI32(fnInitAttr, attrList as RawPtr, 1 as UInt32, 0 as UInt32, szBox:addr() as RawPtr) == 0 } then {
			if { attrList != 0 } then { Mem:free(ptr: attrList); }
			return 0;
		}
		local Int is updOk: DynLib:callI32(
			fnUpdAttr,
			attrList as RawPtr,
			0 as UInt32,
			WindowsProcessLayout:PROC_THREAD_ATTRIBUTE_PSEUDOCONSOLE,
			hpc as RawPtr,
			8,
			0 as RawPtr,
			0 as RawPtr
		);
		if { updOk == 0 } then {
			DynLib:callVoid(fnDelAttr, attrList as RawPtr);
			Mem:free(ptr: attrList);
			return 0;
		}
		return attrList;
	}

	replace Function of Int is read(Int is handle, Int is bufAddr, Int is maxLen){
		if { handle == 0 } then { return -1; }
		return Win32Process:pipeReadNb(
			pipeH: Mem:loadI64(ptr: handle, byteOffset: 16),
			procH: Mem:loadI64(ptr: handle, byteOffset: 24),
			bufAddr: bufAddr,
			maxLen: maxLen,
			aliveAddr: handle + 40
		);
	}

	replace Function of Int is write(Int is handle, Int is bufAddr, Int is len){
		if { handle == 0 || bufAddr == 0 || len <= 0 } then { return -1; }
		local Int is inWrite: Mem:loadI64(ptr: handle, byteOffset: 8);
		if { !Win32Process:isValidHandle(h: inWrite) } then { return -1; }
		local CStructBuf is wBox: (bytes: 8);
		if { wBox:addr() == 0 } then { return -1; }
		local Int32 is ok: Win32Process:WriteFile(
			hFile: inWrite as RawPtr,
			lpBuffer: bufAddr as RawPtr,
			nNumberOfBytesToWrite: (len & 4294967295) as UInt32,
			lpNumberOfBytesWritten: wBox:addr() as RawPtr,
			lpOverlapped: 0 as RawPtr
		);
		if { (ok as Int) == 0 } then { return -1; }
		return Mem:loadU32(ptr: wBox:addr(), byteOffset: 0);
	}

	replace Function of Int is resize(Int is handle, Int is cols, Int is rows){
		if { handle == 0 || cols <= 0 || rows <= 0 } then { return -1; }
		local Int is hpc: Mem:loadI64(ptr: handle, byteOffset: 0);
		if { hpc == 0 } then { return -1; }
		local Int is k32: loadKernel32();
		if { k32 == 0 } then { return -1; }
		local Int is fnResizePC: DynLib:sym(handle: k32, name: WindowsProcessLayout:SYM_RESIZEPSEUDOCONSOLE);
		if { fnResizePC == 0 } then { return -1; }
		local Int is hr: DynLib:callI32(fnResizePC, hpc as RawPtr, packCoord(cols: cols, rows: rows) as UInt32);
		return if({ hr >= 0 }, { 0 }, { -1 });
	}

	replace Function of Int is isAlive(Int is handle){
		if { handle == 0 || Mem:loadS32(ptr: handle, byteOffset: 40) == 0 } then { return 0; }
		local Int is hProc: Mem:loadI64(ptr: handle, byteOffset: 24);
		if { !Win32Process:isValidHandle(h: hProc) } then { return 0; }
		local Int is wr: Win32Process:WaitForSingleObject(hHandle: hProc as RawPtr, dwMilliseconds: 0 as UInt32) as Int;
		if { wr == WindowsProcessLayout:WAIT_OBJECT_0 } then {
			local CStructBuf is ecBox: (bytes: 8);
			if { ecBox:addr() != 0 } then {
				if { (Win32Process:GetExitCodeProcess(hProcess: hProc as RawPtr, lpExitCode: ecBox:addr() as RawPtr) as Int) != 0 } then {
					local Int is ec: Mem:loadU32(ptr: ecBox:addr(), byteOffset: 0);
					if { ec != WindowsProcessLayout:STILL_ACTIVE } then {
						Mem:storeI32(ptr: handle, byteOffset: 44, val: ec);
					}
				}
			}
			Mem:storeI32(ptr: handle, byteOffset: 40, val: 0);
			return 0;
		}
		return 1;
	}

	replace Function of Int is pid(Int is handle){
		if { handle == 0 } then { return 0; }
		local Int is hProc: Mem:loadI64(ptr: handle, byteOffset: 24);
		if { !Win32Process:isValidHandle(h: hProc) } then { return 0; }
		return Win32Process:GetProcessId(hProcess: hProc as RawPtr) as Int;
	}

	replace Function of Int is exitCode(Int is handle){
		if { handle == 0 } then { return -1; }
		local Int is ec: Mem:loadS32(ptr: handle, byteOffset: 44);
		if { ec < 0 } then {
			local Int is hProc: Mem:loadI64(ptr: handle, byteOffset: 24);
			if { Win32Process:isValidHandle(h: hProc) } then {
				local CStructBuf is ecBox: (bytes: 8);
				if { ecBox:addr() != 0 && (Win32Process:GetExitCodeProcess(hProcess: hProc as RawPtr, lpExitCode: ecBox:addr() as RawPtr) as Int) != 0 } then {
					local Int is code: Mem:loadU32(ptr: ecBox:addr(), byteOffset: 0);
					if { code != WindowsProcessLayout:STILL_ACTIVE } then {
						Mem:storeI32(ptr: handle, byteOffset: 44, val: code);
						Mem:storeI32(ptr: handle, byteOffset: 40, val: 0);
						return code;
					}
				}
			}
		}
		return ec;
	}

	replace Function is close(Int is handle){
		if { handle == 0 } then { return; }
		local Int is hpc: Mem:loadI64(ptr: handle, byteOffset: 0);
		if { hpc != 0 } then {
			local Int is k32: loadKernel32();
			if { k32 != 0 } then {
				local Int is fnClosePC: DynLib:sym(handle: k32, name: WindowsProcessLayout:SYM_CLOSEPSEUDOCONSOLE);
				if { fnClosePC != 0 } then { DynLib:callVoid(fnClosePC, hpc as RawPtr); }
			}
			Mem:storeI64(ptr: handle, byteOffset: 0, val: 0);
		}
		Win32Process:closeIfValid(h: Mem:loadI64(ptr: handle, byteOffset: 8));
		Win32Process:closeIfValid(h: Mem:loadI64(ptr: handle, byteOffset: 16));
		local Int is hProc: Mem:loadI64(ptr: handle, byteOffset: 24);
		if { Win32Process:isValidHandle(h: hProc) } then {
			if { (Win32Process:WaitForSingleObject(hHandle: hProc as RawPtr, dwMilliseconds: 50 as UInt32) as Int) != WindowsProcessLayout:WAIT_OBJECT_0 } then {
				Win32Process:TerminateProcess(hProcess: hProc as RawPtr, uExitCode: 1 as UInt32);
				Win32Process:WaitForSingleObject(hHandle: hProc as RawPtr, dwMilliseconds: 50 as UInt32);
			}
			Win32Process:CloseHandle(hObject: hProc as RawPtr);
		}
		Win32Process:closeIfValid(h: Mem:loadI64(ptr: handle, byteOffset: 32));
		Mem:free(ptr: handle);
	}
}
