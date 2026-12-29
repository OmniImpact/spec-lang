#! Package base:sysabi:linux
#! Pure-Spec Linux [DiskAbi] reading `/proc/mounts` + `statvfs(2)` and `/proc/diskstats`.

Class of DiskAbi is LinuxDiskAbi{
	replace [String] is namespace: ['base', 'sysabi', 'linux'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'sys', [CStructBuf, as DynLib(), as Mem()]],
		['base', 'sysabi', 'interfaces', DiskAbi],
		['base', 'sysabi', 'linux', [LinuxLibcProcess, LinuxProcessLayout]]
	];

	replace Function of Int is supportedCapabilities(){
		local LinuxLibcProcess is lc: ();
		if { !lc:load() } then { return 0; }
		return 3;
	}

	local Function of String is readProcText(LinuxLibcProcess is lc, String is path){
		if { lc:fnOpen == 0 || lc:fnRead == 0 || lc:fnClose == 0 } then { return ''; }
		local Int is pCstr: CStructBuf:allocCStr(s: path);
		if { pCstr == 0 } then { return ''; }
		local Int is fd: DynLib:callI32(lc:fnOpen, pCstr as RawPtr, LinuxProcessLayout:O_RDONLY);
		Mem:free(ptr: pCstr);
		if { fd < 0 } then { return ''; }
		local Int is cap: 65536;
		local Int is buf: Mem:alloc(bytes: cap);
		if { buf == 0 } then {
			DynLib:callI32(lc:fnClose, fd);
			return '';
		}
		local Array of String is chunks: Array();
		local Int is n: DynLib:callI64(lc:fnRead, fd, buf as RawPtr, cap - 1);
		while { n > 0 } {
			chunks:add(item: Mem:strFromBytes(srcAddr: buf, len: n));
			n: DynLib:callI64(lc:fnRead, fd, buf as RawPtr, cap - 1);
		}
		Mem:free(ptr: buf);
		DynLib:callI32(lc:fnClose, fd);
		return chunks:join(separator: '');
	}

	local Function of Boolean is isPseudoFs(String is fsType){
		if { fsType == 'proc' || fsType == 'sysfs' || fsType == 'devtmpfs' || fsType == 'devpts' } then { return true; }
		if { fsType == 'tmpfs' || fsType == 'securityfs' || fsType == 'pstore' || fsType == 'bpf' } then { return true; }
		if { fsType == 'tracefs' || fsType == 'debugfs' || fsType == 'configfs' || fsType == 'fusectl' } then { return true; }
		if { fsType == 'mqueue' || fsType == 'hugetlbfs' || fsType == 'ramfs' || fsType == 'autofs' } then { return true; }
		if { fsType == 'nsfs' || fsType == 'efivarfs' || fsType == 'squashfs' || fsType == 'overlay' } then { return true; }
		if { fsType == 'rpc_pipefs' || fsType == 'binfmt_misc' || fsType == 'devfs' } then { return true; }
		if { fsType:startsWith(prefix: 'cgroup') || fsType:startsWith(prefix: 'fuse.') } then { return true; }
		return false;
	}

	local Function of String is unescapeMountPath(String is s){
		if { !s:contains(needle: '\\040') } then { return s; }
		return s:replaceAll(search: '\\040', replacement: ' ');
	}

	local Function of Int is parseUInt(String is s){
		local Int is val: 0;
		local Int is n: s:length();
		local Int is i: 0;
		while { i < n } {
			local Int is b: s:byteAt(index: i, default: 0);
			if { b >= 48 && b <= 57 } then {
				val: val * 10 + (b - 48);
			}
			i++;
		}
		return val;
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

	local Function of String is deviceBase(String is devPath){
		local Array of String is parts: devPath:split(delimiter: '/');
		if { parts:length() == 0 } then { return devPath; }
		return parts:get(index: parts:length() - 1, default: devPath);
	}

	local Function of Boolean is isDigit(Int is b){
		return b >= 48 && b <= 57;
	}

	local Function of String is stripPartSuffix(String is base){
		local Int is end: base:length();
		while { end > 0 && isDigit(b: base:byteAt(index: end - 1, default: 0)) } {
			end: end - 1;
		}
		if { end <= 0 || end == base:length() } then { return base; }
		local String is trimmed: base:substring(start: 0, end: end);
		if { trimmed:length() > 1 && trimmed:byteAt(index: trimmed:length() - 1, default: 0) == 112 } then {
			if { isDigit(b: trimmed:byteAt(index: trimmed:length() - 2, default: 0)) } then {
				return trimmed:substring(start: 0, end: trimmed:length() - 1);
			}
		}
		return trimmed;
	}

	local Function of Boolean is sysfsExists(LinuxLibcProcess is lc, String is path){
		if { lc:fnOpen == 0 || lc:fnClose == 0 } then { return false; }
		local Int is pCstr: CStructBuf:allocCStr(s: path);
		if { pCstr == 0 } then { return false; }
		local Int is fd: DynLib:callI32(lc:fnOpen, pCstr as RawPtr, LinuxProcessLayout:O_RDONLY);
		Mem:free(ptr: pCstr);
		if { fd < 0 } then { return false; }
		DynLib:callI32(lc:fnClose, fd);
		return true;
	}

	local Function of String is resolveParentDisk(LinuxLibcProcess is lc, String is base){
		local String is stripped: stripPartSuffix(base: base);
		if { stripped != base && sysfsExists(lc: lc, path: "/sys/class/block/{{stripped}}/size") } then {
			return stripped;
		}
		return base;
	}

	local Function of String is readMediaType(LinuxLibcProcess is lc, String is parent){
		local String is rem: readProcText(lc: lc, path: "/sys/class/block/{{parent}}/removable"):trim();
		if { rem == '1' } then { return 'USB'; }
		if { parent:startsWith(prefix: 'nvme') } then { return 'NVMe'; }
		local String is rot: readProcText(lc: lc, path: "/sys/class/block/{{parent}}/queue/rotational"):trim();
		if { rot == '0' } then { return 'SSD'; }
		if { rot == '1' } then { return 'HDD'; }
		return '';
	}

	local Function of String is formatMountedLine(
		LinuxLibcProcess is lc,
		Int is fnStatvfs,
		CStructBuf is st,
		String is dev,
		String is mount,
		String is fsType,
		String is majMin
	){
		local Int is mCstr: CStructBuf:allocCStr(s: mount);
		if { mCstr == 0 } then { return ''; }
		local Int is rc: DynLib:callI32(fnStatvfs, mCstr as RawPtr, st:addr() as RawPtr);
		Mem:free(ptr: mCstr);
		if { rc != 0 } then { return ''; }
		local Int is frSize: st:getI64(offset: 8);
		local Int is blocks: st:getI64(offset: 16);
		local Int is bFree: st:getI64(offset: 24);
		local Int is bAvail: st:getI64(offset: 32);
		local Int is total: blocks * frSize;
		if { total <= 0 } then { return ''; }
		local Int is used: (blocks - bFree) * frSize;
		local Int is avail: bAvail * frSize;
		if { used < 0 } then { used: 0; }
		if { avail < 0 } then { avail: 0; }
		local String is base: deviceBase(devPath: dev);
		local String is parent: resolveParentDisk(lc: lc, base: base);
		local String is model: readProcText(lc: lc, path: "/sys/class/block/{{parent}}/device/model"):trim();
		local String is media: readMediaType(lc: lc, parent: parent);
		local Int is diskBytes: parseUInt(s: readProcText(lc: lc, path: "/sys/class/block/{{parent}}/size"):trim()) * 512;
		return "{{dev}}\t{{mount}}\t{{fsType}}\t{{total}}\t{{used}}\t{{avail}}\t{{parent}}\t{{model}}\t{{media}}\t{{diskBytes}}\t1\t{{majMin}}\n";
	}

	local Function of String is formatUnmountedLine(LinuxLibcProcess is lc, String is name, Int is kbBlocks, String is majMin){
		local String is parent: resolveParentDisk(lc: lc, base: name);
		local String is model: readProcText(lc: lc, path: "/sys/class/block/{{parent}}/device/model"):trim();
		local String is media: readMediaType(lc: lc, parent: parent);
		local Int is total: kbBlocks * 1024;
		local Int is diskBytes: parseUInt(s: readProcText(lc: lc, path: "/sys/class/block/{{parent}}/size"):trim()) * 512;
		return "/dev/{{name}}\t\t\t{{total}}\t0\t0\t{{parent}}\t{{model}}\t{{media}}\t{{diskBytes}}\t0\t{{majMin}}\n";
	}

	local Function of Boolean is isVirtualBlock(String is name){
		return name:startsWith(prefix: 'loop') || name:startsWith(prefix: 'ram') || name:startsWith(prefix: 'zram');
	}

	local Function of String is appendUnmountedPartitions(LinuxLibcProcess is lc, String is seenMajMin, String is outIn){
		local String is out: outIn;
		local String is partRaw: readProcText(lc: lc, path: '/proc/partitions');
		local Array of String is lines: partRaw:split(delimiter: "\n");
		times lines:length() { (Int is i)
			local String is line: lines:get(index: i, default: '');
			if { line:length() > 0 } then {
				local Array of String is f: splitFields(line: line);
				if { f:length() >= 4 && isDigit(b: f:get(index: 0, default: ''):byteAt(index: 0, default: 0)) } then {
					local String is name: f:get(index: 3, default: '');
					local String is majMin: "{{f:get(index: 0, default: '0')}}:{{f:get(index: 1, default: '0')}}";
					local String is token: "|{{majMin}}|";
					if { !isVirtualBlock(name: name) && !seenMajMin:contains(needle: token) } then {
						if { sysfsExists(lc: lc, path: "/sys/class/block/{{name}}/partition") } then {
							local Int is kbBlocks: parseUInt(s: f:get(index: 2, default: '0'));
							out: "{{out}}{{formatUnmountedLine(lc: lc, name: name, kbBlocks: kbBlocks, majMin: majMin)}}";
						}
					}
				}
			}
		}
		return out;
	}

	replace Function of Int is listPartitions(Int is outBuf, Int is outCap){
		local LinuxLibcProcess is lc: ();
		if { !lc:load() || lc:hLibc == 0 } then { return 0; }
		local Int is fnStatvfs: DynLib:sym(handle: lc:hLibc, name: 'statvfs');
		if { fnStatvfs == 0 } then { return 0; }
		local CStructBuf is st: (bytes: 128);
		if { st:addr() == 0 } then { return 0; }
		local String is raw: readProcText(lc: lc, path: '/proc/self/mountinfo');
		local Array of String is lines: raw:split(delimiter: "\n");
		local String is seenMajMin: '|';
		local String is out: '';
		times lines:length() { (Int is i)
			local String is line: lines:get(index: i, default: '');
			local Int is sep: line:indexOf(search: ' - ');
			if { sep > 0 } then {
				local Array of String is left: splitFields(line: line:substring(start: 0, end: sep));
				local Array of String is right: splitFields(line: line:substring(start: sep + 3, end: line:length()));
				if { left:length() >= 5 && right:length() >= 2 } then {
					local String is majMin: left:get(index: 2, default: '');
					local String is mount: unescapeMountPath(s: left:get(index: 4, default: ''));
					local String is fsType: right:get(index: 0, default: '');
					local String is dev: right:get(index: 1, default: '');
					local String is token: "|{{majMin}}|";
					if { !isPseudoFs(fsType: fsType) && dev:startsWith(prefix: '/dev/') && !seenMajMin:contains(needle: token) } then {
						local String is entry: formatMountedLine(
							lc: lc, fnStatvfs: fnStatvfs, st: st, dev: dev, mount: mount, fsType: fsType, majMin: majMin
						);
						if { entry:length() > 0 } then {
							seenMajMin: "{{seenMajMin}}{{majMin}}|";
							out: "{{out}}{{entry}}";
						}
					}
				}
			}
		}
		st:free();
		out: appendUnmountedPartitions(lc: lc, seenMajMin: seenMajMin, outIn: out);
		return writeOutput(text: out, outBuf: outBuf, outCap: outCap);
	}

	local Function of Array of String is splitFields(String is line){
		local Array of String is raw: line:split(delimiter: ' ');
		local Array of String is out: Array();
		times raw:length() { (Int is i)
			local String is tok: raw:get(index: i, default: '');
			if { tok:length() > 0 } then {
				out:add(item: tok);
			}
		}
		return out;
	}

	replace Function of Int is listDiskIo(Int is outBuf, Int is outCap){
		local LinuxLibcProcess is lc: ();
		if { !lc:load() } then { return 0; }
		local String is raw: readProcText(lc: lc, path: '/proc/diskstats');
		local Array of String is lines: raw:split(delimiter: "\n");
		local String is out: '';
		times lines:length() { (Int is i)
			local String is line: lines:get(index: i, default: '');
			if { line:length() > 0 } then {
				local Array of String is f: splitFields(line: line);
				if { f:length() >= 13 } then {
					local String is dev: f:get(index: 2, default: '');
					local Int is reads: parseUInt(s: f:get(index: 3, default: '0'));
					local Int is readBytes: parseUInt(s: f:get(index: 5, default: '0')) * 512;
					local Int is writes: parseUInt(s: f:get(index: 7, default: '0'));
					local Int is writeBytes: parseUInt(s: f:get(index: 9, default: '0')) * 512;
					local Int is ioMs: parseUInt(s: f:get(index: 12, default: '0'));
					if { !isVirtualBlock(name: dev) && (reads > 0 || writes > 0) } then {
						out: "{{out}}{{dev}}\t{{reads}}\t{{writes}}\t{{readBytes}}\t{{writeBytes}}\t{{ioMs}}\n";
					}
				}
			}
		}
		return writeOutput(text: out, outBuf: outBuf, outCap: outCap);
	}
}
