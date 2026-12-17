#! Package theojack:view
#! Scrollable Rules screen: pure CIMV view rendering formatted rules text from [IRulesCoordinator].

## Renders the scrollable Blackjack rules view via [IRulesCoordinator].
Class of Frame is RulesFrame{
	replace [String] is namespace: ['theojack', 'view'];

	merge [[String]] is using: [
		['base', 'theo', '*'],
		['theojack', 'coordinator', 'interfaces', IRulesCoordinator],
		['theojack', 'util', HomeStrings]
	];

	IRulesCoordinator is coord;
	FocusTarget is doneFocus: (initial: true);

	## Initializes the rules screen with its hoisted [IRulesCoordinator] interface.
	##
	## @param coord: Rules coordinator contract.
	replace Function is init(IRulesCoordinator is coord){
		:coord: coord;
	}

	## Routes key events to [coord].
	##
	## @param event: Incoming key event.
	## @return: `true` if handled.
	replace Function of Boolean is onKey(KeyEvent is event){
		coord:handleKey(key: event:key, isEsc: event:isEsc(), isChar: event:isChar());
	}

	## Builds the rules screen widget tree.
	##
	## @return: Root [Widget] tree.
	replace Function of Widget is ui(){
		Grid(
			orientation: Orientation:VERTICAL,
			panes: Array([
				Grid:weight(
					weight: 1.0,
					child: Panel(
						border: true,
						padX: 0,
						padY: 0,
						scrollable: true,
						verticalScrollbar: ScrollbarMode:AUTO,
						topTitle: HomeStrings:RULES_TITLE,
						topTitleAlign: TitleAlign:CENTER,
						child: Col(
							gap: 1,
							scrollable: true,
							padX: 2,
							padY: 1,
							children: Array([
								TextGraphic(graphic: coord:rulesText())
							])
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
								Spacer(weight: 1.0),
								Button(
									label: HomeStrings:LABEL_DONE,
									shortcut: ShortcutKey:ctrl(key: 'd'),
									focusTarget: doneFocus,
									onClick: coord:done
								)
							])
						)
					)
				)
			])
		);
	}
}
