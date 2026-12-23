#! Package base:sys
#! High-resolution monotonic and wall-clock timing, precision sleep,
#! synchronous deadline-scheduled timers, and asynchronous callback timers.

Class is Time{
	replace [String] is namespace: ['base', 'sys'];

	merge [[String]] is using: [
		['base', 'sys', [as Mem()]],
		['base', 'sys', 'thread', ThreadScope],
		['base', 'struct', Array],
		['base', 'sys', as Parallel()],
		['base', 'sysabi', 'interfaces', TimeAbi],
		['base', 'sysabi', 'linux', LinuxTimeAbi],
		['base', 'sysabi', 'macos', MacOsTimeAbi],
		['base', 'sysabi', 'windows', WindowsTimeAbi],
		['base', 'sysinternal', Process]
	];

	held Array of Int is activeTimers: Array();
	held TimeAbi is abi: Time:selectAbi();

	local held Function of TimeAbi is selectAbi(){
		local Int is cstr: base:sysinternal:Process:pal_os_name();
		local String is name: if({ cstr != 0 }, { Mem:strFromBytes(srcAddr: cstr, len: Mem:cstrLen(cstrAddr: cstr)) }, { '' });
		if { name == 'windows' } then { return WindowsTimeAbi(); }
		if { name == 'macos' } then { return MacOsTimeAbi(); }
		return LinuxTimeAbi();
	}

	## Returns a monotonic high-resolution timestamp in nanoseconds.
	Function of Int is monotonicNs(){
		return Time:abi:monotonicNs();
	}

	## Returns a monotonic high-resolution timestamp in microseconds.
	Function of Int is monotonicUs(){
		return Time:abi:monotonicNs() / 1000;
	}

	## Returns a monotonic timestamp in milliseconds.
	Function of Int is monotonicMs(){
		return Time:abi:monotonicNs() / 1000000;
	}

	## Returns the current Unix epoch wall-clock timestamp in milliseconds.
	Function of Int is nowMs(){
		return Time:abi:epochNs() / 1000000;
	}

	## Returns the current Unix epoch wall-clock timestamp in nanoseconds.
	Function of Int is nowNs(){
		return Time:abi:epochNs();
	}

	## Returns the current Unix epoch wall-clock timestamp in whole seconds.
	Function of Int is nowSec(){
		return Time:abi:epochNs() / 1000000000;
	}

	## Suspends the current thread for [ms] milliseconds.
	Function is sleepMs(Int is ms){
		if { ms > 0 } then {
			Time:abi:sleepNs(ns: ms * 1000000);
		}
	}

	## Suspends the current thread for [us] microseconds.
	Function is sleepUs(Int is us){
		if { us > 0 } then {
			Time:abi:sleepNs(ns: us * 1000);
		}
	}

	## Suspends the current thread for [ns] nanoseconds.
	Function is sleepNs(Int is ns){
		Time:abi:sleepNs(ns: ns);
	}

	## Suspends the current thread until the monotonic clock reaches [targetNs].
	Function is sleepUntilNs(Int is targetNs){
		local Int is remaining: targetNs - Time:abi:monotonicNs();
		if { remaining > 0 } then {
			Time:abi:sleepNs(ns: remaining);
		}
	}

	## Returns the local timezone offset from UTC in seconds at [epochSec].
	Function of Int is localOffsetSec(Int is epochSec){
		return Time:abi:localOffsetSec(epochSec: epochSec);
	}

	## Executes [action] and returns the elapsed monotonic time in nanoseconds.
	Function of Int is measureNs(Function is action){
		local Int is start: Time:abi:monotonicNs();
		action();
		return Time:abi:monotonicNs() - start;
	}

	## Executes [action] and returns the elapsed monotonic time in microseconds.
	Function of Int is measureUs(Function is action){
		return measureNs(action: action) / 1000;
	}

	## Executes [action] and returns the elapsed monotonic time in milliseconds.
	Function of Int is measureMs(Function is action){
		return measureNs(action: action) / 1000000;
	}

	## Sleeps for [ms] milliseconds and then invokes [callback].
	Function is after(Int is ms, Function is callback){
		sleepMs(ms: ms);
		callback();
	}

	## Sleeps for [us] microseconds and then invokes [callback].
	Function is afterUs(Int is us, Function is callback){
		sleepUs(us: us);
		callback();
	}

	## Invokes [callback] [count] times spaced by [intervalMs] milliseconds using
	## drift-compensated monotonic deadline scheduling.
	Function is interval(Int is intervalMs, Int is count, Function is callback){
		intervalUs(intervalUs: intervalMs * 1000, count: count, callback: callback);
	}

	## Invokes [callback] [count] times spaced by [intervalUs] microseconds using
	## drift-compensated monotonic deadline scheduling.
	Function is intervalUs(Int is intervalUs, Int is count, Function is callback){
		if { count <= 0 } then {
			return;
		}
		local Int is stepNs: intervalUs * 1000;
		local Int is nextDeadline: Time:abi:monotonicNs() + stepNs;
		local Int is i: 0;
		while { i < count } {
			local Int is rem: nextDeadline - Time:abi:monotonicNs();
			if { rem > 0 } then {
				Time:abi:sleepNs(ns: rem);
			}
			callback();
			nextDeadline: nextDeadline + stepNs;
			i: i + 1;
		}
	}

	## Repeatedly invokes [callback] every [intervalMs] milliseconds using
	## drift-compensated deadlines until [callback] returns `false`.
	Function is every(Int is intervalMs, Function of Boolean is callback){
		local Int is stepNs: intervalMs * 1000000;
		local Int is nextDeadline: Time:abi:monotonicNs() + stepNs;
		local Boolean is keepGoing: true;
		while { keepGoing } {
			local Int is rem: nextDeadline - Time:abi:monotonicNs();
			if { rem > 0 } then {
				Time:abi:sleepNs(ns: rem);
			}
			keepGoing: callback();
			nextDeadline: nextDeadline + stepNs;
		}
	}

	## Schedules [callback] to run asynchronously inside [scope] after [ms]
	## milliseconds. Returns a timer ID that can be passed to [cancelTimer].
	Function of Int is setTimeout(ThreadScope is scope, Int is ms, Function is callback){
		return setInterval(scope: scope, ms: ms, count: 1, callback: callback);
	}

	## Schedules [callback] to run asynchronously inside [scope] every [ms] milliseconds
	## for [count] invocations (or indefinitely until cancelled if [count] <= 0). Returns a timer ID.
	Function of Int is setInterval(ThreadScope is scope, Int is ms, Int is count, Function is callback){
		local Int is tid: 0;
		Parallel:syncWith(lock: 78, action: {
			Time:activeTimers:add(item: 0);
			tid: Time:activeTimers:length();
		});
		scope:spawn(task: local Function(){
			local Int is intervalNs: if({ ms > 0 }, { ms * 1000000 }, { 0 });
			local Int is targetNs: Time:abi:monotonicNs() + intervalNs;
			local Int is executed: 0;
			local Boolean is keepGoing: true;
			while { keepGoing && (count <= 0 || executed < count) } {
				local Boolean is waiting: true;
				while { waiting } {
					local Boolean is isCancelled: scope:isCancelled();
					if { !isCancelled } then {
						Parallel:syncWith(lock: 78, action: {
							if { Time:activeTimers:get(index: tid - 1, default: 1) != 0 } then {
								isCancelled: true;
							}
						});
					}
					if { isCancelled } then {
						waiting: false;
						keepGoing: false;
					} else {
						local Int is remNs: targetNs - Time:abi:monotonicNs();
						if { remNs <= 0 } then {
							waiting: false;
						} else {
							local Int is chunkNs: if({ remNs > 5000000 }, { 5000000 }, { remNs });
							Time:abi:sleepNs(ns: chunkNs);
						}
					}
				}
				if { keepGoing } then {
					local Boolean is isCancelledNow: scope:isCancelled();
					if { !isCancelledNow } then {
						Parallel:syncWith(lock: 78, action: {
							if { Time:activeTimers:get(index: tid - 1, default: 1) != 0 } then {
								isCancelledNow: true;
							}
						});
					}
					if { !isCancelledNow } then {
						callback();
						executed: executed + 1;
						targetNs: targetNs + intervalNs;
					} else {
						keepGoing: false;
					}
				}
			}
			Parallel:syncWith(lock: 78, action: {
				Time:activeTimers:set(index: tid - 1, item: 2);
			});
		});
		return tid;
	}

	## Cancels an active asynchronous timer created by [setTimeout] or [setInterval].
	## Returns `true` if the timer was found and marked cancelled.
	Function of Boolean is cancelTimer(Int is timerId){
		local Boolean is found: false;
		Parallel:syncWith(lock: 78, action: {
			if { timerId >= 1 && timerId <= Time:activeTimers:length() && Time:activeTimers:get(index: timerId - 1, default: 1) == 0 } then {
				Time:activeTimers:set(index: timerId - 1, item: 1);
				found: true;
			}
		});
		return found;
	}
}
