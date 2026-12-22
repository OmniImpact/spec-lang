#! Package base:sys
#! Public wrapper over the sysinternal filesystem-directory floor.

Class is Dir{
	replace [String] is namespace: ['base', 'sys'];

	replace [[String]] is using: [
		['base', 'core', [Result, SpecError]],
		['base', 'sys', [FileError, FileInfo, Process]],
		['base', 'struct', Array],
		['base', 'sys', as Conditional()],
		['base', 'sys', as Loops()],
		['base', 'sys', as Mem()],
		['base', 'sysabi', 'macos', MacOsDirAbi],
		['base', 'sysabi', 'windows', WindowsDirAbi],
		['base', 'sysinternal', Dir]
	];

	held MacOsDirAbi is macAbi: ();
	held WindowsDirAbi is winAbi: ();

	local Function of Int is cstrOf(String is s){
		local Int is sAddr: Mem:objToAddr(obj: s);
		if { sAddr == 0 || Mem:loadI64(ptr: sAddr, byteOffset: 8) == 0 } then {
			return 0;
		}
		return Mem:loadI64(ptr: sAddr, byteOffset: 0);
	}

	## Names of the entries in directory [path] ('.' and '..' excluded),
	## returning `Result[Array of String, FileError]`.
	Function of Result[Array of String, FileError] is dirListResult(String is path){
		local Array of String is out: Array();
		local Int is pc: cstrOf(s: path);
		if { pc == 0 } then {
			return Result:Err(error: SpecError(kind: FileError:INVALID_PATH, description: 'invalid path'));
		}
		local Int is handle: if({ Process:isMacOs }, {
			Dir:macAbi:dirOpen(pathCstr: pc)
		}, {
			if({ Process:isWindows }, { Dir:winAbi:dirOpen(pathCstr: pc) }, { base:sysinternal:Dir:pal_dir_open_cstr(path_cstr: pc) })
		});
		if { handle == 0 } then {
			local Int is ec: if({ Process:isMacOs }, {
				Dir:macAbi:lastErrorCstr()
			}, {
				if({ Process:isWindows }, { Dir:winAbi:lastErrorCstr() }, { base:sysinternal:Dir:pal_last_error_cstr() })
			});
			local Int is elen: if({ ec != 0 }, { Mem:cstrLen(cstrAddr: ec) }, { 0 });
			local String is desc: if({ ec != 0 }, { Mem:strFromBytes(srcAddr: ec, len: elen) }, { 'open directory failed' });
			return Result:Err(error: SpecError(kind: FileError:IO_ERROR, description: desc));
		}
		local Int is nameAddr: if({ Process:isMacOs }, {
			Dir:macAbi:dirNext(handle: handle)
		}, {
			if({ Process:isWindows }, { Dir:winAbi:dirNext(handle: handle) }, { base:sysinternal:Dir:pal_dir_next(handle: handle) })
		});
		while { nameAddr != 0 } {
			local Int is nlen: Mem:cstrLen(cstrAddr: nameAddr);
			out:add(item: Mem:strFromBytes(srcAddr: nameAddr, len: nlen));
			nameAddr: if({ Process:isMacOs }, {
				Dir:macAbi:dirNext(handle: handle)
			}, {
				if({ Process:isWindows }, { Dir:winAbi:dirNext(handle: handle) }, { base:sysinternal:Dir:pal_dir_next(handle: handle) })
			});
		}
		if { Process:isMacOs } then {
			Dir:macAbi:dirClose(handle: handle);
		} else if { Process:isWindows } then {
			Dir:winAbi:dirClose(handle: handle);
		} else {
			base:sysinternal:Dir:pal_dir_close(handle: handle);
		}
		return Result:Ok(value: out);
	}

	## Names of the entries in directory [path] ('.' and '..' excluded).
	## Order is filesystem-dependent; failures return the empty listing (Never Null).
	##
	## @param path: Directory to list.
	## @return: Entry names.
	Function of Array of String is dirList(String is path){
		return dirListResult(path: path):unwrapOr(default: Array());
	}

	## Directory containing the running spec executable.
	##
	## @return: The executable's directory.
	Function of String is exeDir(){
		local Int is buf: Mem:alloc(bytes: 4096);
		local Int is n: if({ Process:isMacOs }, {
			Dir:macAbi:exeDir(bufAddr: buf, bufSize: 4096)
		}, {
			if({ Process:isWindows }, { Dir:winAbi:exeDir(bufAddr: buf, bufSize: 4096) }, { base:sysinternal:Dir:pal_exe_dir(buf_addr: buf, buf_size: 4096) })
		});
		local String is res: if({ n > 0 }, { Mem:strFromBytes(srcAddr: buf, len: n) }, { '' });
		Mem:free(ptr: buf);
		return res;
	}

	## Full path of the running spec executable.
	##
	## @return: The executable's file path, or empty if unavailable.
	Function of String is exePath(){
		local Int is buf: Mem:alloc(bytes: 4096);
		local Int is n: if({ Process:isMacOs }, {
			Dir:macAbi:exePath(bufAddr: buf, bufSize: 4096)
		}, {
			if({ Process:isWindows }, { Dir:winAbi:exePath(bufAddr: buf, bufSize: 4096) }, { base:sysinternal:Dir:pal_exe_path(buf_addr: buf, buf_size: 4096) })
		});
		local String is res: if({ n > 0 }, { Mem:strFromBytes(srcAddr: buf, len: n) }, { '' });
		Mem:free(ptr: buf);
		return res;
	}

	## Size of the file at [path] in bytes, or -1 when it does not exist.
	##
	## @param path: File to measure.
	## @return: Size in bytes, or -1.
	Function of Int is fileSize(String is path){
		local Int is pc: cstrOf(s: path);
		if { pc == 0 } then { return -1; }
		if { Process:isMacOs } then { return Dir:macAbi:fileSize(pathCstr: pc); }
		if { Process:isWindows } then { return Dir:winAbi:fileSize(pathCstr: pc); }
		return base:sysinternal:Dir:pal_file_size_cstr(path_cstr: pc);
	}

	## Returns `true` when [path] exists and is a directory.
	Function of Boolean is isDir(String is path){
		local Int is pc: cstrOf(s: path);
		if { pc == 0 } then { return false; }
		local Int is handle: if({ Process:isMacOs }, {
			Dir:macAbi:dirOpen(pathCstr: pc)
		}, {
			if({ Process:isWindows }, { Dir:winAbi:dirOpen(pathCstr: pc) }, { base:sysinternal:Dir:pal_dir_open_cstr(path_cstr: pc) })
		});
		if { handle == 0 } then { return false; }
		if { Process:isMacOs } then {
			Dir:macAbi:dirClose(handle: handle);
		} else if { Process:isWindows } then {
			Dir:winAbi:dirClose(handle: handle);
		} else {
			base:sysinternal:Dir:pal_dir_close(handle: handle);
		}
		return true;
	}

	## Creates a single directory at [path]; returns `true` on success.
	Function of Boolean is makeDir(String is path){
		local Int is pc: cstrOf(s: path);
		if { pc == 0 } then { return false; }
		if { Process:isMacOs } then { return Dir:macAbi:makeDir(pathCstr: pc); }
		if { Process:isWindows } then { return Dir:winAbi:makeDir(pathCstr: pc); }
		return base:sysinternal:Dir:pal_dir_mkdir(path_cstr: pc);
	}

	## Creates [path] and any missing parent directories; returns `true` if [path] exists as a directory.
	Function of Boolean is makeDirAll(String is path){
		if { path == '' } then { return false; }
		if { isDir(path: path) } then { return true; }
		local String is norm: path:replaceAll(search: "\\", replacement: '/');
		local Boolean is isAbs: norm:startsWith(prefix: '/');
		local Array of String is parts: norm:split(delimiter: '/');
		local String is cur: if({ isAbs }, { '' }, { '.' });
		local Int is i: 0;
		while { i < parts:length() } {
			local String is seg: parts:get(index: i, default: '');
			if { seg != '' } then {
				if { cur == '' } then {
					cur: '/' . seg;
				} else {
					if { cur == '.' } then { cur: seg; } else { cur: cur . '/' . seg; }
				}
				if { !isDir(path: cur) } then {
					makeDir(path: cur);
				}
			}
			i: i + 1;
		}
		return isDir(path: path);
	}

	## Removes an empty directory at [path]; returns `true` on success.
	Function of Boolean is removeDir(String is path){
		local Int is pc: cstrOf(s: path);
		if { pc == 0 } then { return false; }
		if { Process:isMacOs } then { return Dir:macAbi:removeDir(pathCstr: pc); }
		if { Process:isWindows } then { return Dir:winAbi:removeDir(pathCstr: pc); }
		return base:sysinternal:Dir:pal_dir_rmdir(path_cstr: pc);
	}

	## Queries full metadata (`size`, `modifiedNs`, `createdNs`, `ownerUid`/`ownerName`, etc.) for [path].
	Function of FileInfo is fileInfo(String is path){
		local FileInfo is info: (path: path);
		local Int is pc: cstrOf(s: path);
		if { pc == 0 } then { return info; }
		local Int is buf: Mem:alloc(bytes: 64);
		local Boolean is ok: if({ Process:isMacOs }, {
			Dir:macAbi:fileStat(pathCstr: pc, outBufAddr: buf)
		}, {
			if({ Process:isWindows }, {
				Dir:winAbi:fileStat(pathCstr: pc, outBufAddr: buf)
			}, {
				base:sysinternal:Dir:pal_file_stat_cstr(path_cstr: pc, out_buf_addr: buf)
			})
		});
		if { ok } then {
			info:exists: Mem:loadI64(ptr: buf, byteOffset: 0) != 0;
			info:isDir: Mem:loadI64(ptr: buf, byteOffset: 8) != 0;
			info:size: Mem:loadI64(ptr: buf, byteOffset: 16);
			info:modifiedNs: Mem:loadI64(ptr: buf, byteOffset: 24);
			info:createdNs: Mem:loadI64(ptr: buf, byteOffset: 32);
			info:ownerUid: Mem:loadI64(ptr: buf, byteOffset: 40);
			info:ownerGid: Mem:loadI64(ptr: buf, byteOffset: 48);
			info:mode: Mem:loadI64(ptr: buf, byteOffset: 56);
			local Int is nameBuf: Mem:alloc(bytes: 256);
			local Int is uLen: if({ Process:isMacOs }, {
				Dir:macAbi:uidName(uid: info:ownerUid, outBufAddr: nameBuf, cap: 256)
			}, {
				if({ Process:isWindows }, {
					Dir:winAbi:uidName(uid: info:ownerUid, outBufAddr: nameBuf, cap: 256)
				}, {
					base:sysinternal:Dir:pal_uid_name(uid: info:ownerUid, out_buf_addr: nameBuf, cap: 256)
				})
			});
			if { uLen > 0 } then {
				info:ownerName: Mem:strFromBytes(srcAddr: nameBuf, len: uLen);
			}
			local Int is gLen: if({ Process:isMacOs }, {
				Dir:macAbi:gidName(gid: info:ownerGid, outBufAddr: nameBuf, cap: 256)
			}, {
				if({ Process:isWindows }, {
					Dir:winAbi:gidName(gid: info:ownerGid, outBufAddr: nameBuf, cap: 256)
				}, {
					base:sysinternal:Dir:pal_gid_name(gid: info:ownerGid, out_buf_addr: nameBuf, cap: 256)
				})
			});
			if { gLen > 0 } then {
				info:groupName: Mem:strFromBytes(srcAddr: nameBuf, len: gLen);
			}
			Mem:free(ptr: nameBuf);
		}
		Mem:free(ptr: buf);
		return info;
	}
}
