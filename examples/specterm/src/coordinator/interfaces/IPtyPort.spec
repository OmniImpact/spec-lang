#! Package specterm:coordinator:interfaces
#! Outbound PTY and background reader port interface for [TerminalSessionCoordinator].

Interface is IPtyPort{
	replace [String] is namespace: ['specterm', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['specterm', 'coordinator', 'interfaces', ITermHost]
	];

	## Spawns [command] in a PTY with initial [cols] by [rows] dimensions and [cwd].
	Function of Boolean is spawn(String is command, String is cwd, Int is cols, Int is rows);

	## Starts the background reader pushing output chunks to [outChannel] and waking [host].
	Function is startReader(>>String<< is outChannel, ITermHost is host);

	## Returns `true` if shutdown was requested.
	Function of Boolean is isStopping();

	## Returns `true` once the PTY child process has exited.
	Function of Boolean is isExited();

	## Writes [text] to the PTY input stream.
	Function is write(String is text);

	## Resizes the PTY to [cols] columns by [rows] rows.
	Function is resize(Int is cols, Int is rows);

	## Signals reader stop and closes the underlying PTY descriptor.
	Function is close();
}

## Headless no-op [IPtyPort] implementation for unit testing without OS PTY or threads.
Class of IPtyPort is NoOpPtyPort{
	replace [String] is namespace: ['specterm', 'coordinator', 'interfaces'];

	local Boolean is stopped: false;

	replace Function of Boolean is spawn(String is _command, String is _cwd, Int is _cols, Int is _rows){
		return false;
	}

	replace Function is startReader(>>String<< is _outChannel, ITermHost is _host){}

	replace Function of Boolean is isStopping(){
		return stopped;
	}

	replace Function of Boolean is isExited(){
		return false;
	}

	replace Function is write(String is _text){}

	replace Function is resize(Int is _cols, Int is _rows){}

	replace Function is close(){
		stopped: true;
	}
}
