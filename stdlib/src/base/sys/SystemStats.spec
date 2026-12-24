#! Package base:sys
#! Cross-platform memory and GPU telemetry wrapper backed by [SystemStatsAbi].

## Reads system RAM and GPU utilization/VRAM counters.
Class is SystemStats{
	replace [String] is namespace: ['base', 'sys'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'sys', [GpuStats, HardwareInfo, as Mem(), MemoryStats, Process, TargetOs]],
		['base', 'sysabi', 'interfaces', SystemStatsAbi],
		['base', 'sysabi', 'linux', LinuxSystemStatsAbi],
		['base', 'sysabi', 'macos', MacOsSystemStatsAbi],
		['base', 'sysabi', 'windows', WindowsSystemStatsAbi]
	];

	held SystemStatsAbi is abi: SystemStats:selectAbi();

	local held Function of SystemStatsAbi is selectAbi(){
		local TargetOs is os: Process():os();
		if { os == TargetOs:WINDOWS } then { return WindowsSystemStatsAbi(); }
		if { os == TargetOs:MACOS } then { return MacOsSystemStatsAbi(); }
		return LinuxSystemStatsAbi();
	}

	## Returns `true` if memory counters are supported on this OS.
	Function of Boolean is supportsMemory(){
		return (SystemStats:abi:supportedCapabilities() & 1) != 0;
	}

	## Returns `true` if GPU utilization counters are supported on this OS.
	Function of Boolean is supportsGpuUsage(){
		return (SystemStats:abi:supportedCapabilities() & 2) != 0;
	}

	## Returns `true` if GPU VRAM counters are supported on this OS.
	Function of Boolean is supportsGpuMemory(){
		return (SystemStats:abi:supportedCapabilities() & 4) != 0;
	}

	## Returns `true` if CPU package temperature reporting is supported on this OS.
	Function of Boolean is supportsCpuTemp(){
		return (SystemStats:abi:supportedCapabilities() & 8) != 0;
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
		local Int is cap: 1024;
		local Int is tries: 0;
		while { tries < 6 } {
			local Int is buf: Mem:alloc(bytes: cap);
			if { buf == 0 } then { return ''; }
			local Int is res: fetchFn(buf, cap);
			if { res >= 0 } then {
				local String is raw: if({ res > 0 }, { Mem:strFromBytes(srcAddr: buf, len: res) }, { '' });
				Mem:free(ptr: buf);
				return raw;
			}
			Mem:free(ptr: buf);
			local Int is need: -res;
			cap: if({ need > cap }, { need + 64 }, { cap * 2 });
			tries++;
		}
		return '';
	}

	## Reads current system memory counters.
	Function of MemoryStats is memory(){
		local String is raw: callGrowingBuffer(fetchFn: local Function of Int(Int is buf, Int is cap){
			return SystemStats:abi:readMemoryStats(outBuf: buf, outCap: cap);
		});
		if { raw:length() == 0 } then { return MemoryStats(); }
		local Array of String is f: raw:split(delimiter: "\t");
		if { f:length() < 5 } then { return MemoryStats(); }
		return MemoryStats(
			totalKb: parseDecimalInt(s: f:get(index: 0, default: '0')),
			freeKb: parseDecimalInt(s: f:get(index: 1, default: '0')),
			availableKb: parseDecimalInt(s: f:get(index: 2, default: '0')),
			buffersKb: parseDecimalInt(s: f:get(index: 3, default: '0')),
			cachedKb: parseDecimalInt(s: f:get(index: 4, default: '0'))
		);
	}

	## Reads current GPU utilization and VRAM counters (`present: false` when no GPU is detected).
	Function of GpuStats is gpu(){
		local String is raw: callGrowingBuffer(fetchFn: local Function of Int(Int is buf, Int is cap){
			return SystemStats:abi:readGpuStats(outBuf: buf, outCap: cap);
		});
		if { raw:length() == 0 } then { return GpuStats(); }
		local Array of String is f: raw:split(delimiter: "\t");
		if { f:length() < 3 } then { return GpuStats(); }
		return GpuStats(
			present: true,
			usagePct: parseDecimalInt(s: f:get(index: 0, default: '0')) as Float,
			vramUsedBytes: parseDecimalInt(s: f:get(index: 1, default: '0')),
			vramTotalBytes: parseDecimalInt(s: f:get(index: 2, default: '0'))
		);
	}

	## Reads human-readable CPU and primary GPU model names.
	Function of HardwareInfo is hardwareInfo(){
		local String is raw: callGrowingBuffer(fetchFn: local Function of Int(Int is buf, Int is cap){
			return SystemStats:abi:readHardwareInfo(outBuf: buf, outCap: cap);
		});
		if { raw:length() == 0 } then { return HardwareInfo(); }
		local Array of String is f: raw:split(delimiter: "\t");
		return HardwareInfo(
			cpuModel: f:get(index: 0, default: ''),
			gpuModel: f:get(index: 1, default: ''),
			osName: f:get(index: 2, default: '')
		);
	}

	## Returns current CPU package temperature in degrees Celsius, or `-1.0` if unavailable.
	Function of Float is cpuTempC(){
		local Int is mc: SystemStats:abi:readCpuTempMillic();
		if { mc < 0 } then { return -1.0; }
		return (mc as Float) / 1000.0;
	}
}
