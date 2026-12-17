#! Package theojack:util
#! Stateless formatter mapping [Card] and [CardStyle] models into pure [CardDisplay] DTOs.

## Converts domain [Card] models into [CardDisplay] DTOs for coordinator emitters.
Class is CardDisplayFormatter{
	replace [String] is namespace: ['theojack', 'util'];

	merge [[String]] is using: [
		['theojack', 'coordinator', 'interfaces', CardDisplay],
		['theojack', 'model', [Card, CardStyle]]
	];

	## Maps [card], [style], and [faceDown] into a pure [CardDisplay].
	held Function of CardDisplay is fromCard(Card is card, CardStyle is style, Boolean is faceDown: false){
		local Boolean is red: card:isRed();
		local Int is fg: CardDisplayFormatter:resolveFg(style: style, red: red);
		local Int is bg: CardDisplayFormatter:resolveBg(style: style, red: red);
		CardDisplay(
			rankText: card:rank:value(),
			suitText: card:suit:value(),
			faceDown: faceDown,
			fgCode: fg,
			bgCode: bg
		);
	}

	## Maps a list of [cards] with [style] and optional [hideSecond] into `[CardDisplay]`.
	held Function of [CardDisplay] is fromHand([Card] is cards, CardStyle is style, Boolean is hideSecond: false){
		local [CardDisplay] is out: [];
		local Int is idx: 0;
		each cards { (Card is c)
			out:push(item: CardDisplayFormatter:fromCard(card: c, style: style, faceDown: hideSecond && idx == 1));
			idx++;
		}
		out;
	}

	local held Function of Int is resolveBg(CardStyle is style, Boolean is red){
		local Int is out: -1;
		match style when [
			CardStyle:BLACK: { out: 16; },
			CardStyle:WHITE: { out: 255; },
			CardStyle:METALLIC: { out: if({ red }, { 94 }, { 240 }); },
			CardStyle:WIREFRAME: { out: -1; }
		];
		out;
	}

	local held Function of Int is resolveFg(CardStyle is style, Boolean is red){
		local Int is out: if({ red }, { 196 }, { 255 });
		match style when [
			CardStyle:WHITE: { out: if({ red }, { 160 }, { 16 }); },
			CardStyle:METALLIC: { out: if({ red }, { 220 }, { 252 }); },
			CardStyle:BLACK: { out: if({ red }, { 196 }, { 255 }); },
			CardStyle:WIREFRAME: { out: if({ red }, { 196 }, { 255 }); }
		];
		out;
	}
}
