#! Package base:sys
#! Interactive POSIX pseudo-terminal ([Pty]) for spawning shells and terminal programs.

Class is Pty{
	replace [String] is namespace: ['base', 'sys'];

	merge [[String]] is using: [
		['base', 'sys', [as Mem(), Process]],
		['base', 'sysabi', 'interfaces', PtyAbi],
		['base', 'sysabi', 'linux', LinuxPtyAbi],
		['base', 'sysabi', 'windows', WindowsPtyAbi],
		['base', 'sysinternal', Pty],
		['base', 'struct', Array]
	];

	held PtyAbi is abi: Pty:selectAbi();

	local held Function of PtyAbi is selectAbi(){
		if { Process:isWindows } then { return WindowsPtyAbi(); }
		return LinuxPtyAbi();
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
		local Int is i: 0;
		while { i < n } {
			Mem:storeI64(ptr: buf, byteOffset: i * 8, val: cstrAddr(s: args:get(index: i)));
			i: i + 1;
		}
		return buf;
	}

	## Spawns [command] with [args] in [cwd] inside a new pseudo-terminal sized [cols]x[rows].
	## Returns `true` on success.
	Function of Boolean is spawn(
		String is command,
		Array of String is args,
		String is cwd: '',
		Int is cols: 80,
		Int is rows: 24
	){
		close();
		local Int is cmdAddr: cstrAddr(s: command);
		local Int is cwdAddr: if({ cwd != '' }, { cstrAddr(s: cwd) }, { 0 });
		local Int is argvAddr: buildCArgv(args: args);
		local Int is h: if({ Process:hasAbi }, {
			Pty:abi:spawn(
				cmdCstr: cmdAddr, argvAddr: argvAddr, nargs: args:length(), cwdCstr: cwdAddr, cols: cols, rows: rows
			)
		}, {
			base:sysinternal:Pty:pal_pty_spawn(
				cmd_cstr: cmdAddr, argv_addr: argvAddr, nargs: args:length(), cwd_cstr: cwdAddr, cols: cols, rows: rows
			)
		});
		if { argvAddr != 0 } then { Mem:free(ptr: argvAddr); }
		handle: h;
		return h != 0;
	}

	## Non-blocking read of up to [maxBytes] from the PTY master.
	## Returns `''` when no data is currently available or the PTY is closed.
	Function of String is readChunk(Int is maxBytes: 4096){
		if { handle == 0 || maxBytes <= 0 } then { return ''; }
		if { readBufCap < maxBytes } then {
			if { readBufAddr != 0 } then { Mem:free(ptr: readBufAddr); }
			readBufAddr: Mem:alloc(bytes: maxBytes);
			readBufCap: maxBytes;
		}
		local Int is n: if({ Process:hasAbi }, {
			Pty:abi:read(handle: handle, bufAddr: readBufAddr, maxLen: maxBytes)
		}, {
			base:sysinternal:Pty:pal_pty_read(handle: handle, buf_addr: readBufAddr, max_len: maxBytes)
		});
		if { n <= 0 } then { return ''; }
		return Mem:strFromBytes(srcAddr: readBufAddr, len: n);
	}

	## Writes UTF-8 [text] to the PTY master, returning bytes written or `-1` on error.
	Function of Int is write(String is text){
		if { handle == 0 || text:length() == 0 } then { return 0; }
		local Int is dataAddr: cstrAddr(s: text);
		if { dataAddr == 0 } then { return 0; }
		return if({ Process:hasAbi }, {
			Pty:abi:write(handle: handle, bufAddr: dataAddr, len: text:length())
		}, {
			base:sysinternal:Pty:pal_pty_write(handle: handle, buf_addr: dataAddr, len: text:length())
		});
	}

	## Resizes the PTY window to [cols]x[rows].
	Function is resize(Int is cols, Int is rows){
		if { handle == 0 || cols <= 0 || rows <= 0 } then { return; }
		if { Process:hasAbi } then {
			Pty:abi:resize(handle: handle, cols: cols, rows: rows);
		} else {
			base:sysinternal:Pty:pal_pty_resize(handle: handle, cols: cols, rows: rows);
		}
	}

	## Returns `true` while the spawned PTY process is still running.
	Function of Boolean is isAlive(){
		if { handle == 0 } then { return false; }
		return if({ Process:hasAbi }, {
			Pty:abi:isAlive(handle: handle) != 0
		}, {
			base:sysinternal:Pty:pal_pty_is_alive(handle: handle) != 0
		});
	}

	## Returns the OS process ID of the spawned PTY child, or `0` if closed/unavailable.
	Function of Int is childPid(){
		if { handle == 0 } then { return 0; }
		return if({ Process:hasAbi }, {
			Pty:abi:pid(handle: handle)
		}, {
			base:sysinternal:Pty:pal_pty_pid(handle: handle)
		});
	}

	## Returns the PTY child's exit code once exited, or `-1` while still running.
	Function of Int is exitCode(){
		if { handle == 0 } then { return -1; }
		return if({ Process:hasAbi }, {
			Pty:abi:exitCode(handle: handle)
		}, {
			base:sysinternal:Pty:pal_pty_exit_code(handle: handle)
		});
	}

	## Closes the PTY master handle and frees internal read buffer memory.
	Function is close(){
		if { handle != 0 } then {
			if { Process:hasAbi } then {
				Pty:abi:close(handle: handle);
			} else {
				base:sysinternal:Pty:pal_pty_close(handle: handle);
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
