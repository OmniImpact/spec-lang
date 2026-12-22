#! Package base:sys
#! Bidirectional non-blocking process pipe (`stdin`/`stdout`/`stderr`) for driving
#! external tools such as `gdb -i dap`, language servers, or build subprocesses.

Class is ProcessPipe{
	replace [String] is namespace: ['base', 'sys'];

	merge [[String]] is using: [
		['base', 'sys', [as Mem(), Process]],
		['base', 'sysabi', 'interfaces', ProcessPipeAbi],
		['base', 'sysabi', 'linux', LinuxProcessPipeAbi],
		['base', 'sysabi', 'windows', WindowsProcessPipeAbi],
		['base', 'sysinternal', ProcessPipe],
		['base', 'struct', Array]
	];

	held ProcessPipeAbi is abi: ProcessPipe:selectAbi();

	local held Function of ProcessPipeAbi is selectAbi(){
		if { Process:isWindows } then { return WindowsProcessPipeAbi(); }
		return LinuxProcessPipeAbi();
	}

	Int is handle: 0;
	local Int is readBufAddr: 0;
	local Int is readBufCap: 0;

	local Function of Int is cstrAddr(String is s){
		local Int is obj: Mem:objToAddr(obj: s);
		if { obj == 0 } then { return 0; }
		return Mem:loadI64(ptr: obj, byteOffset: 0);
	}

	local Function of Int is buildCArgv(Array of String is args){
		local Int is n: args:length();
		if { n <= 0 } then { return 0; }
		local Int is buf: Mem:alloc(bytes: n * 8);
		times n { (Int is i)
			Mem:storeI64(ptr: buf, byteOffset: i * 8, val: cstrAddr(s: args:get(index: i)));
		}
		return buf;
	}

	local Function is ensureReadBuf(Int is maxBytes){
		if { readBufCap < maxBytes } then {
			if { readBufAddr != 0 } then { Mem:free(ptr: readBufAddr); }
			readBufAddr: Mem:alloc(bytes: maxBytes);
			readBufCap: maxBytes;
		}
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
		local Int is h: if({ Process:hasAbi }, {
			ProcessPipe:abi:spawn(
				cmdCstr: cmdAddr, argvAddr: argvAddr, nargs: args:length(), cwdCstr: cwdAddr
			)
		}, {
			base:sysinternal:ProcessPipe:pal_pipe_spawn(
				cmd_cstr: cmdAddr, argv_addr: argvAddr, nargs: args:length(), cwd_cstr: cwdAddr
			)
		});
		if { argvAddr != 0 } then { Mem:free(ptr: argvAddr); }
		handle: h;
		return h != 0;
	}

	## Non-blocking read of up to [maxBytes] from child stdout. Returns `''` if nothing is ready.
	Function of String is readChunk(Int is maxBytes: 4096){
		if { handle == 0 || maxBytes <= 0 } then { return ''; }
		ensureReadBuf(maxBytes: maxBytes);
		local Int is n: if({ Process:hasAbi }, {
			ProcessPipe:abi:read(handle: handle, bufAddr: readBufAddr, maxLen: maxBytes)
		}, {
			base:sysinternal:ProcessPipe:pal_pipe_read(handle: handle, buf_addr: readBufAddr, max_len: maxBytes)
		});
		if { n <= 0 } then { return ''; }
		return Mem:strFromBytes(srcAddr: readBufAddr, len: n);
	}

	## Non-blocking read of up to [maxBytes] from child stderr. Returns `''` if nothing is ready.
	Function of String is readErrChunk(Int is maxBytes: 4096){
		if { handle == 0 || maxBytes <= 0 } then { return ''; }
		ensureReadBuf(maxBytes: maxBytes);
		local Int is n: if({ Process:hasAbi }, {
			ProcessPipe:abi:readErr(handle: handle, bufAddr: readBufAddr, maxLen: maxBytes)
		}, {
			base:sysinternal:ProcessPipe:pal_pipe_read_err(handle: handle, buf_addr: readBufAddr, max_len: maxBytes)
		});
		if { n <= 0 } then { return ''; }
		return Mem:strFromBytes(srcAddr: readBufAddr, len: n);
	}

	## Writes UTF-8 [text] to child stdin, returning bytes written or `-1` on error.
	Function of Int is write(String is text){
		if { handle == 0 || text:length() == 0 } then { return 0; }
		local Int is dataAddr: cstrAddr(s: text);
		if { dataAddr == 0 } then { return 0; }
		return if({ Process:hasAbi }, {
			ProcessPipe:abi:write(handle: handle, bufAddr: dataAddr, len: text:length())
		}, {
			base:sysinternal:ProcessPipe:pal_pipe_write(handle: handle, buf_addr: dataAddr, len: text:length())
		});
	}

	## Returns `true` while the spawned child process is still running.
	Function of Boolean is isAlive(){
		if { handle == 0 } then { return false; }
		return if({ Process:hasAbi }, {
			ProcessPipe:abi:isAlive(handle: handle) != 0
		}, {
			base:sysinternal:ProcessPipe:pal_pipe_is_alive(handle: handle) != 0
		});
	}

	## Returns the OS process ID of the spawned child, or `0` if closed/unavailable.
	Function of Int is childPid(){
		if { handle == 0 } then { return 0; }
		return if({ Process:hasAbi }, {
			ProcessPipe:abi:pid(handle: handle)
		}, {
			base:sysinternal:ProcessPipe:pal_pipe_pid(handle: handle)
		});
	}

	## Returns the child's exit code once exited, or `-1` while still running.
	Function of Int is exitCode(){
		if { handle == 0 } then { return -1; }
		return if({ Process:hasAbi }, {
			ProcessPipe:abi:exitCode(handle: handle)
		}, {
			base:sysinternal:ProcessPipe:pal_pipe_exit_code(handle: handle)
		});
	}

	## Closes pipe descriptors, terminates/reaps the child process, and frees internal read memory.
	Function is close(){
		if { handle != 0 } then {
			if { Process:hasAbi } then {
				ProcessPipe:abi:close(handle: handle);
			} else {
				base:sysinternal:ProcessPipe:pal_pipe_close(handle: handle);
			}
			handle: 0;
		}
		if { readBufAddr != 0 } then {
			Mem:free(ptr: readBufAddr);
			readBufAddr: 0;
			readBufCap: 0;
		}
	}
}
