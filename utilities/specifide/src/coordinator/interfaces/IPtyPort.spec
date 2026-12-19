#! Package specifide:coordinator:interfaces
#! Outbound port isolating POSIX/Windows PTY operations from [TerminalSessionCoordinator].

## Port wrapping pseudo-terminal spawn, background reader, I/O, resize, and close.
Interface is IPtyPort{
	replace [String] is namespace: ['specifide', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['specifide', 'coordinator', 'interfaces', IIdeHost]
	];

	## Spawns [command] in [cwd] sized [cols]x[rows]. Returns `true` on success.
	Function of Boolean is spawn(String is command, String is cwd, Int is cols, Int is rows);

	## Starts the background reader pushing output chunks to [outChannel] and waking [host].
	Function is startReader(>>String<< is outChannel, IIdeHost is host);

	## Writes [text] to the PTY stdin.
	Function is write(String is text);

	## Resizes the PTY to [cols]x[rows].
	Function is resize(Int is cols, Int is rows);

	## Spawns [command] with [args] in [cwd] sized [cols]x[rows]. Returns `true` on success.
	Function of Boolean is spawnWithArgs(String is command, Array of String is args, String is cwd, Int is cols, Int is rows);

	## Returns the spawned PTY child PID, or `0` if unavailable.
	Function of Int is childPid();

	## Returns `true` when the child process has exited.
	Function of Boolean is isExited();

	## Stops reading and closes the PTY handle.
	Function is close();
}

## Deterministic in-memory [IPtyPort] for headless unit tests.
Class of IPtyPort is NoOpPtyPort{
	replace [String] is namespace: ['specifide', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['specifide', 'coordinator', 'interfaces', IPtyPort]
	];

	String is lastCommand: '';
	String is lastCwd: '';
	String is writtenText: '';
	Boolean is closed: false;
	Boolean is spawned: false;

	replace Function of Boolean is spawn(String is command, String is cwd, Int is _cols, Int is _rows){
		lastCommand: command;
		lastCwd: cwd;
		spawned: true;
		closed: false;
		return true;
	}

	replace Function is startReader(>>String<< is _outChannel, IIdeHost is _host){}

	replace Function is write(String is text){
		writtenText: "{{writtenText}}{{text}}";
	}

	replace Function is resize(Int is _cols, Int is _rows){}

	replace Function of Boolean is spawnWithArgs(String is command, Array of String is _args, String is cwd, Int is _cols, Int is _rows){
		lastCommand: command;
		lastCwd: cwd;
		spawned: true;
		closed: false;
		return true;
	}

	replace Function of Int is childPid(){ return if({ spawned && !closed }, { 4242 }, { 0 }); }

	replace Function of Boolean is isExited(){ return closed; }

	replace Function is close(){ closed: true; }
}
