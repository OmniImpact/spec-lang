#! Package specterm:util
#! Concrete [IPtyPort] adapter managing a POSIX [Pty] and background reader task.

Class of IPtyPort is PtyPortAdapter{
	replace [String] is namespace: ['specterm', 'util'];

	merge [[String]] is using: [
		['base', 'sys', Pty],
		['base', 'sys', as Process()],
		['base', 'struct', Array],
		['specterm', 'coordinator', 'interfaces', [IPtyPort, ITermHost, NoOpTermHost]]
	];

	Pty is pty: ();
	Function is spawnTask: local Function(Function is _task){};
	local |Boolean| is stopping: false;
	local |Boolean| is exited: false;

	## Initializes a [PtyPortAdapter] using [spawnTask] to schedule background reader work.
	replace Function is init(Function is spawnTask: local Function(Function is _task){}){
		:spawnTask: spawnTask;
	}

	local Function of Boolean is isPosixShell(String is command){
		return command:endsWith(suffix: '/zsh') || command == 'zsh'
			|| command:endsWith(suffix: '/bash') || command == 'bash'
			|| command:endsWith(suffix: '/sh') || command == 'sh'
			|| command:endsWith(suffix: '/fish') || command == 'fish'
			|| command:endsWith(suffix: '/ksh') || command == 'ksh';
	}

	replace Function of Boolean is spawn(String is command, String is cwd, Int is cols, Int is rows){
		local Array of String is spawnArgs: if({ Process:isMacOs && isPosixShell(command: command) }, {
			Array(['-l'])
		}, {
			Array()
		});
		local Boolean is ok: pty:spawn(command: command, args: spawnArgs, cwd: cwd, cols: cols, rows: rows);
		if { ok } then {
			stopping:set(value: false);
			exited:set(value: false);
		}
		return ok;
	}

	replace Function is startReader(>>String<< is outChannel, ITermHost is host){
		local >>PtyPortAdapter<< is selfQ: ();
		selfQ:push(item: :);
		local >>ITermHost<< is hostQ: ();
		hostQ:push(item: host);
		local >>String<< is chOut: outChannel;
		local Function is spawner: spawnTask;
		spawner(local Function(){
			local PtyPortAdapter is wSelf: selfQ:pop(default: PtyPortAdapter());
			local ITermHost is wHost: hostQ:pop(default: NoOpTermHost());
			forever {
				if { wSelf:isStopping() } then { return false; }
				local String is chunk: wSelf:pty:readChunk(maxBytes: 32768);
				if { chunk:length() > 0 } then {
					chOut:push(item: chunk);
					wHost:requestUiRedraw();
					Process:sleep(milliseconds: 1);
					return true;
				}
				if { !wSelf:pty:isAlive() } then {
					wSelf:markExited();
					wHost:requestUiRedraw();
					return false;
				}
				Process:sleep(milliseconds: 8);
				return true;
			}
		});
	}

	## Marks the PTY child process as exited.
	Function is markExited(){
		exited:set(value: true);
	}

	replace Function of Boolean is isStopping(){
		return stopping:get();
	}

	replace Function of Boolean is isExited(){
		return exited:get();
	}

	replace Function is write(String is text){
		pty:write(text: text);
	}

	replace Function is resize(Int is cols, Int is rows){
		pty:resize(cols: cols, rows: rows);
	}

	replace Function is close(){
		stopping:set(value: true);
		pty:close();
	}
}
