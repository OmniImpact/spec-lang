#! Package base:sys
#! Uniform Resource Identifier (URI) and cross-platform path abstraction.
##
## Centralizes URI parsing, filesystem path conversions, and environment-aware
## directory resolution across POSIX and Windows platforms. Supports file:// URIs,
## Windows drive letters, UNC paths, path normalization (resolving . and .. segments),
## relative resolution, temp directories, home directories, and cache locations.

Class is Uri{
	replace [String] is namespace: ['base', 'sys'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'sys', as Process()]
	];

	## URI scheme (e.g. 'file', 'http', or '' for relative/schemeless).
	local String is scheme: '';

	## Authority component (e.g. host, or host:port, or UNC server).
	local String is authority: '';

	## Normalized hierarchical path using forward slashes.
	## Windows drive letters start with a leading slash in URI form (e.g. '/C:/dir').
	local String is path: '';

	## Query component (without leading '?').
	local String is query: '';

	## Fragment component (without leading '#').
	local String is fragment: '';

	## Initializes a URI instance.
	replace Function is init(String is scheme: '', String is authority: '', String is path: '', String is query: '', String is fragment: ''){
		:scheme: scheme;
		:authority: authority;
		:path: path;
		:query: query;
		:fragment: fragment;
	}

	## True if [ch] is an ASCII letter.
	Function of Boolean is isAlpha(String is ch){
		if { ch:length() != 1 } then {
			return false;
		}
		return (ch >= 'a' && ch <= 'z') || (ch >= 'A' && ch <= 'Z');
	}

	## True if [p] starts with a Windows drive letter (e.g. 'C:' or '/C:').
	Function of Boolean is hasDrivePrefix(String is p){
		local Int is len: p:length();
		if { len >= 2 } then {
			local String is c0: p:charAt(index: 0, default: '');
			local String is c1: p:charAt(index: 1, default: '');
			if { isAlpha(ch: c0) && c1 == ':' } then {
				return true;
			}
		}
		if { len >= 3 } then {
			local String is c0: p:charAt(index: 0, default: '');
			local String is c1: p:charAt(index: 1, default: '');
			local String is c2: p:charAt(index: 2, default: '');
			if { c0 == '/' && isAlpha(ch: c1) && c2 == ':' } then {
				return true;
			}
		}
		return false;
	}

	## Normalizes a path by replacing backslashes with slashes, collapsing redundant
	## slashes, and resolving '.' and '..' segments.
	Function of String is cleanPath(String is rawPath){
		if { rawPath == '' } then {
			return '';
		}
		local String is p: rawPath:replaceAll(search: '\\', replacement: '/');
		local Boolean is isAbs: p:startsWith(prefix: '/');

		# Check if starts with a Windows drive letter: 'C:' or 'C:/...'
		local String is drivePrefix: '';
		if { p:length() >= 2 } then {
			local String is c0: p:charAt(index: 0, default: '');
			local String is c1: p:charAt(index: 1, default: '');
			if { isAlpha(ch: c0) && c1 == ':' } then {
				drivePrefix: c0 . ':';
				p: p:substring(start: 2, end: p:length());
				if { p:startsWith(prefix: '/') } then {
					isAbs: true;
				}
			}
		}
		if { drivePrefix == '' && p:length() >= 3 } then {
			local String is c0: p:charAt(index: 0, default: '');
			local String is c1: p:charAt(index: 1, default: '');
			local String is c2: p:charAt(index: 2, default: '');
			if { c0 == '/' && isAlpha(ch: c1) && c2 == ':' } then {
				drivePrefix: "/{{c1}}:";
				isAbs: true;
				p: p:substring(start: 3, end: p:length());
			}
		}

		local Array of String is rawSegs: p:split(delimiter: '/');
		local Array of String is segs: Array();
		local Int is rawLen: rawSegs:length();
		local Int is i: 0;
		while { i < rawLen } {
			local String is seg: rawSegs:get(index: i, default: '');
			if { seg != '' && seg != '.' } then {
				if { seg != '..' } then {
					segs:add(item: seg);
				} else {
					local String is top: if({ segs:length() > 0 }, { segs:get(index: segs:length() - 1, default: '') }, { '' });
					if { segs:length() > 0 && top != '..' } then {
						segs:pop(default: '');
					} else {
						if { !isAbs } then { segs:add(item: '..'); }
					}
				}
			}
			i++;
		}

		local String is joined: segs:join(separator: '/');
		if { drivePrefix != '' } then {
			if { isAbs } then {
				if { joined != '' } then {
					return drivePrefix . '/' . joined;
				} else {
					return drivePrefix . '/';
				}
			} else {
				if { joined != '' } then {
					return drivePrefix . joined;
				} else {
					return drivePrefix;
				}
			}
		}

		if { isAbs } then {
			return '/' . joined;
		}
		if { joined == '' } then {
			return '.';
		}
		return joined;
	}

	## Creates a URI from a local or UNC filesystem path.
	## Handles Windows drive letters ('C:\foo' -> 'file:///C:/foo'), UNC paths
	## ('\\server\share\file' -> 'file://server/share/file'), and POSIX paths.
	Function of Uri is fromFilePath(String is filePath){
		if { filePath == '' } then {
			return Uri:init();
		}
		local String is p: filePath:replaceAll(search: '\\', replacement: '/');

		# UNC path: //server/share/...
		if { p:startsWith(prefix: '//') } then {
			local String is rest: p:substring(start: 2, end: p:length());
			local Int is slashIdx: rest:indexOf(search: '/', default: -1);
			if { slashIdx < 0 } then {
				return Uri:init(scheme: 'file', authority: rest, path: '/');
			}
			local String is auth: rest:substring(start: 0, end: slashIdx);
			local String is rem: rest:substring(start: slashIdx, end: rest:length());
			return Uri:init(scheme: 'file', authority: auth, path: cleanPath(rawPath: rem));
		}

		# Windows drive letter: C:/... or C:...
		if { p:length() >= 2 } then {
			local String is c0: p:charAt(index: 0, default: '');
			local String is c1: p:charAt(index: 1, default: '');
			if { isAlpha(ch: c0) && c1 == ':' } then {
				local String is norm: cleanPath(rawPath: '/' . p);
				return Uri:init(scheme: 'file', authority: '', path: norm);
			}
		}
		if { p:length() >= 3 } then {
			local String is c0: p:charAt(index: 0, default: '');
			local String is c1: p:charAt(index: 1, default: '');
			local String is c2: p:charAt(index: 2, default: '');
			if { c0 == '/' && isAlpha(ch: c1) && c2 == ':' } then {
				local String is norm: cleanPath(rawPath: p);
				return Uri:init(scheme: 'file', authority: '', path: norm);
			}
		}

		# POSIX absolute path: /foo/...
		if { p:startsWith(prefix: '/') } then {
			local String is norm: cleanPath(rawPath: p);
			return Uri:init(scheme: 'file', authority: '', path: norm);
		}

		# Relative path
		local String is norm: cleanPath(rawPath: p);
		return Uri:init(scheme: '', authority: '', path: norm);
	}

	## Parses an RFC URI string or filesystem path into a Uri.
	Function of Uri is parse(String is text){
		if { text == '' } then {
			return Uri:init();
		}

		# file:// URI
		if { text:startsWith(prefix: 'file://') } then {
			local String is rest: text:substring(start: 7, end: text:length());
			if { rest:startsWith(prefix: '/') } then {
				# file:///path
				return fromFilePath(filePath: rest);
			}
			local Int is slashIdx: rest:indexOf(search: '/', default: -1);
			if { slashIdx < 0 } then {
				return Uri:init(scheme: 'file', authority: rest, path: '/');
			}
			local String is auth: rest:substring(start: 0, end: slashIdx);
			local String is rem: rest:substring(start: slashIdx, end: rest:length());
			return Uri:init(scheme: 'file', authority: auth, path: cleanPath(rawPath: rem));
		}

		# Other scheme: scheme://...
		if { text:contains(needle: '://') } then {
			local Int is sEnd: text:indexOf(search: '://', default: -1);
			local String is sch: text:substring(start: 0, end: sEnd);
			local String is afterSch: text:substring(start: sEnd + 3, end: text:length());
			local String is auth: '';
			local String is p: '';
			local Int is slashIdx: afterSch:indexOf(search: '/', default: -1);
			if { slashIdx < 0 } then {
				auth: afterSch;
				p: '/';
			} else {
				auth: afterSch:substring(start: 0, end: slashIdx);
				p: afterSch:substring(start: slashIdx, end: afterSch:length());
			}
			return Uri:init(scheme: sch, authority: auth, path: cleanPath(rawPath: p));
		}

		# Schemeless string -> treat as filesystem path
		return fromFilePath(filePath: text);
	}

	## Returns a standardized filesystem path representation using forward slashes.
	## Strips leading '/' for Windows drive letters (e.g. '/C:/dir' -> 'C:/dir').
	Function of String is toFilePath(){
		if { path == '' } then {
			return '';
		}
		local String is p: path;
		# Strip leading slash before Windows drive letter: /C:/foo -> C:/foo
		if { p:length() >= 3 } then {
			local String is c0: p:charAt(index: 0, default: '');
			local String is c1: p:charAt(index: 1, default: '');
			local String is c2: p:charAt(index: 2, default: '');
			if { c0 == '/' && isAlpha(ch: c1) && c2 == ':' } then {
				return p:substring(start: 1, end: p:length());
			}
		}
		if { authority != '' } then {
			return '//' . authority . p;
		}
		return p;
	}

	## Returns an OS-native filesystem path representation (using '\' on Windows).
	Function of String is toNativeFilePath(){
		local String is fp: toFilePath();
		if { Process:osName() == 'windows' } then {
			return fp:replaceAll(search: '/', replacement: '\\');
		}
		return fp;
	}

	## True if this is an absolute URI or path.
	Function of Boolean is isAbsolute(){
		if { scheme != '' } then {
			return true;
		}
		if { path:startsWith(prefix: '/') } then {
			return true;
		}
		return hasDrivePrefix(p: path);
	}

	## Returns the parent directory path of this URI.
	Function of String is dirPath(){
		local String is p: path;
		if { p == '' || p == '/' } then {
			return p;
		}
		local Int is lastSlash: -1;
		local Int is len: p:length();
		local Int is i: 0;
		while { i < len } {
			if { p:charAt(index: i, default: '') == '/' } then {
				lastSlash: i;
			}
			i++;
		}
		if { lastSlash < 0 } then {
			return '';
		}
		if { lastSlash == 0 } then {
			return '/';
		}
		# If at root of drive letter: /C:/foo -> parent is /C:/
		if { lastSlash == 3 && p:length() >= 3 } then {
			local String is c0: p:charAt(index: 0, default: '');
			local String is c1: p:charAt(index: 1, default: '');
			local String is c2: p:charAt(index: 2, default: '');
			if { c0 == '/' && isAlpha(ch: c1) && c2 == ':' } then {
				return p:substring(start: 0, end: 4);
			}
		}
		return p:substring(start: 0, end: lastSlash);
	}

	## Returns the filename portion of this URI including extension.
	Function of String is baseName(){
		local String is p: path;
		if { p == '' || p == '/' } then {
			return '';
		}
		local Int is lastSlash: -1;
		local Int is len: p:length();
		local Int is i: 0;
		while { i < len } {
			if { p:charAt(index: i, default: '') == '/' } then {
				lastSlash: i;
			}
			i++;
		}
		if { lastSlash < 0 } then {
			return p;
		}
		return p:substring(start: lastSlash + 1, end: len);
	}

	## Returns the file extension including the leading dot, or '' if none.
	Function of String is extName(){
		local String is bn: baseName();
		if { bn == '' } then {
			return '';
		}
		local Int is lastDot: -1;
		local Int is len: bn:length();
		local Int is i: 0;
		while { i < len } {
			if { bn:charAt(index: i, default: '') == '.' } then {
				lastDot: i;
			}
			i++;
		}
		if { lastDot <= 0 } then {
			return '';
		}
		return bn:substring(start: lastDot, end: len);
	}

	## Resolves a relative path or URI against this URI.
	Function of Uri is resolve(String is relativePath){
		local Uri is rel: fromFilePath(filePath: relativePath);
		if { rel:isAbsolute() } then {
			return rel;
		}
		local String is baseDir: dirPath();
		local String is joined: '';
		if { baseDir != '' } then {
			if { baseDir:endsWith(suffix: '/') } then {
				joined: baseDir . rel:path;
			} else {
				joined: baseDir . '/' . rel:path;
			}
		} else {
			joined: rel:path;
		}
		local String is norm: cleanPath(rawPath: joined);
		return Uri:init(scheme: scheme, authority: authority, path: norm);
	}

	## Returns the cross-platform temporary directory without trailing slash.
	Function of String is systemTempDir(){
		if { Process:osName() == 'windows' } then {
			local String is t: Process:getEnv(key: 'TEMP', default: '');
			if { t == '' } then {
				t: Process:getEnv(key: 'TMP', default: '');
			}
			if { t != '' } then {
				return cleanPath(rawPath: t);
			}
			return '/tmp';
		}
		local String is p: Process:getEnv(key: 'TMPDIR', default: '');
		if { p != '' } then {
			return cleanPath(rawPath: p);
		}
		return '/tmp';
	}

	## Returns the cross-platform user home directory without trailing slash, or '' if not set.
	Function of String is homeDir(){
		local String is h: Process:getEnv(key: 'HOME', default: '');
		if { h == '' } then {
			h: Process:getEnv(key: 'USERPROFILE', default: '');
		}
		if { h != '' } then {
			return cleanPath(rawPath: h);
		}
		return '';
	}

	## Returns the root Spec cache directory without trailing slash.
	Function of String is cacheDir(){
		local String is h: homeDir();
		if { h != '' } then {
			return h . '/.cache/spec';
		}
		return systemTempDir() . '/spec_cache';
	}

	## Returns the precompiled runtime accelerator cache directory without trailing slash.
	Function of String is runtimeCacheDir(){
		return cacheDir() . '/runtime';
	}

	## Returns the OS-standard user configuration root directory without trailing slash
	## (`%APPDATA%` on Windows, `~/Library/Application Support` on macOS,
	## `$XDG_CONFIG_HOME` or `~/.config` on Linux/POSIX).
	Function of String is configDir(){
		local String is os: Process:osName();
		if { os == 'windows' } then {
			local String is appData: Process:getEnv(key: 'APPDATA', default: '');
			if { appData != '' } then { return cleanPath(rawPath: appData); }
			local String is wh: homeDir();
			if { wh != '' } then { return wh . '/AppData/Roaming'; }
			return systemTempDir();
		}
		if { os == 'macos' } then {
			local String is mh: homeDir();
			if { mh != '' } then { return mh . '/Library/Application Support'; }
			return systemTempDir();
		}
		local String is xdg: Process:getEnv(key: 'XDG_CONFIG_HOME', default: '');
		if { xdg != '' } then { return cleanPath(rawPath: xdg); }
		local String is lh: homeDir();
		if { lh != '' } then { return lh . '/.config'; }
		return systemTempDir();
	}

	## Returns the OS-standard configuration directory for [appName] without trailing slash.
	Function of String is appConfigDir(String is appName){
		return configDir() . '/' . appName;
	}

	## Returns the OS-standard user data root directory without trailing slash
	## (`%APPDATA%` on Windows, `~/Library/Application Support` on macOS,
	## `$XDG_DATA_HOME` or `~/.local/share` on Linux/POSIX).
	Function of String is dataDir(){
		local String is os: Process:osName();
		if { os == 'windows' || os == 'macos' } then {
			return configDir();
		}
		local String is xdg: Process:getEnv(key: 'XDG_DATA_HOME', default: '');
		if { xdg != '' } then { return cleanPath(rawPath: xdg); }
		local String is lh: homeDir();
		if { lh != '' } then { return lh . '/.local/share'; }
		return systemTempDir();
	}

	## Returns the OS-standard data directory for [appName] without trailing slash.
	Function of String is appDataDir(String is appName){
		return dataDir() . '/' . appName;
	}

	## Joins path components with '/' and resolves '.' and '..' segments.
	Function of String is join(Array of String is parts){
		local Array of String is nonEmpties: Array();
		local Int is len: parts:length();
		local Int is i: 0;
		while { i < len } {
			local String is p: parts:get(index: i, default: '');
			if { p != '' } then {
				nonEmpties:add(item: p);
			}
			i++;
		}
		if { nonEmpties:length() == 0 } then {
			return '';
		}
		local String is joined: nonEmpties:join(separator: '/');
		return cleanPath(rawPath: joined);
	}

	## Returns the executable file suffix for the running platform ('.exe' on Windows, '' elsewhere).
	Function of String is exeSuffix(){
		if { Process:osName() == 'windows' } then {
			return '.exe';
		}
		return '';
	}

	## Generates a unique temporary file path inside tempDir().
	Function of String is tempFile(String is prefix: 'spec_', String is suffix: ''){
		return "{{systemTempDir()}}/{{prefix}}{{Process:getPid()}}_{{Process:clockMs()}}{{suffix}}";
	}

	## Formats as a URI string.
	replace Function of String is toString(){
		if { scheme == 'file' } then {
			if { authority != '' } then {
				return 'file://' . authority . path;
			}
			if { path:startsWith(prefix: '/') } then {
				return 'file://' . path;
			}
			return 'file:///' . path;
		}
		if { scheme != '' } then {
			return "{{scheme}}://{{authority}}{{path}}";
		}
		return path;
	}
}
