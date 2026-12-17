#! Package cleodbg:view
#! Pure CIMV Cleo view rendering framed debugger sections from [ICleoDbgCoordinator].

## Renders framed Cleo terminal snapshots and handles console prompt/message I/O for [ICleoDbgCoordinator].
Class is CleoDbgView{
	replace [String] is namespace: ['cleodbg', 'view'];

	merge [[String]] is using: [
		['base', 'cli', 'cleo', [Cleo, CleoSection, CleoTheme, as CleoColor(), as CleoWidth(), BorderStyle, TitlePlacement]],
		['base', 'signal', StringListEmitter],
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
		local CleoSection is btSec: addBoundSection(ui: ui, title: ' Backtrace ', items: coord:backtraceEmitter(), fg: CleoDbgConstants:COLOR_BACKTRACE_FG);
		local CleoSection is locSec: addBoundSection(ui: ui, title: ' Locals ', items: coord:localEmitter(), fg: CleoDbgConstants:COLOR_LOCALS_FG);
		local CleoSection is outSec: addBoundSection(ui: ui, title: ' Output ', items: coord:outputEmitter(), fg: CleoDbgConstants:COLOR_OUTPUT_FG);
		ui:render();
		btSec:unbind();
		locSec:unbind();
		outSec:unbind();
	}

	## Prompts for one interactive debugger command, falling back to [ICleoDbgCoordinator:eofCommand] on EOF.
	##
	## @return: Command line entered by the user, or the coordinator's EOF command when stdin reaches EOF.
	Function of String is promptCommand(){
		Output:consOut(text: CleoDbgConstants:REPL_PROMPT);
		local String is line: coord:eofCommand();
		Input:readLine(onLine: local Function(String is text){ line: text; });
		return line;
	}

	## Prints a command response line to stdout.
	##
	## @param text: Message text to display.
	Function is renderMessage(String is text){
		Output:line(text);
	}

	## Appends a titled [CleoSection] bound to [items] and colored with ANSI code [fg].
	##
	## @param ui: Target [Cleo] layout instance.
	## @param title: Section header title.
	## @param items: Reactive line emitter to render.
	## @param fg: ANSI 256-color foreground code.
	## @return: Bound [CleoSection] handle.
	local Function of CleoSection is addBoundSection(Cleo is ui, String is title, StringListEmitter is items, Int is fg){
		local CleoSection is sec: ui:addSection(
			title: title,
			titleColor: ansi(code: CleoDbgConstants:COLOR_SECTION_TITLE),
			titlePlacement: TitlePlacement:INLINE_BORDER,
			fgColor: ansi(code: fg)
		);
		sec:bindLines(items: items, color: ansi(code: fg));
		return sec;
	}
}
