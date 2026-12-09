#! Package theojack:view
#! Options screen for TheoJack: pure CIMV view bound to [IOptionsCoordinator].

## Renders card style, bankroll, and round-count controls via [IOptionsCoordinator].
Class of Frame is OptionsFrame{
	replace [String] is namespace: ['theojack', 'view'];

	merge [[String]] is using: [
		['base', 'theo', '*'],
		['theojack', 'coordinator', 'interfaces', IOptionsCoordinator],
		['theojack', 'model', [Card, CardStyle, Rank, Suit]],
		['theojack', 'util', HomeStrings],
		['theojack', 'view', CardView]
	];

	IOptionsCoordinator is coord;
	CardView is previewCard: (card: Card(rank: Rank:ACE, suit: Suit:HEARTS));
	FocusTarget is styleFocus: (initial: true);
	FocusTarget is amountFocus: ();
	FocusTarget is roundsFocus: ();
	FocusTarget is cancelFocus: ();
	FocusTarget is saveFocus: ();

	## Initializes the options screen with its hoisted [IOptionsCoordinator] interface.
	##
	## @param coord: Options coordinator contract.
	replace Function is init(IOptionsCoordinator is coord){
		:coord: coord;
		previewCard: CardView(
			card: Card(rank: Rank:ACE, suit: Suit:HEARTS),
			style: coord:selectedStyle():current()
		);
		coord:selectedStyle():collect(onEmit: syncPreviewCard);
	}

	## Updates [previewCard] style when [coord:selectedStyle] changes.
	local Function is syncPreviewCard(){
		previewCard:setStyle(next: coord:selectedStyle():current());
		invalidate();
	}

	## Handles `Esc` key presses to cancel and return home.
	##
	## @param event: Incoming key event.
	## @return: `true` if handled.
	replace Function of Boolean is onKey(KeyEvent is event){
		if { event:isEsc() } then {
			coord:cancel();
			return true;
		}
		return false;
	}

	## Builds the card style dropdown row.
	##
	## @return: Card style row [Widget].
	local Function of Widget is cardStyleRow(){
		return Row(
			gap: 2,
			align: RowAlign:CENTER,
			children: Array([
				TextLine(value: HomeStrings:OPTION_CARD_STYLE, bold: true, width: 16),
				Dropdown(
					host: :,
					options: [
						CardStyle:WIREFRAME:value(),
						CardStyle:BLACK:value(),
						CardStyle:WHITE:value(),
						CardStyle:METALLIC:value()
					],
					selected: coord:selectedStyle():current():value(),
					width: 15,
					focusTarget: styleFocus,
					onSelect: coord:selectStyleByName
				)
			])
		);
	}

	## Builds the starting bankroll input row.
	##
	## @return: Starting amount row [Widget].
	local Function of Widget is startingAmountRow(){
		return Row(
			gap: 2,
			align: RowAlign:CENTER,
			children: Array([
				TextLine(value: HomeStrings:OPTION_STARTING_AMOUNT, bold: true, width: 16),
				Surface(
					background: activeTheme:buttonBg,
					width: 15,
					padX: 1,
					child: Row(
						gap: 0,
						children: Array([
							TextLine(value: '$', bold: true),
							TextInput(
								value: coord:selectedAmount():current() as String,
								placeholder: '500',
								width: 12,
								focusTarget: amountFocus,
								onChange: coord:selectAmountText
							)
						])
					)
				)
			])
		);
	}

	## Builds the rounds-per-match dropdown row.
	##
	## @return: Rounds row [Widget].
	local Function of Widget is roundsRow(){
		return Row(
			gap: 2,
			align: RowAlign:CENTER,
			children: Array([
				TextLine(value: HomeStrings:OPTION_NUM_ROUNDS, bold: true, width: 16),
				Dropdown(
					host: :,
					options: ['5', '10', '20', '50'],
					selected: coord:selectedRounds():current() as String,
					width: 15,
					focusTarget: roundsFocus,
					onSelect: coord:selectRoundsText
				)
			])
		);
	}

	## Builds the main options form panel with live card preview.
	##
	## @return: Options body [Widget].
	local Function of Widget is optionsBody(){
		return Panel(
			border: true,
			padX: 2,
			padY: 1,
			topTitle: HomeStrings:OPTIONS_TITLE,
			topTitleAlign: TitleAlign:CENTER,
			child: Col(
				gap: 1,
				children: Array([
					cardStyleRow(),
					startingAmountRow(),
					roundsRow(),
					Spacer(weight: 1.0),
					Row(children: Array([Spacer(weight: 1.0), previewCard, Spacer(weight: 1.0)]))
				])
			)
		);
	}

	## Builds the footer bar with Cancel and Save buttons.
	##
	## @return: Footer bar [Widget].
	local Function of Widget is footerBar(){
		return Panel(
			border: true,
			padX: 1,
			padY: 0,
			child: Row(
				arrowFocus: true,
				children: Array([
					Button(
						label: HomeStrings:LABEL_CANCEL,
						shortcut: ShortcutKey:ctrl(key: 'c'),
						focusTarget: cancelFocus,
						onClick: coord:cancel
					),
					Spacer(weight: 1.0),
					Button(
						label: HomeStrings:LABEL_SAVE,
						shortcut: ShortcutKey:ctrl(key: 's'),
						focusTarget: saveFocus,
						onClick: coord:save
					)
				])
			)
		);
	}

	## Builds the options screen widget tree.
	##
	## @return: Root [Widget] tree.
	replace Function of Widget is ui(){
		Grid(
			orientation: Orientation:VERTICAL,
			panes: Array([
				Grid:weight(weight: 1.0, child: optionsBody()),
				Grid:fixed(size: 3, child: footerBar())
			])
		);
	}
}
