#! Package base:sys
#! Cross-platform disk/partition usage and I/O wrapper backed by [DiskAbi].

## Enumerates mounted partitions and block-device I/O statistics.
Class is Disk{
	replace [String] is namespace: ['base', 'sys'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'sys', [DiskIoStats, DiskPartition, as Mem(), Process, TargetOs]],
		['base', 'sysabi', 'interfaces', DiskAbi],
		['base', 'sysabi', 'linux', LinuxDiskAbi],
		['base', 'sysabi', 'macos', MacOsDiskAbi],
		['base', 'sysabi', 'windows', WindowsDiskAbi]
	];

	held DiskAbi is abi: Disk:selectAbi();

	local held Function of DiskAbi is selectAbi(){
		local TargetOs is os: Process():os();
		if { os == TargetOs:WINDOWS } then { return WindowsDiskAbi(); }
		if { os == TargetOs:MACOS } then { return MacOsDiskAbi(); }
		return LinuxDiskAbi();
	}

	## Returns `true` if partition enumeration is supported on this OS.
	Function of Boolean is supportsPartitions(){
		return (Disk:abi:supportedCapabilities() & 1) != 0;
	}

	## Returns `true` if block-device I/O counters are supported on this OS.
	Function of Boolean is supportsIo(){
		return (Disk:abi:supportedCapabilities() & 2) != 0;
	}

	local Function of Int is parseDecimalInt(String is s){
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

	local Function of String is callGrowingBuffer(Function of Int(Int, Int) is fetchFn){
		local Int is cap: 8192;
		local Int is tries: 0;
		while { tries < 8 } {
			local Int is buf: Mem:alloc(bytes: cap);
			if { buf == 0 } then { return ''; }
			local Int is res: fetchFn(buf, cap);
			if { res >= 0 } then {
				local String is raw: if({ res > 0 }, { Mem:strFromBytes(srcAddr: buf, len: res) }, { '' });
				Mem:free(ptr: buf);
				return raw;
			}
			Mem:free(ptr: buf);
			local Int is needed: -res;
			cap: if({ needed > cap * 2 }, { needed + 2048 }, { cap * 2 });
			tries++;
		}
		return '';
	}

	## Returns mounted non-pseudo storage partitions.
	Function of Array of DiskPartition is listPartitions(){
		local String is raw: callGrowingBuffer(fetchFn: local Function of Int(Int is buf, Int is cap){
			return Disk:abi:listPartitions(outBuf: buf, outCap: cap);
		});
		local Array of DiskPartition is out: Array();
		local Array of String is lines: raw:split(delimiter: "\n");
		times lines:length() { (Int is i)
			local String is line: lines:get(index: i, default: '');
			if { line:length() > 0 } then {
				local Array of String is parts: line:split(delimiter: "\t");
				if { parts:length() >= 6 } then {
					local Boolean is isMounted: if({ parts:length() >= 11 }, { parts:get(index: 10, default: '1') != '0' }, { true });
					out:add(item: DiskPartition(
						device: parts:get(index: 0, default: ''),
						mount: parts:get(index: 1, default: ''),
						fsType: parts:get(index: 2, default: ''),
						totalBytes: parseDecimalInt(s: parts:get(index: 3, default: '0')),
						usedBytes: parseDecimalInt(s: parts:get(index: 4, default: '0')),
						availBytes: parseDecimalInt(s: parts:get(index: 5, default: '0')),
						parentDisk: if({ parts:length() >= 7 }, { parts:get(index: 6, default: '') }, { '' }),
						diskModel: if({ parts:length() >= 8 }, { parts:get(index: 7, default: '') }, { '' }),
						mediaType: if({ parts:length() >= 9 }, { parts:get(index: 8, default: '') }, { '' }),
						diskTotalBytes: if({ parts:length() >= 10 }, { parseDecimalInt(s: parts:get(index: 9, default: '0')) }, { 0 }),
						mounted: isMounted,
						devMajorMinor: if({ parts:length() >= 12 }, { parts:get(index: 11, default: '') }, { '' })
					));
				}
			}
		}
		return out;
	}

	## Returns cumulative I/O counters for active block devices.
	Function of Array of DiskIoStats is listDiskIo(){
		local String is raw: callGrowingBuffer(fetchFn: local Function of Int(Int is buf, Int is cap){
			return Disk:abi:listDiskIo(outBuf: buf, outCap: cap);
		});
		local Array of DiskIoStats is out: Array();
		local Array of String is lines: raw:split(delimiter: "\n");
		times lines:length() { (Int is i)
			local String is line: lines:get(index: i, default: '');
			if { line:length() > 0 } then {
				local Array of String is parts: line:split(delimiter: "\t");
				if { parts:length() >= 6 } then {
					out:add(item: DiskIoStats(
						device: parts:get(index: 0, default: ''),
						reads: parseDecimalInt(s: parts:get(index: 1, default: '0')),
						writes: parseDecimalInt(s: parts:get(index: 2, default: '0')),
						readBytes: parseDecimalInt(s: parts:get(index: 3, default: '0')),
						writeBytes: parseDecimalInt(s: parts:get(index: 4, default: '0')),
						ioMs: parseDecimalInt(s: parts:get(index: 5, default: '0'))
					));
				}
			}
		}
		return out;
	}
}
