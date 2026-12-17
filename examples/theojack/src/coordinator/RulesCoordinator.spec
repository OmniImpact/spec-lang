#! Package theojack:coordinator
#! Coordinator for the TheoJack rules screen: loads structured [RuleItem]s and handles Done navigation.

## Implements [IRulesCoordinator] to drive [RulesFrame].
Class of IRulesCoordinator is RulesCoordinator{
	replace [String] is namespace: ['theojack', 'coordinator'];

	merge [[String]] is using: [
		['theojack', 'coordinator', InMemoryRulesStore],
		['theojack', 'coordinator', 'interfaces', [IRulesCoordinator, IRulesStore]],
		['theojack', 'model', [CardStyle, RuleItem]]
	];

	IRulesStore is loader: InMemoryRulesStore();
	CardStyle is activeCardStyle: CardStyle:WIREFRAME;
	[RuleItem] is loadedItems: [];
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
		:onDone: onDone;
	}

	## Returns the active [CardStyle] for rendering example cards.
	##
	## @return: Active [CardStyle].
	replace Function of CardStyle is cardStyle(){ activeCardStyle }

	## Returns the ordered list of [RuleItem] sections to display.
	##
	## @return: List of [RuleItem]s.
	replace Function of [RuleItem] is items(){ loadedItems }

	## Closes the Rules screen and invokes [onDone].
	replace Function is done(){
		onDone();
	}
}
