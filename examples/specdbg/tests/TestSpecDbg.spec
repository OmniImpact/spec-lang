#! specunit: suite
#! Unit and end-to-end DAP tests for [SpecDbg] (`ProcessPipe`, `SpecValueFormatter`, and `DapClient`).

Class of SpecUnitTest is TestSpecDbg{
	replace [String] is namespace: ['specdbg', 'tests'];

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'sys', ProcessPipe],
		['base', 'sys', as Process()],
		['base', 'struct', Array],
		['base', 'tooling', 'debug', [DapClient, DapFrame, DapStopEvent, DapVariable, SpecValueFormatter]]
	];

	replace [Str] is testGroup: ['examples', 'specdbg'];
	replace TestScope is testScope: TestScope:STRUCTURE;

	## Verifies bidirectional ProcessPipe spawn, non-blocking read, and clean close.
	Function is testProcessPipeSpawnAndRead(){
		local ProcessPipe is p: ();
		Assert:isTrue(p:spawn(command: '/bin/sh', args: Array(['-c', 'echo hello_specdbg_pipe'])));
		local String is out: '';
		local Int is tries: 0;
		while { tries < 80 && !out:contains(needle: 'hello_specdbg_pipe') } {
			local String is ch: p:readChunk(maxBytes: 1024);
			if { ch != '' } then { out: "{{out}}{{ch}}"; } else { Process:sleep(milliseconds: 10); }
			tries: tries + 1;
		}
		p:close();
		Assert:isTrue(out:contains(needle: 'hello_specdbg_pipe'));
	}

	## Verifies SpecValueFormatter hides compiler internals and maps Spec DWARF types cleanly.
	Function is testSpecValueFormatter(){
		local SpecValueFormatter is fmt: SpecValueFormatter:shared;
		Assert:isTrue(fmt:isInternalSymbol(name: '_spec_tmp'));
		Assert:isTrue(fmt:isInternalSymbol(name: 'MyClass_vtable'));
		Assert:isTrue(fmt:isInternalSymbol(name: 'MyClass_spec_meta'));
		Assert:isTrue(fmt:isInternalSymbol(name: 'spec_type_registry'));
		Assert:isFalse(fmt:isInternalSymbol(name: 'answer'));
		Assert:isFalse(fmt:isInternalSymbol(name: 'greeting'));

		Assert:areEqualString('String', fmt:specKindForType(typeName: 'volatile SpecBuf *'));
		Assert:areEqualString('Array', fmt:specKindForType(typeName: 'SpecArray *'));
		Assert:areEqualString('Map', fmt:specKindForType(typeName: 'SpecMap *'));
		Assert:areEqualString('Function', fmt:specKindForType(typeName: 'SpecClosure *'));
		Assert:areEqualString('', fmt:specKindForType(typeName: 'long long'));
		Assert:areEqualString('"Hello"', fmt:extractGdbString(evalResult: '0x55555555 "Hello"'));
	}

	## End-to-end pure-Spec DAP test: compile DebugTarget with --debug, break, inspect locals, step, and exit.
	Function is testDapBreakpointInspectAndStep(){
		local String is targetSrc: 'examples/specdbg/tests/DebugTarget.spec';
		local String is targetBin: '/tmp/specdbg_test_target';
		local Int is rc: Process:execute(
			command: 'bin/spec',
			args: Array(['--quiet', '--debug', '-i', targetSrc, '-o', targetBin])
		);
		Assert:areEqualInt(0, rc);

		local DapClient is client: ();
		Assert:isTrue(client:start(gdbPath: 'gdb'));
		Assert:isTrue(client:initialize());
		Assert:isTrue(client:launch(program: targetBin, args: Array(), stopAtEntry: false));

		# Break on line 15: `local Int is total: answer + items:length();`
		local Array of Int is verified: client:setBreakpoints(file: targetSrc, lines: Array([15]));
		Assert:isTrue(verified:length() >= 1);
		Assert:isTrue(client:configurationDone());

		local DapStopEvent is stop1: client:waitForStop(timeoutMs: 8000);
		Assert:isTrue(stop1:stopped);
		local Array of DapFrame is frames: client:stackTrace(threadId: stop1:threadId);
		Assert:isTrue(frames:length() >= 1);
		local DapFrame is top: frames:get(index: 0);
		Assert:areEqualInt(15, top:line);

		# Verify locals filtering (no registers or _-prefixed compiler internals leak) and DAP evaluate
		local Array of DapVariable is vars: client:locals(frameId: top:id);
		local Boolean is sawInternal: false;
		times vars:length() { (Int is i)
			local DapVariable is v: vars:get(index: i);
			if { v:name:startsWith(prefix: '_') || v:name == 'rax' } then { sawInternal: true; }
		}
		Assert:isFalse(sawInternal);
		Assert:areEqualString('42', client:evaluate(expr: '40 + 2', frameId: top:id));

		# Step over one line to line 16, then continue to clean exit
		Assert:isTrue(client:next(threadId: stop1:threadId));
		local DapStopEvent is stop2: client:waitForStop(timeoutMs: 8000);
		Assert:isTrue(stop2:stopped);
		local Array of DapFrame is frames2: client:stackTrace(threadId: stop2:threadId);
		Assert:isTrue(frames2:length() >= 1);
		Assert:areEqualInt(16, frames2:get(index: 0):line);

		Assert:isTrue(client:continueExec(threadId: stop2:threadId));
		local DapStopEvent is done: client:waitForStop(timeoutMs: 8000);
		Assert:isTrue(done:exited);
		client:close();
	}
}
