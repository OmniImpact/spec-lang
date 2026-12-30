#! specunit: suite
#! Unit and end-to-end DAP tests for [SpecDbg] (`ProcessPipe`, `SpecValueFormatter`, and `DapClient`).

Class of SpecUnitTest is TestSpecDbg{
	replace [String] is namespace: ['specdbg', 'tests'];

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'sys', ProcessPipe],
		['base', 'sys', as Process()],
		['base', 'sys', as Uri()],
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
		local String is shCmd: if({ Process:osName() == 'windows' }, { 'cmd.exe' }, { '/bin/sh' });
		local String is shFlag: if({ Process:osName() == 'windows' }, { '/c' }, { '-c' });
		Assert:isTrue(p:spawn(command: shCmd, args: Array([shFlag, 'echo hello_specdbg_pipe'])));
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

	local Function of String is specCompilerBin(){
		if { Process:osName() == 'windows' } then { return 'bin/spec.exe'; }
		return 'bin/spec';
	}

	local Function of String is specDbgBin(){
		if { Process:osName() == 'windows' } then { return 'bin/specdbg.exe'; }
		return 'bin/specdbg';
	}

	local Function of String is tempTargetBin(String is stem){
		local String is ext: if({ Process:osName() == 'windows' }, { '.exe' }, { '' });
		return "{{Uri:systemTempDir()}}/{{stem}}{{ext}}";
	}

	## End-to-end pure-Spec DAP test: compile DebugTarget with --debug, break, inspect locals, step, and exit.
	Function is testDapBreakpointInspectAndStep(){
		local String is targetSrc: 'utilities/specdbg/tests/DebugTarget.spec';
		local String is targetBin: tempTargetBin(stem: 'specdbg_test_target');
		local Int is rc: Process:execute(
			command: specCompilerBin(),
			args: Array(['--quiet', '--debug', '--plugin', 'specobj', '--plugin', 'specstruct', '-i', targetSrc, '-o', targetBin])
		);
		Assert:areEqualInt(0, rc);

		local DapClient is client: ();
		if { !client:start() } then {
			Assert:isTrue(false, 'step: client:start() failed');
			return;
		}
		Assert:isTrue(client:initialize(), 'step: client:initialize()');
		Assert:isTrue(client:launch(program: targetBin, args: Array(), stopAtEntry: false), 'step: client:launch()');

		# Break on line 15: `local Int is total: answer + items:length();`
		local Array of Int is verified: client:setBreakpoints(file: targetSrc, lines: Array([15]));
		Assert:isTrue(verified:length() >= 1, "step: verified:length()={{verified:length()}} err={{client:lastError}}");
		Assert:isTrue(client:configurationDone(), "step: configDone err={{client:lastError}}");

		local DapStopEvent is stop1: client:waitForStop(timeoutMs: 20000);
		Assert:isTrue(stop1:stopped, "step: stop1:stopped={{stop1:stopped}} exited={{stop1:exited}}");
		local Array of DapFrame is frames: client:stackTrace(threadId: stop1:threadId);
		Assert:isTrue(frames:length() >= 1, "step: frames:length()={{frames:length()}}");
		if { frames:length() == 0 } then {
			client:close();
			return;
		}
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
		Assert:isTrue(client:next(threadId: stop1:threadId), 'step: client:next()');
		local DapStopEvent is stop2: client:waitForStop(timeoutMs: 20000);
		Assert:isTrue(stop2:stopped, "step: stop2:stopped={{stop2:stopped}} exited={{stop2:exited}}");
		local Array of DapFrame is frames2: client:stackTrace(threadId: stop2:threadId);
		Assert:isTrue(frames2:length() >= 1, "step: frames2:length()={{frames2:length()}}");
		if { frames2:length() == 0 } then {
			client:close();
			return;
		}
		Assert:areEqualInt(16, frames2:get(index: 0):line);

		Assert:isTrue(client:continueExec(threadId: stop2:threadId), 'step: client:continueExec()');
		local DapStopEvent is done: client:waitForStop(timeoutMs: 20000);
		Assert:isTrue(done:exited, "step: done:exited={{done:exited}} stopped={{done:stopped}}");
		client:close();
	}

	## Verifies `bin/specdbg --batch`, `-e/--ex` commands, `--json`, and `--break-fn`.
	Function is testSpecDbgBatchScriptedAndJson(){
		local String is targetSrc: 'utilities/specdbg/tests/DebugTarget.spec';
		local String is targetBin: tempTargetBin(stem: 'specdbg_batch_target');
		local Int is rc: Process:execute(
			command: specCompilerBin(),
			args: Array(['--quiet', '--debug', '--plugin', 'specobj', '--plugin', 'specstruct', '-i', targetSrc, '-o', targetBin])
		);
		Assert:areEqualInt(0, rc);

		# 1. Batch mode prints backtrace and executes scripted -e commands
		local String is batchOut: runSpecDbg(args: Array([
			'--batch', '--timeout', '20000',
			'--break', "{{targetSrc}}:15",
			'-e', 'bt 10',
			'-e', 'frame 0',
			'-e', 'p 40 + 2',
			targetBin
		]));
		Assert:isTrue(batchOut:contains(needle: '╠ 0:'));
		Assert:isTrue(batchOut:contains(needle: '= 42'));

		# 2. JSON mode emits structured frames, locals, and command outputs
		local String is jsonOut: runSpecDbg(args: Array([
			'--json', '--timeout', '20000',
			'--break', "{{targetSrc}}:15",
			'-e', 'p 20 + 22',
			targetBin
		]));
		Assert:isTrue(jsonOut:contains(needle: '"stopped":true'));
		Assert:isTrue(jsonOut:contains(needle: '"frames":['));
		Assert:isTrue(jsonOut:contains(needle: '"42"'));

		# 3. Zero-flag invocation auto-enables batch mode off-TTY and forwards target flags without `--`
		local String is zeroFlagOut: runSpecDbg(args: Array([
			targetBin, '-i', 'demo.spec', '--unknown-target-flag'
		]));
		Assert:isTrue(zeroFlagOut:contains(needle: 'SPECDBG:'));
		Assert:isTrue(zeroFlagOut:contains(needle: 'exited'));
	}

	## Verifies DWARF column decoding, threads(), readMemory(), and disassemble() on DapClient.
	Function is testDapThreadsMemoryDisassembleAndColumn(){
		local String is targetSrc: 'utilities/specdbg/tests/DebugTarget.spec';
		local String is targetBin: tempTargetBin(stem: 'specdbg_ide_target');
		local Int is rc: Process:execute(
			command: specCompilerBin(),
			args: Array(['--quiet', '--debug', '--plugin', 'specobj', '--plugin', 'specstruct', '-i', targetSrc, '-o', targetBin])
		);
		Assert:areEqualInt(0, rc);

		local DapClient is client: ();
		if { !client:start() } then {
			Assert:isTrue(false, 'mem: client:start() failed');
			return;
		}
		Assert:isTrue(client:initialize(), 'mem: client:initialize()');
		Assert:isTrue(client:launch(program: targetBin, args: Array(), stopAtEntry: false), 'mem: client:launch()');
		Assert:isTrue(client:setBreakpoints(file: targetSrc, lines: Array([15])):length() >= 1, "mem: setBreakpoints >= 1 err={{client:lastError}}");
		Assert:isTrue(client:configurationDone(), "mem: configDone err={{client:lastError}}");

		local DapStopEvent is stop1: client:waitForStop(timeoutMs: 20000);
		Assert:isTrue(stop1:stopped, "mem: stop1:stopped={{stop1:stopped}} exited={{stop1:exited}}");
		local Array of DapFrame is frames: client:stackTrace(threadId: stop1:threadId);
		Assert:isTrue(frames:length() >= 1, "mem: frames:length()={{frames:length()}}");
		if { frames:length() == 0 } then {
			client:close();
			return;
		}
		local DapFrame is top: frames:get(index: 0);
		Assert:areEqualInt(15, top:line);
		Assert:isTrue(top:column > 1, "mem: top:column={{top:column}}");
		Assert:isTrue(top:pc != '', 'mem: top:pc non-empty');

		local Array of DapThread is tList: client:threads();
		Assert:isTrue(tList:length() >= 1, "mem: tList:length()={{tList:length()}}");

		local DapMemoryBlock is mem: client:readMemory(memoryReference: top:pc, count: 16);
		Assert:isTrue(mem:dataBase64 != '', 'mem: dataBase64 non-empty');

		local Array of DapInstruction is insns: client:disassemble(memoryReference: top:pc, instructionCount: 4);
		Assert:isTrue(insns:length() >= 1, "mem: insns:length()={{insns:length()}}");
		client:close();
	}

	## Verifies background-threaded CIMV DebugSessionCoordinator emits stop state without blocking caller.
	Function is testDebugSessionCoordinatorAsync(){
		local String is targetSrc: 'utilities/specdbg/tests/DebugTarget.spec';
		local String is targetBin: tempTargetBin(stem: 'specdbg_coord_target');
		local Int is rc: Process:execute(
			command: specCompilerBin(),
			args: Array(['--quiet', '--debug', '--plugin', 'specobj', '--plugin', 'specstruct', '-i', targetSrc, '-o', targetBin])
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

	## Cross-thread DAP & specdbg test: break inside an isolated anonymous TaskWorker on a worker thread,
	## verify >= 2 active OS threads, inspect worker locals/stack, step in worker, then hit main-thread breakpoint.
	Function is testDapCrossThreadWorkerBreakpointAndInspection(){
		local String is targetSrc: 'utilities/specdbg/tests/ThreadedDebugTarget.spec';
		local String is targetBin: tempTargetBin(stem: 'specdbg_threaded_target');
		local Int is rc: Process:execute(
			command: specCompilerBin(),
			args: Array(['--quiet', '--debug', '--plugin', 'specobj', '--plugin', 'specstruct', '-i', targetSrc, '-o', targetBin])
		);
		Assert:areEqualInt(0, rc);

		local DapClient is client: ();
		if { !client:start() } then {
			Assert:isTrue(false, 'xthread: client:start() failed');
			return;
		}
		Assert:isTrue(client:initialize(), 'xthread: client:initialize()');
		Assert:isTrue(client:launch(program: targetBin, args: Array(), stopAtEntry: false), 'xthread: client:launch()');

		# Line 27: `counter:add(delta: scaled);` inside anonymous TaskWorker:run() on worker thread
		# Line 39: `Output:line(...)` on main thread after ThreadScope:open joins
		local Array of Int is verified: client:setBreakpoints(file: targetSrc, lines: Array([27, 40]));
		Assert:isTrue(verified:length() >= 2, "xthread: verified:length()={{verified:length()}} err={{client:lastError}}");
		Assert:isTrue(client:configurationDone(), "xthread: configDone err={{client:lastError}}");

		# 1. Stop inside worker thread
		local DapStopEvent is stop1: client:waitForStop(timeoutMs: 20000);
		Assert:isTrue(stop1:stopped, "xthread: stop1:stopped={{stop1:stopped}} exited={{stop1:exited}}");
		local Array of DapThread is tList: client:threads();
		Assert:isTrue(tList:length() >= 2, "xthread: tList:length()={{tList:length()}}");

		local Array of DapFrame is wFrames: client:stackTrace(threadId: stop1:threadId);
		Assert:isTrue(wFrames:length() >= 1, "xthread: wFrames:length()={{wFrames:length()}}");
		if { wFrames:length() == 0 } then {
			client:close();
			return;
		}
		local DapFrame is wTop: wFrames:get(index: 0);
		Assert:areEqualInt(27, wTop:line);

		# Verify `scaled` local is visible (42) and no compiler internals leak
		local Array of DapVariable is wVars: client:locals(frameId: wTop:id);
		local Boolean is sawScaled: false;
		local Boolean is sawInternal: false;
		times wVars:length() { (Int is i)
			local DapVariable is v: wVars:get(index: i);
			if { v:name == 'scaled' && v:value == '42' } then { sawScaled: true; }
			if { v:name:startsWith(prefix: '_') || v:name == 'rax' } then { sawInternal: true; }
		}
		Assert:isTrue(sawScaled, "xthread: sawScaled=false wVars={{wVars:length()}}");
		Assert:isFalse(sawInternal);

		# Step over one line inside worker thread -> line 28 (`logs:push(...)`)
		Assert:isTrue(client:next(threadId: stop1:threadId), 'xthread: client:next()');
		local DapStopEvent is stop2: client:waitForStop(timeoutMs: 20000);
		Assert:isTrue(stop2:stopped, "xthread: stop2:stopped={{stop2:stopped}} exited={{stop2:exited}}");
		local Array of DapFrame is wFrames2: client:stackTrace(threadId: stop2:threadId);
		Assert:isTrue(wFrames2:length() >= 1, "xthread: wFrames2:length()={{wFrames2:length()}}");
		if { wFrames2:length() == 0 } then {
			client:close();
			return;
		}
		Assert:areEqualInt(28, wFrames2:get(index: 0):line);

		# 2. Continue to main-thread breakpoint at line 39 after scope exit
		Assert:isTrue(client:continueExec(threadId: stop2:threadId), 'xthread: continueExec stop2');
		local DapStopEvent is stop3: client:waitForStop(timeoutMs: 20000);
		Assert:isTrue(stop3:stopped, "xthread: stop3:stopped={{stop3:stopped}} exited={{stop3:exited}}");
		local Array of DapFrame is mFrames: client:stackTrace(threadId: stop3:threadId);
		Assert:isTrue(mFrames:length() >= 1, "xthread: mFrames:length()={{mFrames:length()}}");
		if { mFrames:length() == 0 } then {
			client:close();
			return;
		}
		local DapFrame is mTop: mFrames:get(index: 0);
		Assert:areEqualInt(40, mTop:line);

		# Verify cross-thread results propagated cleanly back to main thread (result=42, finalCount=52)
		local Array of DapVariable is mVars: client:locals(frameId: mTop:id);
		local Boolean is sawResult: false;
		local Boolean is sawFinalCount: false;
		times mVars:length() { (Int is i)
			local DapVariable is v: mVars:get(index: i);
			if { v:name == 'result' && v:value == '42' } then { sawResult: true; }
			if { v:name == 'finalCount' && v:value == '52' } then { sawFinalCount: true; }
		}
		Assert:isTrue(sawResult, "xthread: sawResult=false mVars={{mVars:length()}}");
		Assert:isTrue(sawFinalCount, "xthread: sawFinalCount=false mVars={{mVars:length()}}");

		Assert:isTrue(client:continueExec(threadId: stop3:threadId), 'xthread: continueExec stop3');
		local DapStopEvent is done: client:waitForStop(timeoutMs: 20000);
		Assert:isTrue(done:exited, "xthread: done:exited={{done:exited}} stopped={{done:stopped}}");
		client:close();

		# 3. Verify `bin/specdbg --batch` reports active threads, backtrace, and locals on the worker stop
		local String is batchOut: runSpecDbg(args: Array([
			'--batch', '--timeout', '20000',
			'--break', "{{targetSrc}}:27",
			'-e', 'threads',
			'-e', 'bt 10',
			'-e', 'locals',
			targetBin
		]));
		Assert:isTrue(batchOut:contains(needle: '╠ 0:'));
		Assert:isTrue(batchOut:contains(needle: 'scaled'));
	}

	local Function of String is runSpecDbg(Array of String is args){
		local ProcessPipe is p: ();
		Assert:isTrue(p:spawn(command: specDbgBin(), args: args));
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
