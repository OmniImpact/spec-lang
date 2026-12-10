#! Package theojack:coordinator:interfaces
#! Interface contract driving [GameFrame] and [HandView].

## Cohesive CIMV interface exposing reactive Blackjack emitters, card hand queries, and round/betting intents.
Interface is IGameCoordinator{
	replace [String] is namespace: ['theojack', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, IntEmitter, TextEmitter]],
		['theojack', 'model', [Card, CardStyle]]
	];

	## Returns the active [CardStyle] for rendering cards.
	Function of CardStyle is cardStyle();

	## Returns the dealer's current cards.
	Function of [Card] is dealerCards();

	## Returns the player's current cards.
	Function of [Card] is playerCards();

	## Returns `true` while the dealer's hole card should remain face-down.
	Function of Boolean is shouldHideDealerHole();

	## Monotonic revision emitter incremented whenever card hands or visibility change.
	Function of IntEmitter is handVersion();

	## Reactive flag: `true` during the betting phase before cards are dealt.
	Function of BoolEmitter is betting();

	## Reactive flag: `true` during the player's turn after cards are dealt.
	Function of BoolEmitter is playing();

	## Reactive flag: `true` when Double Down is permitted on the current hand.
	Function of BoolEmitter is canDouble();

	## Reactive flag: `true` when the round-over or match-over overlay should be open.
	Function of BoolEmitter is resultOpen();

	## Reactive formatted round counter (`Round X / Y`).
	Function of TextEmitter is roundText();

	## Reactive formatted bankroll string (`Bankroll: $N`).
	Function of TextEmitter is bankrollText();

	## Reactive formatted current bet string (`Bet: $N`).
	Function of TextEmitter is betText();

	## Reactive dealer score label (hidden while hole card is face-down).
	Function of TextEmitter is dealerScoreText();

	## Reactive player score label.
	Function of TextEmitter is playerScoreText();

	## Reactive title for the round/match result overlay.
	Function of TextEmitter is resultTitle();

	## Reactive body message for the round/match result overlay.
	Function of TextEmitter is resultMessage();

	## Reactive primary action button label on the result overlay.
	Function of TextEmitter is resultButtonLabel();

	## Decreases the current bet by one step ($10).
	Function is betDown();

	## Increases the current bet by one step ($10).
	Function is betUp();

	## Deals the current round.
	Function is deal();

	## Draws one card for the player.
	Function is hit();

	## Stands and resolves the dealer's turn.
	Function is stand();

	## Doubles the bet, draws one card, and stands.
	Function is doubleDown();

	## Advances from the round/match result overlay.
	Function is advanceFromResult();

	## Returns to the home screen.
	Function is goHome();
}
