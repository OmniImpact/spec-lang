#! Package theojack:view
#! Home screen for TheoJack: pure reactive CIMV view bound to [IHomeCoordinator].

## Renders the home menu, rotating hero card, and declarative About overlay via [IHomeCoordinator].
Class of Frame is HomeFrame{
	replace [String] is namespace: ['theojack', 'view'];

	merge [[String]] is using: [
		['base', 'theo', '*'],
		['theojack', 'coordinator', 'interfaces', IHomeCoordinator],
		['theojack', 'util', HomeStrings],
		['theojack', 'view', CardView]
	];

	IHomeCoordinator is coord;
	FocusTarget is playFocus: (initial: true);
	FocusTarget is rulesFocus: ();
	FocusTarget is optionsFocus: ();
	FocusTarget is aboutFocus: ();
	FocusTarget is quitFocus: ();
	FocusTarget is aboutCloseFocus: ();
	CardView is heroCard: ();

	## Initializes the home screen with its hoisted [IHomeCoordinator] interface.
	replace Function is init(IHomeCoordinator is coord){
		:coord: coord;
		heroCard: CardView(card: coord:heroCard(), style: coord:cardStyle():current());
		coord:bindOnCardChanged(handler: heroCard:setCard);
		trackBinding(slot: 'cardStyle', emitter: coord:cardStyle(), collector: coord:cardStyle():collect(onEmit: {
			heroCard:setStyle(next: coord:cardStyle():current());
		}));
	}

	## Returns `true` when the About overlay is currently open.
	Function of Boolean is isAboutOpen(){ coord:aboutOpen():current() }

	## Advances the hero-card timer via [coord].
	replace Function of Boolean is onTick(){ coord:onTick() }

	## Handles `Esc` and `q` key presses to quit from the home screen.
	replace Function of Boolean is onKey(KeyEvent is event){
		if { event:isEsc() || (event:isChar() && event:key:toLower() == 'q') } then {
			coord:quit();
			return true;
		}
		return false;
	}

	local Function of Widget is aboutDialog(){
		return Center(
			child: Surface(
				child: Panel(
					border: true,
					padX: 2,
					padY: 1,
					topTitle: HomeStrings:ABOUT_TITLE,
					topTitleAlign: TitleAlign:CENTER,
					child: Col(
						gap: 1,
						children: Array([
							TextGraphic(graphic: HomeStrings:ABOUT_BODY),
							Row(
								children: Array([
									Spacer(weight: 1.0),
									Button(
										label: HomeStrings:ABOUT_CLOSE,
										shortcut: ShortcutKey:ctrl(key: 'c'),
										width: 9,
										focusTarget: aboutCloseFocus,
										onClick: coord:closeAbout
									),
									Spacer(weight: 1.0)
								])
							)
						])
					)
				)
			)
		);
	}

	## Builds the home screen widget tree.
	replace Function of Widget is ui(){
		local Int is w: HomeStrings:CARD_WIDTH;
		Grid(
			orientation: Orientation:VERTICAL,
			panes: Array([
				Grid:weight(
					weight: 1.0,
					child: Panel(
						border: true,
						padX: 2,
						padY: 1,
						topTitle: HomeStrings:HOME_TITLE,
						topTitleAlign: TitleAlign:CENTER,
						child: Center(
							child: Row(
								gap: 3,
								align: RowAlign:CENTER,
								children: Array([
									heroCard,
									Col(
										gap: 1,
										arrowFocus: true,
										children: Array([
											Button(
												label: HomeStrings:MENU_PLAY,
												shortcut: ShortcutKey:ctrl(key: 'p'),
												width: w,
												focusTarget: playFocus,
												onClick: coord:play
											),
											Button(
												label: HomeStrings:MENU_RULES,
												shortcut: ShortcutKey:ctrl(key: 'r'),
												width: w,
												focusTarget: rulesFocus,
												onClick: coord:openRules
											),
											Button(
												label: HomeStrings:MENU_OPTIONS,
												shortcut: ShortcutKey:ctrl(key: 'o'),
												width: w,
												focusTarget: optionsFocus,
												onClick: coord:openOptions
											),
											Button(
												label: HomeStrings:MENU_ABOUT,
												shortcut: ShortcutKey:ctrl(key: 'a'),
												width: w,
												focusTarget: aboutFocus,
												onClick: coord:openAbout
											)
										])
									)
								])
							)
						)
					)
				),
				Grid:fixed(
					size: 3,
					child: Panel(
						border: true,
						padX: 1,
						padY: 0,
						child: Row(
							children: Array([
								Button(
									label: HomeStrings:MENU_QUIT,
									shortcut: ShortcutKey:ctrl(key: 'q'),
									focusTarget: quitFocus,
									onClick: coord:quit
								),
								Spacer(weight: 1.0)
							])
						)
					)
				),
				Grid:fixed(
					size: 0,
					child: Overlay(
						open: coord:aboutOpen(),
						closeOnEsc: true,
						closeOnBackdrop: false,
						restoreFocus: aboutFocus,
						onClose: coord:closeAbout,
						content: aboutDialog()
					)
				)
			])
		);
	}
}
