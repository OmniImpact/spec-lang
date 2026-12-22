#! Package base:sys
#! The console input wrapper over the console floor's read primitives.

Class is Input{
	replace [String] is namespace: ['base', 'sys'];

	merge [[String]] is using: [
		['base', 'sys', InputHandler],
		['base', 'sys', as Mem()],
		['base', 'sys', Process],
		['base', 'sysabi', 'linux', LinuxConsoleAbi],
		['base', 'sysabi', 'macos', MacOsConsoleAbi],
		['base', 'sysabi', 'windows', WindowsConsoleAbi]
	];

	held LinuxConsoleAbi is linAbi: ();
	held MacOsConsoleAbi is macAbi: ();
	held WindowsConsoleAbi is winAbi: ();

	## Reads one line of console input and dispatches it to
	## [handler]'s onInput; at end of input nothing is dispatched.
	##
	## @param handler: An [InputHandler] subclass responding to user input events.
	Function is consIn(InputHandler is handler){
		readLine(onLine: local Function(String is text){
			handler:onInput(text);
		});
	}

	## Reads one line from standard input and passes it to [onLine].
	Function is readLine(Function is onLine){
		local Int is lenBuf: Mem:alloc(bytes: 8);
		local Int is lineAddr: if({ Process:isLinux }, {
			Input:linAbi:readLine(outLenAddr: lenBuf)
		}, {
			if({ Process:isMacOs }, {
				Input:macAbi:readLine(outLenAddr: lenBuf)
			}, {
				Input:winAbi:readLine(outLenAddr: lenBuf)
			})
		});
		local Int is len: Mem:loadI64(ptr: lenBuf, byteOffset: 0);
		Mem:free(ptr: lenBuf);
		if { lineAddr != 0 } then {
			local String is text: Mem:strFromBytes(srcAddr: lineAddr, len: len);
			Mem:free(ptr: lineAddr);
			if { Mem:hasClosure(cb: onLine) } then {
				onLine(text);
			}
		}
	}

	## Reads up to [count] raw bytes from standard input.
	Function of String is readBytes(Int is count){
		if { count <= 0 } then { return ''; }
		local Int is buf: Mem:alloc(bytes: count);
		local Int is got: if({ Process:isLinux }, {
			Input:linAbi:readBytes(dstAddr: buf, count: count)
		}, {
			if({ Process:isMacOs }, {
				Input:macAbi:readBytes(dstAddr: buf, count: count)
			}, {
				Input:winAbi:readBytes(dstAddr: buf, count: count)
			})
		});
		local String is res: Mem:strFromBytes(srcAddr: buf, len: got);
		Mem:free(ptr: buf);
		return res;
	}

	## Switches stdin and stdout to binary mode (required for framed protocols on Windows).
	Function is setBinaryMode(){
		if { Process:isLinux } then {
			Input:linAbi:setBinaryMode();
		} else if { Process:isMacOs } then {
			Input:macAbi:setBinaryMode();
		} else {
			Input:winAbi:setBinaryMode();
		}
	}

	## Enables or disables raw terminal input mode (registers an exit restore guard).
	Function is setRawMode(Boolean is enabled){
		if { Process:isLinux } then {
			Input:linAbi:setRawMode(enabled: enabled);
		} else if { Process:isMacOs } then {
			Input:macAbi:setRawMode(enabled: enabled);
		} else {
			Input:winAbi:setRawMode(enabled: enabled);
		}
	}

	## Polls stdin for a single byte up to [timeoutMs] milliseconds (-1 when timed out or EOF).
	Function of Int is pollByte(Int is timeoutMs: 0){
		if { Process:isLinux } then { return Input:linAbi:pollByte(timeoutMs: timeoutMs); }
		if { Process:isMacOs } then { return Input:macAbi:pollByte(timeoutMs: timeoutMs); }
		return Input:winAbi:pollByte(timeoutMs: timeoutMs);
	}
}
