#! Package specwidgets:view
#! Pure CIMV Welcome screen showing New Widget, Open, and Open Recent list.

## Declarative Welcome screen hoisted onto [IWelcomeCoordinator].
Class is WelcomeView{
	replace [String] is namespace: ['specwidgets', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', 'layout', [Center, Column, Node, Padding, Row, ZStack]],
		['base', 'stitch', [Button, Label, Panel]],
		['base', 'wardrobe', ListView],
		['specwidgets', 'util', SpecWidgetsStrings],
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
								Panel(
									widthPt: 440.0,
									heightPt: 200.0,
									paddingPt: 6.0,
									child: Column(
										gapPt: 4.0,
										flexFlags: Array([false, true]),
										children: Array([
											Label(text: SpecWidgetsStrings:RECENT_EMPTY, muted: true, visible: coord:isRecentEmpty()) as Node,
											ListView(
												itemsEmitter: coord:recentFiles(),
												minWidthPt: 416.0,
												heightPt: 170.0,
												showBorder: false,
												onSelect: coord:openRecentAt
											) as Node
										])
									)
								)
							])
						)
					)
				)
			])
		)
	}
}
