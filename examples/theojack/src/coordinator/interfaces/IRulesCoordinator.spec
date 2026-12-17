#! Package theojack:coordinator:interfaces
#! Interface contract driving [RulesFrame].

## Cohesive CIMV interface exposing loaded [RuleItem]s, active [CardStyle], and Done navigation.
Interface is IRulesCoordinator{
	replace [String] is namespace: ['theojack', 'coordinator', 'interfaces'];

	## Returns the formatted rules text for display.
	##
	## @return: Rules display text.
	Function of String is rulesText();

	## Handles a rules screen key event; returns `true` if consumed.
	Function of Boolean is handleKey(String is key, Boolean is isEsc, Boolean is isChar);

	## Closes the Rules screen and returns to the home screen.
	Function is done();
}
