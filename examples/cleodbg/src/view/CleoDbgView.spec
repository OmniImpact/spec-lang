#! Package cleodbg:view
#! Pure CIMV Cleo view rendering framed debugger sections from [ICleoDbgCoordinator].

Class is CleoDbgView{
	replace [String] is namespace: ['cleodbg', 'view'];

	merge [[String]] is using: [
		['base', 'cleo', [Cleo, CleoSection, as CleoColor(), as CleoWidth(), BorderStyle, TitlePlacement]],
		['base', 'struct', Array],
		['cleodbg', 'coordinator', 'interfaces', ICleoDbgCoordinator]
	];

	ICleoDbgCoordinator is coord;

	replace Function is init(ICleoDbgCoordinator is coord){
		:coord: coord;
	}

	## Renders the current debugger snapshot as a framed [Cleo] terminal layout.
	Function is renderSnapshot(){
		local Cleo is ui: (
			title: " {{coord:sessionTitle()}} ",
			titleColor: ansi(code: 231),
			titleBgColor: ansi(code: 24),
			width: percent(pct: 100),
			outerBorder: BorderStyle:ROUNDED,
			dividerBorder: BorderStyle:ROUNDED,
			borderColor: ansi(code: 39),
			dividerColor: ansi(code: 240),
			tickIntervalMs: 0
		);

		local CleoSection is statusSec: ui:addSection(
			title: ' Status ',
			titleColor: ansi(code: 159),
			titlePlacement: TitlePlacement:INLINE_BORDER,
			fgColor: ansi(code: 229)
		);
		statusSec:addLine(text: coord:statusSummary(), color: ansi(code: 229));
		addLinesSection(ui: ui, title: ' Backtrace ', lines: coord:backtraceLines(), emptyMsg: '(no stack frames)', fg: 195);
		addLinesSection(ui: ui, title: ' Locals ', lines: coord:localLines(), emptyMsg: '(no Spec locals in scope)', fg: 156);
		addLinesSection(ui: ui, title: ' Output ', lines: coord:outputLines(), emptyMsg: '(no program output)', fg: 250);
		ui:render();
	}

	local Function is addLinesSection(Cleo is ui, String is title, Array of String is lines, String is emptyMsg, Int is fg){
		local CleoSection is sec: ui:addSection(
			title: title,
			titleColor: ansi(code: 159),
			titlePlacement: TitlePlacement:INLINE_BORDER,
			fgColor: ansi(code: fg)
		);
		if { lines:length() == 0 } then {
			sec:addLine(text: emptyMsg, color: ansi(code: 244));
			return;
		}
		times lines:length() { (Int is i)
			sec:addLine(text: lines:get(index: i), color: ansi(code: fg));
		}
	}
}
