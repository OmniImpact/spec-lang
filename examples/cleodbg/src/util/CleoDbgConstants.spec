#! Package cleodbg:util
#! Centralized numeric and string constants for CleoDbg.

Class is CleoDbgConstants{
	replace [String] is namespace: ['cleodbg', 'util'];

	## Debugger defaults and limits.
	held Int is DEFAULT_TIMEOUT_MS: 10000;
	held Int is MAX_BACKTRACE_FRAMES: 20;

	## ANSI 256-color palette codes for Cleo sections.
	held Int is COLOR_TITLE_FG: 231;
	held Int is COLOR_TITLE_BG: 24;
	held Int is COLOR_BORDER: 39;
	held Int is COLOR_DIVIDER: 240;
	held Int is COLOR_SECTION_TITLE: 159;
	held Int is COLOR_STATUS_FG: 229;
	held Int is COLOR_BACKTRACE_FG: 195;
	held Int is COLOR_LOCALS_FG: 156;
	held Int is COLOR_OUTPUT_FG: 250;

	## Empty-state placeholder messages.
	held String is EMPTY_BACKTRACE: '(no stack frames)';
	held String is EMPTY_LOCALS: '(no Spec locals in scope)';
	held String is EMPTY_OUTPUT: '(no program output)';

	## Prompt and command help strings.
	held String is REPL_PROMPT: 'cleodbg> ';
	held String is COMMAND_HELP: '(use c, n, s, o, frame <n>, p <expr>, q)';
}
