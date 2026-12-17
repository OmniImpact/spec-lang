#! Package specdraw:view
#! Pure CIMV Welcome dialog displayed over the main window on startup.

## Declarative Welcome dialog hoisted onto [IWelcomeCoordinator].
Class of Dialog is WelcomeDialogView{
	replace [String] is namespace: ['specdraw', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', 'layout', [Center, Column, Node, Padding, Row]],
		['base', 'stitch', [Button, Dialog, Label, Panel]],
		['base', 'wardrobe', ListView],
		['specdraw', 'util', SpecDrawStrings],
		['specdraw', 'coordinator', 'interfaces', IWelcomeCoordinator]
	];

	merge Function is init(IWelcomeCoordinator is coord){
		local String is dlgTitle: SpecDrawStrings:WELCOME_TITLE;
		local Node is body: Padding(
			all: 16.0,
			child: Column(
				gapPt: 12.0,
				children: Array([
					Label(text: SpecDrawStrings:WELCOME_TITLE, bold: true),
					Label(text: SpecDrawStrings:WELCOME_SUBTITLE, muted: true),
					Row(
						gapPt: 10.0,
						children: Array([
							Button(label: SpecDrawStrings:ITEM_NEW, onClick: coord:newDrawing),
							Button(label: SpecDrawStrings:ITEM_OPEN, onClick: coord:requestOpen)
						])
					),
					Label(text: SpecDrawStrings:ITEM_OPEN_RECENT, bold: true),
					Panel(
						widthPt: 440.0,
						heightPt: 170.0,
						paddingPt: 6.0,
						child: Column(
							gapPt: 4.0,
							flexFlags: Array([false, true]),
							children: Array([
								Label(text: SpecDrawStrings:RECENT_EMPTY, muted: true, visible: coord:isRecentEmpty()) as Node,
								ListView(
									itemsEmitter: coord:recentFiles(),
									minWidthPt: 416.0,
									heightPt: 140.0,
									showBorder: false,
									onSelect: coord:openRecentAt
								) as Node
							])
						)
					),
					Center(child: Button(label: SpecDrawStrings:DIALOG_CLOSE, onClick: coord:close))
				])
			)
		);
		(
			title: dlgTitle,
			open: coord:isOpen(),
			widthPt: 480.0,
			heightPt: 380.0,
			hasContent: true,
			content: body
		);
	}
}
