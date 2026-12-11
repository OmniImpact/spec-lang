#! Package specwidgets:view
#! Pure CIMV Welcome screen showing New Widget, Open, and Open Recent list.

## Declarative Welcome screen hoisted onto [IWelcomeCoordinator].
Class is WelcomeView{
	replace [String] is namespace: ['specwidgets', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', 'layout', [Center, Column, Node, Padding, Row, ZStack]],
		['base', 'stitch', [Button, Label, Panel, ScrollView]],
		['specwidgets', 'util', [SpecWidgetsConsts, SpecWidgetsStrings]],
		['specwidgets', 'coordinator', 'interfaces', IWelcomeCoordinator]
	];

	## Builds the Welcome screen bound to [coord].
	Function of Node is build(IWelcomeCoordinator is coord){
		ZStack(
			visible: coord:isWelcomeVisible(),
			children: Array([
				Panel(),
				Center(
					child: Padding(
						all: 24.0,
						child: Column(
							gapPt: 14.0,
							children: Array([
								Label(text: SpecWidgetsStrings:APP_TITLE, bold: true),
								Label(text: SpecWidgetsStrings:WELCOME_SUBTITLE, muted: true),
								Row(
									gapPt: 10.0,
									children: Array([
										Button(label: SpecWidgetsStrings:ITEM_NEW, onClick: coord:newWidget),
										Button(label: SpecWidgetsStrings:ITEM_OPEN, onClick: coord:requestOpen)
									])
								),
								Label(text: SpecWidgetsStrings:ITEM_OPEN_RECENT, bold: true),
								buildRecentList(coord: coord)
							])
						)
					)
				)
			])
		)
	}

	local Function of Node is buildRecentList(IWelcomeCoordinator is coord){
		local Array of Node is rows: Array();
		rows:add(item: Label(text: SpecWidgetsStrings:RECENT_EMPTY, muted: true, visible: coord:isRecentEmpty()) as Node);
		local Int is i: 0;
		while { i < SpecWidgetsConsts:MAX_RECENT_FILES } {
			local Int is capIdx: i;
			rows:add(item: Row(
				visible: coord:recentSlotVisible(index: capIdx),
				gapPt: 4.0,
				flexFlags: Array([true, false]),
				children: Array([
					Button(
						label: coord:recentSlotLabel(index: capIdx),
						compact: true,
						expand: true,
						onClick: local Function(){ coord:openRecentAt(index: capIdx); }
					),
					Button(
						label: 'X',
						compact: true,
						onClick: local Function(){ coord:removeRecentAt(index: capIdx); }
					)
				])
			));
			i: i + 1;
		}
		return Panel(
			widthPt: 440.0,
			heightPt: 200.0,
			paddingPt: 6.0,
			child: ScrollView(
				compact: true,
				child: Column(
					gapPt: 4.0,
					children: rows
				)
			)
		);
	}
}
