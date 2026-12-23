#! Package base:sysabi:macos
#! Per-handle state for [MacOsFileWatcherAbi] kqueue vnode watches and pending event queue.

Class is MacOsWatchSession{
	replace [String] is namespace: ['base', 'sysabi', 'macos'];

	merge [[String]] is using: [
		['base', 'struct', Array]
	];

	Int is kq: -1;
	Int is activePollers: 0;
	Boolean is closing: false;
	Array of Int is fds: Array();
	Array of String is fdPaths: Array();
	Array of Boolean is fdIsDir: Array();
	Array of Int is qKinds: Array();
	Array of String is qPaths: Array();
	Int is qHead: 0;

	## Returns the index of [path] in the tracked descriptor table, or `-1`.
	Function of Int is findPath(String is path){
		local Int is i: 0;
		local Int is n: fdPaths:length();
		while { i < n } {
			if { fdPaths:get(index: i, default: '') == path } then { return i; }
			i: i + 1;
		}
		return -1;
	}

	## Returns the index of [fd] in the tracked descriptor table, or `-1`.
	Function of Int is findFd(Int is fd){
		local Int is i: 0;
		local Int is n: fds:length();
		while { i < n } {
			if { fds:get(index: i, default: -1) == fd } then { return i; }
			i: i + 1;
		}
		return -1;
	}

	## Appends a tracked descriptor entry.
	Function is addTracked(Int is fd, String is path, Boolean is isDir){
		fds:add(item: fd);
		fdPaths:add(item: path);
		fdIsDir:add(item: isDir);
	}

	## Removes tracked descriptor at [idx] by swapping with the last entry, returning the removed fd.
	Function of Int is removeTracked(Int is idx){
		local Int is n: fds:length();
		if { idx < 0 || idx >= n } then { return -1; }
		local Int is removedFd: fds:get(index: idx, default: -1);
		local Int is last: n - 1;
		if { idx != last } then {
			fds:set(index: idx, item: fds:get(index: last, default: -1));
			fdPaths:set(index: idx, item: fdPaths:get(index: last, default: ''));
			fdIsDir:set(index: idx, item: fdIsDir:get(index: last, default: false));
		}
		fds:pop(default: -1);
		fdPaths:pop(default: '');
		fdIsDir:pop(default: false);
		return removedFd;
	}

	## Enqueues a raw file change event.
	Function is pushEvent(Int is kind, String is path){
		qKinds:add(item: kind);
		qPaths:add(item: path);
	}

	## Returns `true` if there is at least one queued event.
	Function of Boolean is hasEvent(){
		return qHead < qKinds:length();
	}

	## Pops the next queued event kind (call only when [hasEvent] is `true`).
	Function of Int is popKind(){
		return qKinds:get(index: qHead, default: 1);
	}

	## Pops the next queued event path and advances the queue head.
	Function of String is popPath(){
		local String is p: qPaths:get(index: qHead, default: '');
		qHead: qHead + 1;
		if { qHead >= qKinds:length() } then {
			qKinds:clear();
			qPaths:clear();
			qHead: 0;
		}
		return p;
	}
}
