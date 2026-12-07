#! Package base:net
#! RFC 959 FTP server supporting control commands, PASV data channel,
#! root-directory jail, and concurrent sessions over [ThreadScope].

Class is FtpServer{
	replace [String] is namespace: ['base', 'net'];

	merge [[String]] is using: [
		['base', 'net', Socket],
		['base', 'net', NetError],
		['base', 'struct', Array],
		['base', 'sys', as File()],
		['base', 'sys', as Dir()],
		['base', 'sys', as Process()],
		['base', 'sys', 'thread', [ThreadScope, ReadOnly, Shared]]
	];

	local Socket is listener: Socket:init();
	local String is rootDir: '.';
	local String is pasvHost: '127.0.0.1';
	local String is expectedUser: 'anonymous';
	local String is expectedPass: '';
	local Boolean is requireAuth: false;
	local Boolean is running: false;
	local Int is clientTimeoutMs: 15000;

	## Initializes a new [FtpServer] instance with [rootDir], [pasvHost], [timeoutMs].
	replace Function is init(String is rootDir: '.', String is pasvHost: '127.0.0.1', Int is timeoutMs: 15000){
		listener: Socket:init();
		:rootDir: rootDir;
		:pasvHost: pasvHost;
		clientTimeoutMs: timeoutMs;
		running: false;
	}

	## Configures optional username/password authentication.
	Function is setCredentials(String is username, String is password){
		expectedUser: username;
		expectedPass: password;
		requireAuth: true;
	}

	## Starts listening on [host]:[port] (`port: 0` selects an ephemeral OS port).
	Function of Boolean is listen(String is host: '0.0.0.0', Int is port: 2121, Int is backlog: 64){
		local Boolean is failed: false;
		listener: Socket():listen(host: host, port: port, backlog: backlog, onError: local Function(SpecError of NetError is _e){
			failed: true;
		});
		if { failed || !listener:isOpen() } then { return false; }
		running: true;
		return true;
	}

	## Computes/returns local port (`Int`).
	Function of Int is localPort(){
		return listener:localPort();
	}

	## Executes stop.
	Function is stop(){
		running: false;
		listener:close();
	}

	local Function of String is normalizeVPath(String is cwd, String is arg){
		local String is combined: if({ arg:startsWith(prefix: '/') }, { arg }, {
			if({ cwd == '/' }, { '/' . arg }, { cwd . '/' . arg })
		});
		local Array of String is parts: combined:split(delimiter: '/');
		local Array of String is stack: Array();
		local Int is i: 0;
		while { i < parts:length() } {
			local String is seg: parts:get(index: i, default: '');
			if { seg == '' || seg == '.' } then {
				# skip
			} else {
				if { seg == '..' } then {
					if { stack:length() > 0 } then { stack:pop(default: ''); }
				} else {
					stack:add(item: seg);
				}
			}
			i: i + 1;
		}
		if { stack:length() == 0 } then { return '/'; }
		return '/' . stack:join(separator: '/');
	}

	local Function of String is toFsPath(String is vPath){
		if { vPath == '/' } then { return rootDir; }
		return rootDir . vPath;
	}

	local Function of String is formatPasvReply(String is ip, Int is port){
		local String is csvIp: ip:replaceAll(search: '.', replacement: ',');
		local Int is p1: (port >> 8) & 255;
		local Int is p2: port & 255;
		return "227 Entering Passive Mode ({{csvIp}},{{p1}},{{p2}})\r\n";
	}

	local Function is sendLine(Socket is sock, String is line){
		if { sock:sendString(text: line . "\r\n", onError: local Function(SpecError of NetError is _e){}) < 0 } then {
			sock:close();
		}
	}

	local Function is handleListCmd(Socket is ctrl, Socket is pasvListener, String is cwd, String is arg){
		if { !pasvListener:isOpen() } then {
			sendLine(sock: ctrl, line: '425 Use PASV first');
			return;
		}
		sendLine(sock: ctrl, line: '150 Opening data connection');
		local Socket is dataSock: pasvListener:accept(onError: local Function(SpecError of NetError is _e){});
		local String is listV: if({ arg == '' }, { cwd }, { normalizeVPath(cwd: cwd, arg: arg) });
		local Array of String is entries: Dir:dirList(path: toFsPath(vPath: listV));
		local Array of String is listParts: Array();
		local Int is ei: 0;
		while { ei < entries:length() } {
			listParts:add(item: entries:get(index: ei, default: '') . "\r\n");
			ei: ei + 1;
		}
		local String is listing: listParts:join(separator: '');
		if { dataSock:isOpen() } then {
			local Int is _sent: dataSock:sendString(text: listing, onError: local Function(SpecError of NetError is _e){});
			dataSock:close();
		}
		pasvListener:close();
		sendLine(sock: ctrl, line: '226 Transfer complete');
	}

	local Function is handleRetrCmd(Socket is ctrl, Socket is pasvListener, String is cwd, String is arg){
		local String is fFs: toFsPath(vPath: normalizeVPath(cwd: cwd, arg: arg));
		if { !pasvListener:isOpen() } then {
			sendLine(sock: ctrl, line: '425 Use PASV first');
			return;
		}
		if { !File:fileExists(path: fFs) } then {
			sendLine(sock: ctrl, line: '550 File not found');
			return;
		}
		sendLine(sock: ctrl, line: '150 Opening data connection');
		local Socket is dataSock: pasvListener:accept(onError: local Function(SpecError of NetError is _e){});
		local String is content: File:fileRead(
			path: fFs,
			onSuccess: local Function(String is _s){},
			onError: local Function(SpecError of FileError is _e){},
			default: ''
		);
		if { dataSock:isOpen() } then {
			local Int is _sent: dataSock:sendString(text: content, onError: local Function(SpecError of NetError is _e){});
			dataSock:close();
		}
		pasvListener:close();
		sendLine(sock: ctrl, line: '226 Transfer complete');
	}

	local Function is handleStorCmd(Socket is ctrl, Socket is pasvListener, String is cwd, String is arg){
		local String is fFs: toFsPath(vPath: normalizeVPath(cwd: cwd, arg: arg));
		if { !pasvListener:isOpen() } then {
			sendLine(sock: ctrl, line: '425 Use PASV first');
			return;
		}
		sendLine(sock: ctrl, line: '150 Ready to receive');
		local Socket is dataSock: pasvListener:accept(onError: local Function(SpecError of NetError is _e){});
		local String is payload: '';
		if { dataSock:isOpen() } then {
			dataSock:setTimeout(timeoutMs: clientTimeoutMs);
			local Boolean is readingData: true;
			while { readingData } {
				local Boolean is dErr: false;
				local String is c: dataSock:receiveString(maxBytes: 8192, onError: local Function(SpecError of NetError is _e){ dErr: true; });
				if { dErr || c:byteLength() == 0 } then {
					readingData: false;
				} else {
					payload: payload . c;
				}
			}
			dataSock:close();
		}
		pasvListener:close();
		local Boolean is wrote: File:fileWrite(
			path: fFs,
			content: payload,
			onSuccess: local Function(Int is _n){},
			onError: local Function(SpecError of FileError is _e){}
		);
		if { wrote } then {
			sendLine(sock: ctrl, line: '226 Transfer complete');
		} else {
			sendLine(sock: ctrl, line: '550 Write failed');
		}
	}

	local Function is handleSession(Socket is ctrl){
		ctrl:setTimeout(timeoutMs: clientTimeoutMs);
		sendLine(sock: ctrl, line: '220 Spec FTP Server Ready');
		local String is rx: '';
		local String is cwd: '/';
		local String is pendingUser: '';
		local Boolean is authed: !requireAuth;
		local Socket is pasvListener: Socket();
		local Boolean is sessionOpen: true;

		while { sessionOpen } {
			local Int is nl: rx:indexOf(search: "\n", default: -1);
			while { nl < 0 && sessionOpen } {
				local Boolean is err: false;
				local String is chunk: ctrl:receiveString(maxBytes: 4096, onError: local Function(SpecError of NetError is _e){ err: true; });
				if { err || chunk:byteLength() == 0 } then {
					sessionOpen: false;
				} else {
					rx: rx . chunk;
					nl: rx:indexOf(search: "\n", default: -1);
				}
			}
			if { sessionOpen && nl >= 0 } then {
				local String is rawLine: rx:substring(start: 0, end: nl):trim();
				rx: rx:substring(start: nl + 1, end: rx:length());
				local Int is sp: rawLine:indexOf(search: ' ', default: -1);
				local String is cmd: if({ sp >= 0 }, { rawLine:substring(start: 0, end: sp):toUpper() }, { rawLine:toUpper() });
				local String is arg: if({ sp >= 0 }, { rawLine:substring(start: sp + 1, end: rawLine:length()):trim() }, { '' });

				if { cmd == 'QUIT' } then {
					sendLine(sock: ctrl, line: '221 Goodbye');
					sessionOpen: false;
				} else { if { cmd == 'USER' } then {
					pendingUser: arg;
					if { !requireAuth } then {
						authed: true;
						sendLine(sock: ctrl, line: '230 Logged in');
					} else {
						sendLine(sock: ctrl, line: '331 Password required');
					}
				} else { if { cmd == 'PASS' } then {
					if { !requireAuth || (pendingUser == expectedUser && arg == expectedPass) } then {
						authed: true;
						sendLine(sock: ctrl, line: '230 Logged in');
					} else {
						sendLine(sock: ctrl, line: '530 Login incorrect');
					}
				} else { if { cmd == 'SYST' } then {
					sendLine(sock: ctrl, line: '215 UNIX Type: L8');
				} else { if { cmd == 'FEAT' } then {
					sendLine(sock: ctrl, line: '211 End');
				} else { if { cmd == 'NOOP' } then {
					sendLine(sock: ctrl, line: '200 OK');
				} else { if { cmd == 'TYPE' } then {
					sendLine(sock: ctrl, line: '200 Type set');
				} else { if { !authed } then {
					sendLine(sock: ctrl, line: '530 Not logged in');
				} else { if { cmd == 'PWD' } then {
					sendLine(sock: ctrl, line: "257 \"{{cwd}}\" is current directory");
				} else { if { cmd == 'CWD' } then {
					local String is targetV: normalizeVPath(cwd: cwd, arg: arg);
					local String is targetFs: toFsPath(vPath: targetV);
					if { Dir:isDir(path: targetFs) } then {
						cwd: targetV;
						sendLine(sock: ctrl, line: '250 Directory changed');
					} else {
						sendLine(sock: ctrl, line: '550 Directory not found');
					}
				} else { if { cmd == 'CDUP' } then {
					cwd: normalizeVPath(cwd: cwd, arg: '..');
					sendLine(sock: ctrl, line: '250 Directory changed');
				} else { if { cmd == 'PASV' } then {
					pasvListener:close();
					local Boolean is pErr: false;
					pasvListener: Socket():listen(host: pasvHost, port: 0, backlog: 4, onError: local Function(SpecError of NetError is _e){ pErr: true; });
					if { pErr || !pasvListener:isOpen() } then {
						sendLine(sock: ctrl, line: '425 Cannot open passive connection');
					} else {
						local Int is pPort: pasvListener:localPort();
						if { ctrl:sendString(text: formatPasvReply(ip: pasvHost, port: pPort), onError: local Function(SpecError of NetError is _e){}) < 0 } then {
							ctrl:close();
						}
					}
				} else { if { cmd == 'LIST' } then {
					handleListCmd(ctrl: ctrl, pasvListener: pasvListener, cwd: cwd, arg: arg);
				} else { if { cmd == 'RETR' } then {
					handleRetrCmd(ctrl: ctrl, pasvListener: pasvListener, cwd: cwd, arg: arg);
				} else { if { cmd == 'STOR' } then {
					handleStorCmd(ctrl: ctrl, pasvListener: pasvListener, cwd: cwd, arg: arg);
				} else { if { cmd == 'DELE' } then {
					local String is fV: normalizeVPath(cwd: cwd, arg: arg);
					local String is fFs: toFsPath(vPath: fV);
					local Boolean is ok: File:fileRemove(path: fFs, onError: local Function(SpecError of FileError is _e){});
					if { ok } then { sendLine(sock: ctrl, line: '250 File deleted'); } else { sendLine(sock: ctrl, line: '550 Delete failed'); }
				} else { if { cmd == 'SIZE' } then {
					local String is fV: normalizeVPath(cwd: cwd, arg: arg);
					local String is fFs: toFsPath(vPath: fV);
					if { File:fileExists(path: fFs) } then {
						sendLine(sock: ctrl, line: "213 {{Dir:fileSize(path: fFs)}}");
					} else {
						sendLine(sock: ctrl, line: '550 File not found');
					}
				} else { if { cmd == 'MKD' } then {
					local String is dV: normalizeVPath(cwd: cwd, arg: arg);
					local Boolean is ok: Dir:makeDirAll(path: toFsPath(vPath: dV));
					if { ok } then { sendLine(sock: ctrl, line: "257 \"{{dV}}\" created"); } else { sendLine(sock: ctrl, line: '550 MKD failed'); }
				} else { if { cmd == 'RMD' } then {
					local String is dV: normalizeVPath(cwd: cwd, arg: arg);
					local Boolean is ok2: Dir:removeDir(path: toFsPath(vPath: dV));
					if { ok2 } then { sendLine(sock: ctrl, line: '250 Directory removed'); } else { sendLine(sock: ctrl, line: '550 RMD failed'); }
				} else {
					sendLine(sock: ctrl, line: '502 Command not implemented');
				} } } } } } } } } } } } } } } } } } }
			}
		}
		pasvListener:close();
		ctrl:close();
	}

	## Accepts and handles one FTP client session synchronously.
	Function of Boolean is serveOne(){
		if { !running } then { return false; }
		local Boolean is err: false;
		local Socket is client: listener:accept(onError: local Function(SpecError of NetError is _e){ err: true; });
		if { err || !client:isOpen() } then { return false; }
		handleSession(ctrl: client);
		return true;
	}

	## Runs a concurrent FTP accept loop inside [scope] until `stop()` is called.
	Function is serve(ThreadScope is scope){
		local ReadOnly of FtpServer is roSrv: ReadOnly(value: :);
		while { running } {
			if { listener:poll(mode: 1, timeoutMs: 100) } then {
				local Boolean is err: false;
				local Socket is client: listener:accept(onError: local Function(SpecError of NetError is _e){ err: true; });
				if { !err && client:isOpen() } then {
					local Shared of Socket is shClient: Shared(value: client);
					scope:spawn(task: local Function(){
						roSrv:get():handleSession(ctrl: shClient:get());
					});
				}
			}
		}
	}
}
