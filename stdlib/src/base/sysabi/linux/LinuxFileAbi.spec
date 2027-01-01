#! Package base:sysabi:linux
#! Pure-Spec Linux x86-64 implementation of [FileAbi] directly over kernel syscalls
#! via `base:sys:Syscall` (zero `libc` / `stdio` overhead).

Class of FileAbi is LinuxFileAbi{
	replace [String] is namespace: ['base', 'sysabi', 'linux'];

	merge [[String]] is using: [
		['base', 'sys', [as Mem(), as Syscall()]],
		['base', 'sysabi', 'interfaces', FileAbi],
		['base', 'sysabi', 'linux', LinuxLibc]
	];

	held Int is SYS_READ: 0;
	held Int is SYS_WRITE: 1;
	held Int is SYS_CLOSE: 3;
	held Int is SYS_LSEEK: 8;
	held Int is SYS_GETPID: 39;
	held Int is SYS_OPENAT: 257;
	held Int is SYS_UNLINKAT: 263;
	held Int is SYS_RENAMEAT: 264;
	held Int is SYS_FACCESSAT: 269;

	held Int is AT_FDCWD: -100;
	held Int is O_RDONLY: 0;
	held Int is O_WRONLY: 1;
	held Int is O_RDWR: 2;
	held Int is O_CREAT: 64;
	held Int is O_EXCL: 128;
	held Int is O_TRUNC: 512;
	held Int is O_APPEND: 1024;
	held Int is MODE_DEFAULT: 420; # 0644

	local Int is tempSeq: 0;

	local Function of Int is parseModeFlags(Int is modeCstr){
		if { modeCstr == 0 } then { return LinuxFileAbi:O_RDONLY; }
		local Int is c0: Mem:loadByte(ptr: modeCstr, byteOffset: 0);
		local Int is c1: Mem:loadByte(ptr: modeCstr, byteOffset: 1);
		local Int is c2: Mem:loadByte(ptr: modeCstr, byteOffset: 2);
		local Boolean is plus: c1 == 43 || c2 == 43;
		if { c0 == 119 } then { # 'w'
			local Int is rw: if({ plus }, { LinuxFileAbi:O_RDWR }, { LinuxFileAbi:O_WRONLY });
			return rw | LinuxFileAbi:O_CREAT | LinuxFileAbi:O_TRUNC;
		}
		if { c0 == 97 } then { # 'a'
			local Int is rw: if({ plus }, { LinuxFileAbi:O_RDWR }, { LinuxFileAbi:O_WRONLY });
			return rw | LinuxFileAbi:O_CREAT | LinuxFileAbi:O_APPEND;
		}
		return if({ plus }, { LinuxFileAbi:O_RDWR }, { LinuxFileAbi:O_RDONLY });
	}

	replace Function of Int is lastErrorCstr(){
		return LinuxLibc:shared:lastErrnoCstr();
	}

	replace Function of Int is fileRead(Int is pathCstr, Int is outLenAddr){
		if { outLenAddr != 0 } then { Mem:storeI64(ptr: outLenAddr, byteOffset: 0, val: 0); }
		if { pathCstr == 0 || Mem:loadByte(ptr: pathCstr, byteOffset: 0) == 0 } then { return -1; }
		local Int is fd: Syscall:call5(
			nr: LinuxFileAbi:SYS_OPENAT,
			a1: LinuxFileAbi:AT_FDCWD,
			a2: pathCstr,
			a3: LinuxFileAbi:O_RDONLY,
			a4: 0
		);
		if { fd < 0 } then { return -1; }
		local Int is size: Syscall:call5(nr: LinuxFileAbi:SYS_LSEEK, a1: fd, a2: 0, a3: 2);
		if { size < 0 } then {
			size: 0;
		}
		Syscall:call5(nr: LinuxFileAbi:SYS_LSEEK, a1: fd, a2: 0, a3: 0);
		local Int is readBytes: 0;
		local Int is buf: 0;
		if { size > 0 } then {
			buf: Mem:alloc(bytes: size + 1);
			if { buf == 0 } then {
				Syscall:call5(nr: LinuxFileAbi:SYS_CLOSE, a1: fd);
				return -2;
			}
			while { readBytes < size } {
				local Int is n: Syscall:call5(
					nr: LinuxFileAbi:SYS_READ, a1: fd, a2: buf + readBytes, a3: size - readBytes
				);
				if { n <= 0 } then {
					Syscall:call5(nr: LinuxFileAbi:SYS_CLOSE, a1: fd);
					Mem:storeByte(ptr: buf, byteOffset: readBytes, val: 0);
					if { outLenAddr != 0 } then { Mem:storeI64(ptr: outLenAddr, byteOffset: 0, val: readBytes); }
					return buf;
				}
				readBytes: readBytes + n;
			}
		} else {
			# Virtual files (e.g. /proc/*, /sys/*) report size 0 from lseek; stream until EOF.
			local Int is cap: 4096;
			buf: Mem:alloc(bytes: cap + 1);
			if { buf == 0 } then {
				Syscall:call5(nr: LinuxFileAbi:SYS_CLOSE, a1: fd);
				return -2;
			}
			local Boolean is done: false;
			while { !done } {
				local Int is avail: cap - readBytes;
				if { avail <= 0 } then {
					local Int is nextCap: cap * 2;
					local Int is grown: Mem:realloc(ptr: buf, bytes: nextCap + 1);
					if { grown == 0 } then {
						Mem:free(ptr: buf);
						Syscall:call5(nr: LinuxFileAbi:SYS_CLOSE, a1: fd);
						return -2;
					}
					buf: grown;
					cap: nextCap;
					avail: cap - readBytes;
				}
				local Int is n: Syscall:call5(
					nr: LinuxFileAbi:SYS_READ, a1: fd, a2: buf + readBytes, a3: avail
				);
				if { n <= 0 } then {
					done: true;
				} else {
					readBytes: readBytes + n;
				}
			}
		}
		Syscall:call5(nr: LinuxFileAbi:SYS_CLOSE, a1: fd);
		Mem:storeByte(ptr: buf, byteOffset: readBytes, val: 0);
		if { outLenAddr != 0 } then { Mem:storeI64(ptr: outLenAddr, byteOffset: 0, val: readBytes); }
		return buf;
	}

	replace Function of Int is fileWrite(Int is pathCstr, Int is dataAddr, Int is len, Int is append){
		if { pathCstr == 0 || Mem:loadByte(ptr: pathCstr, byteOffset: 0) == 0 } then { return -1; }
		local Int is n: if({ len > 0 && dataAddr != 0 }, { len }, { 0 });
		if { append != 0 && n == 0 } then { return 0; }
		local Int is flags: LinuxFileAbi:O_WRONLY | LinuxFileAbi:O_CREAT
			| if({ append != 0 }, { LinuxFileAbi:O_APPEND }, { LinuxFileAbi:O_TRUNC });
		local Int is fd: Syscall:call5(
			nr: LinuxFileAbi:SYS_OPENAT,
			a1: LinuxFileAbi:AT_FDCWD,
			a2: pathCstr,
			a3: flags,
			a4: LinuxFileAbi:MODE_DEFAULT
		);
		if { fd < 0 } then { return -1; }
		local Int is written: 0;
		while { written < n } {
			local Int is w: Syscall:call5(
				nr: LinuxFileAbi:SYS_WRITE, a1: fd, a2: dataAddr + written, a3: n - written
			);
			if { w <= 0 } then {
				Syscall:call5(nr: LinuxFileAbi:SYS_CLOSE, a1: fd);
				return -1;
			}
			written: written + w;
		}
		if { Syscall:call5(nr: LinuxFileAbi:SYS_CLOSE, a1: fd) < 0 } then { return -1; }
		return written;
	}

	replace Function of Boolean is fileExists(Int is pathCstr){
		if { pathCstr == 0 || Mem:loadByte(ptr: pathCstr, byteOffset: 0) == 0 } then { return false; }
		return Syscall:call5(
			nr: LinuxFileAbi:SYS_FACCESSAT, a1: LinuxFileAbi:AT_FDCWD, a2: pathCstr, a3: 0, a4: 0
		) == 0;
	}

	replace Function of Boolean is fileRemove(Int is pathCstr){
		if { pathCstr == 0 || Mem:loadByte(ptr: pathCstr, byteOffset: 0) == 0 } then { return false; }
		return Syscall:call5(
			nr: LinuxFileAbi:SYS_UNLINKAT, a1: LinuxFileAbi:AT_FDCWD, a2: pathCstr, a3: 0
		) == 0;
	}

	replace Function of Boolean is fileRename(Int is srcCstr, Int is dstCstr){
		if { srcCstr == 0 || Mem:loadByte(ptr: srcCstr, byteOffset: 0) == 0 } then { return false; }
		if { dstCstr == 0 || Mem:loadByte(ptr: dstCstr, byteOffset: 0) == 0 } then { return false; }
		return Syscall:call5(
			nr: LinuxFileAbi:SYS_RENAMEAT,
			a1: LinuxFileAbi:AT_FDCWD,
			a2: srcCstr,
			a3: LinuxFileAbi:AT_FDCWD,
			a4: dstCstr
		) == 0;
	}

	replace Function of Int is fileTemp(Int is tplCstr){
		local String is tpl: if({ tplCstr != 0 && Mem:loadByte(ptr: tplCstr, byteOffset: 0) != 0 }, {
			Mem:strFromBytes(srcAddr: tplCstr, len: Mem:cstrLen(cstrAddr: tplCstr))
		}, {
			'/tmp/spec_XXXXXX'
		});
		local Int is xIdx: tpl:indexOf(search: 'XXXXXX', default: -1);
		local String is prefix: tpl;
		local String is suffix: '';
		if { xIdx >= 0 } then {
			prefix: tpl:substring(start: 0, end: xIdx);
			suffix: tpl:substring(start: xIdx + 6, end: tpl:length());
		} else {
			prefix: "{{tpl}}_";
		}
		local Int is pid: Syscall:call5(nr: LinuxFileAbi:SYS_GETPID);
		local Int is tries: 0;
		while { tries < 64 } {
			tempSeq: tempSeq + 1;
			local String is cand: "{{prefix}}{{pid}}_{{tempSeq}}{{suffix}}";
			local Int is cLen: cand:byteLength();
			local Int is buf: Mem:alloc(bytes: cLen + 1);
			if { buf == 0 } then { return 0; }
			Mem:copy(dst: buf, src: LinuxLibc:shared:cstrOf(s: cand), bytes: cLen);
			Mem:storeByte(ptr: buf, byteOffset: cLen, val: 0);
			local Int is fd: Syscall:call5(
				nr: LinuxFileAbi:SYS_OPENAT,
				a1: LinuxFileAbi:AT_FDCWD,
				a2: buf,
				a3: LinuxFileAbi:O_RDWR | LinuxFileAbi:O_CREAT | LinuxFileAbi:O_EXCL,
				a4: 384 # 0600
			);
			if { fd >= 0 } then {
				Syscall:call5(nr: LinuxFileAbi:SYS_CLOSE, a1: fd);
				return buf;
			}
			Mem:free(ptr: buf);
			tries: tries + 1;
		}
		return 0;
	}

	replace Function of Int is rawOpen(Int is pathCstr, Int is modeCstr){
		if { pathCstr == 0 || Mem:loadByte(ptr: pathCstr, byteOffset: 0) == 0 } then { return 0; }
		if { modeCstr == 0 || Mem:loadByte(ptr: modeCstr, byteOffset: 0) == 0 } then { return 0; }
		local Int is flags: parseModeFlags(modeCstr: modeCstr);
		local Int is fd: Syscall:call5(
			nr: LinuxFileAbi:SYS_OPENAT,
			a1: LinuxFileAbi:AT_FDCWD,
			a2: pathCstr,
			a3: flags,
			a4: LinuxFileAbi:MODE_DEFAULT
		);
		if { fd < 0 } then { return 0; }
		return fd + 1;
	}

	replace Function of Int is rawReadChunk(Int is handle, Int is dstAddr, Int is maxBytes){
		if { handle <= 0 || dstAddr == 0 || maxBytes <= 0 } then { return -1; }
		local Int is n: Syscall:call5(nr: LinuxFileAbi:SYS_READ, a1: handle - 1, a2: dstAddr, a3: maxBytes);
		return if({ n < 0 }, { -1 }, { n });
	}

	replace Function of Int is rawWriteChunk(Int is handle, Int is srcAddr, Int is len){
		if { handle <= 0 || srcAddr == 0 || len <= 0 } then {
			return if({ len == 0 && handle > 0 }, { 0 }, { -1 });
		}
		local Int is n: Syscall:call5(nr: LinuxFileAbi:SYS_WRITE, a1: handle - 1, a2: srcAddr, a3: len);
		return if({ n < 0 }, { -1 }, { n });
	}

	replace Function of Int is rawSeek(Int is handle, Int is offset, Int is whence){
		if { handle <= 0 } then { return -1; }
		local Int is w: if({ whence == 1 }, { 1 }, { if({ whence == 2 }, { 2 }, { 0 }) });
		local Int is r: Syscall:call5(nr: LinuxFileAbi:SYS_LSEEK, a1: handle - 1, a2: offset, a3: w);
		return if({ r < 0 }, { -1 }, { 0 });
	}

	replace Function of Int is rawTell(Int is handle){
		if { handle <= 0 } then { return -1; }
		local Int is r: Syscall:call5(nr: LinuxFileAbi:SYS_LSEEK, a1: handle - 1, a2: 0, a3: 1);
		return if({ r < 0 }, { -1 }, { r });
	}

	replace Function of Int is rawFlush(Int is handle){
		return if({ handle <= 0 }, { -1 }, { 0 });
	}

	replace Function of Int is rawClose(Int is handle){
		if { handle <= 0 } then { return 0; }
		return if({ Syscall:call5(nr: LinuxFileAbi:SYS_CLOSE, a1: handle - 1) < 0 }, { -1 }, { 0 });
	}
}
