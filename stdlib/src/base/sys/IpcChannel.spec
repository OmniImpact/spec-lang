#! Package base:sys
#! Local cross-process IPC channel backed by `AF_UNIX` stream sockets (Linux/macOS)
#! or UTF-16 named pipes (Windows), with buffered line framing and bounded reads.

Class is IpcChannel{
	replace [String] is namespace: ['base', 'sys'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'sys', [as Mem(), Process, as Process(), as Time(), as Uri()]],
		['base', 'sysabi', 'interfaces', IpcAbi],
		['base', 'sysabi', 'linux', LinuxIpcAbi],
		['base', 'sysabi', 'macos', MacOsIpcAbi],
		['base', 'sysabi', 'windows', WindowsIpcAbi]
	];

	## Maximum bytes accepted in a single newline-delimited message (`64 KB`).
	held Int is MAX_LINE_BYTES: 65536;
	held IpcAbi is abi: IpcChannel:selectAbi();

	local held Function of IpcAbi is selectAbi(){
		if { Process:isWindows } then { return WindowsIpcAbi(); }
		if { Process:isMacOs } then { return MacOsIpcAbi(); }
		return LinuxIpcAbi();
	}

	local Int is handle: -1;
	local Boolean is isServer: false;
	local String is endpoint: '';
	local String is recvBuf: '';
	local Int is readBufAddr: 0;
	local Int is readBufCap: 4096;
	local Boolean is closed: true;
	local Boolean is eof: false;

	local Function of Int is ipcCstrAddr(String is s){
		local Int is obj: Mem:objToAddr(obj: s);
		if { obj == 0 } then { return 0; }
		return Mem:loadI64(ptr: obj, byteOffset: 0);
	}

	local held Function of String is hexDigit(Int is n){
		local String is digits: '0123456789abcdef';
		local Int is idx: n & 15;
		return digits:substring(start: idx, end: idx + 1);
	}

	local held Function of String is randomToken(){
		local Int is s: (Time:monotonicMs() * 1103515245 + Process():getPid() * 2654435761) & 0x7FFFFFFF;
		local Int is s2: (s * 1664525 + 1013904223) & 0x7FFFFFFF;
		local Array of String is parts: Array();
		times 8 { (Int is i)
			parts:add(item: IpcChannel:hexDigit(n: s >> (i * 4)));
		}
		times 8 { (Int is j)
			parts:add(item: IpcChannel:hexDigit(n: s2 >> (j * 4)));
		}
		return parts:join(separator: '');
	}

	## Generates an unpredictable local IPC endpoint name for [prefix].
	## On POSIX, when [privateDir] is supplied, uses a short filename to stay well within `sun_path` limits.
	held Function of String is uniqueEndpoint(String is prefix: 'spec_ipc', String is privateDir: ''){
		local String is tok: IpcChannel:randomToken();
		local String is pidStr: Process():getPid() as String;
		if { Process:isWindows } then {
			return "\\\\.\\pipe\\{{prefix}}_{{pidStr}}_{{tok}}";
		}
		if { privateDir != '' } then {
			local String is shortTok: tok:substring(start: 0, end: 8);
			return "{{privateDir}}/i_{{shortTok}}.sock";
		}
		return "{{Uri:systemTempDir()}}/{{prefix}}_{{pidStr}}_{{tok}}.sock";
	}

	## Returns `true` if this channel holds an open handle.
	Function of Boolean is isOpen(){
		return !closed && handle >= 0;
	}

	## Returns `true` if the peer has cleanly disconnected.
	Function of Boolean is atEof(){
		return eof;
	}

	## Returns the bound or connected endpoint string.
	Function of String is getEndpoint(){
		return endpoint;
	}

	## Opens a listening IPC server endpoint at [endpoint].
	Function of Boolean is listen(String is endpoint){
		close();
		if { endpoint == '' } then { return false; }
		local Int is h: IpcChannel:abi:listen(nameCstr: ipcCstrAddr(s: endpoint));
		if { h < 0 } then { return false; }
		handle: h;
		:endpoint: endpoint;
		isServer: true;
		closed: false;
		eof: false;
		recvBuf: '';
		return true;
	}

	## Waits up to [timeoutMs] for one incoming client connection.
	## Returns a connected [IpcChannel], or a closed [IpcChannel] on timeout/error.
	Function of IpcChannel is accept(Int is timeoutMs: 5000){
		local IpcChannel is client: ();
		if { closed || !isServer || handle < 0 } then { return client; }
		local Int is ch: IpcChannel:abi:accept(handle: handle, timeoutMs: timeoutMs);
		if { ch < 0 || (ch == 0 && Process:isWindows) } then { return client; }
		if { ch == 0 && !Process:isWindows } then { return client; }
		client:handle: ch;
		client:endpoint: endpoint;
		client:isServer: false;
		client:closed: false;
		client:eof: false;
		# On Windows named pipes, the accepted handle IS the server handle; transfer ownership.
		if { Process:isWindows } then {
			client:isServer: true;
			handle: -1;
			closed: true;
		}
		return client;
	}

	## Connects to an existing IPC server at [endpoint], retrying up to [timeoutMs].
	Function of Boolean is connect(String is endpoint, Int is timeoutMs: 5000){
		close();
		if { endpoint == '' } then { return false; }
		local Int is h: IpcChannel:abi:connect(nameCstr: ipcCstrAddr(s: endpoint), timeoutMs: timeoutMs);
		if { h < 0 } then { return false; }
		handle: h;
		:endpoint: endpoint;
		isServer: false;
		closed: false;
		eof: false;
		recvBuf: '';
		return true;
	}

	## Writes [line] followed by `\n` over the channel. Returns `true` when all bytes are sent.
	Function of Boolean is sendLine(String is line){
		if { closed || handle < 0 } then { return false; }
		local String is payload: "{{line}}\n";
		local Int is baseAddr: ipcCstrAddr(s: payload);
		local Int is total: payload:byteLength();
		if { baseAddr == 0 || total <= 0 } then { return false; }
		local Int is sent: 0;
		while { sent < total } {
			local Int is n: IpcChannel:abi:send(handle: handle, dataAddr: baseAddr + sent, len: total - sent);
			if { n <= 0 } then { return false; }
			sent: sent + n;
		}
		return true;
	}

	## Reads a single newline-delimited message (without trailing `\n`/`\r`), waiting up to [timeoutMs].
	## Returns `''` on timeout, EOF, error, or line exceeding [MAX_LINE_BYTES]; check [atEof()] to distinguish EOF.
	Function of String is recvLine(Int is timeoutMs: 5000){
		local Int is nl: recvBuf:indexOf(search: "\n");
		if { nl >= 0 } then {
			local String is out: recvBuf:substring(start: 0, end: nl);
			recvBuf: recvBuf:substring(start: nl + 1, end: recvBuf:byteLength());
			if { out:endsWith(suffix: "\r") } then {
				out: out:substring(start: 0, end: out:byteLength() - 1);
			}
			return out;
		}
		if { closed || handle < 0 } then {
			eof: true;
			return '';
		}
		if { readBufAddr == 0 } then {
			readBufAddr: Mem:alloc(bytes: readBufCap);
			if { readBufAddr == 0 } then { return ''; }
		}
		local Int is startMs: Time:monotonicMs();
		local Array of String is parts: Array([recvBuf]);
		local Int is bufBytes: recvBuf:byteLength();
		local Boolean is timedOut: false;
		while { !timedOut } {
			local Int is elapsed: Time:monotonicMs() - startMs;
			local Int is rem: if({ timeoutMs >= 0 }, { timeoutMs - elapsed }, { -1 });
			if { timeoutMs >= 0 && rem < 0 } then {
				timedOut: true;
			} else {
				local Int is n: IpcChannel:abi:recv(handle: handle, dstAddr: readBufAddr, maxBytes: readBufCap, timeoutMs: rem);
				if { n == -2 } then {
					recvBuf: parts:join(separator: '');
					return '';
				}
				if { n <= 0 } then {
					eof: true;
					recvBuf: parts:join(separator: '');
					return '';
				}
				local String is chunk: Mem:strFromBytes(srcAddr: readBufAddr, len: n);
				parts:add(item: chunk);
				bufBytes: bufBytes + n;
				if { chunk:indexOf(search: "\n") >= 0 } then {
					local String is joined: parts:join(separator: '');
					local Int is idx: joined:indexOf(search: "\n");
					if { idx > IpcChannel:MAX_LINE_BYTES } then {
						recvBuf: joined:substring(start: idx + 1, end: joined:byteLength());
						return '';
					}
					local String is line: joined:substring(start: 0, end: idx);
					recvBuf: joined:substring(start: idx + 1, end: joined:byteLength());
					if { line:endsWith(suffix: "\r") } then {
						line: line:substring(start: 0, end: line:byteLength() - 1);
					}
					return line;
				}
				if { bufBytes > IpcChannel:MAX_LINE_BYTES } then {
					recvBuf: '';
					eof: true;
					return '';
				}
			}
		}
		recvBuf: parts:join(separator: '');
		return '';
	}

	## ARC destructor failsafe closing any open handle/socket and freeing the read buffer.
	Function is destroy(){
		:close();
	}

	## Idempotently closes the channel and unlinks the socket path on POSIX servers.
	Function is close(){
		if { !closed } then {
			closed: true;
			local Int is epAddr: 0;
			if { isServer && endpoint != '' } then { epAddr: ipcCstrAddr(s: endpoint); }
			IpcChannel:abi:close(handle: handle, isServer: isServer, nameCstr: epAddr);
			handle: -1;
		}
		if { readBufAddr != 0 } then {
			Mem:free(ptr: readBufAddr);
			readBufAddr: 0;
		}
	}
}
