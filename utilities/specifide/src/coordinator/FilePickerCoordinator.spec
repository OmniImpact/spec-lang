#! Package specifide:coordinator
#! Focused coordinator encapsulating the shared file/folder picker state and [DirBrowseMode] locking.

## Owns picker visibility, mode, title emitters, and thread-safe [DirBrowseMode] transitions.
Class is FilePickerCoordinator{
	replace [String] is namespace: ['specifide', 'coordinator'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, TextEmitter]],
		['base', 'sys', SpinLock],
		['specifide', 'coordinator', 'interfaces', [IIdeHost, NoOpIdeHost]],
		['specifide', 'model', DirBrowseMode]
	];

	local IIdeHost is host: NoOpIdeHost();
	local BoolEmitter is openEm: (initial: false);
	local BoolEmitter is dirModeEm: (initial: true);
	local BoolEmitter is saveModeEm: (initial: false);
	local TextEmitter is titleEm: (initial: 'Open or Create Spec Project Directory');
	local DirBrowseMode is mode: DirBrowseMode:OPEN_PROJECT;
	local SpinLock is lock: ();

	## Initializes [FilePickerCoordinator] with UI redraw [host].
	replace Function is init(IIdeHost is host: NoOpIdeHost()){
		:host: host;
	}

	## Releases host reference during teardown.
	Function is destroy(){
		host: NoOpIdeHost();
	}

	Function of BoolEmitter is open(){ return openEm; }
	Function of BoolEmitter is dirMode(){ return dirModeEm; }
	Function of BoolEmitter is saveMode(){ return saveModeEm; }
	Function of TextEmitter is title(){ return titleEm; }

	## Updates the active [DirBrowseMode] safely under lock.
	Function is setMode(DirBrowseMode is next){
		lock:lock();
		mode: next;
		lock:unlock();
	}

	## Atomically returns and resets the active [DirBrowseMode] to `OPEN_PROJECT`.
	Function of DirBrowseMode is takeMode(){
		lock:lock();
		local DirBrowseMode is cur: mode;
		mode: DirBrowseMode:OPEN_PROJECT;
		lock:unlock();
		return cur;
	}

	## Returns the current [DirBrowseMode] safely under lock.
	Function of DirBrowseMode is currentMode(){
		lock:lock();
		local DirBrowseMode is cur: mode;
		lock:unlock();
		return cur;
	}

	## Configures and opens the shared picker dialog.
	Function is show(DirBrowseMode is nextMode, Boolean is isDir, Boolean is isSave, String is dialogTitle){
		setMode(next: nextMode);
		dirModeEm:emit(value: isDir);
		saveModeEm:emit(value: isSave);
		titleEm:emit(value: dialogTitle);
		openEm:emit(value: true);
		host:requestUiRedraw();
	}

	## Closes the picker dialog on the UI thread.
	Function is dismiss(){
		openEm:emit(value: false);
	}
}
