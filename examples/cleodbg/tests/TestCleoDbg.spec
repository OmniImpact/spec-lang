#! specunit: suite
#! End-to-end CIMV test for [CleoDbgCoordinator] and [CleoDbgView].

Class of SpecUnitTest is TestCleoDbg{
	replace [String] is namespace: ['cleodbg', 'tests'];

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'sys', as File()],
		['base', 'sys', as Process()],
		['base', 'struct', Array],
		['cleodbg', 'coordinator', CleoDbgCoordinator],
		['cleodbg', 'util', CleoDbgConstants],
		['cleodbg', 'view', CleoDbgView]
	];

	replace [Str] is testGroup: ['examples', 'cleodbg'];
	replace TestScope is testScope: TestScope:STRUCTURE;

	Function is testInitialPlaceholdersAndUnknownCommand(){
		local CleoDbgCoordinator is coord: ();
		Assert:areEqualString(CleoDbgConstants:EMPTY_BACKTRACE, coord:backtraceLines():get(index: 0, default: ''));
		Assert:areEqualString(CleoDbgConstants:EMPTY_LOCALS, coord:localLines():get(index: 0, default: ''));
		Assert:areEqualString(CleoDbgConstants:EMPTY_OUTPUT, coord:outputLines():get(index: 0, default: ''));

		coord:runCommand(rawCmd: 'bogus');
		Assert:isTrue(coord:lastCommandResult():contains(needle: "Unknown command 'bogus'"));

		coord:runCommand(rawCmd: 'q');
		Assert:isTrue(coord:isFinished());
	}

	Function is testCleoDbgCoordinatorSnapshot(){
		local String is targetSrc: 'utilities/specdbg/tests/DebugTarget.spec';
		local String is targetBin: '/tmp/cleodbg_test_target';
		local Int is rc: Process:execute(
			command: 'bin/spec',
			args: Array(['--quiet', '--debug', '-i', targetSrc, '-o', targetBin])
		);
		Assert:areEqualInt(0, rc);

		local CleoDbgCoordinator is coord: ();
		Assert:isTrue(coord:startSession(
			program: targetBin,
			targetArgs: Array(),
			lineBreaks: Array(["{{targetSrc}}:15"]),
			fnBreaks: Array(),
			timeoutMs: 8000
		));
		Assert:isFalse(coord:isFinished());
		Assert:isTrue(coord:statusSummary():contains(needle: 'STOPPED'));
		Assert:isTrue(coord:backtraceLines():length() >= 1);

		# Render Cleo snapshot without crashing
		local CleoDbgView is view: (coord: coord);
		view:renderSnapshot();

		coord:runCommand(rawCmd: 'frame 0');
		Assert:areEqualString('Selected frame #0', coord:lastCommandResult());

		coord:runCommand(rawCmd: 'p 40 + 2');
		Assert:areEqualString('42', coord:lastCommandResult());

		# Exercise interactive loop with scripted callbacks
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
		Assert:areEqualInt(1, renders);
		Assert:areEqualInt(1, outputs:length());
		Assert:areEqualString('Selected frame #0', outputs:get(index: 0, default: ''));

		coord:close();
		File:fileRemove(path: targetBin);
	}
}
