#! specunit: suite
#! Comprehensive CIMV tests for [CleoDbgCoordinator] and [CleoDbgView].

Class of SpecUnitTest is TestCleoDbg{
	replace [String] is namespace: ['cleodbg', 'tests'];

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'sys', as File()],
		['base', 'sys', as Process()],
		['base', 'sys', as Uri()],
		['base', 'struct', Array],
		['base', 'tooling', 'debug', [DapFrame, DapStopEvent, DapVariable]],
		['cleodbg', 'coordinator', CleoDbgCoordinator],
		['cleodbg', 'tests', MockDapClient],
		['cleodbg', 'util', [CleoDbgConstants, DapClientAdapter]],
		['cleodbg', 'view', CleoDbgView]
	];

	replace [Str] is testGroup: ['examples', 'cleodbg'];
	replace TestScope is testScope: TestScope:STRUCTURE;

	local Function of String is specCompilerBin(){
		if { Process:osName() == 'windows' } then { return 'bin/spec.exe'; }
		return 'bin/spec';
	}

	local Function of String is tempTargetBin(String is stem){
		local String is ext: if({ Process:osName() == 'windows' }, { '.exe' }, { '' });
		return "{{Uri:systemTempDir()}}/{{stem}}{{ext}}";
	}

	local Function of String is compileDebugTarget(String is outPath){
		local String is targetSrc: 'utilities/specdbg/tests/DebugTarget.spec';
		local Int is rc: Process:execute(
			command: specCompilerBin(),
			args: Array(['--quiet', '--debug', '--plugin', 'specobj', '--plugin', 'specstruct', '-i', targetSrc, '-o', outPath])
		);
		Assert:areEqualInt(0, rc);
		return targetSrc;
	}

	Function is testInitialPlaceholdersAndCommandDispatch(){
		local CleoDbgCoordinator is coord: (client: MockDapClient());
		Assert:areEqualString('cleodbg · ', coord:sessionTitle());
		Assert:areEqualString('Idle', coord:statusSummary());
		Assert:isFalse(coord:isFinished());
		Assert:areEqualString(CleoDbgConstants:EMPTY_BACKTRACE, coord:backtraceLines():get(index: 0, default: ''));
		Assert:areEqualString(CleoDbgConstants:EMPTY_LOCALS, coord:localLines():get(index: 0, default: ''));
		Assert:areEqualString(CleoDbgConstants:EMPTY_OUTPUT, coord:outputLines():get(index: 0, default: ''));

		# Blank command is a no-op
		coord:runCommand(rawCmd: '   ');
		Assert:areEqualString('', coord:lastCommandResult());
		Assert:isFalse(coord:isFinished());

		# Unknown command produces help hint
		coord:runCommand(rawCmd: 'bogus');
		Assert:isTrue(coord:lastCommandResult():contains(needle: "Unknown command 'bogus'"));
		Assert:isTrue(coord:lastCommandResult():contains(needle: CleoDbgConstants:COMMAND_HELP));

		# Both q and quit finish the session
		coord:runCommand(rawCmd: 'q');
		Assert:isTrue(coord:isFinished());

		local CleoDbgCoordinator is coord2: (client: MockDapClient());
		coord2:runCommand(rawCmd: 'quit');
		Assert:isTrue(coord2:isFinished());
	}

	Function is testHeadlessMockSessionAndCommands(){
		local MockDapClient is mock: (
			outText: "hello\nworld",
			evalResult: '99',
			mockFrames: Array([
				DapFrame(id: 10, name: 'main', file: 'app.spec', line: 12),
				DapFrame(id: 11, name: 'helper', file: 'util.spec', line: 4)
			]),
			mockLocals: Array([
				DapVariable(name: 'count', typeName: 'Int', value: '7')
			]),
			stopEvents: Array([
				DapStopEvent(stopped: true, reason: 'breakpoint', threadId: 3, description: 'hit bp'),
				DapStopEvent(stopped: true, reason: 'step', threadId: 3, description: 'stepped'),
				DapStopEvent(exited: true, reason: 'exited', exitCode: 0)
			])
		);
		local CleoDbgCoordinator is coord: (client: mock);
		Assert:isTrue(coord:startSession(
			program: '/tmp/app',
			targetArgs: Array(),
			lineBreaks: Array(['app.spec:12']),
			fnBreaks: Array(['main'])
		));
		Assert:areEqualString('cleodbg · /tmp/app', coord:sessionTitle());
		Assert:isFalse(coord:isFinished());
		Assert:isTrue(coord:state:stopped);
		Assert:isTrue(coord:statusSummary():contains(needle: 'STOPPED'));
		Assert:areEqualInt(2, coord:backtraceLines():length());
		Assert:isTrue(coord:backtraceLines():get(index: 0, default: ''):startsWith(prefix: '> #0'));
		Assert:areEqualString('count : Int = 7', coord:localLines():get(index: 0, default: ''));
		Assert:areEqualInt(2, coord:outputLines():length());
		Assert:areEqualInt(1, mock:recordedBpFiles:length());
		Assert:areEqualInt(1, mock:recordedFnBps:length());

		coord:runCommand(rawCmd: 'frame 1');
		Assert:areEqualString('Selected frame #1', coord:lastCommandResult());
		Assert:isTrue(coord:backtraceLines():get(index: 1, default: ''):startsWith(prefix: '> #1'));

		coord:runCommand(rawCmd: 'p count + 1');
		Assert:areEqualString('99', coord:lastCommandResult());

		coord:runCommand(rawCmd: 'n');
		Assert:isFalse(coord:isFinished());
		Assert:isTrue(coord:statusSummary():contains(needle: 'STOPPED'));

		coord:runCommand(rawCmd: 'c');
		Assert:isTrue(coord:isFinished());
		Assert:isFalse(coord:state:stopped);
		Assert:isTrue(coord:statusSummary():contains(needle: 'EXITED'));

		coord:close();
		Assert:isTrue(mock:closed);
	}

	Function is testHeadlessMockInitFailure(){
		local MockDapClient is mock: (initOk: false, errText: 'handshake error');
		local CleoDbgCoordinator is coord: (client: mock);
		Assert:isFalse(coord:startSession(
			program: '/tmp/app',
			targetArgs: Array(),
			lineBreaks: Array(),
			fnBreaks: Array()
		));
		Assert:isTrue(coord:isFinished());
		Assert:isTrue(coord:statusSummary():contains(needle: 'handshake error'));
		Assert:isTrue(mock:closed);
	}

	Function is testStartSessionInvalidAdapterFailsCleanly(){
		local CleoDbgCoordinator is coord: (client: DapClientAdapter());
		local Boolean is started: coord:startSession(
			program: '/tmp/cleodbg_nonexistent_bin',
			targetArgs: Array(),
			lineBreaks: Array(),
			fnBreaks: Array(),
			gdbPath: '/nonexistent/dap-adapter-binary'
		);
		Assert:isFalse(started);
		Assert:isTrue(coord:isFinished());
		Assert:isTrue(coord:statusSummary():contains(needle: 'Failed to start DAP adapter'));
		coord:close();
	}

	Function is testSteppingFramesLocalsAndInteractiveLoop(){
		local String is targetBin: tempTargetBin(stem: 'cleodbg_test_target_step');
		local String is targetSrc: compileDebugTarget(outPath: targetBin);

		local CleoDbgCoordinator is coord: (client: DapClientAdapter());
		Assert:isTrue(coord:startSession(
			program: targetBin,
			targetArgs: Array(['arg1']),
			lineBreaks: Array(["{{targetSrc}}:15"]),
			fnBreaks: Array(),
			timeoutMs: 8000
		));
		Assert:areEqualString("cleodbg · {{targetBin}}", coord:sessionTitle());
		Assert:isFalse(coord:isFinished());
		Assert:isTrue(coord:statusSummary():contains(needle: 'STOPPED'));
		Assert:isTrue(coord:backtraceLines():length() >= 1);
		Assert:isTrue(coord:localLines():length() >= 1);

		# Render Cleo snapshot while stopped
		local CleoDbgView is view: (coord: coord);
		view:renderSnapshot();

		# Frame selection (valid and clamped out-of-bounds)
		coord:runCommand(rawCmd: 'frame 0');
		Assert:areEqualString('Selected frame #0', coord:lastCommandResult());
		coord:runCommand(rawCmd: 'frame 99');
		Assert:areEqualString('Selected frame #99', coord:lastCommandResult());
		Assert:isTrue(coord:localLines():length() >= 1);
		coord:runCommand(rawCmd: 'f 0');
		Assert:areEqualString('Selected frame #0', coord:lastCommandResult());

		# Expression evaluation
		coord:runCommand(rawCmd: 'p 40 + 2');
		Assert:areEqualString('42', coord:lastCommandResult());

		# Step over (n) from line 15 -> 16
		coord:runCommand(rawCmd: 'n');
		Assert:isFalse(coord:isFinished());
		Assert:isTrue(coord:statusSummary():contains(needle: 'STOPPED'));

		# Exercise interactive loop with scripted callbacks until exit
		local Int is step: 0;
		local Int is renders: 0;
		local Array of String is outputs: Array();
		coord:runInteractive(
			onRender: local Function(){ renders: renders + 1; },
			onReadLine: local Function of String(){
				step: step + 1;
				if { step == 1 } then { return 'f 0'; }
				return 'c';
			},
			onOutput: local Function(String is msg){ outputs:add(item: msg); }
		);
		Assert:isTrue(coord:isFinished());
		Assert:isTrue(coord:statusSummary():contains(needle: 'EXITED'));
		Assert:areEqualInt(1, renders);
		Assert:areEqualInt(1, outputs:length());
		Assert:areEqualString('Selected frame #0', outputs:get(index: 0, default: ''));

		# Render snapshot after exit (placeholders restored for backtrace/locals)
		view:renderSnapshot();
		Assert:areEqualString(CleoDbgConstants:EMPTY_BACKTRACE, coord:backtraceLines():get(index: 0, default: ''));
		Assert:areEqualString(CleoDbgConstants:EMPTY_LOCALS, coord:localLines():get(index: 0, default: ''));

		coord:close();
		File:fileRemove(path: targetBin);
	}

	Function is testStopAtEntryAndFunctionBreakpoint(){
		local String is targetBin: tempTargetBin(stem: 'cleodbg_test_target_entry');
		compileDebugTarget(outPath: targetBin);

		local CleoDbgCoordinator is coord: (client: DapClientAdapter());
		Assert:isTrue(coord:startSession(
			program: targetBin,
			targetArgs: Array(),
			lineBreaks: Array(),
			fnBreaks: Array(['DebugTarget_init']),
			stopAtEntry: true,
			timeoutMs: 8000
		));
		Assert:isFalse(coord:isFinished());
		Assert:isTrue(coord:statusSummary():contains(needle: 'STOPPED'));

		# Continue from entry to function breakpoint, then to exit
		coord:runCommand(rawCmd: 'c');
		if { !coord:isFinished() } then {
			Assert:isTrue(coord:statusSummary():contains(needle: 'STOPPED'));
			coord:runCommand(rawCmd: 'c');
		}
		Assert:isTrue(coord:isFinished());
		coord:close();
		File:fileRemove(path: targetBin);
	}
}
