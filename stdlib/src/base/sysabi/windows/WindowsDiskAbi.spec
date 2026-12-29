#! Package base:sysabi:windows
#! Best-effort Windows [DiskAbi] backed by Win32 `GetLogicalDriveStringsW`,
#! `GetDiskFreeSpaceExW`, `GetVolumeInformationW`, and `DeviceIoControl(IOCTL_DISK_PERFORMANCE)`.
#! Note: should be verified natively on Windows.

Class of DiskAbi is WindowsDiskAbi{
	replace [String] is namespace: ['base', 'sysabi', 'windows'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'sys', [CStructBuf, as DynLib(), as Mem()]],
		['base', 'sysabi', 'interfaces', DiskAbi]
	];

	held Int is fnTable: WindowsDiskAbi():buildFnTable();

	Function of Int is buildFnTable(){
		local Int is k32: DynLib:open(path: 'kernel32.dll');
		if { k32 == 0 } then { return 0; }
		local Int is t: Mem:alloc(bytes: 48);
		if { t == 0 } then { return 0; }
		Mem:storeI64(ptr: t, byteOffset: 0, val: DynLib:sym(handle: k32, name: 'GetLogicalDriveStringsW'));
		Mem:storeI64(ptr: t, byteOffset: 8, val: DynLib:sym(handle: k32, name: 'GetDiskFreeSpaceExW'));
		Mem:storeI64(ptr: t, byteOffset: 16, val: DynLib:sym(handle: k32, name: 'GetVolumeInformationW'));
		Mem:storeI64(ptr: t, byteOffset: 24, val: DynLib:sym(handle: k32, name: 'CreateFileW'));
		Mem:storeI64(ptr: t, byteOffset: 32, val: DynLib:sym(handle: k32, name: 'DeviceIoControl'));
		Mem:storeI64(ptr: t, byteOffset: 40, val: DynLib:sym(handle: k32, name: 'CloseHandle'));
		return t;
	}

	local Function of Int is fnAt(Int is slot){
		local Int is t: WindowsDiskAbi:fnTable;
		if { t == 0 } then { return 0; }
		return Mem:loadI64(ptr: t, byteOffset: slot * 8);
	}

	replace Function of Int is supportedCapabilities(){
		local Int is mask: 0;
		if { fnAt(slot: 0) != 0 && fnAt(slot: 1) != 0 } then { mask: mask | 1; }
		if { fnAt(slot: 3) != 0 && fnAt(slot: 4) != 0 && fnAt(slot: 5) != 0 } then { mask: mask | 2; }
		return mask;
	}

	local Function of Int is writeOutput(String is text, Int is outBuf, Int is outCap){
		local Int is len: text:byteLength();
		if { len >= outCap } then { return -(len + 1); }
		if { outBuf != 0 && outCap > 0 } then {
			local Int is i: 0;
			while { i < len } {
				Mem:storeByte(ptr: outBuf, byteOffset: i, val: text:byteAt(index: i, default: 0));
				i++;
			}
			Mem:storeByte(ptr: outBuf, byteOffset: len, val: 0);
		}
		return len;
	}

	local Function of String is readUtf16Ascii(Int is wPtr, Int is maxChars){
		local Array of String is chars: Array();
		local Int is i: 0;
		while { i < maxChars } {
			local Int is lo: Mem:loadByte(ptr: wPtr, byteOffset: i * 2);
			local Int is hi: Mem:loadByte(ptr: wPtr, byteOffset: i * 2 + 1);
			local Int is ch: lo | (hi << 8);
			if { ch == 0 } then { breakLoop(); }
			chars:add(item: String:fromCodePoint(code: ch));
			i++;
		}
		return chars:join(separator: '');
	}

	replace Function of Int is listPartitions(Int is outBuf, Int is outCap){
		local Int is fnDrives: fnAt(slot: 0);
		local Int is fnSpace: fnAt(slot: 1);
		local Int is fnVol: fnAt(slot: 2);
		if { fnDrives == 0 || fnSpace == 0 } then { return 0; }
		local Int is bufChars: 512;
		local Int is buf: Mem:alloc(bytes: bufChars * 2);
		if { buf == 0 } then { return 0; }
		local Int is nChars: DynLib:callI32(fnDrives, bufChars, buf as RawPtr);
		local CStructBuf is availBox: (bytes: 8);
		local CStructBuf is totalBox: (bytes: 8);
		local CStructBuf is freeBox: (bytes: 8);
		local Int is fsBuf: Mem:alloc(bytes: 64);
		local String is out: '';
		local Int is pos: 0;
		while { pos < nChars } {
			local Int is wPtr: buf + pos * 2;
			local Int is ch0: Mem:loadByte(ptr: wPtr, byteOffset: 0);
			if { ch0 == 0 } then { breakLoop(); }
			local String is root: readUtf16Ascii(wPtr: wPtr, maxChars: 64);
			if { availBox:addr() != 0 && totalBox:addr() != 0 && freeBox:addr() != 0 } then {
				local Int is ok: DynLib:callI32(fnSpace, wPtr as RawPtr, availBox:addr() as RawPtr, totalBox:addr() as RawPtr, freeBox:addr() as RawPtr);
				if { ok != 0 } then {
					local Int is total: totalBox:getI64(offset: 0);
					local Int is free: freeBox:getI64(offset: 0);
					local Int is avail: availBox:getI64(offset: 0);
					local String is fsType: '';
					if { fnVol != 0 && fsBuf != 0 } then {
						Mem:storeI32(ptr: fsBuf, byteOffset: 0, val: 0);
						local Int is vok: DynLib:callI32(fnVol, wPtr as RawPtr, 0 as RawPtr, 0, 0 as RawPtr, 0 as RawPtr, 0 as RawPtr, fsBuf as RawPtr, 32);
						if { vok != 0 } then {
							fsType: readUtf16Ascii(wPtr: fsBuf, maxChars: 31);
						}
					}
					if { total > 0 } then {
						local Int is used: total - free;
						if { used < 0 } then { used: 0; }
						out: "{{out}}{{root}}\t{{root}}\t{{fsType}}\t{{total}}\t{{used}}\t{{avail}}\n";
					}
				}
			}
			pos: pos + root:length() + 1;
		}
		if { fsBuf != 0 } then { Mem:free(ptr: fsBuf); }
		availBox:free();
		totalBox:free();
		freeBox:free();
		Mem:free(ptr: buf);
		return writeOutput(text: out, outBuf: outBuf, outCap: outCap);
	}

	local Function of Int is allocWidePath(String is s){
		local Int is n: s:length();
		local Int is buf: Mem:alloc(bytes: (n + 1) * 2);
		if { buf == 0 } then { return 0; }
		local Int is i: 0;
		while { i < n } {
			local Int is ch: s:byteAt(index: i, default: 0);
			Mem:storeByte(ptr: buf, byteOffset: i * 2, val: ch);
			Mem:storeByte(ptr: buf, byteOffset: i * 2 + 1, val: 0);
			i++;
		}
		Mem:storeByte(ptr: buf, byteOffset: n * 2, val: 0);
		Mem:storeByte(ptr: buf, byteOffset: n * 2 + 1, val: 0);
		return buf;
	}

	local Function of String is readDeviceIoLine(
		Int is fnCreate,
		Int is fnIoctl,
		Int is fnClose,
		CStructBuf is perf,
		CStructBuf is bytesRet,
		String is winPath,
		String is label
	){
		local Int is wPath: allocWidePath(s: winPath);
		if { wPath == 0 } then { return ''; }
		# dwDesiredAccess=0, FILE_SHARE_READ|WRITE=3, OPEN_EXISTING=3
		local Int is h: DynLib:callPtr(fnCreate, wPath as RawPtr, 0, 3, 0 as RawPtr, 3, 0, 0 as RawPtr) as Int;
		Mem:free(ptr: wPath);
		if { h == 0 || h == -1 } then { return ''; }
		local String is line: '';
		if { perf:addr() != 0 && bytesRet:addr() != 0 } then {
			local Int is ok: DynLib:callI32(fnIoctl, h as RawPtr, 458784, 0 as RawPtr, 0, perf:addr() as RawPtr, 128, bytesRet:addr() as RawPtr, 0 as RawPtr);
			if { ok != 0 } then {
				# DISK_PERFORMANCE: BytesRead @ 0, BytesWritten @ 8, ReadTime @ 16, WriteTime @ 24,
				# ReadCount @ 40 (u32), WriteCount @ 44 (u32). Times are in 100ns units.
				local Int is readBytes: perf:getI64(offset: 0);
				local Int is writeBytes: perf:getI64(offset: 8);
				local Int is ioMs: (perf:getI64(offset: 16) + perf:getI64(offset: 24)) / 10000;
				local Int is reads: perf:getU32(offset: 40);
				local Int is writes: perf:getU32(offset: 44);
				if { reads > 0 || writes > 0 } then {
					line: "{{label}}\t{{reads}}\t{{writes}}\t{{readBytes}}\t{{writeBytes}}\t{{ioMs}}\n";
				}
			}
		}
		DynLib:callI32(fnClose, h as RawPtr);
		return line;
	}

	## Queries per-volume I/O counters via `IOCTL_DISK_PERFORMANCE` (0x00070020) for logical drives
	## so device keys match `listPartitions`, falling back to `PhysicalDrive0..7` when none match.
	replace Function of Int is listDiskIo(Int is outBuf, Int is outCap){
		local Int is fnDrives: fnAt(slot: 0);
		local Int is fnCreate: fnAt(slot: 3);
		local Int is fnIoctl: fnAt(slot: 4);
		local Int is fnClose: fnAt(slot: 5);
		if { fnCreate == 0 || fnIoctl == 0 || fnClose == 0 } then { return 0; }
		local CStructBuf is perf: (bytes: 128);
		local CStructBuf is bytesRet: (bytes: 8);
		local String is out: '';
		if { fnDrives != 0 } then {
			local Int is bufChars: 512;
			local Int is buf: Mem:alloc(bytes: bufChars * 2);
			if { buf != 0 } then {
				local Int is nChars: DynLib:callI32(fnDrives, bufChars, buf as RawPtr);
				local Int is pos: 0;
				while { pos < nChars } {
					local Int is wPtr: buf + pos * 2;
					if { Mem:loadByte(ptr: wPtr, byteOffset: 0) == 0 } then { breakLoop(); }
					local String is root: readUtf16Ascii(wPtr: wPtr, maxChars: 64);
					if { root:length() >= 2 } then {
						local String is vol: root:substring(start: 0, end: 2);
						local String is entry: readDeviceIoLine(
							fnCreate: fnCreate, fnIoctl: fnIoctl, fnClose: fnClose,
							perf: perf, bytesRet: bytesRet, winPath: "\\\\.\\{{vol}}", label: root
						);
						if { entry:length() > 0 } then { out: "{{out}}{{entry}}"; }
					}
					pos: pos + root:length() + 1;
				}
				Mem:free(ptr: buf);
			}
		}
		if { out:length() == 0 } then {
			local Int is idx: 0;
			while { idx < 8 } {
				local String is entry: readDeviceIoLine(
					fnCreate: fnCreate, fnIoctl: fnIoctl, fnClose: fnClose,
					perf: perf, bytesRet: bytesRet, winPath: "\\\\.\\PhysicalDrive{{idx}}", label: "PhysicalDrive{{idx}}"
				);
				if { entry:length() > 0 } then { out: "{{out}}{{entry}}"; }
				idx++;
			}
		}
		bytesRet:free();
		perf:free();
		return writeOutput(text: out, outBuf: outBuf, outCap: outCap);
	}
}
