#! Package specifide:util
#! Background [ThreadScope] + [ProcessPipe] adapter streaming NDJSON [BuildEvent]s from `specbuild`/`spec`.

## Concrete [IBuildServicePort] running headless builds on a background worker thread.
Class of IBuildServicePort is BuildServiceAdapter{
	replace [String] is namespace: ['specifide', 'util'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'sys', [as Defer(), as Process(), ProcessPipe, SpinLock]],
		['specifide', 'coordinator', 'interfaces', [IBuildServicePort, IIdeHost, NoOpIdeHost]],
		['specifide', 'model', BuildEvent]
	];

	local Function is spawnTask: local Function(Function is _task){};
	local IIdeHost is host: NoOpIdeHost();
	local Boolean is hasSpawner: false;
	local SpinLock is lock: ();
	local ProcessPipe is pipe: ();
	local Int is buildGen: 0;
	local Boolean is active: false;
	local Boolean is cancelRequested: false;
	local Int is cancelAtMs: 0;
	local Boolean is sawDone: false;
	local Int is reqSeq: 0;
	local Array of BuildEvent is eventQueue: Array();

	## Initializes [BuildServiceAdapter] with a task [spawnTask], UI [host], and [enableWorker] toggle.
	replace Function is init(
		Function is spawnTask: local Function(Function is _task){},
		IIdeHost is host: NoOpIdeHost(),
		Boolean is enableWorker: false
	){
		:spawnTask: spawnTask;
		:host: host;
		hasSpawner: enableWorker;
	}

	local Function is enqueue(BuildEvent is ev){
		lock:lock();
		eventQueue:add(item: ev);
		lock:unlock();
	}

	local Function of String is drainBufferLines(String is buf, Boolean is isErr, Int is myGen){
		local String is cur: buf;
		local Int is nl: cur:indexOf(search: "\n");
		while { nl >= 0 } {
			local String is ln: cur:substring(start: 0, end: nl):trim();
			cur: cur:substring(start: nl + 1, end: cur:length());
			if { ln != '' } then {
				if { isErr } then {
					enqueue(ev: BuildEvent(
						eventType: 'diagnostic',
						origin: 'stderr',
						severity: 'error',
						source: 'build',
						message: ln,
						formatted: ln,
						rawJson: ln
					));
				} else {
					local BuildEvent is parsed: BuildEvent:parseJsonLine(rawLine: ln);
					if { parsed:eventType == 'build_done' } then {
						lock:lock();
						if { buildGen == myGen } then { sawDone: true; }
						lock:unlock();
					}
					enqueue(ev: parsed);
				}
			}
			nl: cur:indexOf(search: "\n");
		}
		return cur;
	}

	local Function is finishBuildWorker(Int is myGen, String is outBuf, String is errBuf){
		local String is remO: '';
		local String is remE: '';
		local Int is rc: -1;
		local Boolean is wasCan: false;
		local Boolean is hadDone: false;
		local Boolean is isCurrent: false;
		lock:lock();
		if { buildGen == myGen && active } then {
			isCurrent: true;
			remO: pipe:readChunk(maxBytes: 16384);
			remE: pipe:readErrChunk(maxBytes: 16384);
			rc: pipe:exitCode();
			wasCan: cancelRequested;
			hadDone: sawDone;
			pipe:close();
			active: false;
		}
		lock:unlock();
		if { !isCurrent } then { return; }
		if { outBuf != '' || remO != '' } then {
			drainBufferLines(buf: "{{outBuf}}{{remO}}\n", isErr: false, myGen: myGen);
		}
		if { errBuf != '' || remE != '' } then {
			drainBufferLines(buf: "{{errBuf}}{{remE}}\n", isErr: true, myGen: myGen);
		}
		if { !hadDone && !sawDone } then {
			enqueue(ev: BuildEvent(
				eventType: 'process_exit',
				origin: 'specifide',
				ok: rc == 0 && !wasCan,
				cancelled: wasCan,
				exitCode: if({ rc >= 0 }, { rc }, { if({ wasCan }, { 130 }, { 1 }) })
			));
		}
	}

	replace Function of Boolean is startBuild(String is command, Array of String is args, String is cwd){
		stop();
		local ProcessPipe is p: ();
		if { !p:spawn(command: command, args: args, cwd: cwd) } then {
			enqueue(ev: BuildEvent(
				eventType: 'build_done',
				origin: 'specifide',
				ok: false,
				exitCode: 1,
				error: "Failed to spawn '{{command}}'."
			));
			return false;
		}
		lock:lock();
		buildGen: buildGen + 1;
		local Int is myGen: buildGen;
		pipe: p;
		active: true;
		cancelRequested: false;
		cancelAtMs: 0;
		sawDone: false;
		lock:unlock();

		if { !hasSpawner } then { return true; }
		local >>BuildServiceAdapter<< is selfQ: ();
		selfQ:push(item: :);
		local >>IIdeHost<< is hostQ: ();
		hostQ:push(item: host);
		local Function is spawner: spawnTask;
		spawner(local Function(){
			local BuildServiceAdapter is selfRef: selfQ:pop(default: BuildServiceAdapter());
			local IIdeHost is wHost: hostQ:pop(default: NoOpIdeHost());
			local String is outBuf: '';
			local String is errBuf: '';
			local Int is lastStatusMs: Process:clockMs();
			while { true } {
				selfRef:lock:lock();
				local Boolean is ours: selfRef:buildGen == myGen && selfRef:active;
				local Boolean is alive: if({ ours }, { selfRef:pipe:isAlive() }, { false });
				local String is oc: if({ ours }, { selfRef:pipe:readChunk(maxBytes: 8192) }, { '' });
				local String is ec: if({ ours }, { selfRef:pipe:readErrChunk(maxBytes: 4096) }, { '' });
				local Boolean is timedOutCancel: ours && selfRef:cancelRequested
					&& (Process:clockMs() - selfRef:cancelAtMs >= 300);
				selfRef:lock:unlock();

				if { oc != '' } then {
					outBuf: selfRef:drainBufferLines(buf: "{{outBuf}}{{oc}}", isErr: false, myGen: myGen);
					wHost:requestUiRedraw();
				}
				if { ec != '' } then {
					errBuf: selfRef:drainBufferLines(buf: "{{errBuf}}{{ec}}", isErr: true, myGen: myGen);
					wHost:requestUiRedraw();
				}
				if { !ours } then { return; }
				if { !alive || timedOutCancel } then {
					selfRef:finishBuildWorker(myGen: myGen, outBuf: outBuf, errBuf: errBuf);
					wHost:requestUiRedraw();
					return;
				}
				local Int is nowMs: Process:clockMs();
				if { nowMs - lastStatusMs >= 500 } then {
					lastStatusMs: nowMs;
					selfRef:requestStatus();
				}
				if { oc == '' && ec == '' } then {
					Process:sleep(milliseconds: 10);
				}
			}
		});
		return true;
	}

	replace Function is requestStatus(){
		lock:lock();
		if { active && !cancelRequested } then {
			reqSeq: reqSeq + 1;
			pipe:write(text: "{\"cmd\":\"status\",\"id\":\"s{{reqSeq}}\"}\n");
		}
		lock:unlock();
	}

	replace Function is cancel(){
		lock:lock();
		if { active && !cancelRequested } then {
			cancelRequested: true;
			cancelAtMs: Process:clockMs();
			pipe:write(text: "{\"cmd\":\"cancel\"}\n");
		}
		lock:unlock();
	}

	replace Function of Boolean is isRunning(){
		lock:lock();
		local Boolean is r: active;
		lock:unlock();
		return r;
	}

	replace Function of Array of BuildEvent is drainEvents(){
		local Array of BuildEvent is out: Array();
		lock:lock();
		times eventQueue:length() { (Int is i)
			out:add(item: eventQueue:get(index: i));
		}
		eventQueue:clear();
		lock:unlock();
		return out;
	}

	replace Function is stop(){
		lock:lock();
		buildGen: buildGen + 1;
		if { active } then {
			cancelRequested: true;
			cancelAtMs: Process:clockMs();
			pipe:write(text: "{\"cmd\":\"cancel\"}\n");
			if { !hasSpawner } then {
				pipe:close();
				active: false;
			}
		}
		lock:unlock();
	}
}
