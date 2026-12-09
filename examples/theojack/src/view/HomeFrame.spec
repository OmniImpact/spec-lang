#! Package theojack:view
#! Home screen for TheoJack: pure CIMV view bound to [IHomeCoordinator].

## Renders the home menu, rotating hero card, and About overlay via [IHomeCoordinator].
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
	Array of Overlay is aboutOverlays: Array();
	Array of Button is aboutButtons: Array();

	## Initializes the home screen with its hoisted [IHomeCoordinator] interface.
	##
	## @param coord: Home screen coordinator contract.
	replace Function is init(IHomeCoordinator is coord){
		:coord: coord;
		heroCard: CardView(card: coord:heroCard(), style: coord:cardStyle():current());
		coord:bindOnCardChanged(handler: heroCard:setCard);
		coord:cardStyle():collect(onEmit: {
			heroCard:setStyle(next: coord:cardStyle():current());
		});

		local Overlay is aboutOv: (
			closeOnEsc: true,
			closeOnBackdrop: false,
			onClose: coord:closeAbout,
			content: Center(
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
			)
		);
		aboutOverlays: Array([aboutOv]);
		addOverlay(overlay: aboutOv);

		coord:aboutOpen():collect(onEmit: syncAboutOverlay);
	}

	## Synchronizes the About overlay open/closed state with [coord:aboutOpen].
	local Function is syncAboutOverlay(){
		if { aboutOverlays:length() == 0 } then { return; }
		local Overlay is ov: aboutOverlays:get(index: 0);
		if { coord:aboutOpen():current() } then {
			if { !ov:open } then {
				local Widget is anchor: if({ aboutButtons:length() > 0 }, { aboutButtons:get(index: 0) }, { Widget() });
				showOverlay(overlay: ov, anchor: anchor);
			}
		} else {
			if { ov:open } then {
				closeOverlay(overlay: ov);
			}
		}
	}

	## Returns `true` when the About overlay is currently open.
	##
	## @return: About overlay open state.
	Function of Boolean is isAboutOpen(){ coord:aboutOpen():current() }

	## Advances the hero-card timer via [coord].
	##
	## @return: `true` if the hero card changed and needs a redraw.
	replace Function of Boolean is onTick(){ coord:onTick() }

	## Handles `Esc` and `q` key presses to quit from the home screen.
	##
	## @param event: Incoming key event.
	## @return: `true` if handled.
	replace Function of Boolean is onKey(KeyEvent is event){
		if { event:isEsc() || (event:isChar() && event:key:toLower() == 'q') } then {
			coord:quit();
			return true;
		}
		return false;
	}

	## Builds the home screen widget tree.
	##
	## @return: Root [Widget] tree.
	replace Function of Widget is ui(){
		local Int is w: HomeStrings:CARD_WIDTH;
		local Button is aboutBtn: (
			label: HomeStrings:MENU_ABOUT,
			shortcut: ShortcutKey:ctrl(key: 'a'),
			width: w,
			focusTarget: aboutFocus,
			onClick: coord:openAbout
		);
		aboutButtons: Array([aboutBtn]);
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
											aboutBtn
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
				)
			])
		);
	}
}
