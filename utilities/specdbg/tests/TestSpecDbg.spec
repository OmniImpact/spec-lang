#! specunit: suite
#! Unit and end-to-end DAP tests for [SpecDbg] (`ProcessPipe`, `SpecValueFormatter`, and `DapClient`).

Class of SpecUnitTest is TestSpecDbg{
	replace [String] is namespace: ['specdbg', 'tests'];

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'sys', ProcessPipe],
		['base', 'sys', as Process()],
		['base', 'struct', Array],
		['base', 'tooling', 'debug', [
			DapClient, DapFrame, DapInstruction, DapMemoryBlock, DapStopEvent,
			DapThread, DapVariable, DebugSessionCoordinator, SpecValueFormatter
		]]
	];

	replace [Str] is testGroup: ['utilities', 'specdbg'];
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
		local String is targetSrc: 'utilities/specdbg/tests/DebugTarget.spec';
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

	## Verifies `bin/specdbg --batch`, `-e/--ex` commands, `--json`, and `--break-fn`.
	Function is testSpecDbgBatchScriptedAndJson(){
		local String is targetSrc: 'utilities/specdbg/tests/DebugTarget.spec';
		local String is targetBin: '/tmp/specdbg_batch_target';
		local Int is rc: Process:execute(
			command: 'bin/spec',
			args: Array(['--quiet', '--debug', '-i', targetSrc, '-o', targetBin])
		);
		Assert:areEqualInt(0, rc);

		# 1. Batch mode prints backtrace and executes scripted -e commands
		local String is batchOut: runSpecDbg(args: Array([
			'--batch', '--timeout', '8000',
			'--break', "{{targetSrc}}:15",
			'-e', 'bt 10',
			'-e', 'frame 0',
			'-e', 'p 40 + 2',
			targetBin
		]));
		Assert:isTrue(batchOut:contains(needle: '#0 '));
		Assert:isTrue(batchOut:contains(needle: '= 42'));

		# 2. JSON mode emits structured frames, locals, and command outputs
		local String is jsonOut: runSpecDbg(args: Array([
			'--json', '--timeout', '8000',
			'--break', "{{targetSrc}}:15",
			'-e', 'p 20 + 22',
			targetBin
		]));
		Assert:isTrue(jsonOut:contains(needle: '"stopped":true'));
		Assert:isTrue(jsonOut:contains(needle: '"frames":['));
		Assert:isTrue(jsonOut:contains(needle: '"42"'));
	}

	## Verifies DWARF column decoding, threads(), readMemory(), and disassemble() on DapClient.
	Function is testDapThreadsMemoryDisassembleAndColumn(){
		local String is targetSrc: 'utilities/specdbg/tests/DebugTarget.spec';
		local String is targetBin: '/tmp/specdbg_ide_target';
		local Int is rc: Process:execute(
			command: 'bin/spec',
			args: Array(['--quiet', '--debug', '-i', targetSrc, '-o', targetBin])
		);
		Assert:areEqualInt(0, rc);

		local DapClient is client: ();
		Assert:isTrue(client:start(gdbPath: 'gdb'));
		Assert:isTrue(client:initialize());
		Assert:isTrue(client:launch(program: targetBin, args: Array(), stopAtEntry: false));
		Assert:isTrue(client:setBreakpoints(file: targetSrc, lines: Array([15])):length() >= 1);
		Assert:isTrue(client:configurationDone());

		local DapStopEvent is stop1: client:waitForStop(timeoutMs: 8000);
		Assert:isTrue(stop1:stopped);
		local Array of DapFrame is frames: client:stackTrace(threadId: stop1:threadId);
		Assert:isTrue(frames:length() >= 1);
		local DapFrame is top: frames:get(index: 0);
		Assert:areEqualInt(15, top:line);
		Assert:isTrue(top:column > 1);
		Assert:isTrue(top:pc != '');

		local Array of DapThread is tList: client:threads();
		Assert:isTrue(tList:length() >= 1);

		local DapMemoryBlock is mem: client:readMemory(memoryReference: top:pc, count: 16);
		Assert:isTrue(mem:dataBase64 != '');

		local Array of DapInstruction is insns: client:disassemble(memoryReference: top:pc, instructionCount: 4);
		Assert:isTrue(insns:length() >= 1);
		client:close();
	}

	## Verifies background-threaded CIMV DebugSessionCoordinator emits stop state without blocking caller.
	Function is testDebugSessionCoordinatorAsync(){
		local String is targetSrc: 'utilities/specdbg/tests/DebugTarget.spec';
		local String is targetBin: '/tmp/specdbg_coord_target';
		local Int is rc: Process:execute(
			command: 'bin/spec',
			args: Array(['--quiet', '--debug', '-i', targetSrc, '-o', targetBin])
		);
		Assert:areEqualInt(0, rc);

		local DebugSessionCoordinator is coord: ();
		Assert:isTrue(coord:launch(program: targetBin, args: Array(), stopAtEntry: true));
		local Int is tries: 0;
		while { tries < 200 && !coord:state():stopped:current() && !coord:state():exited:current() } {
			coord:poll();
			if { !coord:state():stopped:current() } then {
				Process:sleep(milliseconds: 25);
			}
			tries: tries + 1;
		}
		Assert:isTrue(coord:state():stopped:current());
		Assert:isTrue(coord:state():frames:current():length() >= 1);
		Assert:isTrue(coord:state():threads:current():length() >= 1);
		coord:close();
	}

	local Function of String is runSpecDbg(Array of String is args){
		local ProcessPipe is p: ();
		Assert:isTrue(p:spawn(command: 'bin/specdbg', args: args));
		local String is out: '';
		local Int is tries: 0;
		while { tries < 300 && p:isAlive() } {
			local String is ch: p:readChunk(maxBytes: 4096);
			if { ch != '' } then { out: "{{out}}{{ch}}"; } else { Process:sleep(milliseconds: 20); }
			tries++;
		}
		local String is tail: p:readChunk(maxBytes: 16384);
		if { tail != '' } then { out: "{{out}}{{tail}}"; }
		p:close();
		return out;
	}
}
