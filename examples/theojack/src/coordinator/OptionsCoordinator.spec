#! Package theojack:coordinator
#! Coordinator for the TheoJack options screen: holds pending option values and coordinates save/cancel persistence.

## Implements [IOptionsCoordinator] to drive [OptionsFrame].
Class of IOptionsCoordinator is OptionsCoordinator{
	replace [String] is namespace: ['theojack', 'coordinator'];

	merge [[String]] is using: [
		['base', 'signal', [EnumEmitter, IntEmitter]],
		['theojack', 'coordinator', InMemoryOptionsStore],
		['theojack', 'coordinator', 'interfaces', [CardDisplay, IOptionsCoordinator, IOptionsStore]],
		['theojack', 'model', [Card, CardStyle, Rank, Suit]],
		['theojack', 'util', CardDisplayFormatter]
	];

	IOptionsStore is storage: InMemoryOptionsStore();
	EnumEmitter of CardStyle is selectedStyleEmitter: (initial: CardStyle:WIREFRAME);
	EnumEmitter of CardDisplay is previewCardEmitter: (initial: CardDisplay());
	IntEmitter is selectedAmountEmitter: (initial: 500);
	IntEmitter is selectedRoundsEmitter: (initial: 10);
	Function() is onCancel: {};
	Function(CardStyle) is onSave: local Function(CardStyle is saved){};

	## Initializes the options coordinator with persisted [storage] and initial values.
	##
	## @param storage: Persistence adapter for reading/writing options JSON.
	## @param initialStyle: Initial [CardStyle] selection.
	## @param initialAmount: Initial starting bankroll.
	## @param initialRounds: Initial round count.
	## @param onCancel: Callback invoked when Cancel is pressed.
	## @param onSave: Callback invoked with the saved [CardStyle] after persistence.
	replace Function is init(
		IOptionsStore is storage: InMemoryOptionsStore(),
		CardStyle is initialStyle: CardStyle:WIREFRAME,
		Int is initialAmount: 500,
		Int is initialRounds: 10,
		Function() is onCancel: {},
		Function(CardStyle) is onSave: local Function(CardStyle is saved){}
	){
		:storage: storage;
		selectedStyleEmitter: EnumEmitter(initial: initialStyle);
		previewCardEmitter: EnumEmitter(initial: CardDisplayFormatter:fromCard(card: Card(rank: Rank:ACE, suit: Suit:HEARTS), style: initialStyle));
		selectedAmountEmitter: IntEmitter(initial: initialAmount);
		selectedRoundsEmitter: IntEmitter(initial: initialRounds);
		:onCancel: onCancel;
		:onSave: onSave;
	}

	## Returns the reactive preview [CardDisplay] emitter.
	replace Function of EnumEmitter of CardDisplay is previewCard(){ previewCardEmitter }

	## Returns the available card style option labels.
	replace Function of [String] is styleOptions(){
		[
			CardStyle:WIREFRAME:value(),
			CardStyle:BLACK:value(),
			CardStyle:WHITE:value(),
			CardStyle:METALLIC:value()
		];
	}

	## Returns the currently selected card style label.
	replace Function of String is selectedStyleName(){ selectedStyleEmitter:current():value() }

	## Returns the currently selected starting bankroll as text.
	replace Function of String is selectedAmountText(){ selectedAmountEmitter:current() as String }

	## Returns the available round-count option labels.
	replace Function of [String] is roundOptions(){ ['5', '10', '20', '50'] }

	## Returns the currently selected round count as text.
	replace Function of String is selectedRoundsText(){ selectedRoundsEmitter:current() as String }

	## Handles an options screen key event; returns `true` if consumed.
	replace Function of Boolean is handleKey(Boolean is isEsc){
		if { isEsc } then {
			cancel();
			return true;
		}
		false;
	}

	## Emits [next] as the pending card style.
	##
	## @param next: Selected [CardStyle].
	Function is selectStyle(CardStyle is next){
		selectedStyleEmitter:emit(value: next);
		previewCardEmitter:emit(value: CardDisplayFormatter:fromCard(card: Card(rank: Rank:ACE, suit: Suit:HEARTS), style: next));
	}

	## Updates the pending card style by display [name].
	##
	## @param name: Style name (`Wireframe`, `Black`, `White`, `Metallic`).
	replace Function is selectStyleByName(String is name){
		selectStyle(next: storage:styleFromName(name: name));
	}

	## Emits [next] as the pending starting bankroll when positive.
	##
	## @param next: Bankroll amount in dollars.
	Function is selectAmount(Int is next){
		if { next > 0 } then {
			selectedAmountEmitter:emit(value: next);
		}
	}

	## Parses and applies a starting bankroll string [raw] when positive.
	##
	## @param raw: Numeric text input.
	replace Function is selectAmountText(String is raw){
		local Int is parsed: raw:trim():parseInt(default: 0);
		if { parsed > 0 } then {
			selectedAmountEmitter:emit(value: parsed);
		}
	}

	## Emits [next] as the pending round count when positive.
	##
	## @param next: Number of rounds per match.
	Function is selectRounds(Int is next){
		if { next > 0 } then {
			selectedRoundsEmitter:emit(value: next);
		}
	}

	## Parses and applies a round-count dropdown selection [chosen] when positive.
	##
	## @param chosen: Selected round-count string.
	replace Function is selectRoundsText(String is chosen){
		selectRounds(next: chosen:trim():parseInt(default: 0));
	}

	## Discards pending edits and invokes [onCancel].
	replace Function is cancel(){
		onCancel();
	}

	## Persists pending options to [storage] and invokes [onSave].
	replace Function is save(){
		local CardStyle is style: selectedStyleEmitter:current();
		storage:save(
			style: style,
			startingAmount: selectedAmountEmitter:current(),
			numRounds: selectedRoundsEmitter:current()
		);
		onSave(style);
	}
}
