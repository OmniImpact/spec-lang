#! Package theojack
#! Composition root for TheoJack: wires TheoApp, coordinators, and CIMV frames.

## Entry point and screen-stack router for the TheoJack Blackjack TUI.
Class is TheoJack{
	replace [String] is namespace: ['theojack'];

	merge [[String]] is using: [
		['base', 'cli', Cli],
		['base', 'theo', [Frame, TheoApp, TheoScreen]],
		['base', 'struct', Map],
		['theojack', 'coordinator', [GameCoordinator, HomeCoordinator, OptionsCoordinator, RulesCoordinator]],
		['theojack', 'model', CardStyle],
		['theojack', 'util', [OptionsStorage, RulesLoader]],
		['theojack', 'view', [GameFrame, HomeFrame, OptionsFrame, RulesFrame]]
	];

	local TheoApp is app: ();
	local OptionsStorage is storage: ();
	local HomeCoordinator is homeCoord: ();
	local TheoScreen is screen: (root: Frame());

	## Pushes the Blackjack gameplay screen onto [screen].
	local Function is openPlay(){
		local GameCoordinator is gCoord: (
			startingAmount: storage:startingAmount,
			maxRounds: storage:numRounds,
			cardStyle: homeCoord:cardStyle():current(),
			onHome: popScreen
		);
		screen:push(frame: GameFrame(coord: gCoord));
	}

	## Pushes the Rules screen onto [screen].
	local Function is openRules(){
		local RulesCoordinator is rCoord: (
			loader: RulesLoader(),
			cardStyle: homeCoord:cardStyle():current(),
			onDone: popScreen
		);
		screen:push(frame: RulesFrame(coord: rCoord));
	}

	## Pushes the Options screen onto [screen].
	local Function is openOptions(){
		local OptionsCoordinator is oCoord: (
			storage: storage,
			initialStyle: homeCoord:cardStyle():current(),
			initialAmount: storage:startingAmount,
			initialRounds: storage:numRounds,
			onCancel: popScreen,
			onSave: onOptionsSaved
		);
		screen:push(frame: OptionsFrame(coord: oCoord));
	}

	## Applies the saved [CardStyle] and pops the Options screen.
	##
	## @param saved: Persisted [CardStyle] from [OptionsCoordinator].
	local Function is onOptionsSaved(CardStyle is saved){
		homeCoord:setCardStyle(next: saved);
		popScreen();
	}

	## Pops the top frame from [screen].
	local Function is popScreen(){
		screen:pop();
	}

	## Parses CLI flags, initializes coordinators and frames, and runs [TheoApp].
	##
	## @param args: Raw process argument map (parsed via [Cli]).
	replace Function is init(Map of String is args){
		Cli():parseOrExit();
		homeCoord: HomeCoordinator(
			initialStyle: storage:cardStyle,
			onOpenPlay: openPlay,
			onOpenRules: openRules,
			onOpenOptions: openOptions,
			onQuit: app:quit
		);
		screen: TheoScreen(root: HomeFrame(coord: homeCoord));
		app:run(screen: screen);
	}
}
