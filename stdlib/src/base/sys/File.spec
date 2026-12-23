#! Package base:sys
#! The filesystem wrapper over the scalar file PAL floor.

Class is File{
	replace [String] is namespace: ['base', 'sys'];

	replace [[String]] is using: [
		['base', 'core', [Result, SpecError]],
		['base', 'sys', [FileError, Process]],
		['base', 'sys', 'thread', [ThreadScope, Task]],
		['base', 'sys', as Conditional()],
		['base', 'sys', as Mem()],
		['base', 'sysabi', 'linux', LinuxFileAbi],
		['base', 'sysabi', 'macos', MacOsFileAbi],
		['base', 'sysabi', 'windows', WindowsFileAbi]
	];

	held LinuxFileAbi is linAbi: ();
	held MacOsFileAbi is macAbi: ();
	held WindowsFileAbi is winAbi: ();

	local Function of Int is cstrOf(String is s){
		local Int is sAddr: Mem:objToAddr(obj: s);
		if { sAddr == 0 || Mem:loadI64(ptr: sAddr, byteOffset: 8) == 0 } then {
			return 0;
		}
		return Mem:loadI64(ptr: sAddr, byteOffset: 0);
	}

	local Function of String is lastErrorText(String is fallback){
		local Int is ec: if({ Process:isLinux }, {
			File:linAbi:lastErrorCstr()
		}, {
			if({ Process:isMacOs }, { File:macAbi:lastErrorCstr() }, { File:winAbi:lastErrorCstr() })
		});
		if { ec != 0 } then {
			local Int is elen: Mem:cstrLen(cstrAddr: ec);
			return Mem:strFromBytes(srcAddr: ec, len: elen);
		}
		return fallback;
	}

	## Reads the entire contents of [path], returning `Result[String, FileError]`.
	Function of Result[String, FileError] is fileReadResult(String is path){
		local Int is pc: cstrOf(s: path);
		if { pc == 0 } then {
			return Result:Err(error: SpecError(kind: FileError:INVALID_PATH, description: 'invalid path'));
		}
		local Int is lenBuf: Mem:alloc(bytes: 8);
		local Int is bufAddr: if({ Process:isLinux }, {
			File:linAbi:fileRead(pathCstr: pc, outLenAddr: lenBuf)
		}, {
			if({ Process:isMacOs }, {
				File:macAbi:fileRead(pathCstr: pc, outLenAddr: lenBuf)
			}, {
				File:winAbi:fileRead(pathCstr: pc, outLenAddr: lenBuf)
			})
		});
		local Int is len: Mem:loadI64(ptr: lenBuf, byteOffset: 0);
		Mem:free(ptr: lenBuf);
		if { bufAddr < 0 } then {
			if { bufAddr == -2 } then {
				return Result:Err(error: SpecError(kind: FileError:OUT_OF_MEMORY, description: 'out of memory'));
			}
			return Result:Err(error: SpecError(kind: FileError:IO_ERROR, description: lastErrorText(fallback: 'read failed')));
		}
		local String is res: Mem:strFromBytes(srcAddr: bufAddr, len: len);
		Mem:free(ptr: bufAddr);
		return Result:Ok(value: res);
	}

	## Reads the entire contents of [path], returning [default] on error.
	Function of String is fileRead(String is path, String is default: ''){
		local String is defStr: if({ Mem:objToAddr(obj: default) != 0 }, { default }, { '' });
		return fileReadResult(path: path):unwrapOr(default: defStr);
	}

	## Reads [path] asynchronously inside [scope], returning `Task of Result[String, FileError]`.
	Function of Task of Result[String, FileError] is fileReadAsync(ThreadScope is scope, String is path){
		return scope:spawn(task: local Function of Result[String, FileError](){
			return fileReadResult(path: path);
		});
	}

	local Function of Result[Int, FileError] is writeInternal(String is path, String is content, Int is append){
		local Int is pc: cstrOf(s: path);
		if { pc == 0 } then {
			return Result:Err(error: SpecError(kind: FileError:INVALID_PATH, description: 'invalid path'));
		}
		local Int is cAddr: Mem:objToAddr(obj: content);
		local Int is dAddr: if({ cAddr != 0 }, { Mem:loadI64(ptr: cAddr, byteOffset: 0) }, { 0 });
		local Int is cLen: if({ cAddr != 0 }, { Mem:loadI64(ptr: cAddr, byteOffset: 8) }, { 0 });
		local Int is written: if({ Process:isLinux }, {
			File:linAbi:fileWrite(pathCstr: pc, dataAddr: dAddr, len: cLen, append: append)
		}, {
			if({ Process:isMacOs }, {
				File:macAbi:fileWrite(pathCstr: pc, dataAddr: dAddr, len: cLen, append: append)
			}, {
				File:winAbi:fileWrite(pathCstr: pc, dataAddr: dAddr, len: cLen, append: append)
			})
		});
		if { written < 0 } then {
			return Result:Err(error: SpecError(kind: FileError:IO_ERROR, description: lastErrorText(fallback: 'write failed')));
		}
		return Result:Ok(value: written);
	}

	## Writes [content] to [path], returning `Result[Int, FileError]` with bytes written.
	Function of Result[Int, FileError] is fileWriteResult(String is path, String is content){
		return writeInternal(path: path, content: content, append: 0);
	}

	## Appends [content] to [path], returning `Result[Int, FileError]` with bytes written.
	Function of Result[Int, FileError] is fileAppendResult(String is path, String is content){
		return writeInternal(path: path, content: content, append: 1);
	}

	## Writes string content to [path], returning `true` on success.
	Function of Boolean is fileWrite(String is path, String is content){
		return writeInternal(path: path, content: content, append: 0):isOk();
	}

	## Appends string content to [path], returning `true` on success.
	Function of Boolean is fileAppend(String is path, String is content){
		return writeInternal(path: path, content: content, append: 1):isOk();
	}

	## Writes [content] to [path] asynchronously inside [scope], returning `Task of Result[Int, FileError]`.
	Function of Task of Result[Int, FileError] is fileWriteAsync(ThreadScope is scope, String is path, String is content){
		return scope:spawn(task: local Function of Result[Int, FileError](){
			return fileWriteResult(path: path, content: content);
		});
	}

	## Tests whether a file or directory exists at the specified path.
	Function of Boolean is fileExists(String is path){
		local Int is pc: cstrOf(s: path);
		if { pc == 0 } then { return false; }
		if { Process:isLinux } then { return File:linAbi:fileExists(pathCstr: pc); }
		if { Process:isMacOs } then { return File:macAbi:fileExists(pathCstr: pc); }
		return File:winAbi:fileExists(pathCstr: pc);
	}

	## Deletes a file at [path], returning `Result[Boolean, FileError]`.
	Function of Result[Boolean, FileError] is fileRemoveResult(String is path){
		local Int is pc: cstrOf(s: path);
		if { pc == 0 } then {
			return Result:Err(error: SpecError(kind: FileError:INVALID_PATH, description: 'invalid path'));
		}
		local Boolean is ok: if({ Process:isLinux }, {
			File:linAbi:fileRemove(pathCstr: pc)
		}, {
			if({ Process:isMacOs }, {
				File:macAbi:fileRemove(pathCstr: pc)
			}, {
				File:winAbi:fileRemove(pathCstr: pc)
			})
		});
		if { ok } then {
			return Result:Ok(value: true);
		}
		return Result:Err(error: SpecError(kind: FileError:IO_ERROR, description: lastErrorText(fallback: 'remove failed')));
	}

	## Deletes a file at [path], returning `true` on success.
	Function of Boolean is fileRemove(String is path){
		return fileRemoveResult(path: path):isOk();
	}

	## Atomically renames or replaces [dst] with [src], returning `Result[Boolean, FileError]`.
	Function of Result[Boolean, FileError] is fileRenameResult(String is src, String is dst){
		local Int is sc: cstrOf(s: src);
		local Int is dc: cstrOf(s: dst);
		if { sc == 0 || dc == 0 } then {
			return Result:Err(error: SpecError(kind: FileError:INVALID_PATH, description: 'invalid path'));
		}
		local Boolean is ok: if({ Process:isLinux }, {
			File:linAbi:fileRename(srcCstr: sc, dstCstr: dc)
		}, {
			if({ Process:isMacOs }, {
				File:macAbi:fileRename(srcCstr: sc, dstCstr: dc)
			}, {
				File:winAbi:fileRename(srcCstr: sc, dstCstr: dc)
			})
		});
		if { ok } then {
			return Result:Ok(value: true);
		}
		return Result:Err(error: SpecError(kind: FileError:IO_ERROR, description: lastErrorText(fallback: 'rename failed')));
	}

	## Atomically renames or replaces [dst] with [src], returning `true` on success.
	Function of Boolean is fileRename(String is src, String is dst){
		return fileRenameResult(src: src, dst: dst):isOk();
	}

	## Creates a unique temporary file securely, returning `Result[String, FileError]` with its path.
	Function of Result[String, FileError] is fileTempResult(String is template: '/tmp/spec_XXXXXX.c'){
		local Int is tc: cstrOf(s: template);
		local Int is outAddr: if({ Process:isLinux }, {
			File:linAbi:fileTemp(tplCstr: tc)
		}, {
			if({ Process:isMacOs }, {
				File:macAbi:fileTemp(tplCstr: tc)
			}, {
				File:winAbi:fileTemp(tplCstr: tc)
			})
		});
		if { outAddr == 0 } then {
			return Result:Err(error: SpecError(kind: FileError:IO_ERROR, description: lastErrorText(fallback: 'mkstemp failed')));
		}
		local Int is olen: Mem:cstrLen(cstrAddr: outAddr);
		local String is res: Mem:strFromBytes(srcAddr: outAddr, len: olen);
		Mem:free(ptr: outAddr);
		return Result:Ok(value: res);
	}

	## Creates a unique temporary file securely and returns its path, or `''` on failure.
	Function of String is fileTemp(String is template: '/tmp/spec_XXXXXX.c'){
		return fileTempResult(template: template):unwrapOr(default: '');
	}

	## Computes/returns raw open (`Int`) from [pathCstr], [modeCstr].
	held Function of Int is rawOpen(Int is pathCstr, Int is modeCstr){
		if { Process:isLinux } then { return File:linAbi:rawOpen(pathCstr: pathCstr, modeCstr: modeCstr); }
		if { Process:isMacOs } then { return File:macAbi:rawOpen(pathCstr: pathCstr, modeCstr: modeCstr); }
		return File:winAbi:rawOpen(pathCstr: pathCstr, modeCstr: modeCstr);
	}

	## Computes/returns raw read chunk (`Int`) from [handle], [dstAddr], [maxBytes].
	held Function of Int is rawReadChunk(Int is handle, Int is dstAddr, Int is maxBytes){
		if { Process:isLinux } then { return File:linAbi:rawReadChunk(handle: handle, dstAddr: dstAddr, maxBytes: maxBytes); }
		if { Process:isMacOs } then { return File:macAbi:rawReadChunk(handle: handle, dstAddr: dstAddr, maxBytes: maxBytes); }
		return File:winAbi:rawReadChunk(handle: handle, dstAddr: dstAddr, maxBytes: maxBytes);
	}

	## Computes/returns raw write chunk (`Int`) from [handle], [srcAddr], [len].
	held Function of Int is rawWriteChunk(Int is handle, Int is srcAddr, Int is len){
		if { Process:isLinux } then { return File:linAbi:rawWriteChunk(handle: handle, srcAddr: srcAddr, len: len); }
		if { Process:isMacOs } then { return File:macAbi:rawWriteChunk(handle: handle, srcAddr: srcAddr, len: len); }
		return File:winAbi:rawWriteChunk(handle: handle, srcAddr: srcAddr, len: len);
	}

	## Computes/returns raw seek (`Int`) from [handle], [offset], [whence].
	held Function of Int is rawSeek(Int is handle, Int is offset, Int is whence){
		if { Process:isLinux } then { return File:linAbi:rawSeek(handle: handle, offset: offset, whence: whence); }
		if { Process:isMacOs } then { return File:macAbi:rawSeek(handle: handle, offset: offset, whence: whence); }
		return File:winAbi:rawSeek(handle: handle, offset: offset, whence: whence);
	}

	## Computes/returns raw tell (`Int`) from [handle].
	held Function of Int is rawTell(Int is handle){
		if { Process:isLinux } then { return File:linAbi:rawTell(handle: handle); }
		if { Process:isMacOs } then { return File:macAbi:rawTell(handle: handle); }
		return File:winAbi:rawTell(handle: handle);
	}

	## Computes/returns raw flush (`Int`) from [handle].
	held Function of Int is rawFlush(Int is handle){
		if { Process:isLinux } then { return File:linAbi:rawFlush(handle: handle); }
		if { Process:isMacOs } then { return File:macAbi:rawFlush(handle: handle); }
		return File:winAbi:rawFlush(handle: handle);
	}

	## Computes/returns raw close (`Int`) from [handle].
	held Function of Int is rawClose(Int is handle){
		if { Process:isLinux } then { return File:linAbi:rawClose(handle: handle); }
		if { Process:isMacOs } then { return File:macAbi:rawClose(handle: handle); }
		return File:winAbi:rawClose(handle: handle);
	}
}
