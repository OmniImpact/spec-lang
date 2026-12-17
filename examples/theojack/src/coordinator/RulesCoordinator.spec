#! Package theojack:coordinator
#! Coordinator for the TheoJack rules screen: loads structured [RuleItem]s and handles Done navigation.

## Implements [IRulesCoordinator] to drive [RulesFrame].
Class of IRulesCoordinator is RulesCoordinator{
	replace [String] is namespace: ['theojack', 'coordinator'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['theojack', 'coordinator', InMemoryRulesStore],
		['theojack', 'coordinator', 'interfaces', [IRulesCoordinator, IRulesStore]],
		['theojack', 'model', [Card, CardStyle, RuleItem, RuleKind]]
	];

	IRulesStore is loader: InMemoryRulesStore();
	CardStyle is activeCardStyle: CardStyle:WIREFRAME;
	[RuleItem] is loadedItems: [];
	String is formattedRules: '';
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
		formattedRules: formatRules(items: loadedItems);
		:onDone: onDone;
	}

	local Function of String is formatRules([RuleItem] is items){
		local Array of String is out: Array();
		each items { (RuleItem is item)
			match item:kind when [
				RuleKind:HEADER: {
					if { out:length() > 0 } then { out:add(item: "\n"); }
					out:add(item: "{{item:text}}\n");
				},
				RuleKind:TEXT: {
					out:add(item: "{{item:text}}\n\n");
				},
				RuleKind:BULLET: {
					each item:bullets { (String is line)
						out:add(item: "  • {{line}}\n");
					}
					out:add(item: "\n");
				},
				RuleKind:CARDS: {
					local Array of String is top: Array(['  ']);
					local Array of String is mid1: Array(['  ']);
					local Array of String is mid2: Array(['  ']);
					local Array of String is mid3: Array(['  ']);
					local Array of String is bot: Array(['  ']);
					each item:cards { (Card is c)
						local String is r: c:rank:value();
						local String is s: c:suit:value();
						local String is pad: if({ r:length() == 1 }, { ' ' }, { '' });
						top:add(item: '╭─────────╮  ');
						mid1:add(item: "│ {{r}}{{pad}}      │  ");
						mid2:add(item: "│    {{s}}    │  ");
						mid3:add(item: "│      {{pad}}{{r}} │  ");
						bot:add(item: '╰─────────╯  ');
					}
					out:add(item: "{{top:join(separator: '')}}\n{{mid1:join(separator: '')}}\n{{mid2:join(separator: '')}}\n{{mid3:join(separator: '')}}\n{{bot:join(separator: '')}}\n\n");
				}
			];
		}
		out:join(separator: '');
	}

	## Returns the formatted rules text for display.
	##
	## @return: Rules display text.
	replace Function of String is rulesText(){ formattedRules }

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
