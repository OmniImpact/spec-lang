#! Package specdocbrowser:view
#! Pure view rendering a full-tab list of detailed [SearchHit] cards.

Class is SearchResultsTabView{
	replace [String] is namespace: ['specdocbrowser', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', 'layout', [Node, Align, Column]],
		['base', 'scrap', [Label, Line, ScrollView]],
		['specdocbrowser', 'model', SearchHit],
		['specdocbrowser', 'util', BrowserStrings],
		['specdocbrowser', 'view', SearchCardView]
	];

	SearchCardView is cardView: SearchCardView();

	## Builds a scrollable page showing detailed search results for [query].
	Function of Node is build(
		String is query,
		Array of SearchHit is hits,
		Function is onOpenHit
	){
		local Array of Node is kids: Array([
			Label(
				text: BrowserStrings:formatSearchTabHeader(query: query, count: hits:length()),
				sizeMultiplier: 1.35,
				bold: true,
				wrap: true
			) as Node,
			Line(orientation: Line:HORIZONTAL, thicknessPt: 1.0) as Node
		]);

		if({ hits:length() == 0 }, {
			kids:add(item: Label(text: BrowserStrings:NO_SEARCH_RESULTS_TAB, muted: true) as Node);
		}, {
			local Int is i: 0;
			while({ i < hits:length() }, {
				kids:add(item: :cardView:full(
					hit: hits:get(index: i),
					onOpenHit: onOpenHit
				));
				i: i + 1;
			});
		});

		local Column is col: Column(
			gapPt: 10.0,
			crossAlign: Align:STRETCH,
			children: kids
		);
		col:setPaddingPt(all: 16.0);

		return ScrollView(
			child: col,
			showEndCaps: true,
			showJumpButtons: true
		) as Node;
	}
}
