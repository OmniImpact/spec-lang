#! Package base:sys
#! Bidirectional non-blocking process pipe (`stdin`/`stdout`/`stderr`) for driving
#! external tools such as `gdb -i dap`, language servers, or build subprocesses.

Class is ProcessPipe{
	replace [String] is namespace: ['base', 'sys'];

	merge [[String]] is using: [
		['base', 'sysinternal', ProcessPipe],
		['base', 'sys', as Mem()],
		['base', 'struct', Array]
	];

	Int is handle: 0;
	local Int is readBufAddr: 0;
	local Int is readBufCap: 0;

	local Function of Int is cstrAddr(String is s){
		local Int is obj: Mem:objToAddr(obj: s);
		if({ obj == 0 }, { return 0; });
		return Mem:loadI64(ptr: obj, byteOffset: 0);
	}

	local Function of Int is buildCArgv(Array of String is args){
		local Int is n: args:length();
		if({ n <= 0 }, { return 0; });
		local Int is buf: Mem:alloc(bytes: n * 8);
		times(count: n, worker: local Function(Int is i){
			Mem:storeI64(ptr: buf, byteOffset: i * 8, val: cstrAddr(s: args:get(index: i)));
		});
		return buf;
	}

	local Function is ensureReadBuf(Int is maxBytes){
		if({ readBufCap < maxBytes }, {
			if({ readBufAddr != 0 }, { Mem:free(ptr: readBufAddr); });
			readBufAddr: Mem:alloc(bytes: maxBytes);
			readBufCap: maxBytes;
		});
	}

	## Spawns [command] with [args] in [cwd] with connected stdin/stdout/stderr pipes.
	Function of Boolean is spawn(
		String is command,
		Array of String is args,
		String is cwd: ''
	){
		close();
		local Int is cmdAddr: cstrAddr(s: command);
		local Int is cwdAddr: if({ cwd != '' }, { cstrAddr(s: cwd) }, { 0 });
		local Int is argvAddr: buildCArgv(args: args);
		local Int is h: base:sysinternal:ProcessPipe:pal_pipe_spawn(
			cmd_cstr: cmdAddr,
			argv_addr: argvAddr,
			nargs: args:length(),
			cwd_cstr: cwdAddr
		);
		if({ argvAddr != 0 }, { Mem:free(ptr: argvAddr); });
		handle: h;
		return h != 0;
	}

	## Non-blocking read of up to [maxBytes] from child stdout. Returns `''` if nothing is ready.
	Function of String is readChunk(Int is maxBytes: 4096){
		if({ handle == 0 || maxBytes <= 0 }, { return ''; });
		ensureReadBuf(maxBytes: maxBytes);
		local Int is n: base:sysinternal:ProcessPipe:pal_pipe_read(handle: handle, buf_addr: readBufAddr, max_len: maxBytes);
		if({ n <= 0 }, { return ''; });
		return Mem:strFromBytes(srcAddr: readBufAddr, len: n);
	}

	## Non-blocking read of up to [maxBytes] from child stderr. Returns `''` if nothing is ready.
	Function of String is readErrChunk(Int is maxBytes: 4096){
		if({ handle == 0 || maxBytes <= 0 }, { return ''; });
		ensureReadBuf(maxBytes: maxBytes);
		local Int is n: base:sysinternal:ProcessPipe:pal_pipe_read_err(handle: handle, buf_addr: readBufAddr, max_len: maxBytes);
		if({ n <= 0 }, { return ''; });
		return Mem:strFromBytes(srcAddr: readBufAddr, len: n);
	}

	## Writes UTF-8 [text] to child stdin, returning bytes written or `-1` on error.
	Function of Int is write(String is text){
		if({ handle == 0 || text:length() == 0 }, { return 0; });
		local Int is dataAddr: cstrAddr(s: text);
		if({ dataAddr == 0 }, { return 0; });
		return base:sysinternal:ProcessPipe:pal_pipe_write(handle: handle, buf_addr: dataAddr, len: text:length());
	}

	## Returns `true` while the spawned child process is still running.
	Function of Boolean is isAlive(){
		if({ handle == 0 }, { return false; });
		return base:sysinternal:ProcessPipe:pal_pipe_is_alive(handle: handle) != 0;
	}

	## Closes pipe descriptors, terminates/reaps the child process, and frees internal read memory.
	Function is close(){
		if({ handle != 0 }, {
			base:sysinternal:ProcessPipe:pal_pipe_close(handle: handle);
			handle: 0;
		});
		if({ readBufAddr != 0 }, {
			Mem:free(ptr: readBufAddr);
			readBufAddr: 0;
			readBufCap: 0;
		});
	}
}
