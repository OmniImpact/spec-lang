#! Package theojack:coordinator
#! Coordinator for the TheoJack rules screen: loads structured [RuleItem]s and handles Done navigation.

## Implements [IRulesCoordinator] to drive [RulesFrame].
Class of IRulesCoordinator is RulesCoordinator{
	replace [String] is namespace: ['theojack', 'coordinator'];

	merge [[String]] is using: [
		['theojack', 'coordinator', 'interfaces', IRulesCoordinator],
		['theojack', 'model', [CardStyle, RuleItem]],
		['theojack', 'util', RulesLoader]
	];

	RulesLoader is loader: ();
	CardStyle is activeCardStyle: CardStyle:WIREFRAME;
	[RuleItem] is loadedItems: [];
	Function() is onDone: local Function(){};

	## Initializes the rules coordinator and loads rules via [loader].
	##
	## @param loader: [RulesLoader] instance reading `rules.json`.
	## @param cardStyle: Active [CardStyle] for rendering example cards.
	## @param onDone: Callback invoked when Done is pressed.
	replace Function is init(
		RulesLoader is loader: (),
		CardStyle is cardStyle: CardStyle:WIREFRAME,
		Function() is onDone: local Function(){}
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
