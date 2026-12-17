#! Package specedit:coordinator:interfaces
#! Outbound port interface for filesystem, directory, environment, and file-watcher I/O.

## Port contract abstracting [File], [Dir], [FileWatcher], and [Process] env lookups.
Interface is IFileStore{
	replace [String] is namespace: ['specedit', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'struct', Array]
	];

	## Returns `true` when a file or directory exists at [path].
	Function of Boolean is exists(String is path);

	## Returns `true` when [path] is an existing directory.
	Function of Boolean is isDir(String is path);

	## Returns the byte size of [path], or `0` if unavailable.
	Function of Int is fileSize(String is path);

	## Reads UTF-8 text from [path], returning [default] on error or missing file.
	Function of String is readText(String is path, String is default);

	## Writes UTF-8 [content] to [path]; returns `true` on success.
	Function of Boolean is writeText(String is path, String is content);

	## Lists entry names in directory [path].
	Function of Array of String is listDir(String is path);

	## Reads environment variable [key], returning [default] when unset.
	Function of String is getEnv(String is key, String is default);

	## Starts watching [path] for changes with [debounceMs], invoking [onChanged] on events.
	Function is watchFile(String is path, Int is debounceMs, Function() is onChanged);

	## Stops any active file watch.
	Function is stopWatch();

	## Returns `true` when a file watch is currently active.
	Function of Boolean is isWatching();

	## Polls the active file watch for pending events up to [timeoutMs].
	Function is pollWatch(Int is timeoutMs);

	## Loads and returns the persisted [IPinnedLocations] list.
	Function of IPinnedLocations is loadPinnedLocations();
}

## No-op [IFileStore] implementation for headless/isolated unit testing.
Class of IFileStore is NoOpFileStore{
	replace [String] is namespace: ['specedit', 'coordinator', 'interfaces'];

	replace Function of Boolean is exists(String is _path){
		return false;
	}

	replace Function of Boolean is isDir(String is _path){
		return false;
	}

	replace Function of Int is fileSize(String is _path){
		return 0;
	}

	replace Function of String is readText(String is _path, String is default){
		return default;
	}

	replace Function of Boolean is writeText(String is _path, String is _content){
		return false;
	}

	replace Function of Array of String is listDir(String is _path){
		return Array();
	}

	replace Function of String is getEnv(String is _key, String is default){
		return default;
	}

	replace Function is watchFile(String is _path, Int is _debounceMs, Function() is _onChanged){}

	replace Function is stopWatch(){}

	replace Function of Boolean is isWatching(){
		return false;
	}

	replace Function is pollWatch(Int is _timeoutMs){}

	replace Function of IPinnedLocations is loadPinnedLocations(){
		return NoOpPinnedLocations();
	}
}

## Port contract abstracting pinned directory persistence.
Interface is IPinnedLocations{
	replace [String] is namespace: ['specedit', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'struct', Array]
	];

	## Returns display names of pinned locations.
	Function of Array of String is names();

	## Returns filesystem paths of pinned locations.
	Function of Array of String is paths();

	## Returns `true` when the entry at [index] is a built-in default location.
	Function of Boolean is isDefaultAt(Int is index);

	## Adds a pinned location with [name] and [path], returning `true` on success.
	Function of Boolean is add(String is name, String is path);

	## Removes the non-default location at [index], returning `true` on success.
	Function of Boolean is removeAt(Int is index);

	## Moves a location from [fromIdx] to [toIdx], returning `true` on success.
	Function of Boolean is move(Int is fromIdx, Int is toIdx);

	## Persists the current pinned locations list.
	Function is save();
}

## No-op [IPinnedLocations] implementation for headless/isolated unit testing.
Class of IPinnedLocations is NoOpPinnedLocations{
	replace [String] is namespace: ['specedit', 'coordinator', 'interfaces'];

	replace Function of Array of String is names(){
		return Array();
	}

	replace Function of Array of String is paths(){
		return Array();
	}

	replace Function of Boolean is isDefaultAt(Int is _index){
		return false;
	}

	replace Function of Boolean is add(String is _name, String is _path){
		return false;
	}

	replace Function of Boolean is removeAt(Int is _index){
		return false;
	}

	replace Function of Boolean is move(Int is _fromIdx, Int is _toIdx){
		return false;
	}

	replace Function is save(){}
}
