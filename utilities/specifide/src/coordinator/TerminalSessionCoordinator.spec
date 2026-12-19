#! Package specifide:coordinator
#! Single terminal session coordinator owning [TerminalBuffer], [AnsiParser], and [IPtyPort].

## Implements [ITerminalSessionCoordinator] over an injected [IPtyPort] and [IIdeHost].
Class of ITerminalSessionCoordinator is TerminalSessionCoordinator{
	replace [String] is namespace: ['specifide', 'coordinator'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'sys', as Process()],
		['base', 'wardrobe', 'terminal', [AnsiParser, TerminalBuffer, TerminalPalette]],
		['specifide', 'coordinator', 'interfaces', [IIdeHost, IPtyPort, ITerminalSessionCoordinator, NoOpIdeHost, NoOpPtyPort]]
	];

	local IPtyPort is ptyPort: NoOpPtyPort();
	local IIdeHost is host: NoOpIdeHost();
	local TerminalBuffer is buffer: (cols: 80, rows: 24);
	local AnsiParser is parser: ();
	local TerminalPalette is palette: ();
	local >>String<< is outChannel: ();

	## Initializes a [TerminalSessionCoordinator] with [ptyPort] and [host].
	replace Function is init(IPtyPort is ptyPort: NoOpPtyPort(), IIdeHost is host: NoOpIdeHost()){
		:ptyPort: ptyPort;
		:host: host;
		palette:dark: true;
		parser:palette:dark: true;
	}

	replace Function of TerminalBuffer is getBuffer(){ return buffer; }
	replace Function of TerminalPalette is getPalette(){ return palette; }
	replace Function of Float is getFontPt(){ return 12.0; }

	local Function of String is defaultShell(){
		local String is sh: Process:getEnv(key: 'SHELL', default: '');
		if { Process:osName() == 'windows' } then {
			if { sh != '' && !sh:startsWith(prefix: '/') } then { return sh; }
			return Process:getEnv(key: 'COMSPEC', default: 'cmd.exe');
		}
		return if({ sh != '' }, { sh }, { '/bin/sh' });
	}

	replace Function of Boolean is start(String is command: '', String is cwd: ''){
		local String is cmd: if({ command != '' }, { command }, { defaultShell() });
		local Boolean is ok: ptyPort:spawn(command: cmd, cwd: cwd, cols: buffer:cols, rows: buffer:rows);
		if { !ok } then { return false; }
		ptyPort:startReader(outChannel: outChannel, host: host);
		return true;
	}

	## Spawns [command] directly with [args] in [cwd] (without a wrapper shell), returning `true` on success.
	Function of Boolean is startDirect(String is command, Array of String is args, String is cwd: ''){
		local Boolean is ok: ptyPort:spawnWithArgs(command: command, args: args, cwd: cwd, cols: buffer:cols, rows: buffer:rows);
		if { !ok } then { return false; }
		ptyPort:startReader(outChannel: outChannel, host: host);
		return true;
	}

	## Returns the spawned child PID for this terminal session, or `0` if unavailable.
	Function of Int is childPid(){
		return ptyPort:childPid();
	}

	## Returns `true` once the spawned terminal process has exited.
	Function of Boolean is isExited(){
		return ptyPort:isExited();
	}

	replace Function is sendLine(String is text){
		if { text:trim() == '' } then { return; }
		local String is eol: if({ Process:osName() == 'windows' }, { "\r\n" }, { "\n" });
		buffer:scrollOffset: 0;
		ptyPort:write(text: "{{text}}{{eol}}");
	}

	replace Function of Boolean is poll(){
		local Boolean is changed: false;
		local Int is budget: 16;
		local Boolean is hasMore: true;
		while { budget > 0 && hasMore } {
			hasMore: outChannel:tryPop(action: local Function(String is chunk){
				parser:feed(chunk: chunk, buf: buffer);
				changed: true;
			});
			budget: budget - 1;
		}
		return changed;
	}

	replace Function of Boolean is shouldSnapToBottom(Boolean is atBottom, Boolean is scrollLocked){
		return (!scrollLocked && atBottom) || buffer:inAltScreen;
	}

	replace Function is sendInput(String is text){
		if { text:length() == 0 } then { return; }
		buffer:scrollOffset: 0;
		ptyPort:write(text: text);
	}

	replace Function is resize(Int is cols, Int is rows){
		if { cols <= 1 || rows <= 1 } then { return; }
		if { cols == buffer:cols && rows == buffer:rows } then { return; }
		buffer:resize(newCols: cols, newRows: rows);
		ptyPort:resize(cols: cols, rows: rows);
	}

	replace Function is shutdown(){
		ptyPort:close();
		host: NoOpIdeHost();
	}
}
