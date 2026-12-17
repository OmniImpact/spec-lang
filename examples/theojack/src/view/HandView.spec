#! Package theojack:view
#! Fractal CIMV widget rendering a Blackjack card hand reactively from an [Emitter] of [CardDisplay].

## Renders a horizontal list of [CardDisplay] DTOs reactively.
Class of Widget is HandView{
	replace [String] is namespace: ['theojack', 'view'];

	merge [[String]] is using: [
		['base', 'signal', ListEmitter],
		['base', 'theo', '*'],
		['theojack', 'coordinator', 'interfaces', CardDisplay],
		['theojack', 'view', CardView]
	];

	ListEmitter of CardDisplay is hand: ();
	Int is gap: 2;

	## Initializes a reactive [HandView] bound to [hand].
	replace Function is init(ListEmitter of CardDisplay is hand, Int is gap: 2){
		:hand: hand;
		:gap: gap;
		trackBinding(slot: 'hand', emitter: hand, collector: hand:collect(onEmit: {
			invalidate();
		}));
	}

	replace Function of Int is measureWidth(Int is maxW){
		local Int is n: hand:current():length();
		if { n == 0 } then { return 0; }
		local Int is w: (n * 11) + ((n - 1) * gap);
		if { w > maxW } then { return maxW; }
		return w;
	}

	replace Function of Int is measureHeight(Int is maxW, Int is maxH){
		if { hand:current():length() == 0 } then { return 0; }
		if { 7 > maxH } then { return maxH; }
		return 7;
	}

	replace Function is paint(TheoBuffer is buf, TheoRenderer is renderer){
		local Int is curX: boxX;
		each hand:current() { (CardDisplay is card)
			local CardView is cv: (display: card);
			cv:applyTheme(theme: activeTheme);
			cv:layout(x: curX, y: boxY, w: 11, h: 7);
			cv:paint(buf: buf, renderer: renderer);
			curX: curX + 11 + gap;
		}
	}
}
