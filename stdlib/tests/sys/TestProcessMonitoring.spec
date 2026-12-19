#! specunit: suite
#! Unit tests for [Process] PID resource sampling and [ProcessPipe] `childPid()` / `exitCode()`.

## Verifies cross-platform PID memory/CPU/thread queries and [ProcessPipe] exit status reporting.
Class of SpecUnitTest is TestProcessMonitoring{
	replace [String] is namespace: ['stdlib', 'tests', 'sys'];

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'struct', Array],
		['base', 'sys', [as Process(), ProcessPipe]]
	];

	replace [Str] is testGroup: ['stdlib', 'sys'];
	replace TestScope is testScope: TestScope:BEHAVIOR;

	Function is testSelfPidMetrics(){
		local Int is selfPid: Process:getPid();
		Assert:isTrue(selfPid > 0);
		Assert:isTrue(Process:pidMemoryKb(pid: selfPid) > 0);
		Assert:isTrue(Process:pidCpuTimeUs(pid: selfPid) >= 0);
		if { Process:osName() != 'windows' } then {
			Assert:isTrue(Process:pidThreadCount(pid: selfPid) >= 1);
		}
		Assert:areEqualInt(0, Process:pidMemoryKb(pid: 0));
		Assert:areEqualInt(0, Process:pidCpuTimeUs(pid: 0));
		Assert:areEqualInt(0, Process:pidThreadCount(pid: 0));
	}

	Function is testProcessPipePidAndExitCode(){
		local ProcessPipe is pipe: ();
		local Boolean is ok: if(
			{ Process:osName() == 'windows' },
			{ pipe:spawn(command: 'cmd', args: Array(['/c', 'exit', '0'])) },
			{ pipe:spawn(command: '/bin/sh', args: Array(['-c', 'exit 0'])) }
		);
		Assert:isTrue(ok);
		Assert:isTrue(pipe:childPid() > 0);
		local Int is waited: 0;
		while { pipe:isAlive() && waited < 2000 } {
			Process:sleep(milliseconds: 10);
			waited: waited + 10;
		}
		Assert:isFalse(pipe:isAlive());
		Assert:areEqualInt(0, pipe:exitCode());
		pipe:close();
		Assert:areEqualInt(0, pipe:childPid());
	}
}
