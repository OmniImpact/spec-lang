#! Package specdocbrowser:view
#! Pure declarative view for compact sidebar search cards and detailed Search Results tab cards.

Class is SearchCardView{
	replace [String] is namespace: ['specdocbrowser', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', 'layout', [Node, Align, Column]],
		['base', 'scrap', [Button, Icon, Label, Panel, SectionH]],
		['specdocbrowser', 'model', SearchHit]
	];

	## Builds a compact search result card for the left sidebar with kind icon, title, and snippet.
	Function of Node is compact(SearchHit is hit, Function is onOpenHit){
		local Icon is kindIcon: Icon(
			svg: hit:iconSvg,
			sizePt: 14.0,
			muted: true
		);
		local Button is titleBtn: Button(
			label: hit:title,
			compact: true,
			expand: true,
			padXPt: 6.0,
			padYPt: 2.0,
			onClick: {
				onOpenHit(hit);
			}
		);
		titleBtn:tooltip: hit:subtitle;

		local SectionH is headerRow: SectionH(
			children: Array([kindIcon as Node, titleBtn as Node]),
			flexFlags: Array([false, true]),
			gapPt: 6.0
		);

		local Array of Node is kids: Array([headerRow as Node]);
		if({ hit:snippet != '' }, {
			kids:add(item: Label(
				text: hit:snippet,
				sizeMultiplier: 0.84,
				muted: true,
				wrap: true
			) as Node);
		});

		return Panel(
			child: Column(gapPt: 3.0, crossAlign: Align:STRETCH, children: kids),
			paddingPt: 6.0
		) as Node;
	}

	## Builds a detailed search result card for a dedicated Search Results tab.
	Function of Node is full(SearchHit is hit, Function is onOpenHit){
		local Icon is kindIcon: Icon(
			svg: hit:iconSvg,
			sizePt: 16.0
		);
		local Button is titleBtn: Button(
			label: hit:title,
			compact: true,
			padXPt: 10.0,
			padYPt: 3.0,
			onClick: {
				onOpenHit(hit);
			}
		);
		local Label is subLbl: Label(
			text: hit:subtitle,
			sizeMultiplier: 0.88,
			muted: true,
			wrap: true
		);

		local SectionH is headerRow: SectionH(
			children: Array([kindIcon as Node, titleBtn as Node, subLbl as Node]),
			flexFlags: Array([false, false, true]),
			gapPt: 8.0
		);

		local Array of Node is kids: Array([headerRow as Node]);
		if({ hit:fullSnippet != '' }, {
			kids:add(item: Label(
				text: hit:fullSnippet,
				sizeMultiplier: 0.94,
				wrap: true
			) as Node);
		});

		return Panel(
			child: Column(gapPt: 6.0, crossAlign: Align:STRETCH, children: kids),
			paddingPt: 10.0
		) as Node;
	}
}
