#! Package base:sysabi:windows
#! Pure-Spec Windows [ProcessPipeAbi] backed by Win32 `CreatePipe` + `CreateProcessW`
#! and non-blocking `PeekNamedPipe` / `ReadFile` / `WriteFile`.

Class of ProcessPipeAbi is WindowsProcessPipeAbi{
	replace [String] is namespace: ['base', 'sysabi', 'windows'];

	merge [[String]] is using: [
		['base', 'sys', [CStructBuf, as Mem()]],
		['base', 'sysabi', 'interfaces', ProcessPipeAbi],
		['base', 'sysabi', 'windows', [Win32Process, WindowsProcessLayout]]
	];

	# Handle layout (48 bytes):
	#   0: in_write (i64 HANDLE)
	#   8: out_read (i64 HANDLE)
	#  16: err_read (i64 HANDLE)
	#  24: h_process (i64 HANDLE)
	#  32: h_thread (i64 HANDLE)
	#  40: alive (i32)
	#  44: exit_code (i32)
	local Function of Int is createPipePair(Int is readOut, Int is writeOut, Int is saAddr){
		return Win32Process:CreatePipe(
			hReadPipe: readOut as RawPtr,
			hWritePipe: writeOut as RawPtr,
			lpPipeAttributes: saAddr as RawPtr,
			nSize: 0 as UInt32
		) as Int;
	}

	replace Function of Int is spawn(Int is cmdCstr, Int is argvAddr, Int is nargs, Int is cwdCstr){
		if { cmdCstr == 0 || Mem:loadByte(ptr: cmdCstr, byteOffset: 0) == 0 } then { return 0; }
		local CStructBuf is sa: (bytes: WindowsProcessLayout:SIZE_SECURITY_ATTRIBUTES);
		local CStructBuf is pipes: (bytes: 48);
		if { sa:addr() == 0 || pipes:addr() == 0 } then { return 0; }
		Mem:storeI32(ptr: sa:addr(), byteOffset: WindowsProcessLayout:OFF_SECURITY_ATTRIBUTES_NLENGTH, val: WindowsProcessLayout:SIZE_SECURITY_ATTRIBUTES);
		Mem:storeI32(ptr: sa:addr(), byteOffset: WindowsProcessLayout:OFF_SECURITY_ATTRIBUTES_BINHERITHANDLE, val: 1);

		local Int is pAddr: pipes:addr();
		if { createPipePair(readOut: pAddr, writeOut: pAddr + 8, saAddr: sa:addr()) == 0 } then { return 0; }
		if { createPipePair(readOut: pAddr + 16, writeOut: pAddr + 24, saAddr: sa:addr()) == 0 } then {
			Win32Process:closeIfValid(h: Mem:loadI64(ptr: pAddr, byteOffset: 0));
			Win32Process:closeIfValid(h: Mem:loadI64(ptr: pAddr, byteOffset: 8));
			return 0;
		}
		if { createPipePair(readOut: pAddr + 32, writeOut: pAddr + 40, saAddr: sa:addr()) == 0 } then {
			Win32Process:closeIfValid(h: Mem:loadI64(ptr: pAddr, byteOffset: 0));
			Win32Process:closeIfValid(h: Mem:loadI64(ptr: pAddr, byteOffset: 8));
			Win32Process:closeIfValid(h: Mem:loadI64(ptr: pAddr, byteOffset: 16));
			Win32Process:closeIfValid(h: Mem:loadI64(ptr: pAddr, byteOffset: 24));
			return 0;
		}

		local Int is inRead: Mem:loadI64(ptr: pAddr, byteOffset: 0);
		local Int is inWrite: Mem:loadI64(ptr: pAddr, byteOffset: 8);
		local Int is outRead: Mem:loadI64(ptr: pAddr, byteOffset: 16);
		local Int is outWrite: Mem:loadI64(ptr: pAddr, byteOffset: 24);
		local Int is errRead: Mem:loadI64(ptr: pAddr, byteOffset: 32);
		local Int is errWrite: Mem:loadI64(ptr: pAddr, byteOffset: 40);

		local UInt32 is inhMask: (WindowsProcessLayout:HANDLE_FLAG_INHERIT & 4294967295) as UInt32;
		Win32Process:SetHandleInformation(hObject: inWrite as RawPtr, dwMask: inhMask, dwFlags: 0 as UInt32);
		Win32Process:SetHandleInformation(hObject: outRead as RawPtr, dwMask: inhMask, dwFlags: 0 as UInt32);
		Win32Process:SetHandleInformation(hObject: errRead as RawPtr, dwMask: inhMask, dwFlags: 0 as UInt32);

		local Int is cmdLine: Win32Process:buildCmdLine(cmdCstr: cmdCstr, argvAddr: argvAddr, nargs: nargs);
		local Int is wcmd: Win32Process:utf8ToWide(utf8Cstr: cmdLine);
		local Int is wcwd: if({ cwdCstr != 0 && Mem:loadByte(ptr: cwdCstr, byteOffset: 0) != 0 }, { Win32Process:utf8ToWide(utf8Cstr: cwdCstr) }, { 0 });
		if { cmdLine != 0 } then { Mem:free(ptr: cmdLine); }
		if { wcmd == 0 } then {
			if { wcwd != 0 } then { Mem:free(ptr: wcwd); }
			Win32Process:closeIfValid(h: inRead);
			Win32Process:closeIfValid(h: inWrite);
			Win32Process:closeIfValid(h: outRead);
			Win32Process:closeIfValid(h: outWrite);
			Win32Process:closeIfValid(h: errRead);
			Win32Process:closeIfValid(h: errWrite);
			return 0;
		}

		local CStructBuf is si: (bytes: WindowsProcessLayout:SIZE_STARTUPINFOW);
		local CStructBuf is pi: (bytes: WindowsProcessLayout:SIZE_PROCESS_INFORMATION);
		local Int is ok: 0;
		if { si:addr() != 0 && pi:addr() != 0 } then {
			Mem:storeI32(ptr: si:addr(), byteOffset: WindowsProcessLayout:OFF_STARTUPINFOW_CB, val: WindowsProcessLayout:SIZE_STARTUPINFOW);
			Mem:storeI32(ptr: si:addr(), byteOffset: WindowsProcessLayout:OFF_STARTUPINFOW_DWFLAGS, val: WindowsProcessLayout:STARTF_USESTDHANDLES);
			Mem:storeI64(ptr: si:addr(), byteOffset: WindowsProcessLayout:OFF_STARTUPINFOW_HSTDINPUT, val: inRead);
			Mem:storeI64(ptr: si:addr(), byteOffset: WindowsProcessLayout:OFF_STARTUPINFOW_HSTDOUTPUT, val: outWrite);
			Mem:storeI64(ptr: si:addr(), byteOffset: WindowsProcessLayout:OFF_STARTUPINFOW_HSTDERROR, val: errWrite);
			ok: Win32Process:CreateProcessW(
				lpApplicationName: 0 as RawPtr,
				lpCommandLine: wcmd as RawPtr,
				lpProcessAttributes: 0 as RawPtr,
				lpThreadAttributes: 0 as RawPtr,
				bInheritHandles: 1 as Int32,
				dwCreationFlags: WindowsProcessLayout:CREATE_NO_WINDOW as UInt32,
				lpEnvironment: 0 as RawPtr,
				lpCurrentDirectory: wcwd as RawPtr,
				lpStartupInfo: si:addr() as RawPtr,
				lpProcessInformation: pi:addr() as RawPtr
			) as Int;
		}
		Mem:free(ptr: wcmd);
		if { wcwd != 0 } then { Mem:free(ptr: wcwd); }
		Win32Process:closeIfValid(h: inRead);
		Win32Process:closeIfValid(h: outWrite);
		Win32Process:closeIfValid(h: errWrite);

		if { ok == 0 } then {
			Win32Process:closeIfValid(h: inWrite);
			Win32Process:closeIfValid(h: outRead);
			Win32Process:closeIfValid(h: errRead);
			return 0;
		}

		local Int is hProc: Mem:loadI64(ptr: pi:addr(), byteOffset: WindowsProcessLayout:OFF_PROCESS_INFORMATION_HPROCESS);
		local Int is hThr: Mem:loadI64(ptr: pi:addr(), byteOffset: WindowsProcessLayout:OFF_PROCESS_INFORMATION_HTHREAD);
		local Int is h: Mem:alloc(bytes: 48);
		if { h == 0 } then {
			Win32Process:TerminateProcess(hProcess: hProc as RawPtr, uExitCode: 1 as UInt32);
			Win32Process:closeIfValid(h: hProc);
			Win32Process:closeIfValid(h: hThr);
			Win32Process:closeIfValid(h: inWrite);
			Win32Process:closeIfValid(h: outRead);
			Win32Process:closeIfValid(h: errRead);
			return 0;
		}
		Mem:storeI64(ptr: h, byteOffset: 0, val: inWrite);
		Mem:storeI64(ptr: h, byteOffset: 8, val: outRead);
		Mem:storeI64(ptr: h, byteOffset: 16, val: errRead);
		Mem:storeI64(ptr: h, byteOffset: 24, val: hProc);
		Mem:storeI64(ptr: h, byteOffset: 32, val: hThr);
		Mem:storeI32(ptr: h, byteOffset: 40, val: 1);
		Mem:storeI32(ptr: h, byteOffset: 44, val: -1);
		return h;
	}

	replace Function of Int is read(Int is handle, Int is bufAddr, Int is maxLen){
		if { handle == 0 } then { return -1; }
		return Win32Process:pipeReadNb(
			pipeH: Mem:loadI64(ptr: handle, byteOffset: 8),
			procH: Mem:loadI64(ptr: handle, byteOffset: 24),
			bufAddr: bufAddr,
			maxLen: maxLen,
			aliveAddr: handle + 40
		);
	}

	replace Function of Int is readErr(Int is handle, Int is bufAddr, Int is maxLen){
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
		local Int is inWrite: Mem:loadI64(ptr: handle, byteOffset: 0);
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
		Win32Process:closeIfValid(h: Mem:loadI64(ptr: handle, byteOffset: 0));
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
