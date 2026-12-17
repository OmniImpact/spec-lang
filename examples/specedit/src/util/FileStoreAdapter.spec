#! Package specedit:util
#! Concrete [IFileStore] adapter wrapping [File], [Dir], [FileWatcher], and [Process].

## Filesystem and file-watcher [IFileStore] adapter.
Class of IFileStore is FileStoreAdapter{
	replace [String] is namespace: ['specedit', 'util'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'sys', [as Dir(), as File(), as Process(), Dir, FileWatcher, FileWatchEvent]],
		['specedit', 'coordinator', 'interfaces', IFileStore]
	];

	FileWatcher is watcher: ();

	replace Function of Boolean is exists(String is path){
		return fileExists(path: path);
	}

	replace Function of Boolean is isDir(String is path){
		return Dir():isDir(path: path);
	}

	replace Function of Int is fileSize(String is path){
		return Dir():fileSize(path: path);
	}

	replace Function of String is readText(String is path, String is default){
		return fileReadResult(path: path):unwrapOr(default: default);
	}

	replace Function of Boolean is writeText(String is path, String is content){
		return fileWriteResult(path: path, content: content):isOk();
	}

	replace Function of Array of String is listDir(String is path){
		return dirList(path: path);
	}

	replace Function of String is getEnv(String is key, String is default){
		return Process:getEnv(key: key, default: default);
	}

	replace Function is watchFile(String is path, Int is debounceMs, Function() is onChanged){
		if { watcher:isRunning() } then {
			watcher:stop();
		}
		watcher: FileWatcher(rootPath: path, debounceMs: debounceMs);
		watcher:subscribe(handler: local Function(FileWatchEvent is _ev){
			onChanged();
		});
		watcher:start();
	}

	replace Function is stopWatch(){
		if { watcher:isRunning() } then {
			watcher:stop();
		}
	}

	replace Function of Boolean is isWatching(){
		return watcher:isRunning();
	}

	replace Function is pollWatch(Int is timeoutMs){
		if { watcher:isRunning() } then {
			watcher:pollOnce(timeoutMs: timeoutMs);
		}
	}
}
