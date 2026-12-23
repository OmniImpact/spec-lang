#! Package base:sys
#! The console output wrapper: the Spec-side names over the console floor.

Class is Output{
	replace [String] is namespace: ['base', 'sys'];

	replace [[String]] is using: [
		['base', 'sys', as Conditional()],
		['base', 'sys', as Mem()],
		['base', 'sys', Process],
		['base', 'sysabi', 'linux', LinuxConsoleAbi],
		['base', 'sysabi', 'macos', MacOsConsoleAbi],
		['base', 'sysabi', 'windows', WindowsConsoleAbi]
	];

	held LinuxConsoleAbi is linAbi: ();
	held MacOsConsoleAbi is macAbi: ();
	held WindowsConsoleAbi is winAbi: ();

	## Writes text to standard output followed by a newline.
	##
	## @param text: Text string to print.
	Function is line(String is text){
		local Int is sAddr: Mem:objToAddr(obj: text);
		local Int is dAddr: if({ sAddr != 0 }, { Mem:loadI64(ptr: sAddr, byteOffset: 0) }, { 0 });
		local Int is len: if({ sAddr != 0 }, { Mem:loadI64(ptr: sAddr, byteOffset: 8) }, { 0 });
		if { Process:isLinux } then {
			Output:linAbi:printLine(dataAddr: dAddr, len: len);
		} else if { Process:isMacOs } then {
			Output:macAbi:printLine(dataAddr: dAddr, len: len);
		} else {
			Output:winAbi:printLine(dataAddr: dAddr, len: len);
		}
	}

	## Writes text to standard output without a trailing newline and
	## flushes stdout.
	##
	## @param text: Text string to write inline.
	Function is consOut(String is text){
		local Int is sAddr: Mem:objToAddr(obj: text);
		local Int is dAddr: if({ sAddr != 0 }, { Mem:loadI64(ptr: sAddr, byteOffset: 0) }, { 0 });
		local Int is len: if({ sAddr != 0 }, { Mem:loadI64(ptr: sAddr, byteOffset: 8) }, { 0 });
		if { Process:isLinux } then {
			Output:linAbi:print(dataAddr: dAddr, len: len);
		} else if { Process:isMacOs } then {
			Output:macAbi:print(dataAddr: dAddr, len: len);
		} else {
			Output:winAbi:print(dataAddr: dAddr, len: len);
		}
	}
}
