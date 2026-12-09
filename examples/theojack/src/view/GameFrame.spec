#! Package theojack:view
#! Blackjack gameplay screen: pure CIMV view bound to [IGameCoordinator].

## Renders Dealer/Player panels, padded action buttons, tooltips, and result overlays via [IGameCoordinator].
Class of Frame is GameFrame{
	replace [String] is namespace: ['theojack', 'view'];

	merge [[String]] is using: [
		['base', 'theo', '*'],
		['theojack', 'coordinator', 'interfaces', IGameCoordinator],
		['theojack', 'model', [Card, CardStyle]],
		['theojack', 'util', HomeStrings],
		['theojack', 'view', CardView]
	];

	IGameCoordinator is coord;
	FocusTarget is primaryFocus: (initial: true);
	FocusTarget is secondaryFocus: ();
	FocusTarget is doubleFocus: ();
	FocusTarget is homeFocus: ();
	FocusTarget is dialogActionFocus: (initial: true);
	FocusTarget is dialogHomeFocus: ();
	Array of Overlay is resultOverlays: Array();

	## Initializes the gameplay screen with its hoisted [IGameCoordinator] interface.
	##
	## @param coord: Gameplay coordinator contract.
	replace Function is init(IGameCoordinator is coord){
		:coord: coord;
		coord:bindOnStateChanged(handler: refreshFromCoordinator);
	}

	## Rebuilds the frame UI and synchronizes the result overlay after a coordinator state change.
	local Function is refreshFromCoordinator(){
		rebuild();
		syncResultOverlay();
	}

	## Builds the round-over / match-over modal dialog widget.
	##
	## @return: Centered result overlay [Widget].
	local Function of Widget is resultDialog(){
		return Center(
			child: Surface(
				child: Panel(
					border: true,
					padX: 2,
					padY: 1,
					topTitle: coord:resultTitle(),
					topTitleAlign: TitleAlign:CENTER,
					child: Col(
						gap: 1,
						children: Array([
							TextLine(value: coord:resultMessage()),
							Row(
								gap: 2,
								arrowFocus: true,
								children: Array([
									Spacer(weight: 1.0),
									Button(
										label: coord:resultButtonLabel(),
										focusTarget: dialogActionFocus,
										onClick: coord:advanceFromResult
									),
									Button(
										label: HomeStrings:ACTION_HOME,
										focusTarget: dialogHomeFocus,
										onClick: coord:goHome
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

	## Shows or clears the blocking result overlay based on [coord:isResultShown].
	local Function is syncResultOverlay(){
		if { coord:isResultShown() } then {
			local Overlay is ov: (
				closeOnEsc: false,
				closeOnBackdrop: false,
				content: resultDialog()
			);
			resultOverlays: Array([ov]);
			overlays: Array();
			showOverlay(overlay: ov);
			return;
		}
		resultOverlays: Array();
		overlays: Array();
	}

	## Maps [cards] to [CardView] widgets, optionally hiding index 1 when [hideSecond] is `true`.
	##
	## @param cards: Cards to display.
	## @param hideSecond: When `true`, renders the second card face-down.
	## @return: Array of [CardView] widgets.
	local Function of Array of Widget is buildCardViews([Card] is cards, Boolean is hideSecond){
		local Array of Widget is out: Array();
		local CardStyle is style: coord:cardStyle();
		times cards:length() { (Int is i)
			out:add(item: CardView(
				card: cards:get(index: i),
				style: style,
				faceDown: hideSecond && i == 1
			));
		}
		return out;
	}

	## Builds the bottom action bar buttons for betting or active play.
	##
	## @return: Array of action [Widget]s.
	local Function of Array of Widget is buildActionButtons(){
		local Array of Widget is btns: Array();
		if { coord:isBetting() } then {
			btns:add(item: Tooltip(
				host: :,
				text: 'Decrease bet by $10',
				side: TooltipSide:TOP,
				child: Button(
					label: HomeStrings:ACTION_BET_DOWN,
					padX: 2,
					padY: 1,
					focusTarget: secondaryFocus,
					onClick: coord:betDown
				)
			));
			btns:add(item: Tooltip(
				host: :,
				text: 'Increase bet by $10',
				side: TooltipSide:TOP,
				child: Button(
					label: HomeStrings:ACTION_BET_UP,
					padX: 2,
					padY: 1,
					focusTarget: doubleFocus,
					onClick: coord:betUp
				)
			));
			btns:add(item: Tooltip(
				host: :,
				text: 'Deal a new hand',
				side: TooltipSide:TOP,
				child: Button(
					label: HomeStrings:ACTION_DEAL,
					shortcut: ShortcutKey:ctrl(key: 'd'),
					padX: 2,
					padY: 1,
					focusTarget: primaryFocus,
					onClick: coord:deal
				)
			));
		} else {
			btns:add(item: Button(
				label: HomeStrings:ACTION_HIT,
				shortcut: ShortcutKey:ctrl(key: 'h'),
				padX: 2,
				padY: 1,
				focusTarget: primaryFocus,
				onClick: coord:hit
			));
			btns:add(item: Button(
				label: HomeStrings:ACTION_STAND,
				shortcut: ShortcutKey:ctrl(key: 's'),
				padX: 2,
				padY: 1,
				focusTarget: secondaryFocus,
				onClick: coord:stand
			));
			if { coord:canDouble() } then {
				btns:add(item: Button(
					label: HomeStrings:ACTION_DOUBLE,
					shortcut: ShortcutKey:ctrl(key: 'b'),
					padX: 2,
					padY: 1,
					focusTarget: doubleFocus,
					onClick: coord:doubleDown
				));
			}
		}
		btns:add(item: Spacer(weight: 1.0));
		btns:add(item: Button(
			label: HomeStrings:ACTION_HOME,
			shortcut: ShortcutKey:ctrl(key: 'q'),
			padX: 2,
			padY: 1,
			focusTarget: homeFocus,
			onClick: coord:goHome
		));
		return btns;
	}

	## Handles `Esc` key presses to return to the home screen.
	##
	## @param event: Incoming key event.
	## @return: `true` if handled.
	replace Function of Boolean is onKey(KeyEvent is event){
		if { event:isEsc() } then {
			coord:goHome();
			return true;
		}
		return false;
	}

	## Builds the top round/bankroll/bet status bar.
	##
	## @return: Status bar [Widget].
	local Function of Widget is statusBar(){
		return Panel(
			border: true,
			padX: 1,
			padY: 0,
			child: Row(
				children: Array([
					TextLine(value: coord:roundText(), bold: true),
					Spacer(weight: 1.0),
					TextLine(value: coord:bankrollText(), color: activeTheme:accentColor, bold: true),
					Spacer(weight: 1.0),
					TextLine(value: coord:betText(), bold: true)
				])
			)
		);
	}

	## Builds the dealer hand panel.
	##
	## @return: Dealer section [Widget].
	local Function of Widget is dealerSection(){
		return Panel(
			border: true,
			padX: 2,
			padY: 1,
			rightTitle: HomeStrings:DEALER_TITLE,
			rightTitleAlign: TitleAlign:CENTER,
			child: Row(
				align: RowAlign:CENTER,
				children: Array([
					Row(gap: 2, children: buildCardViews(cards: coord:dealerCards(), hideSecond: coord:shouldHideDealerHole())),
					Spacer(weight: 1.0),
					TextLine(value: coord:dealerScoreText(), color: activeTheme:mutedColor)
				])
			)
		);
	}

	## Builds the player hand panel.
	##
	## @return: Player section [Widget].
	local Function of Widget is playerSection(){
		return Panel(
			border: true,
			padX: 2,
			padY: 1,
			leftTitle: HomeStrings:PLAYER_TITLE,
			leftTitleAlign: TitleAlign:CENTER,
			child: Row(
				align: RowAlign:CENTER,
				children: Array([
					Row(gap: 2, children: buildCardViews(cards: coord:playerCards(), hideSecond: false)),
					Spacer(weight: 1.0),
					TextLine(value: coord:playerScoreText(), color: activeTheme:mutedColor)
				])
			)
		);
	}

	## Builds the bottom actions bar panel.
	##
	## @return: Actions bar [Widget].
	local Function of Widget is actionsBar(){
		return Panel(
			border: true,
			padX: 1,
			padY: 0,
			child: Row(gap: 2, arrowFocus: true, children: buildActionButtons())
		);
	}

	## Builds the gameplay screen widget tree.
	##
	## @return: Root [Widget] tree.
	replace Function of Widget is ui(){
		Grid(
			orientation: Orientation:VERTICAL,
			panes: Array([
				Grid:fixed(size: 3, child: statusBar()),
				Grid:weight(weight: 1.0, child: dealerSection()),
				Grid:weight(weight: 1.0, child: playerSection()),
				Grid:fixed(size: 5, child: actionsBar())
			])
		);
	}
}
