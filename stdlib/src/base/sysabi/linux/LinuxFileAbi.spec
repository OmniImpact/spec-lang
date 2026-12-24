#! Package base:sysabi:linux
#! Pure-Spec Linux implementation of [FileAbi] via `libc.so.6` (`fopen`, `fread`, `fwrite`, `fseeko`, `ftello`, `mkstemp`, `access`).

Class of FileAbi is LinuxFileAbi{
	replace [String] is namespace: ['base', 'sysabi', 'linux'];

	merge [[String]] is using: [
		['base', 'sys', [as DynLib(), as Mem(), SpinLock]],
		['base', 'sysabi', 'interfaces', FileAbi],
		['base', 'sysabi', 'linux', LinuxLibc]
	];

	SpinLock is initLock: ();
	Int is fnFopen: 0;
	Int is fnFread: 0;
	Int is fnFwrite: 0;
	Int is fnFseeko: 0;
	Int is fnFtello: 0;
	Int is fnFflush: 0;
	Int is fnFclose: 0;
	Int is fnFerror: 0;
	Int is fnAccess: 0;
	Int is fnRemove: 0;
	Int is fnRename: 0;
	Int is fnMkstemp: 0;
	Int is fnClose: 0;
	Boolean is loaded: false;

	local Function is ensureLoaded(){
		initLock:lock();
		if { !loaded } then {
			fnFopen: LinuxLibc:shared:sym(name: 'fopen');
			fnFread: LinuxLibc:shared:sym(name: 'fread');
			fnFwrite: LinuxLibc:shared:sym(name: 'fwrite');
			fnFseeko: LinuxLibc:shared:sym(name: 'fseeko');
			fnFtello: LinuxLibc:shared:sym(name: 'ftello');
			fnFflush: LinuxLibc:shared:sym(name: 'fflush');
			fnFclose: LinuxLibc:shared:sym(name: 'fclose');
			fnFerror: LinuxLibc:shared:sym(name: 'ferror');
			fnAccess: LinuxLibc:shared:sym(name: 'access');
			fnRemove: LinuxLibc:shared:sym(name: 'remove');
			fnRename: LinuxLibc:shared:sym(name: 'rename');
			fnMkstemp: LinuxLibc:shared:sym(name: 'mkstemp');
			fnClose: LinuxLibc:shared:sym(name: 'close');
			loaded: true;
		}
		initLock:unlock();
	}

	replace Function of Int is lastErrorCstr(){
		return LinuxLibc:shared:lastErrnoCstr();
	}

	replace Function of Int is fileRead(Int is pathCstr, Int is outLenAddr){
		ensureLoaded();
		if { outLenAddr != 0 } then { Mem:storeI64(ptr: outLenAddr, byteOffset: 0, val: 0); }
		if { pathCstr == 0 || Mem:loadByte(ptr: pathCstr, byteOffset: 0) == 0 } then { return -1; }
		if { fnFopen == 0 || fnFseeko == 0 || fnFtello == 0 || fnFread == 0 || fnFclose == 0 } then { return -1; }
		local String is mode: 'rb';
		local Int is f: DynLib:callPtr(fnFopen, pathCstr as RawPtr, LinuxLibc:shared:cstrOf(s: mode) as RawPtr) as Int;
		if { f == 0 } then { return -1; }
		if { DynLib:callI32(fnFseeko, f as RawPtr, 0, 2) != 0 } then {
			DynLib:callI32(fnFclose, f as RawPtr);
			return -1;
		}
		local Int is size: DynLib:callI64(fnFtello, f as RawPtr);
		if { size < 0 } then {
			DynLib:callI32(fnFclose, f as RawPtr);
			return -1;
		}
		DynLib:callI32(fnFseeko, f as RawPtr, 0, 0);
		local Int is readBytes: 0;
		local Int is buf: 0;
		if { size > 0 } then {
			buf: Mem:alloc(bytes: size + 1);
			if { buf == 0 } then {
				DynLib:callI32(fnFclose, f as RawPtr);
				return -2;
			}
			readBytes: DynLib:callI64(fnFread, buf as RawPtr, 1, size, f as RawPtr);
		} else {
			# Virtual files (e.g. /proc/*, /sys/*) report size 0 from fseeko/ftello; stream until EOF.
			local Int is cap: 4096;
			buf: Mem:alloc(bytes: cap + 1);
			if { buf == 0 } then {
				DynLib:callI32(fnFclose, f as RawPtr);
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
						DynLib:callI32(fnFclose, f as RawPtr);
						return -2;
					}
					buf: grown;
					cap: nextCap;
					avail: cap - readBytes;
				}
				local Int is n: DynLib:callI64(fnFread, (buf + readBytes) as RawPtr, 1, avail, f as RawPtr);
				if { n <= 0 } then {
					done: true;
				} else {
					readBytes: readBytes + n;
				}
			}
		}
		DynLib:callI32(fnFclose, f as RawPtr);
		Mem:storeByte(ptr: buf, byteOffset: readBytes, val: 0);
		if { outLenAddr != 0 } then { Mem:storeI64(ptr: outLenAddr, byteOffset: 0, val: readBytes); }
		return buf;
	}

	replace Function of Int is fileWrite(Int is pathCstr, Int is dataAddr, Int is len, Int is append){
		ensureLoaded();
		if { pathCstr == 0 || Mem:loadByte(ptr: pathCstr, byteOffset: 0) == 0 } then { return -1; }
		if { fnFopen == 0 || fnFwrite == 0 || fnFclose == 0 } then { return -1; }
		local Int is n: if({ len > 0 && dataAddr != 0 }, { len }, { 0 });
		if { append != 0 && n == 0 } then { return 0; }
		local String is mode: if({ append != 0 }, { 'ab' }, { 'wb' });
		local Int is f: DynLib:callPtr(fnFopen, pathCstr as RawPtr, LinuxLibc:shared:cstrOf(s: mode) as RawPtr) as Int;
		if { f == 0 } then { return -1; }
		local Int is written: 0;
		if { n > 0 } then {
			written: DynLib:callI64(fnFwrite, dataAddr as RawPtr, 1, n, f as RawPtr);
		}
		if { DynLib:callI32(fnFclose, f as RawPtr) != 0 } then { return -1; }
		if { written != n } then { return -1; }
		return written;
	}

	replace Function of Boolean is fileExists(Int is pathCstr){
		ensureLoaded();
		if { pathCstr == 0 || Mem:loadByte(ptr: pathCstr, byteOffset: 0) == 0 || fnAccess == 0 } then { return false; }
		return DynLib:callI32(fnAccess, pathCstr as RawPtr, 0) == 0;
	}

	replace Function of Boolean is fileRemove(Int is pathCstr){
		ensureLoaded();
		if { pathCstr == 0 || Mem:loadByte(ptr: pathCstr, byteOffset: 0) == 0 || fnRemove == 0 } then { return false; }
		return DynLib:callI32(fnRemove, pathCstr as RawPtr) == 0;
	}

	replace Function of Boolean is fileRename(Int is srcCstr, Int is dstCstr){
		ensureLoaded();
		if { srcCstr == 0 || Mem:loadByte(ptr: srcCstr, byteOffset: 0) == 0 } then { return false; }
		if { dstCstr == 0 || Mem:loadByte(ptr: dstCstr, byteOffset: 0) == 0 || fnRename == 0 } then { return false; }
		return DynLib:callI32(fnRename, srcCstr as RawPtr, dstCstr as RawPtr) == 0;
	}

	replace Function of Int is fileTemp(Int is tplCstr){
		ensureLoaded();
		if { fnMkstemp == 0 || fnClose == 0 || fnRename == 0 } then { return 0; }
		local String is tpl: if({ tplCstr != 0 && Mem:loadByte(ptr: tplCstr, byteOffset: 0) != 0 }, {
			Mem:strFromBytes(srcAddr: tplCstr, len: Mem:cstrLen(cstrAddr: tplCstr))
		}, {
			'/tmp/spec_XXXXXX'
		});
		local Int is xIdx: tpl:indexOf(search: 'XXXXXX', default: -1);
		local String is baseTpl: '';
		local String is suffix: '';
		if { xIdx < 0 } then {
			baseTpl: "{{tpl}}_XXXXXX";
		} else {
			baseTpl: tpl:substring(start: 0, end: xIdx + 6);
			suffix: tpl:substring(start: xIdx + 6, end: tpl:length());
		}
		local Int is bLen: baseTpl:byteLength();
		local Int is buf: Mem:alloc(bytes: bLen + 1);
		if { buf == 0 } then { return 0; }
		Mem:copy(dst: buf, src: LinuxLibc:shared:cstrOf(s: baseTpl), bytes: bLen);
		Mem:storeByte(ptr: buf, byteOffset: bLen, val: 0);
		local Int is fd: DynLib:callI32(fnMkstemp, buf as RawPtr);
		if { fd < 0 } then {
			Mem:free(ptr: buf);
			return 0;
		}
		DynLib:callI32(fnClose, fd);
		if { suffix:byteLength() > 0 } then {
			local Int is sLen: suffix:byteLength();
			local Int is finalBuf: Mem:alloc(bytes: bLen + sLen + 1);
			if { finalBuf == 0 } then {
				Mem:free(ptr: buf);
				return 0;
			}
			Mem:copy(dst: finalBuf, src: buf, bytes: bLen);
			Mem:copy(dst: finalBuf + bLen, src: LinuxLibc:shared:cstrOf(s: suffix), bytes: sLen);
			Mem:storeByte(ptr: finalBuf, byteOffset: bLen + sLen, val: 0);
			if { DynLib:callI32(fnRename, buf as RawPtr, finalBuf as RawPtr) != 0 } then {
				Mem:free(ptr: finalBuf);
				Mem:free(ptr: buf);
				return 0;
			}
			Mem:free(ptr: buf);
			return finalBuf;
		}
		return buf;
	}

	replace Function of Int is rawOpen(Int is pathCstr, Int is modeCstr){
		ensureLoaded();
		if { pathCstr == 0 || Mem:loadByte(ptr: pathCstr, byteOffset: 0) == 0 } then { return 0; }
		if { modeCstr == 0 || Mem:loadByte(ptr: modeCstr, byteOffset: 0) == 0 || fnFopen == 0 } then { return 0; }
		return DynLib:callPtr(fnFopen, pathCstr as RawPtr, modeCstr as RawPtr) as Int;
	}

	replace Function of Int is rawReadChunk(Int is handle, Int is dstAddr, Int is maxBytes){
		ensureLoaded();
		if { handle == 0 || dstAddr == 0 || maxBytes <= 0 || fnFread == 0 } then { return -1; }
		local Int is n: DynLib:callI64(fnFread, dstAddr as RawPtr, 1, maxBytes, handle as RawPtr);
		if { n == 0 && fnFerror != 0 && DynLib:callI32(fnFerror, handle as RawPtr) != 0 } then { return -1; }
		return n;
	}

	replace Function of Int is rawWriteChunk(Int is handle, Int is srcAddr, Int is len){
		ensureLoaded();
		if { handle == 0 || srcAddr == 0 || len <= 0 } then {
			return if({ len == 0 && handle != 0 }, { 0 }, { -1 });
		}
		if { fnFwrite == 0 } then { return -1; }
		local Int is n: DynLib:callI64(fnFwrite, srcAddr as RawPtr, 1, len, handle as RawPtr);
		if { n != len && fnFerror != 0 && DynLib:callI32(fnFerror, handle as RawPtr) != 0 } then { return -1; }
		return n;
	}

	replace Function of Int is rawSeek(Int is handle, Int is offset, Int is whence){
		ensureLoaded();
		if { handle == 0 || fnFseeko == 0 } then { return -1; }
		local Int is w: if({ whence == 1 }, { 1 }, { if({ whence == 2 }, { 2 }, { 0 }) });
		return if({ DynLib:callI32(fnFseeko, handle as RawPtr, offset, w) == 0 }, { 0 }, { -1 });
	}

	replace Function of Int is rawTell(Int is handle){
		ensureLoaded();
		if { handle == 0 || fnFtello == 0 } then { return -1; }
		return DynLib:callI64(fnFtello, handle as RawPtr);
	}

	replace Function of Int is rawFlush(Int is handle){
		ensureLoaded();
		if { handle == 0 || fnFflush == 0 } then { return -1; }
		return if({ DynLib:callI32(fnFflush, handle as RawPtr) == 0 }, { 0 }, { -1 });
	}

	replace Function of Int is rawClose(Int is handle){
		ensureLoaded();
		if { handle == 0 } then { return 0; }
		if { fnFclose == 0 } then { return -1; }
		return if({ DynLib:callI32(fnFclose, handle as RawPtr) == 0 }, { 0 }, { -1 });
	}
}
