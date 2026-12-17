#! Package theojack:coordinator
#! Coordinator for the TheoJack home screen: manages hero card rotation, active card style, About dialog state, and navigation intents.

## Implements [IHomeCoordinator] to drive [HomeFrame].
Class of IHomeCoordinator is HomeCoordinator{
	replace [String] is namespace: ['theojack', 'coordinator'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, EnumEmitter]],
		['base', 'sys', as Time()],
		['theojack', 'coordinator', 'interfaces', [CardDisplay, IHomeCoordinator]],
		['theojack', 'model', [Card, CardStyle]],
		['theojack', 'util', CardDisplayFormatter]
	];

	Card is heroCardValue: ();
	EnumEmitter of CardStyle is cardStyleEmitter: (initial: CardStyle:WIREFRAME);
	EnumEmitter of CardDisplay is heroCardEmitter: (initial: CardDisplay());
	BoolEmitter is aboutOpenEmitter: (initial: false);
	Int is lastCardMs: 0;
	Function() is onOpenPlay: {};
	Function() is onOpenRules: {};
	Function() is onOpenOptions: {};
	Function() is onQuit: {};

	## Initializes the home coordinator with [initialStyle] and navigation callbacks.
	##
	## @param initialStyle: Initial persisted [CardStyle].
	## @param onOpenPlay: Callback invoked when Play is selected.
	## @param onOpenRules: Callback invoked when Rules is selected.
	## @param onOpenOptions: Callback invoked when Options is selected.
	## @param onQuit: Callback invoked when Quit is selected.
	replace Function is init(
		CardStyle is initialStyle: CardStyle:WIREFRAME,
		Function() is onOpenPlay: {},
		Function() is onOpenRules: {},
		Function() is onOpenOptions: {},
		Function() is onQuit: {}
	){
		heroCardValue: Card():randomCard();
		cardStyleEmitter: EnumEmitter(initial: initialStyle);
		heroCardEmitter: EnumEmitter(initial: CardDisplayFormatter:fromCard(card: heroCardValue, style: initialStyle));
		aboutOpenEmitter: BoolEmitter(initial: false);
		lastCardMs: monotonicMs();
		:onOpenPlay: onOpenPlay;
		:onOpenRules: onOpenRules;
		:onOpenOptions: onOpenOptions;
		:onQuit: onQuit;
	}

	## Returns the reactive hero [CardDisplay] emitter.
	##
	## @return: Hero card display emitter.
	replace Function of EnumEmitter of CardDisplay is heroCard(){ heroCardEmitter }

	## Returns the reactive [CardStyle] emitter.
	##
	## @return: Style emitter.
	Function of EnumEmitter of CardStyle is cardStyle(){ cardStyleEmitter }

	## Returns the reactive About-dialog visibility emitter.
	##
	## @return: Boolean visibility emitter.
	replace Function of BoolEmitter is aboutOpen(){ aboutOpenEmitter }

	## Updates the active [CardStyle] emitter to [next].
	##
	## @param next: New [CardStyle].
	Function is setCardStyle(CardStyle is next){
		cardStyleEmitter:emit(value: next);
		heroCardEmitter:emit(value: CardDisplayFormatter:fromCard(card: heroCardValue, style: next));
	}

	## Picks a new random hero card and emits an updated [CardDisplay].
	Function is randomizeCard(){
		heroCardValue: Card():randomCard();
		lastCardMs: monotonicMs();
		heroCardEmitter:emit(value: CardDisplayFormatter:fromCard(card: heroCardValue, style: cardStyleEmitter:current()));
	}

	## Handles a home screen key event; returns `true` if consumed.
	replace Function of Boolean is handleKey(String is key, Boolean is isEsc, Boolean is isChar){
		if { isEsc || (isChar && key:toLower() == 'q') } then {
			quit();
			return true;
		}
		false;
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
