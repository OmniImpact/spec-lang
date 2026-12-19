#! Package specifide:util
#! Concrete [IPtyPort] adapter managing a [Pty] and background reader task in [ThreadScope].

## Spawns a pseudo-terminal and streams output chunks off the UI thread with synchronized teardown.
Class of IPtyPort is PtyPortAdapter{
	replace [String] is namespace: ['specifide', 'util'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'sys', [Pty, SpinLock, as Defer()]],
		['base', 'sys', as Process()],
		['specifide', 'coordinator', 'interfaces', [IIdeHost, IPtyPort, NoOpIdeHost]]
	];

	local Pty is pty: ();
	local SpinLock is ioLock: ();
	local Function is spawnTask: local Function(Function is _task){};
	local |Boolean| is stopping: false;
	local |Boolean| is exited: false;
	local |Boolean| is readerActive: false;

	## Initializes [PtyPortAdapter] using [spawnTask] to schedule its background reader.
	replace Function is init(
		Function is spawnTask: local Function(Function is _task){}
	){
		:spawnTask: spawnTask;
	}

	replace Function of Boolean is spawn(String is command, String is cwd, Int is cols, Int is rows){
		return spawnWithArgs(command: command, args: Array(), cwd: cwd, cols: cols, rows: rows);
	}

	replace Function of Boolean is spawnWithArgs(String is command, Array of String is args, String is cwd, Int is cols, Int is rows){
		ioLock:lock();
		Defer:push(action: { ioLock:unlock(); });
		local Boolean is ok: pty:spawn(command: command, args: args, cwd: cwd, cols: cols, rows: rows);
		if { ok } then {
			stopping:set(value: false);
			exited:set(value: false);
		}
		return ok;
	}

	replace Function of Int is childPid(){
		ioLock:lock();
		Defer:push(action: { ioLock:unlock(); });
		return pty:childPid();
	}

	replace Function is startReader(>>String<< is outChannel, IIdeHost is host){
		readerActive:set(value: true);
		local >>PtyPortAdapter<< is selfQ: ();
		selfQ:push(item: :);
		local >>IIdeHost<< is hostQ: ();
		hostQ:push(item: host);
		local >>String<< is chOut: outChannel;
		local Function is spawner: spawnTask;
		spawner(local Function(){
			local PtyPortAdapter is wSelf: selfQ:pop(default: PtyPortAdapter());
			local IIdeHost is wHost: hostQ:pop(default: NoOpIdeHost());
			forever {
				if { wSelf:stopping:get() } then {
					wSelf:readerActive:set(value: false);
					return false;
				}
				wSelf:ioLock:lock();
				local String is chunk: '';
				local Boolean is alive: false;
				if { !wSelf:stopping:get() } then {
					chunk: wSelf:pty:readChunk(maxBytes: 32768);
					if { chunk:length() == 0 } then {
						alive: wSelf:pty:isAlive();
					}
				}
				wSelf:ioLock:unlock();
				if { wSelf:stopping:get() } then {
					wSelf:readerActive:set(value: false);
					return false;
				}
				if { chunk:length() > 0 } then {
					chOut:push(item: chunk);
					wHost:requestUiRedraw();
					Process:sleep(milliseconds: 1);
					return true;
				}
				if { !alive } then {
					wSelf:exited:set(value: true);
					wSelf:readerActive:set(value: false);
					wHost:requestUiRedraw();
					return false;
				}
				Process:sleep(milliseconds: 8);
				return true;
			}
		});
	}

	replace Function is write(String is text){
		ioLock:lock();
		Defer:push(action: { ioLock:unlock(); });
		if { !stopping:get() } then {
			pty:write(text: text);
		}
	}

	replace Function is resize(Int is cols, Int is rows){
		ioLock:lock();
		Defer:push(action: { ioLock:unlock(); });
		if { !stopping:get() } then {
			pty:resize(cols: cols, rows: rows);
		}
	}

	replace Function of Boolean is isExited(){
		return exited:get();
	}

	replace Function is close(){
		stopping:set(value: true);
		ioLock:lock();
		Defer:push(action: { ioLock:unlock(); });
		pty:close();
		exited:set(value: true);
	}
}
