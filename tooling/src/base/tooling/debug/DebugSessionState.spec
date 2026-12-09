#! Package base:tooling:debug
#! Reactive emitter bundle holding observable state for a CIMV [DebugSessionCoordinator].

Class is DebugSessionState{
	replace [String] is namespace: ['base', 'tooling', 'debug'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, IntEmitter, ListEmitter, TextEmitter]],
		['base', 'tooling', 'debug', [DapFrame, DapThread, DapVariable]]
	];

	BoolEmitter is running: (initial: false);
	BoolEmitter is stopped: (initial: false);
	BoolEmitter is exited: (initial: false);
	IntEmitter is activeThreadId: (initial: -1);
	IntEmitter is selectedFrameIdx: (initial: 0);
	TextEmitter is stopReason: (initial: '');
	TextEmitter is stopDescription: (initial: '');
	TextEmitter is lastError: (initial: '');
	TextEmitter is programOutput: (initial: '');
	ListEmitter of DapFrame is frames: (initial: []);
	ListEmitter of DapThread is threads: (initial: []);
	ListEmitter of DapVariable is locals: (initial: []);
}
