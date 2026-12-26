#! Package base:sysabi:windows
#! Pure-Spec Windows implementation of [IpcAbi] backed by UTF-16 Win32 named pipes
#! (`CreateNamedPipeW` / `ConnectNamedPipe` / `CreateFileW`, `maxInstances = 1`, `PIPE_REJECT_REMOTE_CLIENTS`).

Class of IpcAbi is WindowsIpcAbi{
	replace [String] is namespace: ['base', 'sysabi', 'windows'];

	merge [[String]] is using: [
		['base', 'sys', [CStructBuf, as Mem()]],
		['base', 'sysabi', 'interfaces', IpcAbi],
		['base', 'sysabi', 'windows', Win32Process]
	];

	local Int is PIPE_ACCESS_DUPLEX: 3;
	local Int is PIPE_TYPE_BYTE: 0;
	local Int is PIPE_READMODE_BYTE: 0;
	local Int is PIPE_NOWAIT: 1;
	local Int is PIPE_REJECT_REMOTE_CLIENTS: 8;
	local Int is GENERIC_READ_WRITE: 0xC0000000;
	local Int is OPEN_EXISTING: 3;
	local Int is ERROR_PIPE_CONNECTED: 535;
	local Int is ERROR_NO_DATA: 232;
	local Int is ERROR_BROKEN_PIPE: 109;
	local Int is ERROR_PIPE_LISTENING: 536;
	local Int is PIPE_BUF_SIZE: 65536;

	held Function of RawPtr is CreateNamedPipeW(
		RawPtr is lpName,
		UInt32 is dwOpenMode,
		UInt32 is dwPipeMode,
		UInt32 is nMaxInstances,
		UInt32 is nOutBufferSize,
		UInt32 is nInBufferSize,
		UInt32 is nDefaultTimeOut,
		RawPtr is lpSecurityAttributes
	);
	held Function of Int32 is ConnectNamedPipe(RawPtr is hNamedPipe, RawPtr is lpOverlapped);
	held Function of Int32 is DisconnectNamedPipe(RawPtr is hNamedPipe);
	held Function of RawPtr is CreateFileW(
		RawPtr is lpFileName,
		UInt32 is dwDesiredAccess,
		UInt32 is dwShareMode,
		RawPtr is lpSecurityAttributes,
		UInt32 is dwCreationDisposition,
		UInt32 is dwFlagsAndAttributes,
		RawPtr is hTemplateFile
	);
	held Function of Int32 is WaitNamedPipeW(RawPtr is lpNamedPipeName, UInt32 is nTimeOut);
	held Function of Int32 is FlushFileBuffers(RawPtr is hFile);
	held Function is Sleep(UInt32 is dwMilliseconds);

	replace Function of Int is listen(Int is nameCstr){
		if { nameCstr == 0 } then { return -1; }
		local Int is wName: Win32Process:utf8ToWide(utf8Cstr: nameCstr);
		if { wName == 0 } then { return -1; }
		local Int is pipeMode: PIPE_TYPE_BYTE | PIPE_READMODE_BYTE | PIPE_NOWAIT | PIPE_REJECT_REMOTE_CLIENTS;
		local RawPtr is h: WindowsIpcAbi:CreateNamedPipeW(
			lpName: wName as RawPtr,
			dwOpenMode: (PIPE_ACCESS_DUPLEX & 4294967295) as UInt32,
			dwPipeMode: (pipeMode & 4294967295) as UInt32,
			nMaxInstances: 1 as UInt32,
			nOutBufferSize: (PIPE_BUF_SIZE & 4294967295) as UInt32,
			nInBufferSize: (PIPE_BUF_SIZE & 4294967295) as UInt32,
			nDefaultTimeOut: 0 as UInt32,
			lpSecurityAttributes: 0 as RawPtr
		);
		Mem:free(ptr: wName);
		local Int is hInt: h as Int;
		if { !Win32Process:isValidHandle(h: hInt) } then { return -1; }
		return hInt;
	}

	replace Function of Int is accept(Int is handle, Int is timeoutMs){
		if { !Win32Process:isValidHandle(h: handle) } then { return -1; }
		local Int is waited: 0;
		local Int is limitMs: if({ timeoutMs >= 0 }, { timeoutMs }, { 600000 });
		local Boolean is done: false;
		while { !done } {
			local Int32 is rc: WindowsIpcAbi:ConnectNamedPipe(hNamedPipe: handle as RawPtr, lpOverlapped: 0 as RawPtr);
			if { (rc as Int) != 0 } then { return handle; }
			local Int is err: Win32Process:GetLastError() as Int;
			if { err == ERROR_PIPE_CONNECTED } then { return handle; }
			if { err != ERROR_PIPE_LISTENING && err != ERROR_NO_DATA } then { return -1; }
			if { waited >= limitMs } then {
				done: true;
			} else {
				WindowsIpcAbi:Sleep(dwMilliseconds: 20 as UInt32);
				waited: waited + 20;
			}
		}
		return 0;
	}

	replace Function of Int is connect(Int is nameCstr, Int is timeoutMs){
		if { nameCstr == 0 } then { return -1; }
		local Int is wName: Win32Process:utf8ToWide(utf8Cstr: nameCstr);
		if { wName == 0 } then { return -1; }
		local Int is limitMs: if({ timeoutMs > 0 }, { timeoutMs }, { 5000 });
		local Int is waited: 0;
		while { waited <= limitMs } {
			local RawPtr is h: WindowsIpcAbi:CreateFileW(
				lpFileName: wName as RawPtr,
				dwDesiredAccess: (GENERIC_READ_WRITE & 4294967295) as UInt32,
				dwShareMode: 0 as UInt32,
				lpSecurityAttributes: 0 as RawPtr,
				dwCreationDisposition: (OPEN_EXISTING & 4294967295) as UInt32,
				dwFlagsAndAttributes: 0 as UInt32,
				hTemplateFile: 0 as RawPtr
			);
			local Int is hInt: h as Int;
			if { Win32Process:isValidHandle(h: hInt) } then {
				Mem:free(ptr: wName);
				return hInt;
			}
			if { waited >= limitMs } then {
				Mem:free(ptr: wName);
				return -1;
			}
			WindowsIpcAbi:WaitNamedPipeW(lpNamedPipeName: wName as RawPtr, nTimeOut: 50 as UInt32);
			WindowsIpcAbi:Sleep(dwMilliseconds: 20 as UInt32);
			waited: waited + 20;
		}
		Mem:free(ptr: wName);
		return -1;
	}

	replace Function of Int is send(Int is handle, Int is dataAddr, Int is len){
		if { !Win32Process:isValidHandle(h: handle) || dataAddr == 0 || len < 0 } then { return -1; }
		if { len == 0 } then { return 0; }
		local CStructBuf is writtenBuf: (bytes: 4);
		local Int32 is ok: Win32Process:WriteFile(
			hFile: handle as RawPtr,
			lpBuffer: dataAddr as RawPtr,
			nNumberOfBytesToWrite: (len & 4294967295) as UInt32,
			lpNumberOfBytesWritten: writtenBuf:addr() as RawPtr,
			lpOverlapped: 0 as RawPtr
		);
		local Int is written: if({ (ok as Int) == 0 }, { -1 }, { Mem:loadU32(ptr: writtenBuf:addr(), byteOffset: 0) });
		writtenBuf:free();
		return written;
	}

	replace Function of Int is recv(Int is handle, Int is dstAddr, Int is maxBytes, Int is timeoutMs){
		if { !Win32Process:isValidHandle(h: handle) || dstAddr == 0 || maxBytes <= 0 } then { return -1; }
		local CStructBuf is availBuf: (bytes: 4);
		local CStructBuf is readBuf: (bytes: 4);
		local Int is waited: 0;
		local Int is limitMs: if({ timeoutMs >= 0 }, { timeoutMs }, { 600000 });
		local Int is result: -2;
		local Boolean is done: false;
		while { !done } {
			Mem:storeI32(ptr: availBuf:addr(), byteOffset: 0, val: 0);
			local Int32 is pkOk: Win32Process:PeekNamedPipe(
				hNamedPipe: handle as RawPtr,
				lpBuffer: 0 as RawPtr,
				nBufferSize: 0 as UInt32,
				lpBytesRead: 0 as RawPtr,
				lpTotalBytesAvail: availBuf:addr() as RawPtr,
				lpBytesLeftThisMessage: 0 as RawPtr
			);
			if { (pkOk as Int) == 0 } then {
				local Int is err: Win32Process:GetLastError() as Int;
				result: if({ err == ERROR_BROKEN_PIPE || err == ERROR_NO_DATA }, { 0 }, { -1 });
				done: true;
			} else {
				local Int is avail: Mem:loadU32(ptr: availBuf:addr(), byteOffset: 0);
				if { avail > 0 } then {
					local Int is toRead: if({ avail < maxBytes }, { avail }, { maxBytes });
					Mem:storeI32(ptr: readBuf:addr(), byteOffset: 0, val: 0);
					local Int32 is rOk: Win32Process:ReadFile(
						hFile: handle as RawPtr,
						lpBuffer: dstAddr as RawPtr,
						nNumberOfBytesToRead: (toRead & 4294967295) as UInt32,
						lpNumberOfBytesRead: readBuf:addr() as RawPtr,
						lpOverlapped: 0 as RawPtr
					);
					if { (rOk as Int) == 0 } then {
						local Int is rErr: Win32Process:GetLastError() as Int;
						result: if({ rErr == ERROR_BROKEN_PIPE || rErr == ERROR_NO_DATA }, { 0 }, { -1 });
					} else {
						result: Mem:loadU32(ptr: readBuf:addr(), byteOffset: 0);
					}
					done: true;
				} else if { waited >= limitMs } then {
					result: -2;
					done: true;
				} else {
					WindowsIpcAbi:Sleep(dwMilliseconds: 10 as UInt32);
					waited: waited + 10;
				}
			}
		}
		availBuf:free();
		readBuf:free();
		return result;
	}

	replace Function of Int is close(Int is handle, Boolean is isServer, Int is nameCstr){
		if { Win32Process:isValidHandle(h: handle) } then {
			if { isServer } then {
				WindowsIpcAbi:FlushFileBuffers(hFile: handle as RawPtr);
				WindowsIpcAbi:DisconnectNamedPipe(hNamedPipe: handle as RawPtr);
			}
			Win32Process:CloseHandle(hObject: handle as RawPtr);
		}
		return 0;
	}
}
