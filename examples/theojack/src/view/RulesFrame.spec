#! Package theojack:view
#! Scrollable Rules screen: pure CIMV view rendering [RuleItem]s from [IRulesCoordinator].

## Renders the scrollable Blackjack rules view via [IRulesCoordinator].
Class of Frame is RulesFrame{
	replace [String] is namespace: ['theojack', 'view'];

	merge [[String]] is using: [
		['base', 'theo', '*'],
		['theojack', 'coordinator', 'interfaces', IRulesCoordinator],
		['theojack', 'model', [CardStyle, RuleItem, RuleKind]],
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

	## Maps loaded [RuleItem] entries into Theo display widgets.
	##
	## @return: Array of [Widget]s for the scrollable body.
	local Function of Array of Widget is buildContentWidgets(){
		local Array of Widget is out: Array();
		local [RuleItem] is items: coord:items();
		local CardStyle is style: coord:cardStyle();
		times items:length() { (Int is i)
			local RuleItem is item: items:get(index: i);
			match item:kind when [
				RuleKind:HEADER: {
					out:add(item: TextLine(
						value: item:text,
						color: activeTheme:accentColor,
						bold: true
					));
				},
				RuleKind:TEXT: {
					out:add(item: TextGraphic(graphic: item:text));
				},
				RuleKind:BULLET: {
					local Array of Widget is bulletRows: Array();
					times item:bullets:length() { (Int is bi)
						bulletRows:add(item: Row(
							gap: 1,
							children: Array([
								TextLine(value: '•', color: activeTheme:accentColor, bold: true),
								TextGraphic(graphic: item:bullets:get(index: bi))
							])
						));
					}
					out:add(item: Col(gap: 0, padX: 1, children: bulletRows));
				},
				RuleKind:CARDS: {
					local Array of Widget is rowKids: Array();
					times item:cards:length() { (Int is ci)
						rowKids:add(item: CardView(card: item:cards:get(index: ci), style: style));
					}
					out:add(item: Row(gap: 2, children: rowKids));
				}
			]
		}
		return out;
	}

	## Handles `Esc` and `d` key presses to close the rules screen.
	##
	## @param event: Incoming key event.
	## @return: `true` if handled.
	replace Function of Boolean is onKey(KeyEvent is event){
		if { event:isEsc() || (event:isChar() && event:key:toLower() == 'd') } then {
			coord:done();
			return true;
		}
		return false;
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
