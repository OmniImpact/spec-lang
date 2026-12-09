#! Package specdbg:util
#! Shared CLI strings and command constants for [SpecDbg].

Class is DbgStrings{
	replace [String] is namespace: ['specdbg', 'util'];

	held String is APP_NAME: 'specdbg';
	held String is APP_VERSION: '0.1.0';
	held String is DEFAULT_GDB: 'gdb';
	held String is PROMPT: '(specdbg) ';

	held String is FLAG_BREAK: '--break';
	held String is FLAG_BREAK_SHORT: '-b';
	held String is FLAG_BATCH: '--batch';
	held String is FLAG_ENTRY: '--stop-at-entry';
	held String is FLAG_GDB: '--gdb';
	held String is FLAG_HELP: '--help';
	held String is FLAG_HELP_SHORT: '-h';

	held String is CMD_BREAK: 'b';
	held String is CMD_BREAK_LONG: 'break';
	held String is CMD_CONTINUE: 'c';
	held String is CMD_CONTINUE_LONG: 'continue';
	held String is CMD_NEXT: 'n';
	held String is CMD_NEXT_LONG: 'next';
	held String is CMD_STEP: 's';
	held String is CMD_STEP_LONG: 'step';
	held String is CMD_OUT: 'o';
	held String is CMD_OUT_LONG: 'out';
	held String is CMD_BT: 'bt';
	held String is CMD_LOCALS: 'locals';
	held String is CMD_PRINT: 'p';
	held String is CMD_PRINT_LONG: 'print';
	held String is CMD_HELP: 'help';
	held String is CMD_QUIT: 'q';
	held String is CMD_QUIT_LONG: 'quit';
}
