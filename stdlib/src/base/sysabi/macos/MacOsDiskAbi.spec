#! Package base:sysabi:macos
#! macOS [DiskAbi] backed by `getfsstat` from `libSystem.B.dylib` and IOKit `IOBlockStorageDriver`.

Class of DiskAbi is MacOsDiskAbi{
	replace [String] is namespace: ['base', 'sysabi', 'macos'];

	merge [[String]] is using: [
		['base', 'struct', Array],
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

	local Function of String is bsdBaseName(String is devPath){
		if { devPath:startsWith(prefix: '/dev/') } then {
			return devPath:substring(start: 5, end: devPath:length());
		}
		return devPath;
	}

	local Function of String is stripSnapshotSuffix(String is bsd){
		local Int is len: bsd:length();
		local Int is i: len;
		while { i > 0 } {
			local Int is b: bsd:byteAt(index: i - 1, default: 0);
			if { b >= 48 && b <= 57 } then {
				i--;
			} else {
				if { b == 115 && i < len } then {
					return bsd:substring(start: 0, end: i - 1);
				}
				return '';
			}
		}
		return '';
	}

	local Function of String is normalizeMediaType(String is raw){
		if { raw == 'Solid State' } then { return 'SSD'; }
		if { raw == 'Rotational' } then { return 'HDD'; }
		return raw;
	}

	local Function of String is resolvePhysicalDiskMeta(String is devPath){
		local MacOsIoKit is io: MacOsIoKit:shared;
		if { !io:ensureLoaded() } then { return "\t\t\t0"; }
		local String is bsd: bsdBaseName(devPath: devPath);
		local Int is svc: io:serviceForBsdName(bsdName: bsd);
		if { svc == 0 } then {
			local String is parentBsd: stripSnapshotSuffix(bsd: bsd);
			if { parentBsd:length() > 0 } then {
				svc: io:serviceForBsdName(bsdName: parentBsd);
			}
		}
		if { svc == 0 } then { return "\t\t\t0"; }
		local String is diskBsd: '';
		local String is model: '';
		local String is media: '';
		local Int is diskSize: 0;
		local String is prevBsd: '';
		local Int is prevSize: 0;
		local Boolean is sawDriver: false;
		local Int is cur: svc;
		local Int is depth: 0;
		while { cur != 0 && depth < 12 } {
			local String is cls: io:classNameOf(obj: cur);
			local Int is bsdRef: io:createProperty(entry: cur, key: 'BSD Name');
			local String is curBsd: if({ bsdRef != 0 }, { io:asString(ref: bsdRef):trim() }, { '' });
			io:release(ref: bsdRef);
			local Int is szRef: io:createProperty(entry: cur, key: 'Size');
			local Int is curSize: if({ szRef != 0 }, { io:asInt(ref: szRef, fallback: 0) }, { 0 });
			io:release(ref: szRef);
			if { cls == 'IOBlockStorageDriver' } then {
				sawDriver: true;
				diskBsd: prevBsd;
				diskSize: prevSize;
			} else if { sawDriver } then {
				local Int is dcRef: io:createProperty(entry: cur, key: 'Device Characteristics');
				if { dcRef != 0 } then {
					model: io:asString(ref: io:dictValue(dict: dcRef, key: 'Product Name')):trim();
					media: normalizeMediaType(raw: io:asString(ref: io:dictValue(dict: dcRef, key: 'Medium Type')):trim());
					io:release(ref: dcRef);
				}
				if { model:length() == 0 } then {
					local Int is mRef: io:createProperty(entry: cur, key: 'Model');
					if { mRef != 0 } then {
						model: io:asString(ref: mRef):trim();
						io:release(ref: mRef);
					}
				}
				io:releaseObj(obj: cur);
				cur: 0;
			}
			if { cur != 0 } then {
				if { curBsd:length() > 0 } then {
					prevBsd: curBsd;
					prevSize: curSize;
				}
				local Int is par: io:firstParent(entry: cur);
				io:releaseObj(obj: cur);
				cur: par;
			}
			depth++;
		}
		if { cur != 0 } then { io:releaseObj(obj: cur); }
		return "{{diskBsd}}\t{{model}}\t{{media}}\t{{diskSize}}";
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
					local String is meta: resolvePhysicalDiskMeta(devPath: dev);
					out: "{{out}}{{dev}}\t{{mount}}\t{{fsType}}\t{{total}}\t{{used}}\t{{avail}}\t{{meta}}\n";
				}
			}
		}
		Mem:free(ptr: buf);
		return writeOutput(text: out, outBuf: outBuf, outCap: outCap);
	}

	local Function of String is collectApfsVolumeIo(MacOsIoKit is io, Array of String is coveredParents){
		local Int is it: io:matchingServices(className: 'AppleAPFSVolume');
		if { it == 0 } then { return ''; }
		local String is out: '';
		local Int is svc: io:next(iterator: it);
		while { svc != 0 } {
			local Int is bsdRef: io:createProperty(entry: svc, key: 'BSD Name');
			local String is bsdName: if({ bsdRef != 0 }, { io:asString(ref: bsdRef):trim() }, { '' });
			io:release(ref: bsdRef);
			if { bsdName:length() > 0 } then {
				local Int is statsRef: io:createProperty(entry: svc, key: 'Statistics');
				if { statsRef != 0 } then {
					local Int is reads: io:asInt(ref: io:dictValue(dict: statsRef, key: 'Read requests sent to block device'), fallback: 0);
					local Int is writes: io:asInt(ref: io:dictValue(dict: statsRef, key: 'Write requests sent to block device'), fallback: 0);
					local Int is readBytes: io:asInt(ref: io:dictValue(dict: statsRef, key: 'Bytes read from block device'), fallback: 0);
					local Int is writeBytes: io:asInt(ref: io:dictValue(dict: statsRef, key: 'Bytes written to block device'), fallback: 0);
					out: "{{out}}{{bsdName}}\t{{reads}}\t{{writes}}\t{{readBytes}}\t{{writeBytes}}\t0\n";
					local String is pMeta: resolvePhysicalDiskMeta(devPath: bsdName);
					local Int is tabIdx: pMeta:indexOf(search: "\t");
					if { tabIdx > 0 } then {
						local String is pBsd: pMeta:substring(start: 0, end: tabIdx);
						local String is tag: "|{{pBsd}}|";
						if { !coveredParents:get(index: 0, default: ''):contains(needle: tag) } then {
							coveredParents:set(index: 0, item: "{{coveredParents:get(index: 0, default: '')}}{{tag}}");
						}
					}
					io:release(ref: statsRef);
				}
			}
			io:releaseObj(obj: svc);
			svc: io:next(iterator: it);
		}
		io:releaseObj(obj: it);
		return out;
	}

	## Enumerates per-volume APFS I/O counters (`AppleAPFSVolume`), falling back to `IOBlockStorageDriver`
	## for physical disks without APFS volume counters.
	replace Function of Int is listDiskIo(Int is outBuf, Int is outCap){
		local MacOsIoKit is io: MacOsIoKit:shared;
		local Array of String is coveredParents: Array(['']);
		local String is out: collectApfsVolumeIo(io: io, coveredParents: coveredParents);
		local String is covered: coveredParents:get(index: 0, default: '');
		local Int is it: io:matchingServices(className: 'IOBlockStorageDriver');
		if { it == 0 } then { return writeOutput(text: out, outBuf: outBuf, outCap: outCap); }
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
			if { bsdName:length() > 0 && !covered:contains(needle: "|{{bsdName}}|") } then {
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
