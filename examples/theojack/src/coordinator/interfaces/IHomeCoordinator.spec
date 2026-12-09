#! Package theojack:coordinator:interfaces
#! Interface contract driving [HomeFrame].

## Cohesive CIMV interface exposing hero card, style/About emitters, and navigation intents.
Interface is IHomeCoordinator{
	replace [String] is namespace: ['theojack', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, EnumEmitter]],
		['theojack', 'model', [Card, CardStyle]]
	];

	## Returns the current hero [Card] displayed on the home screen.
	##
	## @return: Active [Card].
	Function of Card is heroCard();

	## Returns the reactive [CardStyle] emitter.
	##
	## @return: Style emitter.
	Function of EnumEmitter of CardStyle is cardStyle();

	## Returns the reactive About-dialog visibility emitter.
	##
	## @return: Boolean visibility emitter.
	Function of BoolEmitter is aboutOpen();

	## Registers [handler] to be invoked when the hero card rotates.
	##
	## @param handler: Callback receiving the new [Card].
	Function is bindOnCardChanged(Function(Card) is handler);

	## Advances the hero-card rotation timer; returns `true` when the card changed.
	##
	## @return: `true` if a redraw is needed.
	Function of Boolean is onTick();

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
