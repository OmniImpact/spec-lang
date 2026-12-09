#! Package theojack:coordinator:interfaces
#! Interface contract driving [RulesFrame].

## Cohesive CIMV interface exposing loaded [RuleItem]s, active [CardStyle], and Done navigation.
Interface is IRulesCoordinator{
	replace [String] is namespace: ['theojack', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['theojack', 'model', [CardStyle, RuleItem]]
	];

	## Returns the active [CardStyle] for rendering example cards.
	##
	## @return: Active [CardStyle].
	Function of CardStyle is cardStyle();

	## Returns the ordered list of [RuleItem] sections to display.
	##
	## @return: List of [RuleItem]s.
	Function of [RuleItem] is items();

	## Closes the Rules screen and returns to the home screen.
	Function is done();
}
