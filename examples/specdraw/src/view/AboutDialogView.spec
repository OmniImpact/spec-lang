#! Package specdraw:view
#! Pure CIMV About dialog bound to [IAboutCoordinator].

## Declarative About dialog for SpecDraw.
Class of Dialog is AboutDialogView{
	replace [String] is namespace: ['specdraw', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', 'layout', [Center, Column, Node, Padding]],
		['base', 'stitch', [Button, Dialog, Label]],
		['specdraw', 'util', SpecDrawStrings],
		['specdraw', 'coordinator', 'interfaces', IAboutCoordinator]
	];

	merge Function is init(IAboutCoordinator is coord){
		local String is dlgTitle: SpecDrawStrings:ABOUT_TITLE;
		local Node is body: Center(
			child: Padding(
				all: 16.0,
				child: Column(
					gapPt: 12.0,
					children: Array([
						Label(text: SpecDrawStrings:APP_TITLE, bold: true),
						Label(text: SpecDrawStrings:ABOUT_BODY, wrap: true, muted: true),
						Center(child: Button(label: SpecDrawStrings:DIALOG_OK, onClick: coord:close))
					])
				)
			)
		);
		(
			title: dlgTitle,
			open: coord:isOpen(),
			widthPt: 380.0,
			heightPt: 220.0,
			hasContent: true,
			content: body
		);
	}
}
