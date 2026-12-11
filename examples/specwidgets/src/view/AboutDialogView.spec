#! Package specwidgets:view
#! Pure CIMV About dialog bound to [IAboutCoordinator].

## Declarative About dialog for Spectacular Widgets.
Class of Dialog is AboutDialogView{
	replace [String] is namespace: ['specwidgets', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', 'layout', [Center, Column, Padding]],
		['base', 'stitch', [Button, Dialog, Label]],
		['specwidgets', 'util', SpecWidgetsStrings],
		['specwidgets', 'coordinator', 'interfaces', IAboutCoordinator]
	];

	replace Function is init(IAboutCoordinator is coord){
		title: SpecWidgetsStrings:ABOUT_TITLE;
		open: coord:isOpen();
		widthPt: 380.0;
		heightPt: 220.0;
		hasContent: true;
		content: Center(
			child: Padding(
				all: 16.0,
				child: Column(
					gapPt: 12.0,
					children: Array([
						Label(text: SpecWidgetsStrings:APP_TITLE, bold: true),
						Label(text: SpecWidgetsStrings:ABOUT_BODY, wrap: true, muted: true),
						Center(child: Button(label: SpecWidgetsStrings:DIALOG_OK, onClick: coord:close))
					])
				)
			)
		);
	}
}
