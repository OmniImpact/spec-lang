#! Package specdraw:view
#! Pure CIMV Welcome dialog displayed over the main window on startup.

## Declarative Welcome dialog hoisted onto [IWelcomeCoordinator].
Class of Dialog is WelcomeDialogView{
	replace [String] is namespace: ['specdraw', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', 'layout', Node],
		['base', 'stitch', Dialog],
		['base', 'wardrobe', [RecentAction, RecentDocumentsView]],
		['specdraw', 'util', SpecDrawStrings],
		['specdraw', 'coordinator', 'interfaces', IWelcomeCoordinator]
	];

	merge Function is init(IWelcomeCoordinator is coord){
		local Node is body: RecentDocumentsView(
			framed: false,
			widthPt: 460.0,
			heightPt: 380.0,
			paddingPt: 20.0,
			recentHeader: SpecDrawStrings:ITEM_OPEN_RECENT,
			emptyText: SpecDrawStrings:RECENT_EMPTY,
			stringListEmitter: coord:recentFiles(),
			hasStringListEmitter: true,
			onSelect: coord:openRecentAt,
			onRemove: coord:removeRecentAt,
			actions: Array([
				RecentAction(label: SpecDrawStrings:ITEM_NEW, primary: true, onClick: coord:newDrawing),
				RecentAction(label: SpecDrawStrings:ITEM_OPEN, onClick: coord:requestOpen),
				RecentAction(label: SpecDrawStrings:DIALOG_CLOSE, onClick: coord:close)
			])
		) as Node;
		(
			title: SpecDrawStrings:WELCOME_TITLE,
			open: coord:isOpen(),
			widthPt: 480.0,
			heightPt: 420.0,
			hasContent: true,
			content: body
		);
	}
}
