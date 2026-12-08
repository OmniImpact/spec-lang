#! Package base:sys
#! The filesystem wrapper over the scalar file PAL floor.

Class is File{
	replace [String] is namespace: ['base', 'sys'];

	replace [[String]] is using: [
		['base', 'core', [Result, SpecError]],
		['base', 'sys', FileError],
		['base', 'sys', 'thread', ThreadScope],
		['base', 'sys', 'thread', Task],
		['base', 'sys', as Conditional()],
		['base', 'sys', as Mem()],
		['base', 'sysinternal', File]
	];

	local Function of Int is cstrOf(String is s){
		local Int is sAddr: Mem:objToAddr(obj: s);
		if { sAddr == 0 || Mem:loadI64(ptr: sAddr, byteOffset: 8) == 0 } then {
			return 0;
		}
		return Mem:loadI64(ptr: sAddr, byteOffset: 0);
	}

	## Reports a failure through [onError] as the full error currency:
	## a `SpecError of FileError` whose kind is [kind] and whose
	## description is the OS errno text when available, else [fallback].
	local Function is emitLastError(FileError is kind, Function is onError, String is fallback){
		if { !Mem:hasClosure(cb: onError) } then { return; }
		local String is detail: fallback;
		local Int is ec: base:sysinternal:File:pal_last_error_cstr();
		if { ec != 0 } then {
			local Int is elen: Mem:cstrLen(cstrAddr: ec);
			detail: Mem:strFromBytes(srcAddr: ec, len: elen);
		}
		onError(SpecError(kind: kind, description: detail));
	}

	## Reads the entire contents of a file with optional success and error callback handlers.
	Function of String is fileRead(String is path, Function is onSuccess, Function is onError, String is default: ''){
		local String is defStr: if({ Mem:objToAddr(obj: default) != 0 }, { default }, { '' });
		local Int is pc: cstrOf(s: path);
		if { pc == 0 } then {
			if { Mem:hasClosure(cb: onError) } then { onError(SpecError(kind: FileError:INVALID_PATH, description: 'invalid path')); }
			return defStr;
		}
		local Int is lenBuf: Mem:alloc(bytes: 8);
		local Int is bufAddr: base:sysinternal:File:pal_file_read(path_cstr: pc, out_len_addr: lenBuf);
		local Int is len: Mem:loadI64(ptr: lenBuf, byteOffset: 0);
		Mem:free(ptr: lenBuf);
		if { bufAddr < 0 } then {
			if { bufAddr == -2 } then {
				if { Mem:hasClosure(cb: onError) } then { onError(SpecError(kind: FileError:OUT_OF_MEMORY, description: 'out of memory')); }
			} else {
				emitLastError(kind: FileError:IO_ERROR, onError: onError, fallback: 'read failed');
			}
			return defStr;
		}
		local String is res: Mem:strFromBytes(srcAddr: bufAddr, len: len);
		base:sysinternal:File:pal_file_free(ptr: bufAddr);
		if { Mem:hasClosure(cb: onSuccess) } then {
			onSuccess(res);
		}
		return res;
	}

	## Reads a file asynchronously inside [scope], notifying completion via callbacks and returning the [Task].
	Function of Task of String is fileReadAsync(ThreadScope is scope, String is path, Function is onSuccess, Function is onError, String is default: ''){
		return scope:spawn(task: local Function of String(){
			return fileRead(path: path, onSuccess: onSuccess, onError: onError, default: default);
		});
	}

	## Reads the entire contents of [path], returning `Result[String, FileError]`.
	Function of Result[String, FileError] is fileReadResult(String is path){
		local Boolean is failed: false;
		local SpecError of FileError is errObj: (kind: FileError:IO_ERROR, description: '');
		local String is content: fileRead(
			path: path,
			onSuccess: local Function(String is _s){},
			onError: local Function(SpecError of FileError is e){
				failed: true;
				errObj: e;
			},
			default: ''
		);
		if { failed } then {
			return Result:Err(error: errObj);
		}
		return Result:Ok(value: content);
	}

	## Reads [path] asynchronously inside [scope], returning `Task of Result[String, FileError]`.
	Function of Task of Result[String, FileError] is fileReadAsyncResult(ThreadScope is scope, String is path){
		return scope:spawn(task: local Function of Result[String, FileError](){
			return fileReadResult(path: path);
		});
	}

	## Writes [content] to [path], returning `Result[Int, FileError]` with bytes written.
	Function of Result[Int, FileError] is fileWriteResult(String is path, String is content){
		local Boolean is failed: false;
		local Int is bytesWritten: 0;
		local SpecError of FileError is errObj: (kind: FileError:IO_ERROR, description: '');
		writeInternal(
			path: path,
			content: content,
			append: 0,
			onSuccess: local Function(Int is n){ bytesWritten: n; },
			onError: local Function(SpecError of FileError is e){
				failed: true;
				errObj: e;
			}
		);
		if { failed } then {
			return Result:Err(error: errObj);
		}
		return Result:Ok(value: bytesWritten);
	}

	## Appends [content] to [path], returning `Result[Int, FileError]` with bytes written.
	Function of Result[Int, FileError] is fileAppendResult(String is path, String is content){
		local Boolean is failed: false;
		local Int is bytesWritten: 0;
		local SpecError of FileError is errObj: (kind: FileError:IO_ERROR, description: '');
		writeInternal(
			path: path,
			content: content,
			append: 1,
			onSuccess: local Function(Int is n){ bytesWritten: n; },
			onError: local Function(SpecError of FileError is e){
				failed: true;
				errObj: e;
			}
		);
		if { failed } then {
			return Result:Err(error: errObj);
		}
		return Result:Ok(value: bytesWritten);
	}

	local Function of Boolean is writeInternal(String is path, String is content, Int is append, Function is onSuccess, Function is onError){
		local Int is pc: cstrOf(s: path);
		if { pc == 0 } then {
			if { Mem:hasClosure(cb: onError) } then { onError(SpecError(kind: FileError:INVALID_PATH, description: 'invalid path')); }
			return false;
		}
		local Int is cAddr: Mem:objToAddr(obj: content);
		local Int is dAddr: if({ cAddr != 0 }, { Mem:loadI64(ptr: cAddr, byteOffset: 0) }, { 0 });
		local Int is cLen: if({ cAddr != 0 }, { Mem:loadI64(ptr: cAddr, byteOffset: 8) }, { 0 });
		local Int is written: base:sysinternal:File:pal_file_write(path_cstr: pc, data_addr: dAddr, len: cLen, append: append);
		if { written < 0 } then {
			emitLastError(kind: FileError:IO_ERROR, onError: onError, fallback: 'write failed');
			return false;
		}
		if { Mem:hasClosure(cb: onSuccess) } then {
			onSuccess(written);
		}
		return true;
	}

	## Writes string content to a file with optional success and error callback handlers.
	Function of Boolean is fileWrite(String is path, String is content, Function is onSuccess, Function is onError){
		return writeInternal(path: path, content: content, append: 0, onSuccess: onSuccess, onError: onError);
	}

	## Appends string content to a file with optional success and error callback handlers.
	Function of Boolean is fileAppend(String is path, String is content, Function is onSuccess, Function is onError){
		return writeInternal(path: path, content: content, append: 1, onSuccess: onSuccess, onError: onError);
	}

	## Writes string content to a file asynchronously inside [scope], notifying completion via callbacks and returning the [Task].
	Function of Task of Boolean is fileWriteAsync(ThreadScope is scope, String is path, String is content, Function is onSuccess, Function is onError){
		return scope:spawn(task: local Function of Boolean(){
			return fileWrite(path: path, content: content, onSuccess: onSuccess, onError: onError);
		});
	}

	## Tests whether a file or directory exists at the specified path.
	Function of Boolean is fileExists(String is path){
		local Int is pc: cstrOf(s: path);
		if { pc == 0 } then { return false; }
		return base:sysinternal:File:pal_file_exists(path_cstr: pc);
	}

	## Deletes a file at the specified filesystem path.
	Function of Boolean is fileRemove(String is path, Function is onError: local Function(SpecError of FileError is e){ :raiseError(error: e); }){
		local Int is pc: cstrOf(s: path);
		if { pc == 0 } then {
			if { Mem:hasClosure(cb: onError) } then { onError(SpecError(kind: FileError:INVALID_PATH, description: 'invalid path')); }
			return false;
		}
		if { base:sysinternal:File:pal_file_remove(path_cstr: pc) } then {
			return true;
		}
		emitLastError(kind: FileError:IO_ERROR, onError: onError, fallback: 'remove failed');
		return false;
	}

	## Creates a unique temporary file securely and returns its path.
	Function of String is fileTemp(
		String is template: '/tmp/spec_XXXXXX.c',
		Function is onError: local Function(SpecError of FileError is e){ :raiseError(error: e); }
	){
		local Int is tc: cstrOf(s: template);
		local Int is outAddr: base:sysinternal:File:pal_file_temp(tpl_cstr: tc);
		if { outAddr == 0 } then {
			emitLastError(kind: FileError:IO_ERROR, onError: onError, fallback: 'mkstemp failed');
			return '';
		}
		local Int is olen: Mem:cstrLen(cstrAddr: outAddr);
		local String is res: Mem:strFromBytes(srcAddr: outAddr, len: olen);
		base:sysinternal:File:pal_file_free(ptr: outAddr);
		return res;
	}

	## Computes/returns raw open (`Int`) from [pathCstr], [modeCstr].
	held Function of Int is rawOpen(Int is pathCstr, Int is modeCstr){
		return base:sysinternal:File:pal_file_open(path_cstr: pathCstr, mode_cstr: modeCstr);
	}

	## Computes/returns raw read chunk (`Int`) from [handle], [dstAddr], [maxBytes].
	held Function of Int is rawReadChunk(Int is handle, Int is dstAddr, Int is maxBytes){
		return base:sysinternal:File:pal_file_read_chunk(handle: handle, dst_addr: dstAddr, max_bytes: maxBytes);
	}

	## Computes/returns raw write chunk (`Int`) from [handle], [srcAddr], [len].
	held Function of Int is rawWriteChunk(Int is handle, Int is srcAddr, Int is len){
		return base:sysinternal:File:pal_file_write_chunk(handle: handle, src_addr: srcAddr, len: len);
	}

	## Computes/returns raw seek (`Int`) from [handle], [offset], [whence].
	held Function of Int is rawSeek(Int is handle, Int is offset, Int is whence){
		return base:sysinternal:File:pal_file_seek(handle: handle, offset: offset, whence: whence);
	}

	## Computes/returns raw tell (`Int`) from [handle].
	held Function of Int is rawTell(Int is handle){
		return base:sysinternal:File:pal_file_tell(handle: handle);
	}

	## Computes/returns raw flush (`Int`) from [handle].
	held Function of Int is rawFlush(Int is handle){
		return base:sysinternal:File:pal_file_flush(handle: handle);
	}

	## Computes/returns raw close (`Int`) from [handle].
	held Function of Int is rawClose(Int is handle){
		return base:sysinternal:File:pal_file_close(handle: handle);
	}
}
