#! Package theojack:coordinator:interfaces
#! Interface contract driving [RulesFrame].

## Cohesive CIMV interface exposing styled [RuleBlockDisplay] entries and Done navigation.
Interface is IRulesCoordinator{
	replace [String] is namespace: ['theojack', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['theojack', 'coordinator', 'interfaces', RuleBlockDisplay]
	];

	## Returns the styled rules display blocks for [RulesFrame].
	##
	## @return: Ordered list of [RuleBlockDisplay] entries.
	Function of [RuleBlockDisplay] is ruleBlocks();

	## Handles a rules screen key event; returns `true` if consumed.
	Function of Boolean is handleKey(String is key, Boolean is isEsc, Boolean is isChar);

	## Closes the Rules screen and returns to the home screen.
	Function is done();
}
