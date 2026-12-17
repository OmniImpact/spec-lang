#! specunit: suite

Class of SpecUnitTest is TestTheoJack{
	replace [String] is namespace: ['theojack', 'tests'];

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'theo', [TheoBuffer, TheoRenderer, TheoScreen, KeyEvent, KeyKind, MouseEvent, MouseKind, FocusTarget, ShortcutKey]],
		['base', 'sys', [as File(), as Process()]],
		['theojack', 'model', [BlackjackGame, Card, CardStyle, GamePhase, Hand, Rank, Suit]],
		['theojack', 'util', [CardDisplayFormatter, OptionsStorage, RulesLoader]],
		['theojack', 'coordinator', [GameCoordinator, HomeCoordinator, OptionsCoordinator, RulesCoordinator]],
		['theojack', 'coordinator', 'interfaces', CardDisplay],
		['theojack', 'view', [CardView, GameFrame, HomeFrame, OptionsFrame, RulesFrame]]
	];

	replace [Str] is testGroup: ['examples', 'theojack'];
	replace TestScope is testScope: TestScope:BEHAVIOR;

	Function is testHomeScreenCenteredAndEqualWidth(){
		local Boolean is quitCalled: false;
		local Boolean is rulesOpened: false;
		local Boolean is optionsOpened: false;
		local HomeCoordinator is coord: (
			onOpenRules: { rulesOpened: true; },
			onOpenOptions: { optionsOpened: true; },
			onQuit: { quitCalled: true; }
		);
		local HomeFrame is home: (coord: coord);
		local [FocusTarget] is fts: [home:playFocus, home:rulesFocus, home:optionsFocus, home:aboutFocus, home:quitFocus, home:aboutCloseFocus];
		times fts:length() { (Int is i)
			fts:get(index: i):bindOwner(handler: local Function(Any is target){
				times fts:length() { (Int is j)
					fts:get(index: j):focused: j == i;
				}
			});
		}
		local TheoBuffer is buf: (width: 80, height: 24);
		local TheoRenderer is ren: ();

		home:layout(x: 0, y: 0, w: 80, h: 24);
		home:paint(buf: buf, renderer: ren);

		Assert:areEqualInt(11, home:heroCard:measureWidth(maxW: 80));
		Assert:areEqualInt(7, home:heroCard:boxH);
		Assert:areEqualString('H', buf:cellAt(x: 38, y: 0):ch);

		# Play -> Rules -> Options -> About
		Assert:isTrue(home:playFocus:focused);
		Assert:isTrue(home:handleKey(event: KeyEvent(kind: KeyKind:DOWN)));
		Assert:isTrue(home:rulesFocus:focused);
		Assert:isTrue(home:handleKey(event: KeyEvent(kind: KeyKind:ENTER)));
		Assert:isTrue(rulesOpened);

		Assert:isTrue(home:handleKey(event: KeyEvent(kind: KeyKind:DOWN)));
		Assert:isTrue(home:optionsFocus:focused);
		Assert:isTrue(home:handleKey(event: KeyEvent(kind: KeyKind:ENTER)));
		Assert:isTrue(optionsOpened);

		# Down to About, Enter opens the About Overlay
		Assert:isTrue(home:handleKey(event: KeyEvent(kind: KeyKind:DOWN)));
		Assert:isTrue(home:aboutFocus:focused);
		Assert:isTrue(home:handleKey(event: KeyEvent(kind: KeyKind:ENTER)));
		Assert:isTrue(home:isAboutOpen());
		Assert:isTrue(home:aboutCloseFocus:focused);

		# While About overlay is open, 'q' is blocked from reaching HomeFrame:onKey
		Assert:isTrue(home:handleKey(event: KeyEvent(kind: KeyKind:CHAR, key: 'q')));
		Assert:isFalse(quitCalled);

		# Esc closes About overlay and restores focus to About button
		Assert:isTrue(home:handleKey(event: KeyEvent(kind: KeyKind:ESC)));
		Assert:isFalse(home:isAboutOpen());
		Assert:isTrue(home:aboutFocus:focused);

		# 'q' triggers Quit from HomeFrame
		Assert:isTrue(home:handleKey(event: KeyEvent(kind: KeyKind:CHAR, key: 'q')));
		Assert:isTrue(quitCalled);

		# ShortcutKey wrapper matches modifier + key cleanly
		local ShortcutKey is sk: ShortcutKey:ctrl(key: 's');
		Assert:isTrue(sk:matches(event: KeyEvent(kind: KeyKind:CHAR, key: 's', ctrl: true)));
		Assert:isFalse(sk:matches(event: KeyEvent(kind: KeyKind:CHAR, key: 's', ctrl: false)));
		Assert:areEqualString('Ctrl+S', sk:displayText());
	}

	Function is testCardRenderingAndOptionsPersistence(){
		local OptionsStorage is defaultStorage: ();
		Assert:isTrue(defaultStorage:filePath:endsWith(suffix: '/theojack/options.json'));

		local String is tmpPath: "/tmp/theojack_opts_{{getPid()}}.json";
		if { fileExists(path: tmpPath) } then { fileRemove(path: tmpPath); }
		local OptionsStorage is storage: (filePath: tmpPath);
		Assert:isTrue(storage:loadCardStyle() == CardStyle:WIREFRAME);

		local HomeCoordinator is hCoord: ();
		local HomeFrame is home: (coord: hCoord);
		local TheoScreen is scr: (root: home);
		local OptionsCoordinator is oCoord: (
			storage: storage,
			initialStyle: hCoord:cardStyle():current(),
			initialAmount: storage:startingAmount,
			initialRounds: storage:numRounds,
			onCancel: { scr:pop(); },
			onSave: local Function(CardStyle is saved){
				hCoord:setCardStyle(next: saved);
				scr:pop();
			}
		);
		local OptionsFrame is opts: (coord: oCoord);
		scr:push(frame: opts);
		Assert:areEqualInt(2, scr:stack:length());

		# Open Card Style dropdown via Enter, move down to Metallic, Enter selects it
		opts:layout(x: 0, y: 0, w: 80, h: 24);
		opts:styleFocus:focused: true;
		Assert:isTrue(opts:handleKey(event: KeyEvent(kind: KeyKind:ENTER)));
		Assert:isTrue(opts:hasOpenOverlay());
		Assert:isTrue(opts:handleKey(event: KeyEvent(kind: KeyKind:DOWN)));
		Assert:isTrue(opts:handleKey(event: KeyEvent(kind: KeyKind:DOWN)));
		Assert:isTrue(opts:handleKey(event: KeyEvent(kind: KeyKind:DOWN)));
		Assert:isTrue(opts:handleKey(event: KeyEvent(kind: KeyKind:ENTER)));
		Assert:isFalse(opts:hasOpenOverlay());
		Assert:isTrue(oCoord:selectedStyleName() == 'Metallic');
		local CardDisplay is expectedPreview: CardDisplayFormatter:fromCard(card: Card(rank: Rank:ACE, suit: Suit:HEARTS), style: CardStyle:METALLIC);
		Assert:areEqualInt(expectedPreview:fgCode, opts:previewCard:card:fgCode);
		Assert:areEqualInt(expectedPreview:bgCode, opts:previewCard:card:bgCode);

		oCoord:selectAmountText(raw: '1250');
		oCoord:selectRounds(next: 20);
		local TheoBuffer is buf: (width: 80, height: 24);
		local TheoRenderer is ren: ();
		opts:layout(x: 0, y: 0, w: 80, h: 24);
		opts:paint(buf: buf, renderer: ren);

		# Save persists JSON, pops back, and updates HomeFrame card style
		oCoord:save();
		Assert:areEqualInt(1, scr:stack:length());
		Assert:isTrue(hCoord:cardStyle():current() == CardStyle:METALLIC);
		local CardDisplay is expectedHero: CardDisplayFormatter:fromCard(card: hCoord:heroCardValue, style: CardStyle:METALLIC);
		Assert:areEqualInt(expectedHero:fgCode, home:heroCard:card:fgCode);
		Assert:areEqualInt(expectedHero:bgCode, home:heroCard:card:bgCode);
		Assert:isTrue(storage:loadCardStyle() == CardStyle:METALLIC);
		Assert:areEqualInt(1250, storage:startingAmount);
		Assert:areEqualInt(20, storage:numRounds);

		# Card 10 of Diamonds renders without shifting border
		local CardView is tenDia: (display: CardDisplayFormatter:fromCard(card: Card(rank: Rank:TEN, suit: Suit:DIAMONDS), style: CardStyle:BLACK));
		tenDia:layout(x: 0, y: 0, w: 11, h: 7);
		buf:clear();
		tenDia:paint(buf: buf, renderer: ren);
		Assert:areEqualString('╭', buf:cellAt(x: 0, y: 0):ch);
		Assert:areEqualString('1', buf:cellAt(x: 2, y: 1):ch);
		Assert:areEqualString('0', buf:cellAt(x: 3, y: 1):ch);
		Assert:areEqualString('♦', buf:cellAt(x: 5, y: 3):ch);
		Assert:areEqualString('╮', buf:cellAt(x: 10, y: 0):ch);

		fileRemove(path: tmpPath);
	}

	Function is testRulesScreenLoadsJsonAndScrolls(){
		local HomeFrame is home: (coord: HomeCoordinator());
		local TheoScreen is scr: (root: home);
		local RulesCoordinator is rCoord: (
			loader: RulesLoader(),
			cardStyle: CardStyle:METALLIC,
			onDone: { scr:pop(); }
		);
		local RulesFrame is rules: (coord: rCoord);
		scr:push(frame: rules);
		Assert:areEqualInt(2, scr:stack:length());

		local TheoBuffer is buf: (width: 80, height: 20);
		local TheoRenderer is ren: ();
		rules:layout(x: 0, y: 0, w: 80, h: 20);
		rules:paint(buf: buf, renderer: ren);

		# Scrollbar sits flush against top (y=1) and right (x=78) inner border
		Assert:areEqualString('▐', buf:cellAt(x: 78, y: 1):ch);
		Assert:areEqualString('▐', buf:cellAt(x: 78, y: 15):ch);

		# Scroll down inside RulesFrame, then press 'd' (Done) to pop back
		Assert:isTrue(rules:handleKey(event: KeyEvent(kind: KeyKind:DOWN)));
		Assert:isTrue(rules:handleKey(event: KeyEvent(kind: KeyKind:CHAR, key: 'd')));
		Assert:areEqualInt(1, scr:stack:length());
	}

	Function is testMatchEndsWithSummaryThenResets(){
		local GameCoordinator is gCoord: (startingAmount: 500, maxRounds: 1);
		gCoord:deal();
		if { gCoord:game:phase == GamePhase:PLAYER_TURN } then {
			gCoord:stand();
		}
		Assert:isTrue(gCoord:game:phase == GamePhase:ROUND_OVER);
		Assert:areEqualString('See Results', gCoord:resultButtonLabel():current());

		gCoord:advanceFromResult();
		Assert:isTrue(gCoord:game:phase == GamePhase:MATCH_OVER);
		Assert:isTrue(gCoord:resultOpen():current());
		Assert:areEqualString(' Match Over ', gCoord:resultTitle():current());
		Assert:areEqualString('Play Again', gCoord:resultButtonLabel():current());

		gCoord:advanceFromResult();
		Assert:isTrue(gCoord:game:phase == GamePhase:BETTING);
		Assert:areEqualInt(1, gCoord:game:currentRound);
		Assert:areEqualInt(500, gCoord:game:bankroll);
	}

	Function is testDeckReshufflesBetweenRoundsNotMidRound(){
		local BlackjackGame is game: (startingAmount: 100000, maxRounds: 1000);
		times 40 { (Int is roundIdx)
			game:deal();
			if { game:phase == GamePhase:PLAYER_TURN } then {
				game:stand();
			}
			Assert:isTrue(game:phase == GamePhase:ROUND_OVER);
			local [String] is labels: [];
			times game:playerHand:count() { (Int is pi)
				labels:push(item: game:playerHand:cards:get(index: pi):label());
			}
			times game:dealerHand:count() { (Int is di)
				labels:push(item: game:dealerHand:cards:get(index: di):label());
			}
			times labels:length() { (Int is a)
				local Int is b: a + 1;
				while { b < labels:length() } {
					Assert:isFalse(labels:get(index: a) == labels:get(index: b));
					b++;
				}
			}
			game:nextRound();
		}
	}

	Function is testGamePlayDealStandAndWinLoseOverlay(){
		local Hand is h: ();
		h:add(card: Card(rank: Rank:ACE, suit: Suit:SPADES));
		h:add(card: Card(rank: Rank:KING, suit: Suit:HEARTS));
		Assert:areEqualInt(21, h:score());
		Assert:isTrue(h:isBlackjack());
		h:add(card: Card(rank: Rank:FIVE, suit: Suit:CLUBS));
		Assert:areEqualInt(16, h:score());

		local HomeFrame is home: (coord: HomeCoordinator());
		local TheoScreen is scr: (root: home);
		local GameCoordinator is gCoord: (
			startingAmount: 500,
			maxRounds: 5,
			cardStyle: CardStyle:BLACK,
			onHome: { scr:pop(); }
		);
		local GameFrame is gf: (coord: gCoord);
		scr:push(frame: gf);
		local TheoBuffer is buf: (width: 80, height: 24);
		local TheoRenderer is ren: ();
		gf:layout(x: 0, y: 0, w: 80, h: 24);
		gf:paint(buf: buf, renderer: ren);

		# Verify Dealer title on right edge (x=79) and Player title on left edge (x=0)
		local Boolean is foundDealerR: false;
		range 3 10 { (Int is ry)
			if { buf:cellAt(x: 79, y: ry):ch == 'D' } then { foundDealerR: true; }
		}
		Assert:isTrue(foundDealerR);

		local Boolean is foundPlayerL: false;
		range 11 18 { (Int is ry)
			if { buf:cellAt(x: 0, y: ry):ch == 'P' } then { foundPlayerL: true; }
		}
		Assert:isTrue(foundPlayerL);

		# Hover over -$10 button (at x=2..10, y=20..22) -> shows non-blocking tooltip above it
		Assert:isTrue(gf:handleMouse(event: MouseEvent(kind: MouseKind:MOVE, x: 4, y: 21)));
		Assert:isTrue(gf:hasOpenOverlay());
		Assert:isFalse(gf:hasBlockingOverlay());

		# Moving mouse away hides the tooltip
		Assert:isTrue(gf:handleMouse(event: MouseEvent(kind: MouseKind:MOVE, x: 0, y: 0)));
		Assert:isFalse(gf:hasOpenOverlay());

		# Hover again and click -$10 while tooltip is open (non-blocking)
		Assert:isTrue(gf:handleMouse(event: MouseEvent(kind: MouseKind:MOVE, x: 4, y: 21)));
		Assert:isTrue(gf:hasOpenOverlay());
		Assert:isTrue(gf:handleMouse(event: MouseEvent(kind: MouseKind:PRESS, button: 0, x: 4, y: 21)));

		# Bet +10 -> 20, Deal -> either PLAYER_TURN or immediate ROUND_OVER (Blackjack)
		gCoord:betUp();
		Assert:areEqualInt(20, gCoord:game:currentBet);
		gCoord:deal();
		if { gCoord:game:phase == GamePhase:PLAYER_TURN } then {
			gCoord:stand();
		}
		Assert:isTrue(gCoord:game:phase == GamePhase:ROUND_OVER);
		Assert:isTrue(gf:hasOpenOverlay());

		gf:layout(x: 0, y: 0, w: 80, h: 24);
		gf:paint(buf: buf, renderer: ren);
	}
}
