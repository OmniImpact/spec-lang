#! Package base:sys
#! Unified thread-local OS/runtime error reader backed by `base:sysinternal:DynLib`.

Class is OsError{
	replace [String] is namespace: ['base', 'sys'];

	merge [[String]] is using: [
		['base', 'sysinternal', [DynLib, Mem]]
	];

	## Returns the last thread-local OS/runtime error code.
	held Function of Int is lastCode(){
		return base:sysinternal:DynLib:osLastErrno();
	}

	## Returns the last thread-local OS/runtime error message, or [default] if empty.
	held Function of String is lastMessage(String is default: ''){
		local Int is cstr: base:sysinternal:DynLib:osLastErrorCstr();
		if { cstr == 0 } then { return default; }
		local Int is len: base:sysinternal:Mem:cstrLen(cstrAddr: cstr);
		return if({ len > 0 }, { base:sysinternal:Mem:strFromBytes(srcAddr: cstr, len: len) }, { default });
	}

	## Returns the raw C-string address of the last thread-local OS/runtime error message.
	held Function of Int is lastMessageCstr(){
		return base:sysinternal:DynLib:osLastErrorCstr();
	}
}
