#! Package base:sysabi:macos
#! macOS [DiskAbi] backed by `getfsstat` from `libSystem.B.dylib` and IOKit `IOBlockStorageDriver`.

Class of DiskAbi is MacOsDiskAbi{
	replace [String] is namespace: ['base', 'sysabi', 'macos'];

	merge [[String]] is using: [
		['base', 'sys', [as DynLib(), as Mem()]],
		['base', 'sysabi', 'interfaces', DiskAbi],
		['base', 'sysabi', 'macos', [MacOsIoKit, MacOsLibSystem]]
	];

	replace Function of Int is supportedCapabilities(){
		local Int is caps: 0;
		if { MacOsLibSystem:shared:symInode64(name: 'getfsstat') != 0 } then {
			caps: caps | 1;
		}
		if { MacOsIoKit:shared:ensureLoaded() } then {
			caps: caps | 2;
		}
		return caps;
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
		if { outCap < len + 1 || outBuf == 0 } then { return -(len + 1); }
		times len { (Int is i)
			Mem:storeByte(ptr: outBuf, byteOffset: i, val: text:byteAt(index: i, default: 0));
		}
		Mem:storeByte(ptr: outBuf, byteOffset: len, val: 0);
		return len;
	}

	## macOS partition enumeration via `getfsstat(..., MNT_NOWAIT)`.
	## Darwin 64-bit `struct statfs` (sizeof = 2168, verified on macOS arm64 27.2.0):
	## f_bsize @ 0 (u32), f_blocks @ 8 (u64), f_bfree @ 16 (u64), f_bavail @ 24 (u64),
	## f_fstypename @ 72 (char[16]), f_mntonname @ 88 (char[1024]), f_mntfromname @ 1112 (char[1024]).
	replace Function of Int is listPartitions(Int is outBuf, Int is outCap){
		local Int is fnGetFsStat: MacOsLibSystem:shared:symInode64(name: 'getfsstat');
		if { fnGetFsStat == 0 } then { return writeOutput(text: '', outBuf: outBuf, outCap: outCap); }
		# MNT_NOWAIT = 2
		local Int is count: DynLib:callI32(fnGetFsStat, 0 as RawPtr, 0, 2);
		if { count <= 0 } then { return writeOutput(text: '', outBuf: outBuf, outCap: outCap); }
		local Int is entrySz: 2168;
		local Int is bufSz: count * entrySz;
		local Int is buf: Mem:alloc(bytes: bufSz);
		if { buf == 0 } then { return writeOutput(text: '', outBuf: outBuf, outCap: outCap); }
		local Int is got: DynLib:callI32(fnGetFsStat, buf as RawPtr, bufSz, 2);
		local String is out: '';
		if { got > 0 } then {
			times got { (Int is i)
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
			}
		}
		Mem:free(ptr: buf);
		return writeOutput(text: out, outBuf: outBuf, outCap: outCap);
	}

	## Enumerates physical block-device I/O counters via IOKit `IOBlockStorageDriver`.
	replace Function of Int is listDiskIo(Int is outBuf, Int is outCap){
		local MacOsIoKit is io: MacOsIoKit:shared;
		local Int is it: io:matchingServices(className: 'IOBlockStorageDriver');
		if { it == 0 } then { return writeOutput(text: '', outBuf: outBuf, outCap: outCap); }
		local String is out: '';
		local Int is svc: io:next(iterator: it);
		while { svc != 0 } {
			local String is bsdName: '';
			local Int is child: io:firstChild(entry: svc);
			if { child != 0 } then {
				local Int is bsdRef: io:createProperty(entry: child, key: 'BSD Name');
				if { bsdRef != 0 } then {
					bsdName: io:asString(ref: bsdRef):trim();
					io:release(ref: bsdRef);
				}
				io:releaseObj(obj: child);
			}
			if { bsdName:length() > 0 } then {
				local Int is statsRef: io:createProperty(entry: svc, key: 'Statistics');
				if { statsRef != 0 } then {
					local Int is reads: io:asInt(ref: io:dictValue(dict: statsRef, key: 'Operations (Read)'), fallback: 0);
					local Int is writes: io:asInt(ref: io:dictValue(dict: statsRef, key: 'Operations (Write)'), fallback: 0);
					local Int is readBytes: io:asInt(ref: io:dictValue(dict: statsRef, key: 'Bytes (Read)'), fallback: 0);
					local Int is writeBytes: io:asInt(ref: io:dictValue(dict: statsRef, key: 'Bytes (Write)'), fallback: 0);
					local Int is readNs: io:asInt(ref: io:dictValue(dict: statsRef, key: 'Total Time (Read)'), fallback: 0);
					local Int is writeNs: io:asInt(ref: io:dictValue(dict: statsRef, key: 'Total Time (Write)'), fallback: 0);
					local Int is ioMs: (readNs + writeNs) / 1000000;
					out: "{{out}}{{bsdName}}\t{{reads}}\t{{writes}}\t{{readBytes}}\t{{writeBytes}}\t{{ioMs}}\n";
					io:release(ref: statsRef);
				}
			}
			io:releaseObj(obj: svc);
			svc: io:next(iterator: it);
		}
		io:releaseObj(obj: it);
		return writeOutput(text: out, outBuf: outBuf, outCap: outCap);
	}
}
