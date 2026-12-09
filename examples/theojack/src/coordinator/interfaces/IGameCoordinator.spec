#! Package theojack:coordinator:interfaces
#! Interface contract driving [GameFrame].

## Cohesive CIMV interface exposing Blackjack hands, scores, phase flags, and round/betting intents.
Interface is IGameCoordinator{
	replace [String] is namespace: ['theojack', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['theojack', 'model', [Card, CardStyle]]
	];

	## Registers [handler] to be invoked whenever game state changes.
	##
	## @param handler: Zero-argument refresh callback.
	Function is bindOnStateChanged(Function() is handler);

	## Returns the active [CardStyle] for rendering cards.
	##
	## @return: Active [CardStyle].
	Function of CardStyle is cardStyle();

	## Returns the dealer's current cards.
	##
	## @return: List of dealer [Card]s.
	Function of [Card] is dealerCards();

	## Returns the player's current cards.
	##
	## @return: List of player [Card]s.
	Function of [Card] is playerCards();

	## Returns `true` during the betting phase before cards are dealt.
	##
	## @return: Betting-phase flag.
	Function of Boolean is isBetting();

	## Returns `true` when the round-over or match-over overlay should be visible.
	##
	## @return: Result-overlay flag.
	Function of Boolean is isResultShown();

	## Returns `true` while the dealer's hole card should remain face-down.
	##
	## @return: Hole-card hidden flag.
	Function of Boolean is shouldHideDealerHole();

	## Returns `true` when Double Down is permitted on the current hand.
	##
	## @return: Double-down availability flag.
	Function of Boolean is canDouble();

	## Returns the formatted round counter (`Round X / Y`).
	##
	## @return: Round status string.
	Function of String is roundText();

	## Returns the formatted bankroll string (`Bankroll: $N`).
	##
	## @return: Bankroll status string.
	Function of String is bankrollText();

	## Returns the formatted current bet string (`Bet: $N`).
	##
	## @return: Bet status string.
	Function of String is betText();

	## Returns the dealer's score label (hidden while hole card is face-down).
	##
	## @return: Dealer score string.
	Function of String is dealerScoreText();

	## Returns the player's score label.
	##
	## @return: Player score string.
	Function of String is playerScoreText();

	## Returns the title for the round/match result overlay.
	##
	## @return: Outcome title string.
	Function of String is resultTitle();

	## Returns the body message for the round/match result overlay.
	##
	## @return: Outcome message string.
	Function of String is resultMessage();

	## Returns the primary action button label on the result overlay.
	##
	## @return: Action label (`Next Round`, `See Results`, or `Play Again`).
	Function of String is resultButtonLabel();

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
