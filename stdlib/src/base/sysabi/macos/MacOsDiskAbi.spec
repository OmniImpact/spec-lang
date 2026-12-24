#! Package base:sysabi:macos
#! Best-effort macOS [DiskAbi] backed by `getfsstat` from `libSystem.B.dylib`.
#! Note: `struct statfs` offsets should be verified natively on macOS.

Class of DiskAbi is MacOsDiskAbi{
	replace [String] is namespace: ['base', 'sysabi', 'macos'];

	merge [[String]] is using: [
		['base', 'sys', [as DynLib(), as Mem()]],
		['base', 'sysabi', 'interfaces', DiskAbi],
		['base', 'sysabi', 'macos', MacOsLibcProcess]
	];

	replace Function of Int is supportedCapabilities(){
		local MacOsLibcProcess is lc: ();
		if { !lc:load() || lc:hLibc == 0 } then { return 0; }
		if { DynLib:sym(handle: lc:hLibc, name: 'getfsstat') == 0 } then { return 0; }
		return 1;
	}

	local Function of String is readCStrAt(Int is addr, Int is maxLen){
		local Int is len: 0;
		while { len < maxLen && Mem:loadByte(ptr: addr, byteOffset: len) != 0 } {
			len++;
		}
		if { len == 0 } then { return ''; }
		return Mem:strFromBytes(srcAddr: addr, len: len);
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

	## Best-effort macOS partition enumeration via `getfsstat(..., MNT_NOWAIT)`.
	## Darwin 64-bit `struct statfs` (sizeof = 2168):
	## f_bsize @ 0 (u32), f_blocks @ 8 (u64), f_bfree @ 16 (u64), f_bavail @ 24 (u64),
	## f_fstypename @ 72 (char[16]), f_mntonname @ 88 (char[1024]), f_mntfromname @ 1112 (char[1024]).
	replace Function of Int is listPartitions(Int is outBuf, Int is outCap){
		local MacOsLibcProcess is lc: ();
		if { !lc:load() || lc:hLibc == 0 } then { return 0; }
		local Int is fnGetFsStat: DynLib:sym(handle: lc:hLibc, name: 'getfsstat');
		if { fnGetFsStat == 0 } then { return 0; }
		# MNT_NOWAIT = 2
		local Int is count: DynLib:callI32(fnGetFsStat, 0 as RawPtr, 0, 2);
		if { count <= 0 } then { return 0; }
		local Int is entrySz: 2168;
		local Int is bufSz: count * entrySz;
		local Int is buf: Mem:alloc(bytes: bufSz);
		if { buf == 0 } then { return 0; }
		local Int is got: DynLib:callI32(fnGetFsStat, buf as RawPtr, bufSz, 2);
		local String is out: '';
		local Int is i: 0;
		while { i < got } {
			local Int is base: buf + i * entrySz;
			local Int is bSize: Mem:loadU32(ptr: base, byteOffset: 0);
			local Int is blocks: Mem:loadI64(ptr: base, byteOffset: 8);
			local Int is bFree: Mem:loadI64(ptr: base, byteOffset: 16);
			local Int is bAvail: Mem:loadI64(ptr: base, byteOffset: 24);
			local String is fsType: readCStrAt(addr: base + 72, maxLen: 16);
			local String is mount: readCStrAt(addr: base + 88, maxLen: 1024);
			local String is dev: readCStrAt(addr: base + 1112, maxLen: 1024);
			local Int is total: blocks * bSize;
			if { total > 0 && dev:startsWith(prefix: '/dev/') && fsType != 'devfs' && fsType != 'autofs' } then {
				local Int is used: (blocks - bFree) * bSize;
				local Int is avail: bAvail * bSize;
				if { used < 0 } then { used: 0; }
				if { avail < 0 } then { avail: 0; }
				out: "{{out}}{{dev}}\t{{mount}}\t{{fsType}}\t{{total}}\t{{used}}\t{{avail}}\n";
			}
			i++;
		}
		Mem:free(ptr: buf);
		return writeOutput(text: out, outBuf: outBuf, outCap: outCap);
	}

	## Block-device I/O via IOKit is not yet implemented on macOS (`CAP_IO` unset).
	replace Function of Int is listDiskIo(Int is _outBuf, Int is _outCap){
		return 0;
	}
}
