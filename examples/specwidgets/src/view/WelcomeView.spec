#! Package specwidgets:view
#! Pure CIMV Welcome screen showing New Widget, Open, and Open Recent list.

## Declarative Welcome screen hoisted onto [IWelcomeCoordinator].
Class is WelcomeView{
	replace [String] is namespace: ['specwidgets', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', 'layout', [Center, Node, ZStack]],
		['base', 'stitch', Panel],
		['base', 'wardrobe', [RecentAction, RecentDocumentsView]],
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
					child: RecentDocumentsView(
						recentHeader: SpecWidgetsStrings:ITEM_OPEN_RECENT,
						emptyText: SpecWidgetsStrings:RECENT_EMPTY,
						stringListEmitter: coord:recentFiles(),
						hasStringListEmitter: true,
						onSelect: coord:openRecentAt,
						onRemove: coord:removeRecentAt,
						actions: Array([
							RecentAction(label: SpecWidgetsStrings:ITEM_NEW, primary: true, onClick: coord:newWidget),
							RecentAction(label: SpecWidgetsStrings:ITEM_OPEN, onClick: coord:requestOpen)
						])
					) as Node
				)
			])
		)
	}
}
