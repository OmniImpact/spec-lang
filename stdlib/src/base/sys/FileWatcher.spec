#! Package base:sys
#! Cross-platform filesystem watcher with event coalescing, full [FileInfo] metadata,
#! and standardized [FileWatchEvent] emission via [Emitter].

Class is FileWatcher{
	replace [String] is namespace: ['base', 'sys'];

	replace [[String]] is using: [
		['base', 'sys', as Mem()],
		['base', 'sys', as Dir()],
		['base', 'sys', as Time()],
		['base', 'sys', [FileInfo, FileWatchBackend, FileChangeKind, FileWatchEvent, FileWatchCollector, Process]],
		['base', 'sys', 'thread', [ThreadScope, Task]],
		['base', 'signal', Emitter],
		['base', 'signal', Collector],
		['base', 'struct', Array],
		['base', 'struct', Map],
		['base', 'sysabi', 'macos', MacOsFileWatcherAbi],
		['base', 'sysabi', 'windows', WindowsFileWatcherAbi],
		['base', 'sysinternal', FileWatcher]
	];

	held MacOsFileWatcherAbi is macAbi: ();
	held WindowsFileWatcherAbi is winAbi: ();

	String is rootPath: '.';
	Int is debounceMs: 100;
	Int is fallbackPollMs: 500;
	Boolean is forceFallback: false;
	Array of String is ignoreDirs: Array(['.git', 'bin', '.cache']);
	Emitter is onChange: ();
	FileWatchBackend is activeBackend: FileWatchBackend:FALLBACK;

	local Int is watchHandle: 0;
	local Boolean is running: false;
	local Boolean is stopRequested: false;
	local Int is lastFallbackScanMs: 0;
	local Map of Int is pendingKind: [:];
	local Map of Int is pendingMs: [:];
	local Map of Int is snapshotMtime: [:];
	local Map of Int is snapshotSize: [:];

	local Function of Int is cstrOf(String is s){
		local Int is sAddr: Mem:objToAddr(obj: s);
		if { sAddr == 0 || Mem:loadI64(ptr: sAddr, byteOffset: 8) == 0 } then {
			return 0;
		}
		return Mem:loadI64(ptr: sAddr, byteOffset: 0);
	}

	local Function of Boolean is isIgnoredSegment(String is name){
		local Int is i: 0;
		while { i < ignoreDirs:length() } {
			if { ignoreDirs:get(index: i, default: '') == name } then {
				return true;
			}
			i: i + 1;
		}
		return false;
	}

	local Function of Boolean is isIgnoredPath(String is fullPath){
		local Array of String is parts: fullPath:split(delimiter: '/');
		local Int is i: 0;
		while { i < parts:length() } {
			if { :isIgnoredSegment(name: parts:get(index: i, default: '')) } then {
				return true;
			}
			i: i + 1;
		}
		return false;
	}

	local Function of FileWatchBackend is backendFromCode(Int is code){
		if { code == 0 } then { return FileWatchBackend:LINUX; }
		if { code == 1 } then { return FileWatchBackend:OSX; }
		if { code == 2 } then { return FileWatchBackend:WINDOWS; }
		return FileWatchBackend:FALLBACK;
	}

	local Function of FileChangeKind is kindFromCode(Int is code){
		if { code == 0 } then { return FileChangeKind:CREATED; }
		if { code == 2 } then { return FileChangeKind:DELETED; }
		if { code == 3 } then { return FileChangeKind:RENAMED; }
		return FileChangeKind:MODIFIED;
	}

	local Function is registerDirsRecursive(String is dirPath){
		local Int is dc: :cstrOf(s: dirPath);
		if { dc == 0 } then { return; }
		if { Process:isMacOs } then {
			FileWatcher:macAbi:addDir(watchHandle: watchHandle, dirCstr: dc);
		} else if { Process:isWindows } then {
			FileWatcher:winAbi:addDir(watchHandle: watchHandle, dirCstr: dc);
		} else {
			base:sysinternal:FileWatcher:pal_watch_add_dir(watch_handle: watchHandle, dir_cstr: dc);
		}
		local Array of String is entries: Dir:dirList(path: dirPath);
		local Int is i: 0;
		while { i < entries:length() } {
			local String is name: entries:get(index: i, default: '');
			if { name != '' && !:isIgnoredSegment(name: name) } then {
				local String is child: dirPath . '/' . name;
				if { Dir:isDir(path: child) } then {
					:registerDirsRecursive(dirPath: child);
				}
			}
			i: i + 1;
		}
	}

	local Function is scanSnapshotRecursive(String is dirPath, Map of Int is mtimes, Map of Int is sizes){
		local Array of String is entries: Dir:dirList(path: dirPath);
		local Int is i: 0;
		while { i < entries:length() } {
			local String is name: entries:get(index: i, default: '');
			if { name != '' && !:isIgnoredSegment(name: name) } then {
				local String is child: dirPath . '/' . name;
				local FileInfo is info: Dir:fileInfo(path: child);
				if { info:exists } then {
					mtimes:set(key: child, value: info:modifiedNs);
					sizes:set(key: child, value: info:size);
					if { info:isDir } then {
						:scanSnapshotRecursive(dirPath: child, mtimes: mtimes, sizes: sizes);
					}
				}
			}
			i: i + 1;
		}
	}

	local Function is recordRawEvent(String is path, Int is kindCode){
		if { path == '' || :isIgnoredPath(fullPath: path) } then { return; }
		local Int is nowMs: Time:monotonicMs();
		if { pendingKind:has(key: path) } then {
			local Int is prev: pendingKind:get(key: path, default: 1);
			# Coalesce bursts: CREATED + MODIFIED stays CREATED; DELETED overrides CREATED/MODIFIED
			local Int is merged: kindCode;
			if { prev == 0 && kindCode == 1 } then {
				merged: 0;
			}
			pendingKind:set(key: path, value: merged);
		} else {
			pendingKind:set(key: path, value: kindCode);
		}
		pendingMs:set(key: path, value: nowMs);
	}

	local Function is emitReady(Boolean is forceAll){
		local Int is nowMs: Time:monotonicMs();
		local Array of String is keys: pendingKind:keys();
		local Array of String is emitted: Array();
		local Int is i: 0;
		while { i < keys:length() } {
			local String is p: keys:get(index: i, default: '');
			local Int is lastMs: pendingMs:get(key: p, default: nowMs);
			if { forceAll || (nowMs - lastMs) >= debounceMs } then {
				local Int is kCode: pendingKind:get(key: p, default: 1);
				local FileInfo is info: Dir:fileInfo(path: p);
				local FileWatchEvent is ev: (
					path: p,
					kind: :kindFromCode(code: kCode),
					backend: activeBackend,
					info: info,
					timestampNs: Time:nowNs()
				);
				onChange:notifyCollectors(value: ev);
				emitted:add(item: p);
			}
			i: i + 1;
		}
		local Int is j: 0;
		while { j < emitted:length() } {
			local String is ep: emitted:get(index: j, default: '');
			pendingKind:remove(key: ep);
			pendingMs:remove(key: ep);
			j: j + 1;
		}
	}

	## Subscribes [handler] (`Function(FileWatchEvent is ev)`) to coalesced file change events.
	Function of Collector is subscribe(Function is handler){
		local FileWatchCollector is col: (handler: handler);
		return onChange:attach(collector: col);
	}

	## Starts watching [rootPath] (native OS backend, or [FileWatchBackend:FALLBACK]).
	Function of Boolean is start(){
		:stop();
		pendingKind:clear();
		pendingMs:clear();
		snapshotMtime:clear();
		snapshotSize:clear();

		if { !forceFallback } then {
			local Int is bBuf: Mem:alloc(bytes: 8);
			Mem:storeI64(ptr: bBuf, byteOffset: 0, val: 3);
			watchHandle: if({ Process:isMacOs }, {
				FileWatcher:macAbi:open(outBackendAddr: bBuf)
			}, {
				if({ Process:isWindows }, {
					FileWatcher:winAbi:open(outBackendAddr: bBuf)
				}, {
					base:sysinternal:FileWatcher:pal_watch_open(out_backend_addr: bBuf)
				})
			});
			local Int is bCode: Mem:loadI64(ptr: bBuf, byteOffset: 0);
			Mem:free(ptr: bBuf);
			activeBackend: :backendFromCode(code: bCode);
			if { watchHandle != 0 } then {
				:registerDirsRecursive(dirPath: rootPath);
			} else {
				activeBackend: FileWatchBackend:FALLBACK;
			}
		} else {
			activeBackend: FileWatchBackend:FALLBACK;
		}

		if { activeBackend == FileWatchBackend:FALLBACK } then {
			:scanSnapshotRecursive(dirPath: rootPath, mtimes: snapshotMtime, sizes: snapshotSize);
			lastFallbackScanMs: Time:monotonicMs();
		}

		stopRequested: false;
		running: true;
		return true;
	}

	## Polls the active backend once (blocking at most [timeoutMs]) and emits coalesced events whose debounce window elapsed.
	Function is pollOnce(Int is timeoutMs: 25){
		if { !running } then { return; }
		if { activeBackend != FileWatchBackend:FALLBACK && watchHandle != 0 } then {
			local Int is kindBuf: Mem:alloc(bytes: 8);
			local Int is pathBuf: Mem:alloc(bytes: 4096);
			local Int is t: timeoutMs;
			while { true } {
				local Int is got: if({ Process:isMacOs }, {
					FileWatcher:macAbi:poll(
						watchHandle: watchHandle,
						timeoutMs: t,
						outKindAddr: kindBuf,
						outPathBuf: pathBuf,
						pathCap: 4096
					)
				}, {
					if({ Process:isWindows }, {
						FileWatcher:winAbi:poll(
							watchHandle: watchHandle,
							timeoutMs: t,
							outKindAddr: kindBuf,
							outPathBuf: pathBuf,
							pathCap: 4096
						)
					}, {
						base:sysinternal:FileWatcher:pal_watch_poll(
							watch_handle: watchHandle,
							timeout_ms: t,
							out_kind_addr: kindBuf,
							out_path_buf: pathBuf,
							path_cap: 4096
						)
					})
				});
				if { got <= 0 } then {
					Mem:free(ptr: kindBuf);
					Mem:free(ptr: pathBuf);
					:emitReady(forceAll: false);
					return;
				}
				local Int is kCode: Mem:loadI64(ptr: kindBuf, byteOffset: 0);
				local String is p: Mem:cstrToStr(cstrAddr: pathBuf);
				:recordRawEvent(path: p, kindCode: kCode);
				t: 0;
			}
		} else {
			local Int is nowMs: Time:monotonicMs();
			if { nowMs - lastFallbackScanMs >= fallbackPollMs } then {
				lastFallbackScanMs: nowMs;
				local Map of Int is nextMtime: [:];
				local Map of Int is nextSize: [:];
				:scanSnapshotRecursive(dirPath: rootPath, mtimes: nextMtime, sizes: nextSize);
				local Array of String is newKeys: nextMtime:keys();
				local Int is i: 0;
				while { i < newKeys:length() } {
					local String is np: newKeys:get(index: i, default: '');
					local Int is nm: nextMtime:get(key: np, default: 0);
					local Int is ns: nextSize:get(key: np, default: 0);
					if { !snapshotMtime:has(key: np) } then {
						:recordRawEvent(path: np, kindCode: 0);
					} else {
						if { snapshotMtime:get(key: np, default: 0) != nm || snapshotSize:get(key: np, default: 0) != ns } then {
							:recordRawEvent(path: np, kindCode: 1);
						}
					}
					i: i + 1;
				}
				local Array of String is oldKeys: snapshotMtime:keys();
				local Int is k: 0;
				while { k < oldKeys:length() } {
					local String is op: oldKeys:get(index: k, default: '');
					if { !nextMtime:has(key: op) } then {
						:recordRawEvent(path: op, kindCode: 2);
					}
					k: k + 1;
				}
				snapshotMtime: nextMtime;
				snapshotSize: nextSize;
			} else {
				if { timeoutMs > 0 } then {
					Time:sleepMs(ms: timeoutMs);
				}
			}
			:emitReady(forceAll: false);
		}
	}

	## Immediately emits all pending coalesced events without waiting for [debounceMs].
	Function is flushPending(){
		:emitReady(forceAll: true);
	}

	## Starts watching and spawns the background polling loop inside [scope]. Call [stop] to terminate.
	Function of Task of Void is startAsync(ThreadScope is scope){
		:start();
		local >>FileWatcher<< is wq: ();
		wq:push(item: :);
		return scope:spawn(task: local Function(){
			local FileWatcher is w: wq:pop(default: FileWatcher());
			while { !w:stopRequested } {
				w:pollOnce(timeoutMs: 25);
			}
		});
	}

	## Stops watching and releases OS watcher resources.
	Function is stop(){
		stopRequested: true;
		running: false;
		if { watchHandle != 0 } then {
			if { Process:isMacOs } then {
				FileWatcher:macAbi:close(watchHandle: watchHandle);
			} else if { Process:isWindows } then {
				FileWatcher:winAbi:close(watchHandle: watchHandle);
			} else {
				base:sysinternal:FileWatcher:pal_watch_close(watch_handle: watchHandle);
			}
			watchHandle: 0;
		}
	}

	## True while the watcher is active.
	Function of Boolean is isRunning(){
		return running;
	}
}
