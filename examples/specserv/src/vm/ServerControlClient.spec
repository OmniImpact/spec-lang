#! Package specserv:vm
#! Control-port TCP client and subprocess lifecycle manager for the SpecServ daemon.

Class is ServerControlClient{
	replace [String] is namespace: ['specserv', 'vm'];

	merge [[String]] is using: [
		['specserv', 'model', ServerConfig],
		['base', 'core', SpecError],
		['base', 'net', [as Socket(), NetError]],
		['base', 'struct', Array],
		['base', 'sys', [as Dir(), as File(), as Process(), as Time()]],
		['base', 'sys', 'thread', [Channel, ThreadScope]]
	];

	Int is controlPort: 0;
	Int is logCursor: 0;
	Int is cpuTenthsPct: 0;
	Int is memKb: 0;
	Int is reqLast60s: 0;
	Int is lastStatsRefreshMs: 0;
	Channel of Int is exitChannel: Channel:bounded(capacity: 4);

	## Locates the compiled `specserv` binary next to the current executable or under `bin/`.
	Function of String is findSpecServBinary(){
		local String is exeDirPath: exeDir();
		if({ exeDirPath != '' && fileExists(path: exeDirPath . '/specserv') }, {
			return exeDirPath . '/specserv';
		});
		if({ fileExists(path: 'bin/specserv') }, { return 'bin/specserv'; });
		return 'specserv';
	}

	## Chooses a local control port that does not collide with any configured site port.
	Function of Int is pickControlPort(ServerConfig is config){
		local Int is candidate: 47900 + (getPid() % 500);
		local Boolean is clash: true;
		while({ clash }, {
			clash: false;
			times(count: config:sites:length(), worker: local Function(Int is i){
				if({ config:sites:get(index: i):port == candidate }, {
					clash: true;
				});
			});
			if({ clash }, {
				candidate++;
			});
		});
		return candidate;
	}

	## Sends a single-line command [cmd] to the active control port and returns the response body.
	Function of String is sendControl(String is cmd){
		if({ controlPort <= 0 }, { return ''; });
		local Boolean is ok: true;
		local Socket is sock: connect(host: '127.0.0.1', port: controlPort, timeoutMs: 250, onError: local Function(SpecError of NetError is _e){
			ok: false;
		});
		if({ !ok || !sock:isOpen() }, {
			return '';
		});
		sock:setTimeout(timeoutMs: 500);
		sock:sendString(text: cmd . "\n", onError: local Function(SpecError of NetError is _e){
			ok: false;
		});
		local String is out: '';
		if({ ok }, {
			local Boolean is reading: true;
			while({ reading }, {
				local String is chunk: sock:receiveString(maxBytes: 8192, onError: local Function(SpecError of NetError is _e){});
				if({ chunk == '' }, {
					reading: false;
				}, {
					out: out . chunk;
				});
			});
		});
		sock:close();
		return out;
	}

	## Parses a `STATS <cpu> <memKb> <req60s>` line into cached telemetry fields.
	Function is parseStatsLine(String is ln){
		local String is rest: ln:substring(start: 6, end: ln:length()):trim();
		local Array of String is parts: rest:split(delimiter: ' ');
		if({ parts:length() >= 3 }, {
			cpuTenthsPct: parts:get(index: 0, default: '0'):parseInt(default: 0);
			memKb: parts:get(index: 1, default: '0'):parseInt(default: 0);
			reqLast60s: parts:get(index: 2, default: '0'):parseInt(default: 0);
		});
	}

	## Formats the CPU, memory, and request-rate title banner for the log panel.
	Function of String is formatStatsTitle(){
		local String is cpuStr: (cpuTenthsPct / 10) as String . '.' . (cpuTenthsPct % 10) as String . '%';
		local String is memStr: if({ memKb >= 1024 }, { ((memKb / 1024) as String) . ' MB' }, { (memKb as String) . ' KB' });
		local Int is hund: (reqLast60s * 100 + 30) / 60;
		local Int is frac: hund % 100;
		local String is fracStr: if({ frac < 10 }, { '0' . (frac as String) }, { frac as String });
		local String is reqStr: ((hund / 100) as String) . '.' . fracStr . ' req/s (1m)';
		return ' CPU ' . cpuStr . ' · Mem ' . memStr . ' · ' . reqStr . ' ';
	}

	## Probes [port] for an already-running SpecServ instance, delivering initial log lines to [onLog].
	Function of Boolean is probeExisting(Int is port, Function is onLog){
		controlPort: port;
		local String is resp: sendControl(cmd: 'LOGS 0');
		if({ resp != '' && (resp:startsWith(prefix: 'LOG ') || resp:startsWith(prefix: 'END ')) }, {
			local Array of String is lines: resp:split(delimiter: "\n");
			times(count: lines:length(), worker: local Function(Int is i){
				local String is ln: lines:get(index: i, default: '');
				if({ ln:startsWith(prefix: 'LOG ') }, {
					onLog(ln:substring(start: 4, end: ln:length()));
				}, {
					if({ ln:startsWith(prefix: 'STATS ') }, {
						parseStatsLine(ln: ln);
					}, {
						if({ ln:startsWith(prefix: 'END ') }, {
							local Int is nextCur: ln:substring(start: 4, end: ln:length()):trim():parseInt(default: 0);
							if({ nextCur > logCursor }, { logCursor: nextCur; });
						});
					});
				});
			});
			return true;
		});
		controlPort: 0;
		return false;
	}

	## Spawns the SpecServ daemon on a fresh control port and returns the resolved binary path.
	Function of String is spawn(ServerConfig is config, String is configPath, String is logFilePath, Boolean is allowThreads){
		controlPort: pickControlPort(config: config);
		logCursor: 0;
		while({ exitChannel:tryReceive(default: -1) != -1 }, {});

		local String is binPath: findSpecServBinary();
		local Array of String is procArgs: Array(['--config', configPath, '--control-port', controlPort as String]);
		if({ logFilePath != '' }, {
			procArgs:add(item: '--log-file');
			procArgs:add(item: logFilePath);
		});
		local Channel of Int is doneCh: exitChannel;

		if({ allowThreads }, {
			ThreadScope:dispatch(task: local Function(){
				local Int is code: execute(command: binPath, args: procArgs);
				doneCh:send(item: code);
			});
		});
		return binPath;
	}

	## Sends `STOP` to the running daemon and resets connection and telemetry state.
	Function is stop(Boolean is allowThreads, Boolean is attachedExternal){
		if({ allowThreads }, {
			if({ attachedExternal }, {
				local Int is tries: 0;
				local Boolean is ack: false;
				while({ !ack && tries < 10 }, {
					local String is r: sendControl(cmd: 'STOP');
					if({ r:contains(needle: 'OK') }, { ack: true; }, {
						sleep(milliseconds: 25);
						tries++;
					});
				});
			}, {
				local Int is waited: 0;
				local Boolean is exited: false;
				local Boolean is sentStop: false;
				while({ !exited && waited < 60 }, {
					if({ !sentStop }, {
						local String is r: sendControl(cmd: 'STOP');
						if({ r:contains(needle: 'OK') }, {
							sentStop: true;
						});
					});
					if({ exitChannel:tryReceive(default: -9999) != -9999 }, {
						exited: true;
					}, {
						sleep(milliseconds: 25);
						waited++;
					});
				});
			});
		});
		reset();
	}

	## Resets control port and cached resource stats.
	Function is reset(){
		controlPort: 0;
		cpuTenthsPct: 0;
		memKb: 0;
		reqLast60s: 0;
	}

	## Polls incremental logs and stats from the daemon, invoking [onLog] for each new line.
	Function of Boolean is pollLogs(Function is onLog){
		local Boolean is anyNew: false;
		if({ controlPort <= 0 }, { return false; });
		local String is resp: sendControl(cmd: 'LOGS ' . (logCursor as String));
		if({ resp == '' }, { return false; });
		local Array of String is lines: resp:split(delimiter: "\n");
		times(count: lines:length(), worker: local Function(Int is i){
			local String is ln: lines:get(index: i, default: '');
			if({ ln:startsWith(prefix: 'LOG ') }, {
				onLog(ln:substring(start: 4, end: ln:length()));
				anyNew: true;
			}, {
				if({ ln:startsWith(prefix: 'STATS ') }, {
					local Int is prevCpu: cpuTenthsPct;
					local Int is prevMem: memKb;
					local Int is prevReq: reqLast60s;
					parseStatsLine(ln: ln);
					local Int is nowMs: monotonicMs();
					if({ cpuTenthsPct != prevCpu || memKb != prevMem || reqLast60s != prevReq || (nowMs - lastStatsRefreshMs >= 1000) }, {
						lastStatsRefreshMs: nowMs;
						anyNew: true;
					});
				}, {
					if({ ln:startsWith(prefix: 'END ') }, {
						local Int is nextCur: ln:substring(start: 4, end: ln:length()):trim():parseInt(default: logCursor);
						if({ nextCur > logCursor }, {
							logCursor: nextCur;
						});
					});
				});
			});
		});
		return anyNew;
	}

	## Non-blocking check for child process exit; returns `-9999` while still running.
	Function of Int is pollExitCode(){
		exitChannel:tryReceive(default: -9999)
	}
}
