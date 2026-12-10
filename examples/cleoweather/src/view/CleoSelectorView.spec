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

	## Renders a titled selection menu and prompts until [trySelect] returns `''`.
	##
	## @param subtitle: Window title suffix (`Step 1 of 2` / `Step 2 of 2`).
	## @param title: Section header text.
	## @param titleColor: Section title ANSI foreground color code.
	## @param titleBg: Section title ANSI background color code.
	## @param rows: Pre-formatted [MenuRow] entries to display.
	## @param prompt: Input prompt label.
	## @param trySelect: Validation callback returning `''` on success or an error message.
	local Function is renderMenuAndPrompt(
		String is subtitle,
		String is title,
		Int is titleColor,
		Int is titleBg,
		Array of MenuRow is rows,
		String is prompt,
		Function of String(String) is trySelect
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
			sec:addLine(text: r:text, color: ansi(code: CleoWeatherConstants:COLOR_MENU_ROW), rightText: r:rightText);
		}
		ui:render();

		local Boolean is picked: false;
		until { picked } {
			consOut(text: prompt);
			readLine(onLine: local Function(String is lineText){
				local String is errMsg: trySelect(lineText);
				if { errMsg == '' } then {
					picked: true;
				} else {
					line(errMsg);
				}
			});
		}
	}

	## Prompts the user to select a US state from [coord].
	Function is chooseState(){
		renderMenuAndPrompt(
			subtitle: 'Step 1 of 2',
			title: ' Choose a US State ',
			titleColor: CleoWeatherConstants:COLOR_STATE_TITLE,
			titleBg: CleoWeatherConstants:COLOR_STATE_BG,
			rows: coord:stateMenuRows(),
			prompt: coord:statePrompt(),
			trySelect: coord:trySelectStateInput
		);
	}

	## Prompts the user to select a major city in the chosen state from [coord].
	Function is chooseCity(){
		renderMenuAndPrompt(
			subtitle: 'Step 2 of 2',
			title: coord:cityMenuTitle(),
			titleColor: CleoWeatherConstants:COLOR_CITY_TITLE,
			titleBg: CleoWeatherConstants:COLOR_CITY_BG,
			rows: coord:cityMenuRows(),
			prompt: coord:cityPrompt(),
			trySelect: coord:trySelectCityInput
		);
	}

	## Prints an error message when `locations.json` could not be loaded.
	Function is showMissingLocations(){
		line('Error: could not load locations.json');
	}
}
