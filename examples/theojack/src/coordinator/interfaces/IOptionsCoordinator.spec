#! Package theojack:coordinator:interfaces
#! Interface contract driving [OptionsFrame].

## Cohesive CIMV interface exposing reactive option emitters and save/cancel intents.
Interface is IOptionsCoordinator{
	replace [String] is namespace: ['theojack', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'signal', [EnumEmitter, IntEmitter]],
		['theojack', 'model', CardStyle]
	];

	## Returns the reactive emitter for the pending [CardStyle].
	##
	## @return: Card style emitter.
	Function of EnumEmitter of CardStyle is selectedStyle();

	## Returns the reactive emitter for the pending starting bankroll.
	##
	## @return: Starting amount emitter.
	Function of IntEmitter is selectedAmount();

	## Returns the reactive emitter for the pending round count.
	##
	## @return: Round count emitter.
	Function of IntEmitter is selectedRounds();

	## Updates the pending card style by display [name].
	##
	## @param name: Style name (`Wireframe`, `Black`, `White`, `Metallic`).
	Function is selectStyleByName(String is name);

	## Parses and applies a starting bankroll string [raw] when positive.
	##
	## @param raw: Numeric text input.
	Function is selectAmountText(String is raw);

	## Parses and applies a round-count dropdown selection [chosen] when positive.
	##
	## @param chosen: Selected round-count string.
	Function is selectRoundsText(String is chosen);

	## Discards pending edits and returns to the previous screen.
	Function is cancel();

	## Persists pending options and returns to the previous screen.
	Function is save();
}
