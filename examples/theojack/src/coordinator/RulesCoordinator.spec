#! Package theojack:coordinator
#! Coordinator for the TheoJack rules screen: loads structured [RuleItem]s and maps them to [RuleBlockDisplay] DTOs.

## Implements [IRulesCoordinator] to drive [RulesFrame].
Class of IRulesCoordinator is RulesCoordinator{
	replace [String] is namespace: ['theojack', 'coordinator'];

	merge [[String]] is using: [
		['theojack', 'coordinator', InMemoryRulesStore],
		['theojack', 'coordinator', 'interfaces', [IRulesCoordinator, IRulesStore, RuleBlockDisplay, RuleBlockKind]],
		['theojack', 'model', [CardStyle, RuleItem, RuleKind]],
		['theojack', 'util', CardDisplayFormatter]
	];

	IRulesStore is loader: InMemoryRulesStore();
	CardStyle is activeCardStyle: CardStyle:WIREFRAME;
	[RuleItem] is loadedItems: [];
	[RuleBlockDisplay] is displayBlocks: [];
	Function() is onDone: {};

	## Initializes the rules coordinator and loads rules via [loader].
	##
	## @param loader: [RulesLoader] instance reading `rules.json`.
	## @param cardStyle: Active [CardStyle] for rendering example cards.
	## @param onDone: Callback invoked when Done is pressed.
	replace Function is init(
		IRulesStore is loader: InMemoryRulesStore(),
		CardStyle is cardStyle: CardStyle:WIREFRAME,
		Function() is onDone: {}
	){
		:loader: loader;
		activeCardStyle: cardStyle;
		loadedItems: loader:loadItems();
		displayBlocks: buildBlocks(items: loadedItems, style: activeCardStyle);
		:onDone: onDone;
	}

	local Function of [RuleBlockDisplay] is buildBlocks([RuleItem] is items, CardStyle is style){
		local [RuleBlockDisplay] is out: [];
		each items { (RuleItem is item)
			match item:kind when [
				RuleKind:HEADER: {
					out:push(item: RuleBlockDisplay(kind: RuleBlockKind:HEADER, text: item:text));
				},
				RuleKind:TEXT: {
					out:push(item: RuleBlockDisplay(kind: RuleBlockKind:TEXT, text: item:text));
				},
				RuleKind:BULLET: {
					out:push(item: RuleBlockDisplay(kind: RuleBlockKind:BULLET, bullets: item:bullets));
				},
				RuleKind:CARDS: {
					out:push(item: RuleBlockDisplay(
						kind: RuleBlockKind:CARDS,
						cards: CardDisplayFormatter:fromHand(cards: item:cards, style: style)
					));
				}
			];
		}
		out;
	}

	## Returns the styled rules display blocks for [RulesFrame].
	##
	## @return: Ordered list of [RuleBlockDisplay] entries.
	replace Function of [RuleBlockDisplay] is ruleBlocks(){ displayBlocks }

	## Handles a rules screen key event; returns `true` if consumed.
	replace Function of Boolean is handleKey(String is key, Boolean is isEsc, Boolean is isChar){
		if { isEsc || (isChar && key:toLower() == 'd') } then {
			done();
			return true;
		}
		false;
	}

	## Closes the Rules screen and invokes [onDone].
	replace Function is done(){
		onDone();
	}
}
