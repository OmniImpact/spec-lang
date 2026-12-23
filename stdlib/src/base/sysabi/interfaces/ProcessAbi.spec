#! Package base:sysabi:interfaces
#! Cross-platform OS process execution, environment, and PID metrics ABI contract
#! implemented by per-OS `base:sysabi:{linux,macos,windows}` providers.

Interface is ProcessAbi{
	replace [String] is namespace: ['base', 'sysabi', 'interfaces'];

	## Executes [cmdCstr] with [nargs] C-string args at [argvAddr], returning exit status.
	Function of Int is execute(Int is cmdCstr, Int is argvAddr, Int is nargs);

	## Spawns [cmdCstr] with [nargs] args at [argvAddr] and writes `[exit, wall_us, cpu_us, rss_kb]` to [outAddr].
	Function is measure(Int is cmdCstr, Int is argvAddr, Int is nargs, Int is outAddr);

	## Returns the raw C-string address of environment variable [keyCstr], or `0` if unset.
	Function of Int is getEnv(Int is keyCstr);

	## Returns the current resident memory (KB) of process [pid], or `0` if unavailable.
	Function of Int is pidRssKb(Int is pid);

	## Returns cumulative CPU time (microseconds) of process [pid], or `0` if unavailable.
	Function of Int is pidCpuUs(Int is pid);

	## Returns the active OS thread count of process [pid], or `0` if unavailable.
	Function of Int is pidThreads(Int is pid);
}
