#! Package base:sys
#! The diagnostics wrapper over the console floor's error-line primitive.

Class is Stderr{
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

	## Writes text to standard error followed by a newline.
	##
	## @param text: Text string to write.
	Function is line(String is text){
		local Int is sAddr: Mem:objToAddr(obj: text);
		local Int is dAddr: if({ sAddr != 0 }, { Mem:loadI64(ptr: sAddr, byteOffset: 0) }, { 0 });
		local Int is len: if({ sAddr != 0 }, { Mem:loadI64(ptr: sAddr, byteOffset: 8) }, { 0 });
		if { Process:isLinux } then {
			Stderr:linAbi:errorLine(dataAddr: dAddr, len: len);
		} else if { Process:isMacOs } then {
			Stderr:macAbi:errorLine(dataAddr: dAddr, len: len);
		} else {
			Stderr:winAbi:errorLine(dataAddr: dAddr, len: len);
		}
	}
}
