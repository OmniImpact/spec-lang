#! Package theojack:coordinator
#! Coordinator for the TheoJack home screen: manages hero card rotation, active card style, About dialog state, and navigation intents.

## Implements [IHomeCoordinator] to drive [HomeFrame].
Class of IHomeCoordinator is HomeCoordinator{
	replace [String] is namespace: ['theojack', 'coordinator'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, EnumEmitter]],
		['base', 'sys', as Time()],
		['theojack', 'coordinator', 'interfaces', IHomeCoordinator],
		['theojack', 'model', [Card, CardStyle]]
	];

	Card is heroCardValue: ();
	EnumEmitter of CardStyle is cardStyleEmitter: (initial: CardStyle:WIREFRAME);
	BoolEmitter is aboutOpenEmitter: (initial: false);
	Int is lastCardMs: 0;
	Function(Card) is onCardChanged: local Function(Card is next){};
	Function() is onOpenPlay: local Function(){};
	Function() is onOpenRules: local Function(){};
	Function() is onOpenOptions: local Function(){};
	Function() is onQuit: local Function(){};

	## Initializes the home coordinator with [initialStyle] and navigation callbacks.
	##
	## @param initialStyle: Initial persisted [CardStyle].
	## @param onOpenPlay: Callback invoked when Play is selected.
	## @param onOpenRules: Callback invoked when Rules is selected.
	## @param onOpenOptions: Callback invoked when Options is selected.
	## @param onQuit: Callback invoked when Quit is selected.
	replace Function is init(
		CardStyle is initialStyle: CardStyle:WIREFRAME,
		Function() is onOpenPlay: local Function(){},
		Function() is onOpenRules: local Function(){},
		Function() is onOpenOptions: local Function(){},
		Function() is onQuit: local Function(){}
	){
		heroCardValue: Card():randomCard();
		cardStyleEmitter: EnumEmitter(initial: initialStyle);
		aboutOpenEmitter: BoolEmitter(initial: false);
		lastCardMs: monotonicMs();
		:onOpenPlay: onOpenPlay;
		:onOpenRules: onOpenRules;
		:onOpenOptions: onOpenOptions;
		:onQuit: onQuit;
	}

	## Returns the current hero [Card].
	##
	## @return: Active [Card].
	replace Function of Card is heroCard(){ heroCardValue }

	## Returns the reactive [CardStyle] emitter.
	##
	## @return: Style emitter.
	replace Function of EnumEmitter of CardStyle is cardStyle(){ cardStyleEmitter }

	## Returns the reactive About-dialog visibility emitter.
	##
	## @return: Boolean visibility emitter.
	replace Function of BoolEmitter is aboutOpen(){ aboutOpenEmitter }

	## Registers [handler] to be invoked when the hero card rotates.
	##
	## @param handler: Callback receiving the new [Card].
	replace Function is bindOnCardChanged(Function(Card) is handler){
		onCardChanged: handler;
	}

	## Updates the active [CardStyle] emitter to [next].
	##
	## @param next: New [CardStyle].
	Function is setCardStyle(CardStyle is next){
		cardStyleEmitter:emit(value: next);
	}

	## Picks a new random hero card and notifies [onCardChanged].
	Function is randomizeCard(){
		heroCardValue: Card():randomCard();
		lastCardMs: monotonicMs();
		onCardChanged(heroCardValue);
	}

	## Advances the hero-card rotation timer; returns `true` when the card changed.
	##
	## @return: `true` if a redraw is needed.
	replace Function of Boolean is onTick(){
		if { aboutOpenEmitter:current() } then { return false; }
		local Int is now: monotonicMs();
		if { now - lastCardMs >= 1000 } then {
			randomizeCard();
			return true;
		}
		return false;
	}

	## Navigates to the Blackjack gameplay screen.
	replace Function is play(){
		onOpenPlay();
	}

	## Navigates to the Rules screen.
	replace Function is openRules(){
		onOpenRules();
	}

	## Navigates to the Options screen.
	replace Function is openOptions(){
		onOpenOptions();
	}

	## Opens the About overlay.
	replace Function is openAbout(){
		aboutOpenEmitter:emit(value: true);
	}

	## Closes the About overlay.
	replace Function is closeAbout(){
		aboutOpenEmitter:emit(value: false);
	}

	## Exits the application.
	replace Function is quit(){
		onQuit();
	}
}
