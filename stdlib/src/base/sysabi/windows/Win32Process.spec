#! Package base:sysabi:windows
#! Flat C-ABI extern declarations and shared Win32 helpers for Windows process, pipe, and ConPTY providers.

Class is Win32Process{
	replace [String] is namespace: ['base', 'sysabi', 'windows'];

	held [String] is linkLibs: ['psapi'];

	merge [[String]] is using: [
		['base', 'sys', [as DynLib(), as Mem()]],
		['base', 'sysabi', 'windows', WindowsProcessLayout]
	];

	# --- Win32 kernel32 / psapi / UCRT flat C-ABI externs ---
	held Function of Int32 is CreateProcessW(
		RawPtr is lpApplicationName,
		RawPtr is lpCommandLine,
		RawPtr is lpProcessAttributes,
		RawPtr is lpThreadAttributes,
		Int32 is bInheritHandles,
		UInt32 is dwCreationFlags,
		RawPtr is lpEnvironment,
		RawPtr is lpCurrentDirectory,
		RawPtr is lpStartupInfo,
		RawPtr is lpProcessInformation
	);
	held Function of UInt32 is WaitForSingleObject(RawPtr is hHandle, UInt32 is dwMilliseconds);
	held Function of Int32 is GetExitCodeProcess(RawPtr is hProcess, RawPtr is lpExitCode);
	held Function of Int32 is GetProcessTimes(
		RawPtr is hProcess,
		RawPtr is lpCreationTime,
		RawPtr is lpExitTime,
		RawPtr is lpKernelTime,
		RawPtr is lpUserTime
	);
	held Function of Int32 is GetProcessMemoryInfo(RawPtr is hProcess, RawPtr is ppsmemCounters, UInt32 is cb);
	held Function of RawPtr is OpenProcess(UInt32 is dwDesiredAccess, Int32 is bInheritHandle, UInt32 is dwProcessId);
	held Function of UInt32 is GetProcessId(RawPtr is hProcess);
	held Function of Int32 is TerminateProcess(RawPtr is hProcess, UInt32 is uExitCode);
	held Function of Int32 is CloseHandle(RawPtr is hObject);
	held Function of Int32 is CreatePipe(
		RawPtr is hReadPipe,
		RawPtr is hWritePipe,
		RawPtr is lpPipeAttributes,
		UInt32 is nSize
	);
	held Function of Int32 is SetHandleInformation(RawPtr is hObject, UInt32 is dwMask, UInt32 is dwFlags);
	held Function of Int32 is PeekNamedPipe(
		RawPtr is hNamedPipe,
		RawPtr is lpBuffer,
		UInt32 is nBufferSize,
		RawPtr is lpBytesRead,
		RawPtr is lpTotalBytesAvail,
		RawPtr is lpBytesLeftThisMessage
	);
	held Function of Int32 is ReadFile(
		RawPtr is hFile,
		RawPtr is lpBuffer,
		UInt32 is nNumberOfBytesToRead,
		RawPtr is lpNumberOfBytesRead,
		RawPtr is lpOverlapped
	);
	held Function of Int32 is WriteFile(
		RawPtr is hFile,
		RawPtr is lpBuffer,
		UInt32 is nNumberOfBytesToWrite,
		RawPtr is lpNumberOfBytesWritten,
		RawPtr is lpOverlapped
	);
	held Function of UInt32 is GetLastError();
	held Function of RawPtr is GetStdHandle(UInt32 is nStdHandle);
	held Function of RawPtr is GetConsoleWindow();
	held Function of Int32 is QueryPerformanceFrequency(RawPtr is lpFrequency);
	held Function of Int32 is QueryPerformanceCounter(RawPtr is lpPerformanceCount);
	held Function of RawPtr is CreateToolhelp32Snapshot(UInt32 is dwFlags, UInt32 is th32ProcessID);
	held Function of Int32 is Process32FirstW(RawPtr is hSnapshot, RawPtr is lppe);
	held Function of Int32 is Process32NextW(RawPtr is hSnapshot, RawPtr is lppe);
	held Function of Int32 is MultiByteToWideChar(
		UInt32 is codePage,
		UInt32 is dwFlags,
		RawPtr is lpMultiByteStr,
		Int32 is cbMultiByte,
		RawPtr is lpWideCharStr,
		Int32 is cchWideChar
	);
	held Function of Int32 is system(RawPtr is command);
	held Function of RawPtr is getenv(RawPtr is name);

	# --- Shared helpers ---

	## True when [h] is a non-null, non-INVALID_HANDLE_VALUE Win32 handle.
	held Function of Boolean is isValidHandle(Int is h){
		return h != 0 && h != -1;
	}

	## Closes [h] if valid.
	held Function is closeIfValid(Int is h){
		if { Win32Process:isValidHandle(h: h) } then {
			Win32Process:CloseHandle(hObject: h as RawPtr);
		}
	}

	## Converts a 64-bit Win32 FILETIME struct at [ftAddr] to 100ns ticks.
	held Function of Int is filetimeTicks(Int is ftAddr){
		local Int is lo: Mem:loadU32(ptr: ftAddr, byteOffset: WindowsProcessLayout:OFF_FILETIME_DWLOWDATETIME);
		local Int is hi: Mem:loadU32(ptr: ftAddr, byteOffset: WindowsProcessLayout:OFF_FILETIME_DWHIGHDATETIME);
		return (hi << 32) | lo;
	}

	## Converts UTF-8 C string at [utf8Cstr] to a newly allocated null-terminated UTF-16LE buffer.
	## Caller must free the returned address with `Mem:free()`.
	held Function of Int is utf8ToWide(Int is utf8Cstr){
		if { utf8Cstr == 0 } then { return 0; }
		local Int is cp: WindowsProcessLayout:CP_UTF8;
		local Int32 is needed: Win32Process:MultiByteToWideChar(
			codePage: (cp & 4294967295) as UInt32,
			dwFlags: 0 as UInt32,
			lpMultiByteStr: utf8Cstr as RawPtr,
			cbMultiByte: -1 as Int32,
			lpWideCharStr: 0 as RawPtr,
			cchWideChar: 0 as Int32
		);
		local Int is n: needed as Int;
		if { n <= 0 } then { return 0; }
		local Int is wbuf: Mem:alloc(bytes: n * 2);
		if { wbuf == 0 } then { return 0; }
		local Int32 is written: Win32Process:MultiByteToWideChar(
			codePage: (cp & 4294967295) as UInt32,
			dwFlags: 0 as UInt32,
			lpMultiByteStr: utf8Cstr as RawPtr,
			cbMultiByte: -1 as Int32,
			lpWideCharStr: wbuf as RawPtr,
			cchWideChar: (n & 2147483647) as Int32
		);
		if { (written as Int) <= 0 } then {
			Mem:free(ptr: wbuf);
			return 0;
		}
		return wbuf;
	}

	## Builds a Windows CommandLineToArgvW-compatible UTF-8 command line buffer.
	## Caller must free the returned address with `Mem:free()`.
	held Function of Int is buildCmdLine(Int is cmdCstr, Int is argvAddr, Int is nargs){
		if { cmdCstr == 0 } then { return 0; }
		local Int is n: if({ nargs > 0 && argvAddr != 0 }, { nargs }, { 0 });
		local Int is cmdLen: Mem:cstrLen(cstrAddr: cmdCstr);
		local Int is totalLen: cmdLen * 2 + 4;
		local Int is i: 0;
		while { i < n } {
			local Int is a: Mem:loadI64(ptr: argvAddr, byteOffset: i * 8);
			if { a != 0 } then {
				totalLen: totalLen + Mem:cstrLen(cstrAddr: a) * 2 + 4;
			} else {
				totalLen: totalLen + 4;
			}
			i++;
		}
		local Int is buf: Mem:alloc(bytes: totalLen + 1);
		if { buf == 0 } then { return 0; }
		local Int is w: 0;
		local Boolean is cmdQuote: false;
		local Int is k: 0;
		while { k < cmdLen && !cmdQuote } {
			local Int is cb: Mem:loadByte(ptr: cmdCstr, byteOffset: k);
			if { cb == 32 || cb == 9 || cb == 34 } then { cmdQuote: true; }
			k++;
		}
		if { cmdQuote } then {
			Mem:storeByte(ptr: buf, byteOffset: w, val: 34);
			w++;
		}
		Mem:copy(dst: buf + w, src: cmdCstr, bytes: cmdLen);
		w: w + cmdLen;
		if { cmdQuote } then {
			Mem:storeByte(ptr: buf, byteOffset: w, val: 34);
			w++;
		}
		i: 0;
		while { i < n } {
			local Int is a: Mem:loadI64(ptr: argvAddr, byteOffset: i * 8);
			local Int is aLen: if({ a != 0 }, { Mem:cstrLen(cstrAddr: a) }, { 0 });
			Mem:storeByte(ptr: buf, byteOffset: w, val: 32);
			w++;
			local Boolean is needsQuote: aLen == 0;
			k: 0;
			while { k < aLen && !needsQuote } {
				local Int is b: Mem:loadByte(ptr: a, byteOffset: k);
				if { b == 32 || b == 9 || b == 10 || b == 11 || b == 34 } then { needsQuote: true; }
				k++;
			}
			if { !needsQuote } then {
				if { aLen > 0 } then {
					Mem:copy(dst: buf + w, src: a, bytes: aLen);
					w: w + aLen;
				}
			} else {
				Mem:storeByte(ptr: buf, byteOffset: w, val: 34);
				w++;
				local Int is slashes: 0;
				k: 0;
				while { k < aLen } {
					local Int is b: Mem:loadByte(ptr: a, byteOffset: k);
					if { b == 92 } then {
						slashes++;
					} else if { b == 34 } then {
						local Int is s: 0;
						while { s < slashes * 2 + 1 } {
							Mem:storeByte(ptr: buf, byteOffset: w, val: 92);
							w++;
							s++;
						}
						Mem:storeByte(ptr: buf, byteOffset: w, val: 34);
						w++;
						slashes: 0;
					} else {
						local Int is s: 0;
						while { s < slashes } {
							Mem:storeByte(ptr: buf, byteOffset: w, val: 92);
							w++;
							s++;
						}
						Mem:storeByte(ptr: buf, byteOffset: w, val: b);
						w++;
						slashes: 0;
					}
					k++;
				}
				local Int is s: 0;
				while { s < slashes * 2 } {
					Mem:storeByte(ptr: buf, byteOffset: w, val: 92);
					w++;
					s++;
				}
				Mem:storeByte(ptr: buf, byteOffset: w, val: 34);
				w++;
			}
			i++;
		}
		Mem:storeByte(ptr: buf, byteOffset: w, val: 0);
		return buf;
	}

	## Non-blocking read from Win32 pipe [pipeH] using `PeekNamedPipe` + `ReadFile`.
	## Stores `0` to [aliveAddr] if the pipe closes or [procH] has exited.
	held Function of Int is pipeReadNb(Int is pipeH, Int is procH, Int is bufAddr, Int is maxLen, Int is aliveAddr){
		if { !Win32Process:isValidHandle(h: pipeH) || bufAddr == 0 || maxLen <= 0 } then { return -1; }
		local Int is availBox: Mem:alloc(bytes: 8);
		if { availBox == 0 } then { return -1; }
		Mem:storeI32(ptr: availBox, byteOffset: 0, val: 0);
		Mem:storeI32(ptr: availBox, byteOffset: 4, val: 0);
		local Int32 is peekOk: Win32Process:PeekNamedPipe(
			hNamedPipe: pipeH as RawPtr,
			lpBuffer: 0 as RawPtr,
			nBufferSize: 0 as UInt32,
			lpBytesRead: 0 as RawPtr,
			lpTotalBytesAvail: availBox as RawPtr,
			lpBytesLeftThisMessage: 0 as RawPtr
		);
		if { (peekOk as Int) == 0 } then {
			local Int is err: Win32Process:GetLastError() as Int;
			Mem:free(ptr: availBox);
			if { err == WindowsProcessLayout:ERROR_BROKEN_PIPE || err == WindowsProcessLayout:ERROR_INVALID_HANDLE } then {
				if { aliveAddr != 0 } then { Mem:storeI32(ptr: aliveAddr, byteOffset: 0, val: 0); }
				return -1;
			}
			return 0;
		}
		local Int is avail: Mem:loadU32(ptr: availBox, byteOffset: 0);
		if { avail == 0 } then {
			Mem:free(ptr: availBox);
			if { Win32Process:isValidHandle(h: procH) } then {
				local Int is wr: Win32Process:WaitForSingleObject(hHandle: procH as RawPtr, dwMilliseconds: 0 as UInt32) as Int;
				if { wr == WindowsProcessLayout:WAIT_OBJECT_0 && aliveAddr != 0 } then {
					Mem:storeI32(ptr: aliveAddr, byteOffset: 0, val: 0);
				}
			}
			return 0;
		}
		local Int is toRead: if({ avail < maxLen }, { avail }, { maxLen });
		local Int32 is readOk: Win32Process:ReadFile(
			hFile: pipeH as RawPtr,
			lpBuffer: bufAddr as RawPtr,
			nNumberOfBytesToRead: (toRead & 4294967295) as UInt32,
			lpNumberOfBytesRead: (availBox + 4) as RawPtr,
			lpOverlapped: 0 as RawPtr
		);
		local Int is nread: Mem:loadU32(ptr: availBox, byteOffset: 4);
		Mem:free(ptr: availBox);
		if { (readOk as Int) == 0 } then {
			local Int is err: Win32Process:GetLastError() as Int;
			if { err == WindowsProcessLayout:ERROR_BROKEN_PIPE && aliveAddr != 0 } then {
				Mem:storeI32(ptr: aliveAddr, byteOffset: 0, val: 0);
			}
			return -1;
		}
		if { nread == 0 } then {
			if { aliveAddr != 0 } then { Mem:storeI32(ptr: aliveAddr, byteOffset: 0, val: 0); }
			return -1;
		}
		return nread;
	}

	held Function of RawPtr is GetModuleHandleW(RawPtr is lpModuleName);
	held Function of RawPtr is GetProcAddress(RawPtr is hModule, RawPtr is lpProcName);
}
