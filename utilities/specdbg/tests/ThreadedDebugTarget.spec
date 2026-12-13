#! Fixture target compiled with `spec --debug` for cross-thread [TestSpecDbg] tests.

Class is ThreadedDebugTarget{
	replace [String] is namespace: ['specdbg', 'fixture'];

	merge [[String]] is using: [
		['base', 'sys', as Output()],
		['base', 'sys', 'thread', [ThreadScope, Task, TaskWorker, ThreadPriority]],
		['base', 'core', SpecError]
	];

	replace Function is init(){
		local <<WorkerCfg>> is cfg: WorkerCfg(label: 'dbg-job', factor: 7);
		local >>String<< is logs: ();
		local >>Int<< is results: ();
		local |Int| is counter: 10;

		ThreadScope:open(
			onError: local Function of Boolean(SpecError is err){ return false; },
			body: { (ThreadScope is scope)
				local Task of Int is t: scope:spawn(
					priority: ThreadPriority:NORMAL,
					worker: Class of TaskWorker of Int {
						(<<WorkerCfg>> is cfg: cfg, >>String<< is logs: logs, |Int| is counter: counter)
						replace Function of Int is run(){
							local Int is scaled: cfg:factor * 6;
							counter:add(delta: scaled);
							logs:push(item: cfg:label);
							return scaled;
						}
					}
				);
				results:push(item: t:await());
			}
		);

		local String is msg: logs:pop(default: '');
		local Int is result: results:pop(default: 0);
		local Int is finalCount: counter:get();
		Output:line("{{msg}}:{{result}}:{{finalCount}}");
	}
}

Class is WorkerCfg{
	String is label: '';
	Int is factor: 0;
}
