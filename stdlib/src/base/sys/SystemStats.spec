#! Package base:sys
#! Cross-platform memory and GPU telemetry wrapper backed by [SystemStatsAbi].

## Reads system RAM and GPU utilization/VRAM counters.
Class is SystemStats{
	replace [String] is namespace: ['base', 'sys'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'sys', [CoreCpuStats, GpuStats, HardwareInfo, HostStatus, as Mem(), MemoryStats, NetInterfaceStats, Process, TargetOs]],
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

	## Returns `true` if per-core CPU tick counters are supported on this OS.
	Function of Boolean is supportsCoreCpu(){
		return (SystemStats:abi:supportedCapabilities() & 16) != 0;
	}

	## Returns `true` if network interface throughput counters are supported on this OS.
	Function of Boolean is supportsNetwork(){
		return (SystemStats:abi:supportedCapabilities() & 32) != 0;
	}

	## Returns `true` if live CPU clock frequency reporting is supported on this OS.
	Function of Boolean is supportsCpuFreq(){
		return (SystemStats:abi:supportedCapabilities() & 64) != 0;
	}

	local Function of Int is parseDecimalInt(String is s){
		local Int is val: 0;
		local Boolean is neg: false;
		local Boolean is seenDigit: false;
		local Int is n: s:length();
		local Int is i: 0;
		while { i < n } {
			local Int is b: s:byteAt(index: i, default: 0);
			if { b == 45 && !seenDigit } then {
				neg: true;
			} else if { b >= 48 && b <= 57 } then {
				seenDigit: true;
				val: val * 10 + (b - 48);
			}
			i++;
		}
		return if({ neg }, { -val }, { val });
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
			cachedKb: parseDecimalInt(s: f:get(index: 4, default: '0')),
			swapTotalKb: parseDecimalInt(s: f:get(index: 5, default: '0')),
			swapFreeKb: parseDecimalInt(s: f:get(index: 6, default: '0'))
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
		local Int is tempMc: if({ f:length() >= 4 }, { parseDecimalInt(s: f:get(index: 3, default: '-1')) }, { -1 });
		local Float is tempC: if({ tempMc >= 0 }, { (tempMc as Float) / 1000.0 }, { -1.0 });
		local Int is clockMhz: if({ f:length() >= 5 }, { parseDecimalInt(s: f:get(index: 4, default: '-1')) }, { -1 });
		return GpuStats(
			present: true,
			usagePct: parseDecimalInt(s: f:get(index: 0, default: '0')) as Float,
			vramUsedBytes: parseDecimalInt(s: f:get(index: 1, default: '0')),
			vramTotalBytes: parseDecimalInt(s: f:get(index: 2, default: '0')),
			tempC: tempC,
			clockMhz: clockMhz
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
			osName: f:get(index: 2, default: ''),
			hostname: f:get(index: 3, default: ''),
			kernel: f:get(index: 4, default: ''),
			arch: f:get(index: 5, default: '')
		);
	}

	## Returns current CPU package temperature in degrees Celsius, or `-1.0` if unavailable.
	Function of Float is cpuTempC(){
		local Int is mc: SystemStats:abi:readCpuTempMillic();
		if { mc < 0 } then { return -1.0; }
		return (mc as Float) / 1000.0;
	}

	## Returns current CPU clock frequency in MHz, or `-1` if unavailable.
	Function of Int is cpuFreqMhz(){
		return SystemStats:abi:readCpuFreqMhz();
	}

	## Reads cumulative per-core `(total, idle)` CPU tick counters.
	Function of CoreCpuStats is coreCpu(){
		local Array of Int is totals: Array();
		local Array of Int is idles: Array();
		local String is raw: callGrowingBuffer(fetchFn: local Function of Int(Int is buf, Int is cap){
			return SystemStats:abi:readCoreCpuStats(outBuf: buf, outCap: cap);
		});
		if { raw:length() == 0 } then { return CoreCpuStats(coreTotals: totals, coreIdles: idles); }
		local Array of String is lines: raw:split(delimiter: "\n");
		times lines:length() { (Int is i)
			local String is ln: lines:get(index: i, default: '');
			if { ln:length() > 0 } then {
				local Array of String is f: ln:split(delimiter: "\t");
				if { f:length() >= 2 } then {
					totals:add(item: parseDecimalInt(s: f:get(index: 0, default: '0')));
					idles:add(item: parseDecimalInt(s: f:get(index: 1, default: '0')));
				}
			}
		}
		return CoreCpuStats(coreTotals: totals, coreIdles: idles);
	}

	## Reads live host uptime and 1/5/15-minute load averages.
	Function of HostStatus is hostStatus(){
		local String is raw: callGrowingBuffer(fetchFn: local Function of Int(Int is buf, Int is cap){
			return SystemStats:abi:readHostStatus(outBuf: buf, outCap: cap);
		});
		if { raw:length() == 0 } then { return HostStatus(); }
		local Array of String is f: raw:split(delimiter: "\t");
		return HostStatus(
			uptimeSec: parseDecimalInt(s: f:get(index: 0, default: '0')),
			load1: f:get(index: 1, default: '0.00'),
			load5: f:get(index: 2, default: '0.00'),
			load15: f:get(index: 3, default: '0.00')
		);
	}

	## Reads non-loopback network interface receive/transmit counters and link status.
	Function of Array of NetInterfaceStats is network(){
		local Array of NetInterfaceStats is out: Array();
		local String is raw: callGrowingBuffer(fetchFn: local Function of Int(Int is buf, Int is cap){
			return SystemStats:abi:readNetworkStats(outBuf: buf, outCap: cap);
		});
		if { raw:length() == 0 } then { return out; }
		local Array of String is lines: raw:split(delimiter: "\n");
		times lines:length() { (Int is i)
			local String is ln: lines:get(index: i, default: '');
			if { ln:length() > 0 } then {
				local Array of String is f: ln:split(delimiter: "\t");
				if { f:length() >= 5 } then {
					out:add(item: NetInterfaceStats(
						name: f:get(index: 0, default: ''),
						rxBytes: parseDecimalInt(s: f:get(index: 1, default: '0')),
						txBytes: parseDecimalInt(s: f:get(index: 2, default: '0')),
						isUp: f:get(index: 3, default: '0') == '1',
						speedMbps: parseDecimalInt(s: f:get(index: 4, default: '0')),
						rxPackets: parseDecimalInt(s: f:get(index: 5, default: '0')),
						txPackets: parseDecimalInt(s: f:get(index: 6, default: '0')),
						rxErrors: parseDecimalInt(s: f:get(index: 7, default: '0')),
						txErrors: parseDecimalInt(s: f:get(index: 8, default: '0')),
						rxDrops: parseDecimalInt(s: f:get(index: 9, default: '0')),
						txDrops: parseDecimalInt(s: f:get(index: 10, default: '0')),
						mac: f:get(index: 11, default: ''),
						ipv4: f:get(index: 12, default: ''),
						ipv6: f:get(index: 13, default: '')
					));
				}
			}
		}
		return out;
	}
}
