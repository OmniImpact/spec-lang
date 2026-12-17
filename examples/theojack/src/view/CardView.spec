#! Package theojack:view
#! Playing card widget rendering any [CardDisplay] at 11x7 cells.

Class of Widget is CardView{
	replace [String] is namespace: ['theojack', 'view'];

	merge [[String]] is using: [
		['base', 'signal', EnumEmitter],
		['base', 'theo', [Widget, TheoColor, TheoBuffer, TheoRenderer]],
		['theojack', 'coordinator', 'interfaces', CardDisplay]
	];

	CardDisplay is card: ();

	replace Function is init(CardDisplay | EnumEmitter of CardDisplay is display: CardDisplay()){
		local CardView is selfRef: :;
		match display when [
			CardDisplay: local Function(CardDisplay is d){
				card: d;
			},
			EnumEmitter: local Function(EnumEmitter of CardDisplay is em){
				card: em:current();
				signalBag:track(slot: 'display', emitter: em, collector: em:collect(onEmit: {
					selfRef:setCard(next: em:current());
				}));
			}
		];
	}

	Function is setCard(CardDisplay is next){
		card: next;
		invalidate();
	}

	replace Function of Int is measureWidth(Int is maxW){
		if { 11 > maxW } then { return maxW; }
		return 11;
	}

	replace Function of Int is measureHeight(Int is maxW, Int is maxH){
		if { 7 > maxH } then { return maxH; }
		return 7;
	}

	replace Function is paint(TheoBuffer is buf, TheoRenderer is renderer){
		if { boxW < 11 || boxH < 7 } then { return; }
		local TheoColor is fg: TheoColor:ansi(code: card:fgCode);
		local TheoColor is bg: if({ card:bgCode >= 0 }, { TheoColor:ansi(code: card:bgCode) }, { TheoColor:none() });
		if { bg:isSet() } then {
			buf:fillRect(x: boxX, y: boxY, w: 11, h: 7, fg: fg, bg: bg);
		}
		buf:drawBox(x: boxX, y: boxY, w: 11, h: 7, borderColor: fg, bg: bg, rounded: true);

		if { card:faceDown } then {
			range 1 5 { (Int is ry)
				buf:drawText(x: boxX + 2, y: boxY + ry, text: '░░░░░░░', fg: fg, bg: bg);
			}
			return;
		}

		local String is r: card:rankText;
		local String is s: card:suitText;
		buf:drawText(x: boxX + 2, y: boxY + 1, text: r, fg: fg, bg: bg, bold: true);
		buf:drawText(x: boxX + 5, y: boxY + 3, text: s, fg: fg, bg: bg, bold: true);
		local Int is brX: boxX + 9 - r:length();
		buf:drawText(x: brX, y: boxY + 5, text: r, fg: fg, bg: bg, bold: true);
	}
}
