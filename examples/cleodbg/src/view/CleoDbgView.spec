#! Package cleodbg:view
#! Pure CIMV Cleo view rendering framed debugger sections from [ICleoDbgCoordinator].

## Renders framed Cleo terminal snapshots and handles console prompt/message I/O for [ICleoDbgCoordinator].
Class is CleoDbgView{
	replace [String] is namespace: ['cleodbg', 'view'];

	merge [[String]] is using: [
		['base', 'cli', 'cleo', [Cleo, CleoSection, CleoTheme, as CleoColor(), as CleoWidth(), BorderStyle, TitlePlacement]],
		['base', 'struct', Array],
		['base', 'sys', as Input()],
		['base', 'sys', as Output()],
		['cleodbg', 'coordinator', 'interfaces', ICleoDbgCoordinator],
		['cleodbg', 'util', CleoDbgConstants]
	];

	ICleoDbgCoordinator is coord;

	## Initializes the view with its hoisted [ICleoDbgCoordinator] interface.
	##
	## @param coord: Coordinator contract supplying snapshot lines and command handling.
	replace Function is init(ICleoDbgCoordinator is coord){
		:coord: coord;
	}

	## Renders the current debugger snapshot as a framed [Cleo] terminal layout.
	Function is renderSnapshot(){
		local CleoTheme is th: (
			titleColor: ansi(code: CleoDbgConstants:COLOR_TITLE_FG),
			titleBgColor: ansi(code: CleoDbgConstants:COLOR_TITLE_BG),
			outerBorder: BorderStyle:ROUNDED,
			dividerBorder: BorderStyle:ROUNDED,
			borderColor: ansi(code: CleoDbgConstants:COLOR_BORDER),
			dividerColor: ansi(code: CleoDbgConstants:COLOR_DIVIDER)
		);
		local Cleo is ui: (
			title: " {{coord:sessionTitle()}} ",
			theme: th,
			width: percent(pct: 100),
			tickIntervalMs: 0
		);

		local CleoSection is statusSec: ui:addSection(
			title: ' Status ',
			titleColor: ansi(code: CleoDbgConstants:COLOR_SECTION_TITLE),
			titlePlacement: TitlePlacement:INLINE_BORDER,
			fgColor: ansi(code: CleoDbgConstants:COLOR_STATUS_FG)
		);
		statusSec:addLine(text: coord:statusSummary(), color: ansi(code: CleoDbgConstants:COLOR_STATUS_FG));
		addLinesSection(ui: ui, title: ' Backtrace ', lines: coord:backtraceLines(), fg: CleoDbgConstants:COLOR_BACKTRACE_FG);
		addLinesSection(ui: ui, title: ' Locals ', lines: coord:localLines(), fg: CleoDbgConstants:COLOR_LOCALS_FG);
		addLinesSection(ui: ui, title: ' Output ', lines: coord:outputLines(), fg: CleoDbgConstants:COLOR_OUTPUT_FG);
		ui:render();
	}

	## Prompts for one interactive debugger command, returning `'q'` on EOF.
	##
	## @return: Command line entered by the user, or `'q'` when stdin reaches EOF.
	Function of String is promptCommand(){
		Output:consOut(text: CleoDbgConstants:REPL_PROMPT);
		local String is line: 'q';
		Input:readLine(onLine: local Function(String is text){ line: text; });
		return line;
	}

	## Prints a command response line to stdout.
	##
	## @param text: Message text to display.
	Function is renderMessage(String is text){
		Output:line(text);
	}

	## Appends a titled [CleoSection] populated with [lines] colored with ANSI code [fg].
	##
	## @param ui: Target [Cleo] layout instance.
	## @param title: Section header title.
	## @param lines: Pre-formatted display lines to render.
	## @param fg: ANSI 256-color foreground code.
	local Function is addLinesSection(Cleo is ui, String is title, Array of String is lines, Int is fg){
		local CleoSection is sec: ui:addSection(
			title: title,
			titleColor: ansi(code: CleoDbgConstants:COLOR_SECTION_TITLE),
			titlePlacement: TitlePlacement:INLINE_BORDER,
			fgColor: ansi(code: fg)
		);
		times lines:length() { (Int is i)
			sec:addLine(text: lines:get(index: i), color: ansi(code: fg));
		}
	}
}
