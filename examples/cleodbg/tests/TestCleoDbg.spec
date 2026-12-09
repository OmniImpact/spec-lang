#! specunit: suite
#! End-to-end CIMV test for [CleoDbgCoordinator] and [CleoDbgView].

Class of SpecUnitTest is TestCleoDbg{
	replace [String] is namespace: ['cleodbg', 'tests'];

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'sys', as Process()],
		['base', 'struct', Array],
		['cleodbg', 'coordinator', CleoDbgCoordinator],
		['cleodbg', 'view', CleoDbgView]
	];

	replace [Str] is testGroup: ['examples', 'cleodbg'];
	replace TestScope is testScope: TestScope:STRUCTURE;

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

		coord:runCommand(rawCmd: 'p 40 + 2');
		Assert:areEqualString('42', coord:lastCommandResult());
		coord:runCommand(rawCmd: 'c');
		Assert:isTrue(coord:isFinished());
		coord:close();
	}
}
