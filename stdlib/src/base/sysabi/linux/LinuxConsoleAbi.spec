#! Package base:sysabi:linux
#! Pure-Spec Linux implementation of [ConsoleAbi] via `libc.so.6` (`read`, `write`, `ioctl`, `termios`, `poll`).

Class of ConsoleAbi is LinuxConsoleAbi{
	replace [String] is namespace: ['base', 'sysabi', 'linux'];

	merge [[String]] is using: [
		['base', 'sys', [as DynLib(), as Mem(), SpinLock]],
		['base', 'sysabi', 'interfaces', ConsoleAbi],
		['base', 'sysabi', 'linux', [LinuxConsoleLayout, LinuxLibc]]
	];

	SpinLock is initLock: ();
	Int is fnRead: 0;
	Int is fnWrite: 0;
	Int is fnIsatty: 0;
	Int is fnIoctl: 0;
	Int is fnTcgetattr: 0;
	Int is fnTcsetattr: 0;
	Int is fnPoll: 0;
	Int is fnGetenv: 0;
	Boolean is loaded: false;
	Int is rawStateBuf: 0;

	local Function is ensureLoaded(){
		initLock:lock();
		if { !loaded } then {
			fnRead: LinuxLibc:shared:sym(name: LinuxConsoleLayout:SYM_READ);
			fnWrite: LinuxLibc:shared:sym(name: LinuxConsoleLayout:SYM_WRITE);
			fnIsatty: LinuxLibc:shared:sym(name: LinuxConsoleLayout:SYM_ISATTY);
			fnIoctl: LinuxLibc:shared:sym(name: LinuxConsoleLayout:SYM_IOCTL);
			fnTcgetattr: LinuxLibc:shared:sym(name: LinuxConsoleLayout:SYM_TCGETATTR);
			fnTcsetattr: LinuxLibc:shared:sym(name: LinuxConsoleLayout:SYM_TCSETATTR);
			fnPoll: LinuxLibc:shared:sym(name: LinuxConsoleLayout:SYM_POLL);
			fnGetenv: LinuxLibc:shared:sym(name: LinuxConsoleLayout:SYM_GETENV);
			loaded: true;
		}
		initLock:unlock();
	}

	local Function of Int is ensureRawState(){
		if { rawStateBuf == 0 } then {
			local Int is sz: 8 + LinuxConsoleLayout:SIZE_TERMIOS;
			rawStateBuf: Mem:alloc(bytes: sz);
			if { rawStateBuf != 0 } then { Mem:set(dst: rawStateBuf, byteVal: 0, bytes: sz); }
		}
		return rawStateBuf;
	}

	local Function of Int is loadU16LE(Int is ptr, Int is byteOffset){
		local Int is lo: Mem:loadByte(ptr: ptr, byteOffset: byteOffset);
		local Int is hi: Mem:loadByte(ptr: ptr, byteOffset: byteOffset + 1);
		return lo | (hi << 8);
	}

	local Function is storeU16LE(Int is ptr, Int is byteOffset, Int is val){
		Mem:storeByte(ptr: ptr, byteOffset: byteOffset, val: val & 255);
		Mem:storeByte(ptr: ptr, byteOffset: byteOffset + 1, val: (val >> 8) & 255);
	}

	local Function is writeAll(Int is fd, Int is dataAddr, Int is len){
		ensureLoaded();
		local Int is f: fnWrite;
		if { f == 0 || dataAddr == 0 || len <= 0 } then { return; }
		local Int is off: 0;
		while { off < len } {
			local Int is n: DynLib:callI64(f, fd, (dataAddr + off) as RawPtr, len - off);
			if { n <= 0 } then { return; }
			off: off + n;
		}
	}

	local Function is writeNewline(Int is fd){
		ensureLoaded();
		local Int is f: fnWrite;
		if { f == 0 } then { return; }
		local Int is nl: Mem:alloc(bytes: 1);
		if { nl == 0 } then { return; }
		Mem:storeByte(ptr: nl, byteOffset: 0, val: 10);
		DynLib:callI64(f, fd, nl as RawPtr, 1);
		Mem:free(ptr: nl);
	}

	replace Function is print(Int is dataAddr, Int is len){
		writeAll(fd: LinuxConsoleLayout:STDOUT_FILENO, dataAddr: dataAddr, len: len);
	}

	replace Function is printLine(Int is dataAddr, Int is len){
		writeAll(fd: LinuxConsoleLayout:STDOUT_FILENO, dataAddr: dataAddr, len: len);
		writeNewline(fd: LinuxConsoleLayout:STDOUT_FILENO);
	}

	replace Function is errorLine(Int is dataAddr, Int is len){
		writeAll(fd: LinuxConsoleLayout:STDERR_FILENO, dataAddr: dataAddr, len: len);
		writeNewline(fd: LinuxConsoleLayout:STDERR_FILENO);
	}

	replace Function of Int is readLine(Int is outLenAddr){
		ensureLoaded();
		if { outLenAddr != 0 } then { Mem:storeI64(ptr: outLenAddr, byteOffset: 0, val: 0); }
		local Int is f: fnRead;
		if { f == 0 } then { return 0; }
		local Int is cap: 256;
		local Int is len: 0;
		local Int is buf: Mem:alloc(bytes: cap);
		if { buf == 0 } then { return 0; }
		local Int is chBuf: Mem:alloc(bytes: 1);
		if { chBuf == 0 } then { Mem:free(ptr: buf); return 0; }
		local Boolean is gotAny: false;
		local Boolean is done: false;
		while { !done } {
			local Int is n: DynLib:callI64(f, LinuxConsoleLayout:STDIN_FILENO, chBuf as RawPtr, 1);
			if { n <= 0 } then {
				done: true;
			} else {
				gotAny: true;
				local Int is b: Mem:loadByte(ptr: chBuf, byteOffset: 0);
				if { b == 10 } then {
					done: true;
				} else {
					if { len + 1 >= cap } then {
						cap: cap * 2;
						local Int is nb: Mem:realloc(ptr: buf, bytes: cap);
						if { nb == 0 } then {
							Mem:free(ptr: chBuf);
							Mem:free(ptr: buf);
							return 0;
						}
						buf: nb;
					}
					Mem:storeByte(ptr: buf, byteOffset: len, val: b);
					len: len + 1;
				}
			}
		}
		Mem:free(ptr: chBuf);
		if { !gotAny && len == 0 } then {
			Mem:free(ptr: buf);
			return 0;
		}
		while { len > 0 && (Mem:loadByte(ptr: buf, byteOffset: len - 1) == 10 || Mem:loadByte(ptr: buf, byteOffset: len - 1) == 13) } {
			len: len - 1;
		}
		Mem:storeByte(ptr: buf, byteOffset: len, val: 0);
		if { outLenAddr != 0 } then { Mem:storeI64(ptr: outLenAddr, byteOffset: 0, val: len); }
		return buf;
	}

	replace Function of Int is readBytes(Int is dstAddr, Int is count){
		ensureLoaded();
		local Int is f: fnRead;
		if { f == 0 || dstAddr == 0 || count <= 0 } then { return 0; }
		local Int is got: 0;
		while { got < count } {
			local Int is n: DynLib:callI64(
				f, LinuxConsoleLayout:STDIN_FILENO, (dstAddr + got) as RawPtr, count - got
			);
			if { n <= 0 } then { return got; }
			got: got + n;
		}
		return got;
	}

	replace Function is setBinaryMode(){
	}

	replace Function is setRawMode(Boolean is enabled){
		ensureLoaded();
		local Int is fIsatty: fnIsatty;
		local Int is fGet: fnTcgetattr;
		local Int is fSet: fnTcsetattr;
		local Int is stBuf: ensureRawState();
		if { fIsatty == 0 || fGet == 0 || fSet == 0 || stBuf == 0 } then { return; }
		if { DynLib:callI32(fIsatty, LinuxConsoleLayout:STDIN_FILENO) == 0 } then { return; }
		local Int is origPtr: stBuf + 8;
		local Boolean is active: Mem:loadI64(ptr: stBuf, byteOffset: 0) != 0;
		if { enabled } then {
			if { !active } then {
				if { DynLib:callI32(fGet, LinuxConsoleLayout:STDIN_FILENO, origPtr as RawPtr) == 0 } then {
					local Int is rawPtr: Mem:alloc(bytes: LinuxConsoleLayout:SIZE_TERMIOS);
					if { rawPtr != 0 } then {
						Mem:copy(dst: rawPtr, src: origPtr, bytes: LinuxConsoleLayout:SIZE_TERMIOS);
						local Int is iflagMask: LinuxConsoleLayout:BRKINT | LinuxConsoleLayout:ICRNL
							| LinuxConsoleLayout:INPCK | LinuxConsoleLayout:ISTRIP | LinuxConsoleLayout:IXON;
						local Int is lflagMask: LinuxConsoleLayout:ECHO | LinuxConsoleLayout:ICANON
							| LinuxConsoleLayout:IEXTEN | LinuxConsoleLayout:ISIG;
						# Linux tcflag_t is 32-bit unsigned int.
						local Int is iflag: Mem:loadU32(ptr: rawPtr, byteOffset: LinuxConsoleLayout:OFF_TERMIOS_C_IFLAG);
						local Int is oflag: Mem:loadU32(ptr: rawPtr, byteOffset: LinuxConsoleLayout:OFF_TERMIOS_C_OFLAG);
						local Int is cflag: Mem:loadU32(ptr: rawPtr, byteOffset: LinuxConsoleLayout:OFF_TERMIOS_C_CFLAG);
						local Int is lflag: Mem:loadU32(ptr: rawPtr, byteOffset: LinuxConsoleLayout:OFF_TERMIOS_C_LFLAG);
						Mem:storeI32(ptr: rawPtr, byteOffset: LinuxConsoleLayout:OFF_TERMIOS_C_IFLAG, val: iflag & (iflagMask ^ -1));
						Mem:storeI32(
							ptr: rawPtr, byteOffset: LinuxConsoleLayout:OFF_TERMIOS_C_OFLAG,
							val: oflag & (LinuxConsoleLayout:OPOST ^ -1)
						);
						Mem:storeI32(
							ptr: rawPtr, byteOffset: LinuxConsoleLayout:OFF_TERMIOS_C_CFLAG,
							val: cflag | LinuxConsoleLayout:CS8
						);
						Mem:storeI32(ptr: rawPtr, byteOffset: LinuxConsoleLayout:OFF_TERMIOS_C_LFLAG, val: lflag & (lflagMask ^ -1));
						Mem:storeByte(ptr: rawPtr, byteOffset: LinuxConsoleLayout:OFF_TERMIOS_C_CC + LinuxConsoleLayout:VMIN, val: 0);
						Mem:storeByte(ptr: rawPtr, byteOffset: LinuxConsoleLayout:OFF_TERMIOS_C_CC + LinuxConsoleLayout:VTIME, val: 0);
						local Int is rc: DynLib:callI32(
							fSet, LinuxConsoleLayout:STDIN_FILENO, LinuxConsoleLayout:TCSAFLUSH, rawPtr as RawPtr
						);
						if { rc == 0 } then {
							Mem:storeI64(ptr: stBuf, byteOffset: 0, val: 1);
						}
						Mem:free(ptr: rawPtr);
					}
				}
			}
		} else if { active } then {
			DynLib:callI32(fSet, LinuxConsoleLayout:STDIN_FILENO, LinuxConsoleLayout:TCSAFLUSH, origPtr as RawPtr);
			Mem:storeI64(ptr: stBuf, byteOffset: 0, val: 0);
		}
	}

	replace Function of Int is pollByte(Int is timeoutMs){
		ensureLoaded();
		local Int is fPoll: fnPoll;
		local Int is fRead: fnRead;
		if { fPoll == 0 || fRead == 0 } then { return -1; }
		local Int is pfd: Mem:alloc(bytes: LinuxConsoleLayout:SIZE_POLLFD + 1);
		if { pfd == 0 } then { return -1; }
		Mem:set(dst: pfd, byteVal: 0, bytes: LinuxConsoleLayout:SIZE_POLLFD + 1);
		Mem:storeI32(ptr: pfd, byteOffset: LinuxConsoleLayout:OFF_POLLFD_FD, val: LinuxConsoleLayout:STDIN_FILENO);
		storeU16LE(ptr: pfd, byteOffset: LinuxConsoleLayout:OFF_POLLFD_EVENTS, val: LinuxConsoleLayout:POLLIN);
		local Int is t: if({ timeoutMs < 0 }, { -1 }, { timeoutMs });
		local Int is rc: DynLib:callI32(fPoll, pfd as RawPtr, 1, t);
		local Int is res: -1;
		if { rc > 0 } then {
			local Int is rev: loadU16LE(ptr: pfd, byteOffset: LinuxConsoleLayout:OFF_POLLFD_REVENTS);
			if { (rev & LinuxConsoleLayout:POLLIN) != 0 } then {
				local Int is chPtr: pfd + LinuxConsoleLayout:SIZE_POLLFD;
				local Int is n: DynLib:callI64(fRead, LinuxConsoleLayout:STDIN_FILENO, chPtr as RawPtr, 1);
				if { n == 1 } then {
					res: Mem:loadByte(ptr: chPtr, byteOffset: 0);
				}
			}
		}
		Mem:free(ptr: pfd);
		return res;
	}

	local Function of Int is parsePositiveEnvInt(String is key, Int is fallback){
		ensureLoaded();
		local Int is fEnv: fnGetenv;
		if { fEnv == 0 } then { return fallback; }
		local Int is kCstr: LinuxLibc:shared:cstrOf(s: key);
		if { kCstr == 0 } then { return fallback; }
		local Int is vPtr: DynLib:callI64(fEnv, kCstr as RawPtr);
		if { vPtr == 0 } then { return fallback; }
		local Int is val: 0;
		local Int is i: 0;
		local Boolean is any: false;
		local Boolean is done: false;
		while { !done } {
			local Int is ch: Mem:loadByte(ptr: vPtr, byteOffset: i);
			if { ch >= 48 && ch <= 57 } then {
				val: val * 10 + (ch - 48);
				any: true;
				i: i + 1;
			} else {
				done: true;
			}
		}
		return if({ any && val > 0 }, { val }, { fallback });
	}

	local Function of Int is queryWinSizeField(Int is fieldOffset){
		ensureLoaded();
		local Int is fIoctl: fnIoctl;
		if { fIoctl == 0 } then { return 0; }
		local Int is ws: Mem:alloc(bytes: LinuxConsoleLayout:SIZE_WINSIZE);
		if { ws == 0 } then { return 0; }
		Mem:set(dst: ws, byteVal: 0, bytes: LinuxConsoleLayout:SIZE_WINSIZE);
		local Int is rc: DynLib:callVarI32(
			fIoctl, 2, LinuxConsoleLayout:STDOUT_FILENO, LinuxConsoleLayout:TIOCGWINSZ, ws as RawPtr
		);
		local Int is v: 0;
		if { rc == 0 } then {
			v: loadU16LE(ptr: ws, byteOffset: fieldOffset);
		}
		Mem:free(ptr: ws);
		return v;
	}

	replace Function of Int is termWidth(){
		local Int is w: queryWinSizeField(fieldOffset: LinuxConsoleLayout:OFF_WINSIZE_WS_COL);
		if { w > 0 } then { return w; }
		return parsePositiveEnvInt(key: 'COLUMNS', fallback: 78);
	}

	replace Function of Int is termHeight(){
		local Int is h: queryWinSizeField(fieldOffset: LinuxConsoleLayout:OFF_WINSIZE_WS_ROW);
		if { h > 0 } then { return h; }
		return parsePositiveEnvInt(key: 'LINES', fallback: 24);
	}

	replace Function of Boolean is isTty(){
		ensureLoaded();
		local Int is f: fnIsatty;
		if { f == 0 } then { return false; }
		return DynLib:callI32(f, LinuxConsoleLayout:STDOUT_FILENO) != 0;
	}

	replace Function of Boolean is enableVt(){
		return isTty();
	}
}
