#! Package theojack:coordinator:interfaces
#! Interface contract driving [OptionsFrame].

## Cohesive CIMV interface exposing reactive option emitters and save/cancel intents.
Interface is IOptionsCoordinator{
	replace [String] is namespace: ['theojack', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'signal', EnumEmitter],
		['theojack', 'coordinator', 'interfaces', CardDisplay]
	];

	## Returns the reactive preview [CardDisplay] emitter.
	Function of EnumEmitter of CardDisplay is previewCard();

	## Returns the available card style option labels.
	Function of [String] is styleOptions();

	## Returns the currently selected card style label.
	Function of String is selectedStyleName();

	## Returns the currently selected starting bankroll as text.
	Function of String is selectedAmountText();

	## Returns the available round-count option labels.
	Function of [String] is roundOptions();

	## Returns the currently selected round count as text.
	Function of String is selectedRoundsText();

	## Handles an options screen key event; returns `true` if consumed.
	Function of Boolean is handleKey(Boolean is isEsc);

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
