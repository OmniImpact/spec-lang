#! Package base:sys
#! The process wrapper backed by `base:sysabi:{linux,macos,windows}` ([ProcessAbi]).

## Dispatches external system commands, timing, memory and thread
## introspection, and lock-free atomic slots. Every method delegates
## to the process floor.

Class is Process{
	replace [String] is namespace: ['base', 'sys'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'sys', CliArgs],
		['base', 'sys', 'thread', ThreadScope],
		['base', 'sys', [as Arc(), as Mem(), ProcessAction, ProcessInfo, TargetOs, as Thread(), as Time()]],
		['base', 'sysabi', 'interfaces', ProcessAbi],
		['base', 'sysabi', 'linux', LinuxProcessAbi],
		['base', 'sysabi', 'macos', MacOsProcessAbi],
		['base', 'sysabi', 'windows', WindowsProcessAbi],
		['base', 'sysinternal', Process]
	];

	held TargetOs is currentOs: Process:detectTargetOs();
	held Boolean is isLinux: Process:detectTargetOs() == TargetOs:LINUX;
	held Boolean is isMacOs: Process:detectTargetOs() == TargetOs:MACOS;
	held Boolean is isWindows: Process:detectTargetOs() == TargetOs:WINDOWS;
	held ProcessAbi is abi: Process:selectAbi();
	held Boolean is arcWarnSynced: Process:syncArcWarnEnv();

	local held Function of TargetOs is detectTargetOs(){
		local Int is cstr: base:sysinternal:Process:rt_os_name();
		if { cstr == 0 } then { return TargetOs:UNKNOWN; }
		local String is name: Mem:strFromBytes(srcAddr: cstr, len: Mem:cstrLen(cstrAddr: cstr));
		if { name == 'linux' } then { return TargetOs:LINUX; }
		if { name == 'macos' } then { return TargetOs:MACOS; }
		if { name == 'windows' } then { return TargetOs:WINDOWS; }
		return TargetOs:UNKNOWN;
	}

	local held Function of Boolean is syncArcWarnEnv(){
		local String is key: 'SPEC_ARC_WARN';
		local Int is kAddr: Mem:objToAddr(obj: key);
		local Int is kCstr: if({ kAddr != 0 }, { Mem:loadI64(ptr: kAddr, byteOffset: 0) }, { 0 });
		local ProcessAbi is pAbi: Process:selectAbi();
		local Int is valCstr: pAbi:getEnv(keyCstr: kCstr);
		local Boolean is enabled: valCstr != 0 && Mem:loadByte(ptr: valCstr, byteOffset: 0) == 49 && Mem:loadByte(ptr: valCstr, byteOffset: 1) == 0;
		Arc:syncCycleWarning(enabled: enabled);
		return true;
	}

	local held Function of ProcessAbi is selectAbi(){
		local TargetOs is os: Process:detectTargetOs();
		if { os == TargetOs:WINDOWS } then { return WindowsProcessAbi(); }
		if { os == TargetOs:MACOS } then { return MacOsProcessAbi(); }
		return LinuxProcessAbi();
	}

	## Returns the host operating system as a [TargetOs] enum.
	Function of TargetOs is os(){
		return Process:currentOs;
	}

	## Atomic monitor state block (9 x i64 slots: state, samples, memSum, peakMem, peakCpu, startWall, startCpu, totalWall, totalCpu).
	held Int is monBuf: Process:allocMonBuf();

	local held Function of Int is allocMonBuf(){
		local Int is p: Mem:alloc(bytes: 72);
		if { p != 0 } then {
			Mem:set(dst: p, byteVal: 0, bytes: 72);
		}
		return p;
	}

	local Function of Int is monLoad(Int is slot){
		local Int is p: Process:monBuf;
		if { p == 0 } then { return 0; }
		return Mem:atomicLoadI64(addr: p + slot * 8);
	}

	local Function is monStore(Int is slot, Int is val){
		local Int is p: Process:monBuf;
		if { p == 0 } then { return; }
		Mem:atomicStoreI64(addr: p + slot * 8, val: val);
	}

	local Function is monAdd(Int is slot, Int is delta){
		local Int is p: Process:monBuf;
		if { p == 0 } then { return; }
		Mem:atomicAddI64(addr: p + slot * 8, delta: delta);
	}

	local Function of Int is cstrAddr(String is s){
		local Int is sAddr: Mem:objToAddr(obj: s);
		return if({ sAddr != 0 }, { Mem:loadI64(ptr: sAddr, byteOffset: 0) }, { 0 });
	}

	local Function of Int is buildCArgv(Array of String is args){
		local Int is n: args:length();
		if { n <= 0 } then { return 0; }
		local Int is buf: Mem:alloc(bytes: n * 8);
		if { buf == 0 } then { return 0; }
		times n { (Int is i)
			local String is s: args:get(index: i, default: '');
			Mem:storeI64(ptr: buf, byteOffset: i * 8, val: cstrAddr(s: s));
		}
		return buf;
	}

	## Spawns a child process executing [command] with [args], waiting for completion.
	##
	## @param command: System binary or executable name to invoke.
	## @param args: Command-line arguments passed to the process.
	## @return: Process exit status code (`0` for success).
	Function of Int is execute(String is command, Array of String is args){
		local Int is n: args:length();
		local Int is argvBuf: buildCArgv(args: args);
		if { n > 0 && argvBuf == 0 } then { return -1; }
		local Int is code: Process:abi:execute(cmdCstr: cstrAddr(s: command), argvAddr: argvBuf, nargs: n);
		if { argvBuf != 0 } then { Mem:free(ptr: argvBuf); }
		return code;
	}

	## Returns the raw command-line arguments passed to the program (`argv[1..]`).
	##
	## @return: Array of argument strings in exact CLI order.
	Function of Array of String is rawArgs(){
		return CliArgs():rawArgsFromGlobals();
	}

	## Spawns [command] directly with [args] (without a shell) and measures
	## exit code, wall time (`wall_us`), CPU time (`cpu_us`), and peak RSS (`rss_kb`).
	##
	## @param command: Executable name or path.
	## @param args: Command-line arguments passed to the child process.
	## @return: Map with stringified integer keys `'exit'`, `'wall_us'`, `'cpu_us'`, `'rss_kb'`.
	Function of Map of String is measure(String is command, Array of String is args){
		local Int is n: args:length();
		local Int is argvBuf: buildCArgv(args: args);
		local Int is outBuf: Mem:alloc(bytes: 32);
		local Map of String is m: Map();
		if { (n > 0 && argvBuf == 0) || outBuf == 0 } then {
			if { argvBuf != 0 } then { Mem:free(ptr: argvBuf); }
			if { outBuf != 0 } then { Mem:free(ptr: outBuf); }
			m:set(key: 'exit', value: '-1');
			m:set(key: 'wall_us', value: '0');
			m:set(key: 'cpu_us', value: '0');
			m:set(key: 'rss_kb', value: '0');
			return m;
		}
		Process:abi:measure(cmdCstr: cstrAddr(s: command), argvAddr: argvBuf, nargs: n, outAddr: outBuf);
		if { argvBuf != 0 } then { Mem:free(ptr: argvBuf); }
		m:set(key: 'exit', value: Mem:loadI64(ptr: outBuf, byteOffset: 0) as String);
		m:set(key: 'wall_us', value: Mem:loadI64(ptr: outBuf, byteOffset: 8) as String);
		m:set(key: 'cpu_us', value: Mem:loadI64(ptr: outBuf, byteOffset: 16) as String);
		m:set(key: 'rss_kb', value: Mem:loadI64(ptr: outBuf, byteOffset: 24) as String);
		Mem:free(ptr: outBuf);
		return m;
	}

	## Suspends execution of the current process for the specified duration.
	##
	## @param milliseconds: Duration to sleep in milliseconds.
	Function is sleep(Int is milliseconds){
		Time:sleepMs(ms: milliseconds);
	}

	## Returns the current process ID.
	##
	## @return: Current process ID.
	Function of Int is getPid(){
		if { Process:isLinux } then { return LinuxProcessAbi():getPid(); }
		if { Process:isMacOs } then { return MacOsProcessAbi():getPid(); }
		return WindowsProcessAbi():getPid();
	}

	## Returns `true` if the current user has permission to inspect [pid].
	Function of Boolean is canInspectPid(Int is pid){
		return Process:abi:canInspectPid(pid: pid);
	}

	## Returns `true` if per-PID I/O byte counters are supported on this OS.
	Function of Boolean is supportsPidIo(){
		return (Process:abi:supportedPidMetrics() & 1) != 0;
	}

	## Returns `true` if per-PID GPU utilization is supported on this OS.
	Function of Boolean is supportsPidGpu(){
		return (Process:abi:supportedPidMetrics() & 2) != 0;
	}

	## Returns `true` if per-PID extended details are supported on this OS.
	Function of Boolean is supportsPidDetails(){
		return (Process:abi:supportedPidMetrics() & 8) != 0;
	}

	local Function of String is callPidGrowingBuffer(Int is pid, Function of Int(Int, Int, Int) is fetchFn){
		local Int is cap: 1024;
		local Int is tries: 0;
		while { tries < 4 } {
			local Int is buf: Mem:alloc(bytes: cap);
			if { buf == 0 } then { return ''; }
			local Int is res: fetchFn(pid, buf, cap);
			if { res >= 0 } then {
				local String is raw: if({ res > 0 }, { Mem:strFromBytes(srcAddr: buf, len: res) }, { '' });
				Mem:free(ptr: buf);
				return raw;
			}
			Mem:free(ptr: buf);
			local Int is need: -res;
			cap: if({ need > cap }, { need + 128 }, { cap * 2 });
			tries++;
		}
		return '';
	}

	## Returns cumulative I/O transfer bytes `[readBytes, writeBytes]` for [pid] (empty array if unavailable).
	Function of Array of Int is pidIoBytes(Int is pid){
		local String is raw: callPidGrowingBuffer(pid: pid, fetchFn: local Function of Int(Int is p, Int is b, Int is c){
			return Process:abi:pidIoBytes(pid: p, outBuf: b, outCap: c);
		});
		local Array of Int is out: Array();
		if { raw:length() == 0 } then { return out; }
		local Array of String is f: raw:split(delimiter: "\t");
		if { f:length() < 2 } then { return out; }
		local Int is rVal: 0;
		local Int is wVal: 0;
		local String is rs: f:get(index: 0, default: '0');
		local String is ws: f:get(index: 1, default: '0');
		times rs:length() { (Int is i)
			local Int is b: rs:byteAt(index: i, default: 0);
			if { b >= 48 && b <= 57 } then { rVal: rVal * 10 + (b - 48); }
		}
		times ws:length() { (Int is i)
			local Int is b: ws:byteAt(index: i, default: 0);
			if { b >= 48 && b <= 57 } then { wVal: wVal * 10 + (b - 48); }
		}
		out:add(item: rVal);
		out:add(item: wVal);
		return out;
	}

	## Returns live GPU utilization percentage (`0..100`) for [pid], or `-1` if unavailable.
	Function of Int is pidGpuPct(Int is pid){
		return Process:abi:pidGpuPct(pid: pid);
	}

	## Returns extended details `[exePath, startTimeMs, priority, handles]` for [pid] (empty array if unavailable).
	Function of Array of String is pidDetails(Int is pid){
		local String is raw: callPidGrowingBuffer(pid: pid, fetchFn: local Function of Int(Int is p, Int is b, Int is c){
			return Process:abi:pidDetails(pid: p, outBuf: b, outCap: c);
		});
		if { raw:length() == 0 } then { return Array(); }
		return raw:split(delimiter: "\t");
	}

	## Returns the environment variable value for [key], or [default] if unset.
	##
	## @param key: The environment variable name.
	## @param default: Fallback value if the variable is not set.
	## @return: The environment variable value.
	Function of String is getEnv(String is key, String is default){
		local Int is valCstr: Process:abi:getEnv(keyCstr: cstrAddr(s: key));
		if { valCstr == 0 } then { return default; }
		return Mem:strFromBytes(srcAddr: valCstr, len: Mem:cstrLen(cstrAddr: valCstr));
	}

	## Returns the operating system name ('linux', 'macos', 'windows', or 'unknown').
	##
	## @return: Operating system name string.
	Function of String is osName(){
		return match(on: Process:currentOs, when: [
			TargetOs:LINUX: { 'linux' },
			TargetOs:MACOS: { 'macos' },
			TargetOs:WINDOWS: { 'windows' },
			else: { 'unknown' }
		]);
	}

	## Terminates the current process with the given exit status.
	##
	## @param status: Process exit code (0 = success).
	Function is exit(Int is status){
		if { Process:isLinux } then {
			LinuxProcessAbi():exit(status: status);
		} else if { Process:isMacOs } then {
			MacOsProcessAbi():exit(status: status);
		} else {
			WindowsProcessAbi():exit(status: status);
		}
	}

	## Returns monotonic wall-clock milliseconds since an arbitrary epoch.
	##
	## @return: Monotonic clock reading in milliseconds.
	Function of Int is clockMs(){
		return Time:monotonicMs();
	}

	## Returns cumulative process CPU time (user + kernel) in microseconds.
	##
	## @return: Process CPU time in microseconds.
	Function of Int is cpuTimeUs(){
		if { Process:isLinux } then { return LinuxProcessAbi():cpuTimeUs(); }
		if { Process:isMacOs } then { return MacOsProcessAbi():cpuTimeUs(); }
		return WindowsProcessAbi():cpuTimeUs();
	}

	## Returns the current resident memory used by this process, in kilobytes.
	##
	## @return: Current resident memory in KB.
	Function of Int is currentMemoryKb(){
		if { Process:isLinux } then { return LinuxProcessAbi():currentMemoryKb(); }
		if { Process:isMacOs } then { return MacOsProcessAbi():currentMemoryKb(); }
		return WindowsProcessAbi():currentMemoryKb();
	}

	## Returns the peak resident memory used by this process, in kilobytes.
	##
	## @return: Peak memory in KB.
	Function of Int is peakMemoryKb(){
		if { Process:isLinux } then { return LinuxProcessAbi():peakMemoryKb(); }
		if { Process:isMacOs } then { return MacOsProcessAbi():peakMemoryKb(); }
		return WindowsProcessAbi():peakMemoryKb();
	}

	## Returns the number of hardware threads available to the runtime.
	##
	## @return: Hardware thread count.
	Function of Int is threadCount(){
		if { Process:isLinux } then { return LinuxProcessAbi():threadCount(); }
		if { Process:isMacOs } then { return MacOsProcessAbi():threadCount(); }
		return WindowsProcessAbi():threadCount();
	}

	## Returns the current resident memory (KB) of process [pid], or `0` if unavailable.
	Function of Int is pidMemoryKb(Int is pid){
		return Process:abi:pidRssKb(pid: pid);
	}

	## Returns cumulative CPU time (microseconds) of process [pid], or `0` if unavailable.
	Function of Int is pidCpuTimeUs(Int is pid){
		return Process:abi:pidCpuUs(pid: pid);
	}

	## Returns the active OS thread count of process [pid], or `0` if unavailable.
	Function of Int is pidThreadCount(Int is pid){
		return Process:abi:pidThreads(pid: pid);
	}

	## Returns `true` if [action] is supported on the current operating system.
	Function of Boolean is supportsAction(ProcessAction is action){
		return (Process:abi:supportedActions() & action:value()) != 0;
	}

	## Sends process-control [action] to [pid], returning `true` on success.
	Function of Boolean is sendAction(Int is pid, ProcessAction is action){
		return Process:abi:sendAction(pid: pid, action: action:value());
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

	local Function of Array of ProcessInfo is parseProcessSnapshot(String is raw){
		local Array of ProcessInfo is out: Array();
		local Array of String is lines: raw:split(delimiter: "\n");
		lines:each(action: local Function(String is line){
			if { line:length() == 0 } then { return; }
			local Array of String is parts: line:split(delimiter: "\t");
			if { parts:length() < 3 } then { return; }
			local Int is pid: parseDecimalInt(s: parts:get(index: 0, default: '0'));
			local Int is ppid: parseDecimalInt(s: parts:get(index: 1, default: '0'));
			local String is name: parts:get(index: 2, default: '');
			local String is user: parts:get(index: 3, default: '');
			local String is group: parts:get(index: 4, default: '');
			if { pid > 0 } then {
				out:add(item: ProcessInfo(pid: pid, ppid: ppid, name: name, user: user, group: group));
			}
		});
		return out;
	}

	## Returns a snapshot of currently running OS processes (`pid`, `ppid`, `name`, `user`, `group`).
	Function of Array of ProcessInfo is listProcesses(){
		local Int is cap: 16384;
		local Int is tries: 0;
		while { tries < 8 } {
			local Int is buf: Mem:alloc(bytes: cap);
			if { buf == 0 } then { return Array(); }
			local Int is res: Process:abi:listProcesses(outBuf: buf, outCap: cap);
			if { res >= 0 } then {
				local String is raw: if({ res > 0 }, { Mem:strFromBytes(srcAddr: buf, len: res) }, { '' });
				Mem:free(ptr: buf);
				return parseProcessSnapshot(raw: raw);
			}
			Mem:free(ptr: buf);
			local Int is needed: -res;
			cap: if({ needed > cap * 2 }, { needed + 4096 }, { cap * 2 });
			tries++;
		}
		return Array();
	}

	## Atomically adds [value] to the slot at [slot] and returns the previous value.
	Function of Int is atomicAdd(Int is slot, Int is value){
		return base:sysinternal:Process:atomic_add(slot: slot, value: value);
	}

	## Atomically writes [value] into the slot at [slot].
	Function is atomicPut(Int is slot, Int is value){
		base:sysinternal:Process:atomic_put(slot: slot, value: value);
	}

	## Atomically reads the slot at [slot].
	Function of Int is atomicGet(Int is slot){
		return base:sysinternal:Process:atomic_get(slot: slot);
	}

	## Starts the background resource monitor task inside [scope] (samples RSS and CPU).
	Function is monitorStart(ThreadScope is scope){
		times 9 { (Int is i)
			monStore(slot: i, val: 0);
		}
		if { Thread:currentId() == 0 } then { return; }
		local Int is startWall: Time:monotonicNs() / 1000;
		local Int is startCpu: cpuTimeUs();
		monStore(slot: 5, val: startWall);
		monStore(slot: 6, val: startCpu);
		monStore(slot: 0, val: 1);
		scope:spawn(task: local Function(){
			if { !scope:isCancelled() } then {
				runMonitorLoop(startWall: startWall, startCpu: startCpu);
			} else {
				monStore(slot: 0, val: 0);
			}
		});
	}

	local Function is runMonitorLoop(Int is startWall, Int is startCpu){
		local Int is lastWall: startWall;
		local Int is lastCpu: startCpu;
		while { monLoad(slot: 0) == 1 } {
			local Int is s: 0;
			while { s < 4 && monLoad(slot: 0) == 1 } {
				Time:sleepNs(ns: 5000000);
				s++;
			}
			if { monLoad(slot: 0) == 1 } then {
				local Int is curRss: currentMemoryKb();
				if { curRss > 0 } then {
					monAdd(slot: 2, delta: curRss);
					monAdd(slot: 1, delta: 1);
					if { curRss > monLoad(slot: 3) } then {
						monStore(slot: 3, val: curRss);
					}
				}
				local Int is nowWall: Time:monotonicNs() / 1000;
				local Int is nowCpu: cpuTimeUs();
				local Int is dWall: nowWall - lastWall;
				local Int is dCpu: nowCpu - lastCpu;
				if { dWall >= 15000 } then {
					local Int is cpuPct: (dCpu * 100) / dWall;
					if { cpuPct > monLoad(slot: 4) } then {
						monStore(slot: 4, val: cpuPct);
					}
					lastWall: nowWall;
					lastCpu: nowCpu;
				}
			}
		}
		local Int is p: Process:monBuf;
		if { p != 0 } then {
			Mem:atomicCasI64(addr: p, expected: 2, desired: 0);
		}
	}

	## Stops the background resource monitor thread and computes final metrics.
	Function is monitorStop(){
		monStore(slot: 0, val: 2);
		local Int is waitIters: 0;
		while { monLoad(slot: 0) == 2 && waitIters < 50 } {
			Time:sleepNs(ns: 1000000);
			waitIters++;
		}
		local Int is endWall: Time:monotonicNs() / 1000;
		local Int is endCpu: cpuTimeUs();
		monStore(slot: 7, val: endWall - monLoad(slot: 5));
		monStore(slot: 8, val: endCpu - monLoad(slot: 6));
		local Int is peakRu: peakMemoryKb();
		if { peakRu > monLoad(slot: 3) } then {
			monStore(slot: 3, val: peakRu);
		}
		local Int is avgCpu: monitorAvgCpuPct();
		if { avgCpu > monLoad(slot: 4) } then {
			monStore(slot: 4, val: avgCpu);
		}
	}

	## Returns the average memory usage in kilobytes.
	Function of Int is monitorAvgMemKb(){
		local Int is count: monLoad(slot: 1);
		if { count <= 0 } then { return monLoad(slot: 3); }
		return monLoad(slot: 2) / count;
	}

	## Returns the peak memory usage in kilobytes.
	Function of Int is monitorPeakMemKb(){
		return monLoad(slot: 3);
	}

	## Returns the average CPU usage percentage (sum of cores, can exceed 100%).
	Function of Int is monitorAvgCpuPct(){
		local Int is wall: monLoad(slot: 7);
		if { wall <= 0 } then { return 0; }
		return (monLoad(slot: 8) * 100) / wall;
	}

	## Returns the peak interval CPU usage percentage (sum of cores, can exceed 100%).
	Function of Int is monitorPeakCpuPct(){
		return monLoad(slot: 4);
	}

	## Freezes a map for lock-free concurrent reads across worker threads.
	Function is mapFreeze(Any is m){
		local Map is mp: m as Map;
		mp:freeze();
	}

	## Freezes an array for lock-free concurrent reads across worker threads.
	Function is arrayFreeze(Any is a){
		local Array is ar: a as Array;
		ar:freeze();
	}

	## Returns true when hardware SIMD vectors (SSE2/AVX2/NEON) are available.
	Function of Boolean is cpuHasSimd(){
		return base:sysinternal:Process:rt_cpu_has_simd() != 0;
	}

	## Returns true when x86 AVX2 is supported at runtime.
	Function of Boolean is cpuHasAvx2(){
		return base:sysinternal:Process:rt_cpu_has_avx2() != 0;
	}

	## Captures a formatted native stack trace, skipping [skipFrames] inner frames.
	Function of String is captureBacktrace(Int is skipFrames: 2){
		local Int is cap: 4096;
		local Int is buf: Mem:alloc(bytes: cap);
		if { buf == 0 } then { return ''; }
		local Int is n: base:sysinternal:Process:rt_capture_backtrace(
			out_buf: buf, out_cap: cap, skip_frames: skipFrames
		);
		local String is out: if({ n > 0 }, { Mem:strFromBytes(srcAddr: buf, len: n) }, { '' });
		Mem:free(ptr: buf);
		return out;
	}
}
