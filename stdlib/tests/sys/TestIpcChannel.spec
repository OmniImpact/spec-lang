#! specunit: suite
#! Loopback round-trip, multi-line framing, EOF, and cleanup tests for `base:sys:IpcChannel`.

Class of SpecUnitTest is TestIpcChannel{
	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, Assert]],
		['base', 'sys', [as File(), IpcChannel, as Time()]],
		['base', 'sys', 'thread', [Task, TaskWorker, ThreadScope]]
	];

	replace [Str] is testGroup: ['sys', 'ipc'];
	replace TestScope is testScope: TestScope:BEHAVIOR;

	Function is testRoundTripAndMultiLineFraming(){
		local String is ep: IpcChannel:uniqueEndpoint(prefix: 'spec_ipc_test');
		local IpcChannel is srv: ();
		Assert:isTrue(srv:listen(endpoint: ep));

		local String is cliStatus: '';
		local String is l1: '';
		local String is l2: '';
		local String is l3: '';
		local String is l4: '';
		local Boolean is sawEof: false;
		local Boolean is peerOpened: false;
		ThreadScope:open(body: { (ThreadScope is scope)
			local Task of String is cliTask: scope:spawn(worker: Class of TaskWorker of String { (String is targetEp: ep)
				replace Function of String is run(){
					local IpcChannel is cli: ();
					if { !cli:connect(endpoint: targetEp, timeoutMs: 2000) } then { return 'connect_fail'; }
					local Boolean is ok1: cli:sendLine(line: '{"step":1,"status":"running"}');
					local Boolean is ok2: cli:sendLine(line: '{"step":1,"status":"done"}');
					local Boolean is ok3: cli:sendLine(line: '{"done":true}');
					Time:sleepMs(ms: 20);
					cli:close();
					return if({ ok1 && ok2 && ok3 }, { 'ok' }, { 'send_fail' });
				}
			});
			local IpcChannel is peer: srv:accept(timeoutMs: 2000);
			peerOpened: peer:isOpen();
			l1: peer:recvLine(timeoutMs: 2000);
			l2: peer:recvLine(timeoutMs: 2000);
			l3: peer:recvLine(timeoutMs: 2000);
			l4: peer:recvLine(timeoutMs: 500);
			sawEof: peer:atEof();
			peer:close();
			peer:close();
			cliStatus: cliTask:await();
		});
		Assert:isTrue(peerOpened);
		Assert:areEqualString('{"step":1,"status":"running"}', l1);
		Assert:areEqualString('{"step":1,"status":"done"}', l2);
		Assert:areEqualString('{"done":true}', l3);
		Assert:areEqualString('', l4);
		Assert:isTrue(sawEof);
		Assert:areEqualString('ok', cliStatus);
		srv:close();
		srv:close();
		Assert:isFalse(File:fileExists(path: ep));
	}

	Function is testAcceptTimeout(){
		local String is ep: IpcChannel:uniqueEndpoint(prefix: 'spec_ipc_timeout');
		local IpcChannel is srv: ();
		Assert:isTrue(srv:listen(endpoint: ep));
		local IpcChannel is peer: srv:accept(timeoutMs: 60);
		Assert:isFalse(peer:isOpen());
		srv:close();
		Assert:isFalse(File:fileExists(path: ep));
	}
}
