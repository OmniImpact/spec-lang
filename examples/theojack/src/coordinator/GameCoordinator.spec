#! Package theojack:coordinator
#! Coordinator for the TheoJack gameplay screen: wraps [BlackjackGame] state, formatting, and round/match actions.

## Implements [IGameCoordinator] to drive [GameFrame].
Class of IGameCoordinator is GameCoordinator{
	replace [String] is namespace: ['theojack', 'coordinator'];

	merge [[String]] is using: [
		['theojack', 'coordinator', 'interfaces', IGameCoordinator],
		['theojack', 'model', [BlackjackGame, Card, CardStyle, GamePhase]],
		['theojack', 'util', HomeStrings]
	];

	BlackjackGame is game: ();
	CardStyle is activeCardStyle: CardStyle:WIREFRAME;
	Function() is onStateChanged: local Function(){};
	Function() is onHome: local Function(){};

	## Initializes a new Blackjack match coordinator.
	##
	## @param startingAmount: Initial player bankroll in dollars.
	## @param maxRounds: Maximum number of rounds in the match.
	## @param cardStyle: Active [CardStyle] for rendering cards.
	## @param onHome: Navigation callback invoked when returning to the home screen.
	replace Function is init(
		Int is startingAmount: 500,
		Int is maxRounds: 10,
		CardStyle is cardStyle: CardStyle:WIREFRAME,
		Function() is onHome: local Function(){}
	){
		game: BlackjackGame(startingAmount: startingAmount, maxRounds: maxRounds);
		activeCardStyle: cardStyle;
		:onHome: onHome;
	}

	## Registers [handler] to be invoked whenever game state changes.
	##
	## @param handler: Zero-argument refresh callback.
	replace Function is bindOnStateChanged(Function() is handler){
		onStateChanged: handler;
	}

	## Returns the active [CardStyle] for rendering cards.
	##
	## @return: Active [CardStyle].
	replace Function of CardStyle is cardStyle(){ activeCardStyle }

	## Returns the dealer's current cards.
	##
	## @return: List of dealer [Card]s.
	replace Function of [Card] is dealerCards(){ game:dealerHand:cards }

	## Returns the player's current cards.
	##
	## @return: List of player [Card]s.
	replace Function of [Card] is playerCards(){ game:playerHand:cards }

	## Adjusts the current bet by [delta] and notifies listeners.
	##
	## @param delta: Dollar amount to add or subtract.
	Function is adjustBet(Int is delta){
		game:adjustBet(delta: delta);
		onStateChanged();
	}

	## Decreases the current bet by $10.
	replace Function is betDown(){
		adjustBet(delta: -10);
	}

	## Increases the current bet by $10.
	replace Function is betUp(){
		adjustBet(delta: 10);
	}

	## Deals the current round and notifies listeners.
	replace Function is deal(){
		game:deal();
		onStateChanged();
	}

	## Draws one card for the player and notifies listeners.
	replace Function is hit(){
		game:hit();
		onStateChanged();
	}

	## Stands and resolves the dealer's turn, notifying listeners.
	replace Function is stand(){
		game:stand();
		onStateChanged();
	}

	## Doubles the bet, draws one card, stands, and notifies listeners.
	replace Function is doubleDown(){
		game:doubleDown();
		onStateChanged();
	}

	## Advances from the round-over or match-over result overlay.
	replace Function is advanceFromResult(){
		if { game:phase == GamePhase:MATCH_OVER } then {
			game:resetMatch();
		} else {
			game:nextRound();
		}
		onStateChanged();
	}

	## Navigates back to the home screen.
	replace Function is goHome(){
		onHome();
	}

	## Returns `true` during the betting phase.
	##
	## @return: Betting-phase flag.
	replace Function of Boolean is isBetting(){ game:phase == GamePhase:BETTING }

	## Returns `true` when the round-over or match-over overlay should be visible.
	##
	## @return: Result-overlay flag.
	replace Function of Boolean is isResultShown(){ game:phase == GamePhase:ROUND_OVER || game:phase == GamePhase:MATCH_OVER }

	## Returns `true` while the dealer's hole card should remain face-down.
	##
	## @return: Hole-card hidden flag.
	replace Function of Boolean is shouldHideDealerHole(){ game:phase == GamePhase:PLAYER_TURN }

	## Returns `true` when Double Down is permitted on the current hand.
	##
	## @return: Double-down availability flag.
	replace Function of Boolean is canDouble(){ game:canDouble() }

	## Returns the formatted round counter (`Round X / Y`).
	##
	## @return: Round status string.
	replace Function of String is roundText(){ "Round {{game:currentRound}} / {{game:maxRounds}}" }

	## Returns the formatted bankroll string (`Bankroll: $N`).
	##
	## @return: Bankroll status string.
	replace Function of String is bankrollText(){ "Bankroll: \${{game:bankroll}}" }

	## Returns the formatted current bet string (`Bet: $N`).
	##
	## @return: Bet status string.
	replace Function of String is betText(){ "Bet: \${{game:currentBet}}" }

	## Returns the dealer's score label (hidden while hole card is face-down).
	##
	## @return: Dealer score string.
	replace Function of String is dealerScoreText(){
		if { game:dealerHand:count() == 0 } then { return 'Waiting for deal...'; }
		if { shouldHideDealerHole() } then { return 'Score: ?'; }
		return "Score: {{game:dealerHand:score()}}";
	}

	## Returns the player's score label.
	##
	## @return: Player score string.
	replace Function of String is playerScoreText(){
		if { game:playerHand:count() == 0 } then { return 'Place your bet and deal.'; }
		return "Score: {{game:playerHand:score()}}";
	}

	## Returns the title for the round/match result overlay.
	##
	## @return: Outcome title string.
	replace Function of String is resultTitle(){
		if { game:phase == GamePhase:MATCH_OVER } then { return ' Match Over '; }
		return game:outcomeTitle;
	}

	## Returns the body message for the round/match result overlay.
	##
	## @return: Outcome message string.
	replace Function of String is resultMessage(){
		if { game:phase == GamePhase:MATCH_OVER } then {
			return "Finished {{game:currentRound}} round(s). Final bankroll: \${{game:bankroll}}";
		}
		return game:outcomeMessage;
	}

	## Returns the primary action button label on the result overlay.
	##
	## @return: Action label (`Next Round`, `See Results`, or `Play Again`).
	replace Function of String is resultButtonLabel(){
		if { game:phase == GamePhase:MATCH_OVER } then {
			return HomeStrings:ACTION_PLAY_AGAIN;
		}
		if { game:isMatchFinished() } then {
			return HomeStrings:ACTION_SEE_RESULTS;
		}
		return HomeStrings:ACTION_NEXT_ROUND;
	}
}
