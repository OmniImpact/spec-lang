#! Package specifide:util
#! Background [FileWatcher] adapter pushing coalesced events onto a UI-thread-drained queue.

## Concrete [IFileWatcherPort] wrapping `base:sys:FileWatcher` safely across threads.
Class of IFileWatcherPort is FileWatcherAdapter{
	replace [String] is namespace: ['specifide', 'util'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'sys', [FileWatchEvent, FileWatcher, SpinLock]],
		['specifide', 'coordinator', 'interfaces', [IFileWatcherPort, IIdeHost, NoOpIdeHost]]
	];

	local Function is spawnTask: local Function(Function is _task){};
	local IIdeHost is host: NoOpIdeHost();
	local Boolean is hasSpawner: false;
	local SpinLock is lock: ();
	local Int is watchGen: 0;
	local Array of FileWatchEvent is eventQueue: Array();

	## Initializes [FileWatcherAdapter] with [spawnTask], UI redraw [host], and [enableWorker] toggle.
	replace Function is init(
		Function is spawnTask: local Function(Function is _task){},
		IIdeHost is host: NoOpIdeHost(),
		Boolean is enableWorker: false
	){
		:spawnTask: spawnTask;
		:host: host;
		hasSpawner: enableWorker;
	}

	local Function of Boolean is shouldIgnorePath(String is path){
		if { path == '' } then { return true; }
		if { path:contains(needle: '.tmp.') } then { return true; }
		if { path:contains(needle: '/.specifide/') || path:endsWith(suffix: '/.specifide') } then { return true; }
		return false;
	}

	local Function is enqueue(Int is myGen, FileWatchEvent is ev){
		if { shouldIgnorePath(path: ev:path) } then { return; }
		lock:lock();
		if { watchGen == myGen } then {
			eventQueue:add(item: ev);
		}
		lock:unlock();
		host:requestUiRedraw();
	}

	local Function of Boolean is isGenCurrent(Int is myGen){
		lock:lock();
		local Boolean is ok: watchGen == myGen;
		lock:unlock();
		return ok;
	}

	replace Function is start(String is rootDir){
		stop();
		if { rootDir == '' || !hasSpawner } then { return; }
		lock:lock();
		local Int is myGen: watchGen;
		lock:unlock();

		local >>FileWatcherAdapter<< is selfQ: ();
		selfQ:push(item: :);
		local Function is spawner: spawnTask;
		spawner(local Function(){
			local FileWatcherAdapter is selfRef: selfQ:pop(default: FileWatcherAdapter());
			local FileWatcher is watcher: (
				rootPath: rootDir,
				debounceMs: 120,
				ignoreDirs: Array(['.git', 'bin', '.cache', '.specifide'])
			);
			watcher:subscribe(handler: local Function(FileWatchEvent is ev){
				selfRef:enqueue(myGen: myGen, ev: ev);
			});
			if { !watcher:start() } then { return; }
			while { selfRef:isGenCurrent(myGen: myGen) } {
				watcher:pollOnce(timeoutMs: 50);
			}
			watcher:stop();
		});
	}

	replace Function is stop(){
		lock:lock();
		watchGen: watchGen + 1;
		eventQueue:clear();
		lock:unlock();
	}

	replace Function of Array of FileWatchEvent is drainEvents(){
		local Array of FileWatchEvent is out: Array();
		lock:lock();
		times eventQueue:length() { (Int is i)
			out:add(item: eventQueue:get(index: i));
		}
		eventQueue:clear();
		lock:unlock();
		return out;
	}
}
