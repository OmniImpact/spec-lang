#! Package theojack:view
#! Blackjack gameplay screen: pure reactive CIMV view bound to [IGameCoordinator].

## Renders Dealer/Player panels, reactive action bars, host-free tooltips, and declarative result overlay via [IGameCoordinator].
Class of Frame is GameFrame{
	replace [String] is namespace: ['theojack', 'view'];

	merge [[String]] is using: [
		['base', 'theo', '*'],
		['theojack', 'coordinator', 'interfaces', IGameCoordinator],
		['theojack', 'util', HomeStrings],
		['theojack', 'view', HandView]
	];

	IGameCoordinator is coord;
	FocusTarget is primaryFocus: (initial: true);
	FocusTarget is secondaryFocus: ();
	FocusTarget is doubleFocus: ();
	FocusTarget is hitFocus: ();
	FocusTarget is standFocus: ();
	FocusTarget is homeFocus: ();
	FocusTarget is dialogActionFocus: (initial: true);
	FocusTarget is dialogHomeFocus: ();

	## Initializes the gameplay screen with its hoisted [IGameCoordinator] interface.
	replace Function is init(IGameCoordinator is coord){
		:coord: coord;
	}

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

	replace Function of Boolean is onKey(KeyEvent is event){
		if { event:isEsc() } then {
			coord:goHome();
			return true;
		}
		return false;
	}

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
					HandView(coord: coord, isDealer: true),
					Spacer(weight: 1.0),
					TextLine(value: coord:dealerScoreText(), color: activeTheme:mutedColor)
				])
			)
		);
	}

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
					HandView(coord: coord, isDealer: false),
					Spacer(weight: 1.0),
					TextLine(value: coord:playerScoreText(), color: activeTheme:mutedColor)
				])
			)
		);
	}

	local Function of Widget is actionsBar(){
		local Widget is bettingActions: Row(
			gap: 2,
			visible: coord:betting(),
			children: Array([
				Tooltip(
					text: 'Decrease bet by $10',
					side: TooltipSide:TOP,
					child: Button(
						label: HomeStrings:ACTION_BET_DOWN,
						padX: 2,
						padY: 1,
						focusTarget: secondaryFocus,
						onClick: coord:betDown
					)
				),
				Tooltip(
					text: 'Increase bet by $10',
					side: TooltipSide:TOP,
					child: Button(
						label: HomeStrings:ACTION_BET_UP,
						padX: 2,
						padY: 1,
						focusTarget: doubleFocus,
						onClick: coord:betUp
					)
				),
				Tooltip(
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
				)
			])
		);
		local Widget is playActions: Row(
			gap: 2,
			visible: coord:playing(),
			children: Array([
				Button(
					label: HomeStrings:ACTION_HIT,
					shortcut: ShortcutKey:ctrl(key: 'h'),
					padX: 2,
					padY: 1,
					focusTarget: hitFocus,
					onClick: coord:hit
				),
				Button(
					label: HomeStrings:ACTION_STAND,
					shortcut: ShortcutKey:ctrl(key: 's'),
					padX: 2,
					padY: 1,
					focusTarget: standFocus,
					onClick: coord:stand
				),
				Button(
					label: HomeStrings:ACTION_DOUBLE,
					shortcut: ShortcutKey:ctrl(key: 'b'),
					padX: 2,
					padY: 1,
					focusTarget: doubleFocus,
					onClick: coord:doubleDown,
					visible: coord:canDouble()
				)
			])
		);
		return Panel(
			border: true,
			padX: 1,
			padY: 0,
			child: Row(
				gap: 2,
				arrowFocus: true,
				children: Array([
					bettingActions,
					playActions,
					Spacer(weight: 1.0),
					Button(
						label: HomeStrings:ACTION_HOME,
						shortcut: ShortcutKey:ctrl(key: 'q'),
						padX: 2,
						padY: 1,
						focusTarget: homeFocus,
						onClick: coord:goHome
					)
				])
			)
		);
	}

	replace Function of Widget is ui(){
		Grid(
			orientation: Orientation:VERTICAL,
			panes: Array([
				Grid:fixed(size: 3, child: statusBar()),
				Grid:weight(weight: 1.0, child: dealerSection()),
				Grid:weight(weight: 1.0, child: playerSection()),
				Grid:fixed(size: 5, child: actionsBar()),
				Grid:fixed(size: 0, child: Overlay(
					open: coord:resultOpen(),
					closeOnEsc: false,
					closeOnBackdrop: false,
					content: resultDialog()
				))
			])
		);
	}
}
