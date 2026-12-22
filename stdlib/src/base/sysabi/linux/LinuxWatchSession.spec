#! Package base:sysabi:linux
#! Per-handle state for [LinuxFileWatcherAbi] inotify watches and pending event queue.

Class is LinuxWatchSession{
	replace [String] is namespace: ['base', 'sysabi', 'linux'];

	merge [[String]] is using: [
		['base', 'struct', Array]
	];

	Int is infd: -1;
	Int is activePollers: 0;
	Boolean is closing: false;
	Array of Int is wds: Array();
	Array of String is wdPaths: Array();
	Array of Int is qKinds: Array();
	Array of String is qPaths: Array();
	Int is qHead: 0;

	## Returns the directory path associated with watch descriptor [wd], or `''` if unknown.
	Function of String is findWdPath(Int is wd){
		local Int is i: 0;
		local Int is n: wds:length();
		while { i < n } {
			if { wds:get(index: i, default: -1) == wd } then {
				return wdPaths:get(index: i, default: '');
			}
			i: i + 1;
		}
		return '';
	}

	## Records or updates the watch descriptor [wd] mapping to [path].
	Function is setWatch(Int is wd, String is path){
		local Int is i: 0;
		local Int is n: wds:length();
		while { i < n } {
			if { wds:get(index: i, default: -1) == wd } then {
				wdPaths:set(index: i, item: path);
				return;
			}
			i: i + 1;
		}
		wds:add(item: wd);
		wdPaths:add(item: path);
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
