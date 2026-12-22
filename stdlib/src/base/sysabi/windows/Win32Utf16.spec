#! Package base:sysabi:windows
#! Shared UTF-8 <-> UTF-16 conversion helpers calling `kernel32.dll` for full Unicode Win32 `*W` APIs.

Class is Win32Utf16{
	replace [String] is namespace: ['base', 'sysabi', 'windows'];

	merge [[String]] is using: [
		['base', 'sys', [as DynLib(), as Mem()]]
	];

	# Native table slots (8 bytes each, 2 slots = 16 bytes):
	# 0: MultiByteToWideChar, 1: WideCharToMultiByte
	held Int is fnTable: Win32Utf16():buildTable();
	held Int is CP_UTF8: 65001;

	Function of Int is buildTable(){
		local Int is h: DynLib:open(path: 'kernel32.dll');
		if { h == 0 } then { return 0; }
		local Int is t: Mem:alloc(bytes: 16);
		if { t == 0 } then {
			DynLib:close(handle: h);
			return 0;
		}
		Mem:storeI64(ptr: t, byteOffset: 0, val: DynLib:sym(handle: h, name: 'MultiByteToWideChar'));
		Mem:storeI64(ptr: t, byteOffset: 8, val: DynLib:sym(handle: h, name: 'WideCharToMultiByte'));
		return t;
	}

	local held Function of Int is fnAt(Int is slot){
		local Int is t: Win32Utf16:fnTable;
		if { t == 0 } then { return 0; }
		return Mem:loadI64(ptr: t, byteOffset: slot * 8);
	}

	## Converts NUL-terminated UTF-8 [utf8Cstr] to a heap-allocated NUL-terminated UTF-16 buffer (`Mem:free` to release).
	## Returns `0` on failure or null input.
	held Function of Int is fromUtf8Cstr(Int is utf8Cstr){
		if { utf8Cstr == 0 } then { return 0; }
		local Int is fM2W: Win32Utf16:fnAt(slot: 0);
		if { fM2W == 0 } then { return 0; }
		local Int is wlen: DynLib:callI32(fM2W, Win32Utf16:CP_UTF8, 0, utf8Cstr as RawPtr, -1, 0 as RawPtr, 0);
		if { wlen <= 0 } then { return 0; }
		local Int is wbuf: Mem:alloc(bytes: wlen * 2);
		if { wbuf == 0 } then { return 0; }
		local Int is wrote: DynLib:callI32(fM2W, Win32Utf16:CP_UTF8, 0, utf8Cstr as RawPtr, -1, wbuf as RawPtr, wlen);
		if { wrote <= 0 } then {
			Mem:free(ptr: wbuf);
			return 0;
		}
		return wbuf;
	}

	## Converts NUL-terminated UTF-16 [utf16Ptr] into a heap-allocated NUL-terminated UTF-8 buffer (`Mem:free` to release).
	## Returns `0` on failure or null input.
	held Function of Int is toUtf8Alloc(Int is utf16Ptr){
		if { utf16Ptr == 0 } then { return 0; }
		local Int is fW2M: Win32Utf16:fnAt(slot: 1);
		if { fW2M == 0 } then { return 0; }
		local Int is ulen: DynLib:callI32(fW2M, Win32Utf16:CP_UTF8, 0, utf16Ptr as RawPtr, -1, 0 as RawPtr, 0, 0 as RawPtr, 0 as RawPtr);
		if { ulen <= 0 } then { return 0; }
		local Int is ubuf: Mem:alloc(bytes: ulen);
		if { ubuf == 0 } then { return 0; }
		local Int is wrote: DynLib:callI32(fW2M, Win32Utf16:CP_UTF8, 0, utf16Ptr as RawPtr, -1, ubuf as RawPtr, ulen, 0 as RawPtr, 0 as RawPtr);
		if { wrote <= 0 } then {
			Mem:free(ptr: ubuf);
			return 0;
		}
		return ubuf;
	}

	## Converts NUL-terminated UTF-16 [utf16Ptr] into caller buffer [dstAddr] (capacity [dstCap]).
	## Returns byte length excluding NUL terminator, or `0` on failure.
	held Function of Int is toUtf8Buf(Int is utf16Ptr, Int is dstAddr, Int is dstCap){
		if { utf16Ptr == 0 || dstAddr == 0 || dstCap <= 0 } then { return 0; }
		Mem:storeByte(ptr: dstAddr, byteOffset: 0, val: 0);
		local Int is fW2M: Win32Utf16:fnAt(slot: 1);
		if { fW2M == 0 } then { return 0; }
		local Int is wrote: DynLib:callI32(
			fW2M, Win32Utf16:CP_UTF8, 0, utf16Ptr as RawPtr, -1,
			dstAddr as RawPtr, dstCap, 0 as RawPtr, 0 as RawPtr
		);
		if { wrote <= 1 } then { return 0; }
		return wrote - 1;
	}

	## Converts NUL-terminated UTF-16 [utf16Ptr] into [dstAddr] (capacity [dstCap]) with `\` normalized to `/`.
	## Returns byte length excluding NUL terminator, or `0` on failure.
	held Function of Int is toUtf8PathBuf(Int is utf16Ptr, Int is dstAddr, Int is dstCap){
		local Int is n: Win32Utf16:toUtf8Buf(utf16Ptr: utf16Ptr, dstAddr: dstAddr, dstCap: dstCap);
		local Int is i: 0;
		while { i < n } {
			if { (Mem:loadByte(ptr: dstAddr, byteOffset: i) & 255) == 92 } then {
				Mem:storeByte(ptr: dstAddr, byteOffset: i, val: 47);
			}
			i++;
		}
		return n;
	}
}
