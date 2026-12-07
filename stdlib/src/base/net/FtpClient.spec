#! Package base:net
#! RFC 959 FTP client supporting authentication, PASV transfers, LIST, RETR, STOR, DELE, PWD, CWD.

Class is FtpClient{
	replace [String] is namespace: ['base', 'net'];

	merge [[String]] is using: [
		['base', 'net', Socket],
		['base', 'net', NetError],
		['base', 'struct', Array]
	];

	local Socket is ctrl: Socket:init();
	local String is host: '';
	local Int is timeoutMs: 10000;
	local String is lastReply: '';

	## Initializes a new [FtpClient] instance with [timeoutMs].
	replace Function is init(Int is timeoutMs: 10000){
		ctrl: Socket:init();
		:timeoutMs: timeoutMs;
	}

	local Function of String is readReply(){
		local Boolean is err: false;
		local String is r: ctrl:receiveString(maxBytes: 4096, onError: local Function(SpecError of NetError is _e){ err: true; });
		if { err } then { lastReply: ''; return ''; }
		lastReply: r:trim();
		return lastReply;
	}

	local Function of String is sendCmd(String is cmd){
		local Boolean is err: false;
		ctrl:sendString(text: cmd . "\r\n", onError: local Function(SpecError of NetError is _e){ err: true; });
		if { err } then { return ''; }
		return readReply();
	}

	local Function of Int is openPasvPort(){
		local String is r: sendCmd(cmd: 'PASV');
		local Int is lp: r:indexOf(search: '(', default: -1);
		local Int is rp: r:indexOf(search: ')', default: -1);
		if { lp < 0 || rp <= lp } then { return -1; }
		local Array of String is parts: r:substring(start: lp + 1, end: rp):split(delimiter: ',');
		if { parts:length() < 6 } then { return -1; }
		return parts:get(index: 4, default: '0'):parseInt(default: 0) * 256 + parts:get(index: 5, default: '0'):parseInt(default: 0);
	}

	## Performs connect ([host], [port]), returning `true` on success.
	Function of Boolean is connect(String is host, Int is port: 21){
		:host: host;
		local Boolean is err: false;
		ctrl: Socket():connect(host: host, port: port, timeoutMs: timeoutMs, onError: local Function(SpecError of NetError is _e){ err: true; });
		if { err || !ctrl:isOpen() } then { return false; }
		ctrl:setTimeout(timeoutMs: timeoutMs);
		local String is greet: readReply();
		return greet:startsWith(prefix: '220');
	}

	## Performs login ([username], [password]), returning `true` on success.
	Function of Boolean is login(String is username, String is password: ''){
		local String is r1: sendCmd(cmd: 'USER ' . username);
		if { r1:startsWith(prefix: '230') } then { return true; }
		if { !r1:startsWith(prefix: '331') } then { return false; }
		local String is r2: sendCmd(cmd: 'PASS ' . password);
		return r2:startsWith(prefix: '230');
	}

	## Computes/returns pwd (`String`).
	Function of String is pwd(){
		return sendCmd(cmd: 'PWD');
	}

	## Performs cwd ([dir]), returning `true` on success.
	Function of Boolean is cwd(String is dir){
		return sendCmd(cmd: 'CWD ' . dir):startsWith(prefix: '250');
	}

	## Performs delete ([path]), returning `true` on success.
	Function of Boolean is delete(String is path){
		return sendCmd(cmd: 'DELE ' . path):startsWith(prefix: '250');
	}

	## Performs upload ([remotePath], [content]), returning `true` on success.
	Function of Boolean is upload(String is remotePath, String is content){
		local Int is dp: openPasvPort();
		if { dp <= 0 } then { return false; }
		local String is r1: sendCmd(cmd: 'STOR ' . remotePath);
		if { !r1:startsWith(prefix: '150') } then { return false; }
		local Socket is data: Socket():connect(host: host, port: dp, timeoutMs: timeoutMs, onError: local Function(SpecError of NetError is _e){});
		if { !data:isOpen() } then { return false; }
		local Int is sent: data:sendString(text: content, onError: local Function(SpecError of NetError is _e){});
		data:close();
		if { sent < 0 } then { return false; }
		local String is r2: readReply();
		return r2:startsWith(prefix: '226');
	}

	## Computes/returns download (`String`) from [remotePath].
	Function of String is download(String is remotePath){
		local Int is dp: openPasvPort();
		if { dp <= 0 } then { return ''; }
		local String is r1: sendCmd(cmd: 'RETR ' . remotePath);
		if { !r1:startsWith(prefix: '150') } then { return ''; }
		local Socket is data: Socket():connect(host: host, port: dp, timeoutMs: timeoutMs, onError: local Function(SpecError of NetError is _e){});
		local String is out: '';
		if { data:isOpen() } then {
			data:setTimeout(timeoutMs: timeoutMs);
			local Boolean is reading: true;
			while { reading } {
				local Boolean is dErr: false;
				local String is c: data:receiveString(maxBytes: 8192, onError: local Function(SpecError of NetError is _e){ dErr: true; });
				if { dErr || c:byteLength() == 0 } then { reading: false; } else { out: out . c; }
			}
			data:close();
		}
		readReply();
		return out;
	}

	## Computes/returns list (`String`) from [path].
	Function of String is list(String is path: ''){
		local Int is dp: openPasvPort();
		if { dp <= 0 } then { return ''; }
		local String is cmd: if({ path == '' }, { 'LIST' }, { 'LIST ' . path });
		local String is r1: sendCmd(cmd: cmd);
		if { !r1:startsWith(prefix: '150') } then { return ''; }
		local Socket is data: Socket():connect(host: host, port: dp, timeoutMs: timeoutMs, onError: local Function(SpecError of NetError is _e){});
		local String is out: '';
		if { data:isOpen() } then {
			data:setTimeout(timeoutMs: timeoutMs);
			local Boolean is reading: true;
			while { reading } {
				local Boolean is dErr: false;
				local String is c: data:receiveString(maxBytes: 8192, onError: local Function(SpecError of NetError is _e){ dErr: true; });
				if { dErr || c:byteLength() == 0 } then { reading: false; } else { out: out . c; }
			}
			data:close();
		}
		readReply();
		return out;
	}

	## Executes quit.
	Function is quit(){
		if { ctrl:isOpen() } then {
			sendCmd(cmd: 'QUIT');
			ctrl:close();
		}
	}

	## Returns last reply.
	Function of String is getLastReply(){ lastReply }
}
