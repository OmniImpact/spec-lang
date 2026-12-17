#! Package cleoweather:view
#! Pure CIMV Cleo menu view for choosing a US state and major city via [IWeatherCoordinator].

## Renders state and city selection menus and prompts stdin via [IWeatherCoordinator].
Class is CleoSelectorView{
	replace [String] is namespace: ['cleoweather', 'view'];

	merge [[String]] is using: [
		['base', 'cli', 'cleo', [Cleo, CleoSection, CleoTheme, as CleoColor(), as CleoWidth(), BorderStyle, TitlePlacement]],
		['base', 'struct', Array],
		['base', 'sys', [as Input(), as Output()]],
		['cleoweather', 'coordinator', 'interfaces', IWeatherCoordinator],
		['cleoweather', 'model', MenuRow],
		['cleoweather', 'util', CleoWeatherConstants]
	];

	IWeatherCoordinator is coord;

	## Initializes the selector view with its hoisted [IWeatherCoordinator] interface.
	##
	## @param coord: Coordinator contract supplying menu rows and input validation.
	replace Function is init(IWeatherCoordinator is coord){
		:coord: coord;
	}

	## Builds the outer [Cleo] frame for a selector step.
	##
	## @param subtitle: Step subtitle shown in the title bar.
	## @return: Configured [Cleo] layout instance.
	local Function of Cleo is buildMenuUi(String is subtitle){
		local CleoTheme is th: (
			titleColor: ansi(code: CleoWeatherConstants:COLOR_TITLE_FG),
			titleBgColor: ansi(code: CleoWeatherConstants:COLOR_TITLE_BG),
			outerBorder: BorderStyle:ROUNDED,
			dividerBorder: BorderStyle:THIN,
			borderColor: ansi(code: CleoWeatherConstants:COLOR_BORDER),
			dividerColor: ansi(code: CleoWeatherConstants:COLOR_DIVIDER)
		);
		return Cleo(
			title: " cleoweather · {{subtitle}} ",
			theme: th,
			width: percent(pct: 100)
		);
	}

	## Renders a titled selection menu displaying pre-formatted [rows].
	##
	## @param subtitle: Window title suffix (`Step 1 of 2` / `Step 2 of 2`).
	## @param title: Section header text.
	## @param titleColor: Section title ANSI foreground color code.
	## @param titleBg: Section title ANSI background color code.
	## @param rows: Pre-formatted [MenuRow] entries to display.
	local Function is renderMenu(
		String is subtitle,
		String is title,
		Int is titleColor,
		Int is titleBg,
		Array of MenuRow is rows
	){
		local Cleo is ui: buildMenuUi(subtitle: subtitle);
		local CleoSection is sec: ui:addSection(
			title: title,
			titleColor: ansi(code: titleColor),
			titleBgColor: ansi(code: titleBg),
			titlePlacement: TitlePlacement:INLINE_BORDER,
			fgColor: ansi(code: CleoWeatherConstants:COLOR_MENU_FG)
		);
		times rows:length() { (Int is i)
			local MenuRow is r: rows:get(index: i);
			sec:addLine(
				text: r:text,
				color: ansi(code: CleoWeatherConstants:COLOR_MENU_ROW),
				rightText: r:rightText
			);
		}
		ui:render();
	}

	## Prompts stdin once with [prompt] and returns the entered line (or empty on EOF).
	##
	## @param prompt: Prompt label written to stdout.
	## @return: Entered line text.
	local Function of String is promptLine(String is prompt){
		consOut(text: prompt);
		local String is text: '';
		readLine(onLine: local Function(String is lineText){ text: lineText; });
		return text;
	}

	## Prints a validation error line to stdout.
	##
	## @param errMsg: Error text to display.
	local Function is renderError(String is errMsg){
		line(errMsg);
	}

	## Prompts the user to select a US state from [coord].
	Function is chooseState(){
		renderMenu(
			subtitle: 'Step 1 of 2',
			title: ' Choose a US State ',
			titleColor: CleoWeatherConstants:COLOR_STATE_TITLE,
			titleBg: CleoWeatherConstants:COLOR_STATE_BG,
			rows: coord:stateMenuRows()
		);
		coord:promptSelectState(onPrompt: promptLine, onInvalid: renderError);
	}

	## Prompts the user to select a major city in the chosen state from [coord].
	Function is chooseCity(){
		renderMenu(
			subtitle: 'Step 2 of 2',
			title: coord:cityMenuTitle(),
			titleColor: CleoWeatherConstants:COLOR_CITY_TITLE,
			titleBg: CleoWeatherConstants:COLOR_CITY_BG,
			rows: coord:cityMenuRows()
		);
		coord:promptSelectCity(onPrompt: promptLine, onInvalid: renderError);
	}

	## Prints an error message when `locations.json` could not be loaded.
	Function is showMissingLocations(){
		line('Error: could not load locations.json');
	}
}
