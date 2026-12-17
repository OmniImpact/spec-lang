#! Package theojack:view
#! Scrollable Rules screen: pure CIMV view rendering [RuleBlockDisplay] DTOs from [IRulesCoordinator].

## Renders the scrollable Blackjack rules view via [IRulesCoordinator].
Class of Frame is RulesFrame{
	replace [String] is namespace: ['theojack', 'view'];

	merge [[String]] is using: [
		['base', 'theo', '*'],
		['theojack', 'coordinator', 'interfaces', [CardDisplay, IRulesCoordinator, RuleBlockDisplay, RuleBlockKind]],
		['theojack', 'util', HomeStrings],
		['theojack', 'view', CardView]
	];

	IRulesCoordinator is coord;
	FocusTarget is doneFocus: (initial: true);

	## Initializes the rules screen with its hoisted [IRulesCoordinator] interface.
	##
	## @param coord: Rules coordinator contract.
	replace Function is init(IRulesCoordinator is coord){
		:coord: coord;
	}

	## Maps [RuleBlockDisplay] DTOs into styled Theo display widgets.
	##
	## @return: Array of [Widget]s for the scrollable body.
	local Function of Array of Widget is buildContentWidgets(){
		local Array of Widget is out: Array();
		each coord:ruleBlocks() { (RuleBlockDisplay is block)
			match block:kind when [
				RuleBlockKind:HEADER: {
					out:add(item: TextLine(
						value: block:text,
						color: activeTheme:accentColor,
						bold: true
					));
				},
				RuleBlockKind:TEXT: {
					out:add(item: TextGraphic(graphic: block:text));
				},
				RuleBlockKind:BULLET: {
					local Array of Widget is bulletRows: Array();
					each block:bullets { (String is line)
						bulletRows:add(item: Row(
							gap: 1,
							children: Array([
								TextLine(value: '•', color: activeTheme:accentColor, bold: true),
								TextGraphic(graphic: line)
							])
						));
					}
					out:add(item: Col(gap: 0, padX: 1, children: bulletRows));
				},
				RuleBlockKind:CARDS: {
					local Array of Widget is rowKids: Array();
					each block:cards { (CardDisplay is display)
						rowKids:add(item: CardView(display: display));
					}
					out:add(item: Row(gap: 2, children: rowKids));
				}
			];
		}
		return out;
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
							children: buildContentWidgets()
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
