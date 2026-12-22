#! Package base:sys
#! The process wrapper: the Spec-side names over the process floor's
#! C names (spec_pal_process_execute_cstr and friends).

## Dispatches external system commands, timing, memory and thread
## introspection, and lock-free atomic slots. Every method delegates
## to the process floor.

Class is Process{
	replace [String] is namespace: ['base', 'sys'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'sys', CliArgs],
		['base', 'sys', 'thread', ThreadScope],
		['base', 'sys', as Mem()],
		['base', 'sys', as Time()],
		['base', 'sysabi', 'interfaces', ProcessAbi],
		['base', 'sysabi', 'linux', LinuxProcessAbi],
		['base', 'sysabi', 'windows', WindowsProcessAbi],
		['base', 'sysinternal', Process]
	];

	held Boolean is isLinux: Process:detectOs(name: 'linux');
	held Boolean is isWindows: Process:detectOs(name: 'windows');
	held Boolean is hasAbi: Process:detectOs(name: 'linux') || Process:detectOs(name: 'windows');
	held ProcessAbi is abi: Process:selectAbi();

	local held Function of Boolean is detectOs(String is name){
		local Int is cstr: base:sysinternal:Process:pal_os_name();
		if { cstr == 0 } then { return false; }
		return Mem:strFromBytes(srcAddr: cstr, len: Mem:cstrLen(cstrAddr: cstr)) == name;
	}

	local held Function of ProcessAbi is selectAbi(){
		if { Process:detectOs(name: 'windows') } then { return WindowsProcessAbi(); }
		return LinuxProcessAbi();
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
		local Int is i: 0;
		while { i < n } {
			local String is s: args:get(index: i, default: '');
			Mem:storeI64(ptr: buf, byteOffset: i * 8, val: cstrAddr(s: s));
			i: i + 1;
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
		local Int is code: if({ Process:hasAbi }, {
			Process:abi:execute(cmdCstr: cstrAddr(s: command), argvAddr: argvBuf, nargs: n)
		}, {
			base:sysinternal:Process:pal_process_execute_cstr(cmd_cstr: cstrAddr(s: command), argv_addr: argvBuf, nargs: n)
		});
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
		if { Process:hasAbi } then {
			Process:abi:measure(cmdCstr: cstrAddr(s: command), argvAddr: argvBuf, nargs: n, outAddr: outBuf);
		} else {
			base:sysinternal:Process:pal_process_measure_cstr(cmd_cstr: cstrAddr(s: command), argv_addr: argvBuf, nargs: n, out_addr: outBuf);
		}
		if { argvBuf != 0 } then { Mem:free(ptr: argvBuf); }
		local Map of String is m: Map();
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
		return base:sysinternal:Process:process_get_pid();
	}

	## Returns the environment variable value for [key], or [default] if unset.
	##
	## @param key: The environment variable name.
	## @param default: Fallback value if the variable is not set.
	## @return: The environment variable value.
	Function of String is getEnv(String is key, String is default){
		local Int is valCstr: if({ Process:hasAbi }, {
			Process:abi:getEnv(keyCstr: cstrAddr(s: key))
		}, {
			base:sysinternal:Process:pal_getenv(key_cstr: cstrAddr(s: key))
		});
		if { valCstr == 0 } then { return default; }
		return Mem:strFromBytes(srcAddr: valCstr, len: Mem:cstrLen(cstrAddr: valCstr));
	}

	## Returns the operating system name ('linux', 'macos', 'windows', or 'unknown').
	##
	## @return: Operating system name string.
	Function of String is osName(){
		local Int is cstr: base:sysinternal:Process:pal_os_name();
		if { cstr == 0 } then { return 'unknown'; }
		return Mem:strFromBytes(srcAddr: cstr, len: Mem:cstrLen(cstrAddr: cstr));
	}

	## Terminates the current process with the given exit status.
	##
	## @param status: Process exit code (0 = success).
	Function is exit(Int is status){
		base:sysinternal:Process:process_exit(status: status);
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
		return base:sysinternal:Process:cpu_time_us();
	}

	## Returns the current resident memory used by this process, in kilobytes.
	##
	## @return: Current resident memory in KB.
	Function of Int is currentMemoryKb(){
		return base:sysinternal:Process:mem_current_kb();
	}

	## Returns the peak resident memory used by this process, in kilobytes.
	##
	## @return: Peak memory in KB.
	Function of Int is peakMemoryKb(){
		return base:sysinternal:Process:mem_peak_kb();
	}

	## Returns the number of hardware threads available to the runtime.
	##
	## @return: Hardware thread count.
	Function of Int is threadCount(){
		return base:sysinternal:Process:thread_count();
	}

	## Returns the current resident memory (KB) of process [pid], or `0` if unavailable.
	Function of Int is pidMemoryKb(Int is pid){
		return if({ Process:hasAbi }, { Process:abi:pidRssKb(pid: pid) }, { base:sysinternal:Process:pal_pid_rss_kb(pid: pid) });
	}

	## Returns cumulative CPU time (microseconds) of process [pid], or `0` if unavailable.
	Function of Int is pidCpuTimeUs(Int is pid){
		return if({ Process:hasAbi }, { Process:abi:pidCpuUs(pid: pid) }, { base:sysinternal:Process:pal_pid_cpu_us(pid: pid) });
	}

	## Returns the active OS thread count of process [pid], or `0` if unavailable.
	Function of Int is pidThreadCount(Int is pid){
		return if({ Process:hasAbi }, { Process:abi:pidThreads(pid: pid) }, { base:sysinternal:Process:pal_pid_threads(pid: pid) });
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
		local Int is startWall: Time:monotonicNs() / 1000;
		local Int is startCpu: base:sysinternal:Process:cpu_time_us();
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
				local Int is curRss: base:sysinternal:Process:mem_current_kb();
				if { curRss > 0 } then {
					monAdd(slot: 2, delta: curRss);
					monAdd(slot: 1, delta: 1);
					if { curRss > monLoad(slot: 3) } then {
						monStore(slot: 3, val: curRss);
					}
				}
				local Int is nowWall: Time:monotonicNs() / 1000;
				local Int is nowCpu: base:sysinternal:Process:cpu_time_us();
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
		local Int is endCpu: base:sysinternal:Process:cpu_time_us();
		monStore(slot: 7, val: endWall - monLoad(slot: 5));
		monStore(slot: 8, val: endCpu - monLoad(slot: 6));
		local Int is peakRu: base:sysinternal:Process:mem_peak_kb();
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
		return base:sysinternal:Process:pal_cpu_has_simd() != 0;
	}

	## Returns true when x86 AVX2 is supported at runtime.
	Function of Boolean is cpuHasAvx2(){
		return base:sysinternal:Process:pal_cpu_has_avx2() != 0;
	}

	## Captures a formatted native stack trace, skipping [skipFrames] inner frames.
	Function of String is captureBacktrace(Int is skipFrames: 2){
		local Int is cap: 4096;
		local Int is buf: Mem:alloc(bytes: cap);
		if { buf == 0 } then { return ''; }
		local Int is n: base:sysinternal:Process:pal_capture_backtrace(
			out_buf: buf, out_cap: cap, skip_frames: skipFrames
		);
		local String is out: if({ n > 0 }, { Mem:strFromBytes(srcAddr: buf, len: n) }, { '' });
		Mem:free(ptr: buf);
		return out;
	}
}
