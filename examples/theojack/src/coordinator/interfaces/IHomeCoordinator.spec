#! Package theojack:coordinator:interfaces
#! Interface contract driving [HomeFrame].

## Cohesive CIMV interface exposing hero card, style/About emitters, and navigation intents.
Interface is IHomeCoordinator{
	replace [String] is namespace: ['theojack', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, EnumEmitter]],
		['theojack', 'coordinator', 'interfaces', CardDisplay]
	];

	## Returns the reactive hero [CardDisplay] emitter for the home screen.
	##
	## @return: Hero card display emitter.
	Function of EnumEmitter of CardDisplay is heroCard();

	## Returns the reactive About-dialog visibility emitter.
	##
	## @return: Boolean visibility emitter.
	Function of BoolEmitter is aboutOpen();

	## Advances the hero-card rotation timer; returns `true` when the card changed.
	##
	## @return: `true` if a redraw is needed.
	Function of Boolean is onTick();

	## Handles a home screen key event; returns `true` if consumed.
	Function of Boolean is handleKey(String is key, Boolean is isEsc, Boolean is isChar);

	## Navigates to the Blackjack gameplay screen.
	Function is play();

	## Navigates to the Rules screen.
	Function is openRules();

	## Navigates to the Options screen.
	Function is openOptions();

	## Opens the About overlay.
	Function is openAbout();

	## Closes the About overlay.
	Function is closeAbout();

	## Exits the application.
	Function is quit();
}
