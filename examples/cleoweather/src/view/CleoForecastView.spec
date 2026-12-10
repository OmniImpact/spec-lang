#! Package cleoweather:view
#! Pure CIMV Cleo forecast view displaying the NWS HTTP request status and pre-formatted forecast rows.

## Renders the live throbber and resolved forecast rows from [IWeatherCoordinator].
Class is CleoForecastView{
	replace [String] is namespace: ['cleoweather', 'view'];

	merge [[String]] is using: [
		['base', 'core', SpecError],
		['base', 'cli', 'cleo', [Cleo, CleoSection, CleoSlot, CleoTheme, as CleoColor(), as CleoWidth(), BorderStyle, ThrobberShape, ThrobberEffect, TitlePlacement]],
		['base', 'struct', Array],
		['base', 'sys', 'thread', ThreadScope],
		['cleoweather', 'coordinator', 'interfaces', IWeatherCoordinator],
		['cleoweather', 'model', ForecastRow],
		['cleoweather', 'util', CleoWeatherConstants]
	];

	IWeatherCoordinator is coord;

	## Initializes the forecast view with its hoisted [IWeatherCoordinator] interface.
	##
	## @param coord: Coordinator contract supplying request URL, status, and forecast rows.
	replace Function is init(IWeatherCoordinator is coord){
		:coord: coord;
	}

	## Fetches and displays the NWS forecast for the city currently selected in [coord].
	Function is show(){
		local String is url: coord:forecastUrl();
		local CleoTheme is th: (
			titleColor: ansi(code: CleoWeatherConstants:COLOR_TITLE_FG),
			titleBgColor: ansi(code: CleoWeatherConstants:COLOR_TITLE_BG),
			outerBorder: BorderStyle:ROUNDED,
			dividerBorder: BorderStyle:THIN,
			borderColor: ansi(code: CleoWeatherConstants:COLOR_BORDER),
			dividerColor: ansi(code: CleoWeatherConstants:COLOR_DIVIDER)
		);
		local Cleo is ui: (
			title: ' cleoweather ',
			theme: th,
			width: percent(pct: 100)
		);
		local CleoSection is statusSec: ui:addSection(
			title: ' Request ',
			titleColor: ansi(code: CleoWeatherConstants:COLOR_REQ_TITLE),
			titleBgColor: ansi(code: CleoWeatherConstants:COLOR_REQ_BG),
			titlePlacement: TitlePlacement:INLINE_BORDER,
			fgColor: ansi(code: CleoWeatherConstants:COLOR_BODY_FG)
		);
		local CleoSlot is reqSlot: statusSec:addShapeThrobber(
			shape: ThrobberShape:CIRCLE_DOT,
			effect: ThrobberEffect:BLINK,
			text: url,
			color: ansi(code: CleoWeatherConstants:COLOR_REQ_TEXT),
			rightText: 'fetching'
		);
		local CleoSection is fcSec: ui:addSection(
			title: coord:forecastTitle(),
			titleColor: ansi(code: CleoWeatherConstants:COLOR_STATE_TITLE),
			titleBgColor: ansi(code: CleoWeatherConstants:COLOR_STATE_BG),
			titlePlacement: TitlePlacement:INLINE_BORDER,
			fgColor: ansi(code: CleoWeatherConstants:COLOR_BODY_FG)
		);

		ThreadScope:open(
			body: local Function(ThreadScope is scope){
				ui:start(scope: scope);
				coord:fetchAndApply(scope: scope);
				reqSlot:resolve(
					badge: coord:statusBadge(),
					text: url,
					color: ansi(code: coord:statusColorCode()),
					rightText: coord:statusRightText()
				);
				local Array of ForecastRow is rows: coord:forecastRows();
				times rows:length() { (Int is i)
					local ForecastRow is r: rows:get(index: i);
					fcSec:addLine(
						text: r:text,
						color: ansi(code: r:colorCode),
						rightText: r:rightText,
						bold: r:bold
					);
				}
				ui:finish();
			},
			onError: local Function of Boolean(SpecError is err){ false }
		);
	}
}
