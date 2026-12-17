#! Package theojack:coordinator
#! Coordinator for the TheoJack options screen: holds pending option values and coordinates save/cancel persistence.

## Implements [IOptionsCoordinator] to drive [OptionsFrame].
Class of IOptionsCoordinator is OptionsCoordinator{
	replace [String] is namespace: ['theojack', 'coordinator'];

	merge [[String]] is using: [
		['base', 'signal', [EnumEmitter, IntEmitter]],
		['theojack', 'coordinator', InMemoryOptionsStore],
		['theojack', 'coordinator', 'interfaces', [IOptionsCoordinator, IOptionsStore]],
		['theojack', 'model', CardStyle]
	];

	IOptionsStore is storage: InMemoryOptionsStore();
	EnumEmitter of CardStyle is selectedStyleEmitter: (initial: CardStyle:WIREFRAME);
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
		selectedAmountEmitter: IntEmitter(initial: initialAmount);
		selectedRoundsEmitter: IntEmitter(initial: initialRounds);
		:onCancel: onCancel;
		:onSave: onSave;
	}

	## Returns the reactive emitter for the pending [CardStyle].
	##
	## @return: Card style emitter.
	replace Function of EnumEmitter of CardStyle is selectedStyle(){ selectedStyleEmitter }

	## Returns the reactive emitter for the pending starting bankroll.
	##
	## @return: Starting amount emitter.
	replace Function of IntEmitter is selectedAmount(){ selectedAmountEmitter }

	## Returns the reactive emitter for the pending round count.
	##
	## @return: Round count emitter.
	replace Function of IntEmitter is selectedRounds(){ selectedRoundsEmitter }

	## Emits [next] as the pending card style.
	##
	## @param next: Selected [CardStyle].
	Function is selectStyle(CardStyle is next){
		selectedStyleEmitter:emit(value: next);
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
