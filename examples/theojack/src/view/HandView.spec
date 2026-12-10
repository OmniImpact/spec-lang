#! Package theojack:view
#! Fractal CIMV widget rendering a Blackjack card hand reactively from [IGameCoordinator].

## Renders either the dealer's or player's [Card] list horizontally without requiring parent [Frame:rebuild].
Class of Widget is HandView{
	replace [String] is namespace: ['theojack', 'view'];

	merge [[String]] is using: [
		['base', 'theo', '*'],
		['theojack', 'coordinator', 'interfaces', IGameCoordinator],
		['theojack', 'model', [Card, CardStyle]],
		['theojack', 'view', CardView]
	];

	IGameCoordinator is coord;
	Boolean is isDealer: false;
	Int is gap: 2;

	## Initializes a reactive [HandView] bound to [coord] for dealer ([isDealer]=true) or player.
	replace Function is init(IGameCoordinator is coord, Boolean is isDealer: false, Int is gap: 2){
		:coord: coord;
		:isDealer: isDealer;
		:gap: gap;
		trackBinding(slot: 'handVersion', emitter: coord:handVersion(), collector: coord:handVersion():collect(onEmit: {
			invalidate();
		}));
	}

	local Function of [Card] is currentCards(){
		if { isDealer } then { return coord:dealerCards(); }
		return coord:playerCards();
	}

	replace Function of Int is measureWidth(Int is maxW){
		local Int is n: currentCards():length();
		if { n == 0 } then { return 0; }
		local Int is w: (n * 11) + ((n - 1) * gap);
		if { w > maxW } then { return maxW; }
		return w;
	}

	replace Function of Int is measureHeight(Int is maxW, Int is maxH){
		if { currentCards():length() == 0 } then { return 0; }
		if { 7 > maxH } then { return maxH; }
		return 7;
	}

	replace Function is paint(TheoBuffer is buf, TheoRenderer is renderer){
		local [Card] is cards: currentCards();
		local Boolean is hideSecond: isDealer && coord:shouldHideDealerHole();
		local CardStyle is style: coord:cardStyle();
		local Int is curX: boxX;
		times cards:length() { (Int is i)
			local CardView is cv: (
				card: cards:get(index: i),
				style: style,
				faceDown: hideSecond && i == 1
			);
			cv:applyTheme(theme: activeTheme);
			cv:layout(x: curX, y: boxY, w: 11, h: 7);
			cv:paint(buf: buf, renderer: renderer);
			curX: curX + 11 + gap;
		}
	}
}
