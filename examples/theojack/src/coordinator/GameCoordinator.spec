#! Package theojack:coordinator
#! Coordinator for the TheoJack gameplay screen: wraps [BlackjackGame] state, formatting, and round/match actions.

## Implements [IGameCoordinator] using reactive emitters with zero View references.
Class of IGameCoordinator is GameCoordinator{
	replace [String] is namespace: ['theojack', 'coordinator'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, ListEmitter, TextEmitter]],
		['theojack', 'coordinator', 'interfaces', [CardDisplay, IGameCoordinator]],
		['theojack', 'model', [BlackjackGame, CardStyle, GamePhase]],
		['theojack', 'util', [CardDisplayFormatter, HomeStrings]]
	];

	BlackjackGame is game: ();
	CardStyle is activeCardStyle: CardStyle:WIREFRAME;
	Function() is onHome: {};

	local ListEmitter of CardDisplay is dealerHandEm: ();
	local ListEmitter of CardDisplay is playerHandEm: ();
	local BoolEmitter is bettingEm: (initial: true);
	local BoolEmitter is playingEm: (initial: false);
	local BoolEmitter is canDoubleEm: (initial: false);
	local BoolEmitter is resultOpenEm: (initial: false);
	local TextEmitter is roundTextEm: (initial: '');
	local TextEmitter is bankrollTextEm: (initial: '');
	local TextEmitter is betTextEm: (initial: '');
	local TextEmitter is dealerScoreTextEm: (initial: '');
	local TextEmitter is playerScoreTextEm: (initial: '');
	local TextEmitter is resultTitleEm: (initial: '');
	local TextEmitter is resultMessageEm: (initial: '');
	local TextEmitter is resultButtonLabelEm: (initial: '');

	## Initializes a new Blackjack match coordinator.
	replace Function is init(
		Int is startingAmount: 500,
		Int is maxRounds: 10,
		CardStyle is cardStyle: CardStyle:WIREFRAME,
		Function() is onHome: {}
	){
		game: BlackjackGame(startingAmount: startingAmount, maxRounds: maxRounds);
		activeCardStyle: cardStyle;
		:onHome: onHome;
		publishState();
	}

	local Function is publishState(){
		local Boolean is isBet: game:phase == GamePhase:BETTING;
		local Boolean is isRes: game:phase == GamePhase:ROUND_OVER || game:phase == GamePhase:MATCH_OVER;
		bettingEm:emit(value: isBet);
		playingEm:emit(value: !isBet);
		canDoubleEm:emit(value: !isBet && game:canDouble());
		resultOpenEm:emit(value: isRes);
		roundTextEm:emit(value: "Round {{game:currentRound}} / {{game:maxRounds}}");
		bankrollTextEm:emit(value: "Bankroll: \${{game:bankroll}}");
		betTextEm:emit(value: "Bet: \${{game:currentBet}}");

		if { game:dealerHand:count() == 0 } then {
			dealerScoreTextEm:emit(value: 'Waiting for deal...');
		} else {
			if { shouldHideDealerHole() } then {
				dealerScoreTextEm:emit(value: 'Score: ?');
			} else {
				dealerScoreTextEm:emit(value: "Score: {{game:dealerHand:score()}}");
			}
		}

		if { game:playerHand:count() == 0 } then {
			playerScoreTextEm:emit(value: 'Place your bet and deal.');
		} else {
			playerScoreTextEm:emit(value: "Score: {{game:playerHand:score()}}");
		}

		if { game:phase == GamePhase:MATCH_OVER } then {
			resultTitleEm:emit(value: ' Match Over ');
			resultMessageEm:emit(value: "Finished {{game:currentRound}} round(s). Final bankroll: \${{game:bankroll}}");
			resultButtonLabelEm:emit(value: HomeStrings:ACTION_PLAY_AGAIN);
		} else {
			resultTitleEm:emit(value: game:outcomeTitle);
			resultMessageEm:emit(value: game:outcomeMessage);
			if { game:isMatchFinished() } then {
				resultButtonLabelEm:emit(value: HomeStrings:ACTION_SEE_RESULTS);
			} else {
				resultButtonLabelEm:emit(value: HomeStrings:ACTION_NEXT_ROUND);
			}
		}

		dealerHandEm:emit(value: CardDisplayFormatter:fromHand(cards: game:dealerHand:cards, style: activeCardStyle, hideSecond: shouldHideDealerHole()));
		playerHandEm:emit(value: CardDisplayFormatter:fromHand(cards: game:playerHand:cards, style: activeCardStyle, hideSecond: false));
	}

	Function of Boolean is shouldHideDealerHole(){ game:phase == GamePhase:PLAYER_TURN }

	replace Function of ListEmitter of CardDisplay is dealerHand(){ dealerHandEm }
	replace Function of ListEmitter of CardDisplay is playerHand(){ playerHandEm }
	replace Function of BoolEmitter is betting(){ bettingEm }
	replace Function of BoolEmitter is playing(){ playingEm }
	replace Function of BoolEmitter is canDouble(){ canDoubleEm }
	replace Function of BoolEmitter is resultOpen(){ resultOpenEm }
	replace Function of TextEmitter is roundText(){ roundTextEm }
	replace Function of TextEmitter is bankrollText(){ bankrollTextEm }
	replace Function of TextEmitter is betText(){ betTextEm }
	replace Function of TextEmitter is dealerScoreText(){ dealerScoreTextEm }
	replace Function of TextEmitter is playerScoreText(){ playerScoreTextEm }
	replace Function of TextEmitter is resultTitle(){ resultTitleEm }
	replace Function of TextEmitter is resultMessage(){ resultMessageEm }
	replace Function of TextEmitter is resultButtonLabel(){ resultButtonLabelEm }

	## Adjusts the current bet by [delta] and publishes updated state.
	Function is adjustBet(Int is delta){
		game:adjustBet(delta: delta);
		publishState();
	}

	replace Function is betDown(){ adjustBet(delta: -10); }
	replace Function is betUp(){ adjustBet(delta: 10); }
	replace Function is deal(){ game:deal(); publishState(); }
	replace Function is hit(){ game:hit(); publishState(); }
	replace Function is stand(){ game:stand(); publishState(); }
	replace Function is doubleDown(){ game:doubleDown(); publishState(); }

	replace Function is advanceFromResult(){
		if { game:phase == GamePhase:MATCH_OVER } then {
			game:resetMatch();
		} else {
			game:nextRound();
		}
		publishState();
	}

	replace Function is goHome(){ onHome(); }

	## Handles a gameplay screen key event; returns `true` if consumed.
	replace Function of Boolean is handleKey(Boolean is isEsc){
		if { isEsc } then {
			goHome();
			return true;
		}
		false;
	}
}
