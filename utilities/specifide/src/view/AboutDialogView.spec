#! Package specifide:view
#! Pure declarative About dialog for `specifide`.

## About dialog displaying application icon, title, and description.
Class of Dialog is AboutDialogView{
	replace [String] is namespace: ['specifide', 'view'];

	merge [[String]] is using: [
		['base', 'suit', 'layout', [Align, Column, Center, Node]],
		['base', 'scrap', ImageSvg],
		['base', 'stitch', [Dialog, Label]],
		['specifide', 'coordinator', 'interfaces', IIdeCoordinator],
		['specifide', 'util', [IdeConstants, IdeIcons]]
	];

	## Initializes [AboutDialogView] bound to [coord].
	merge Function is init(IIdeCoordinator is coord){
		local Node is body: Column(
			gapPt: 8.0,
			crossAlign: Align:CENTER,
			children: Array([
				Center(
					child: ImageSvg(
						svg: IdeIcons:shared:appIcon,
						widthPt: 48.0,
						heightPt: 48.0
					)
				) as Node,
				Center(
					child: Label(text: IdeConstants:APP_TITLE, sizeMultiplier: 1.3, bold: true)
				) as Node,
				Center(
					child: Label(text: IdeConstants:APP_SUBTITLE, muted: true)
				) as Node
			])
		) as Node;
		(
			title: "About {{IdeConstants:APP_TITLE}}",
			open: coord:aboutOpen(),
			widthPt: 360.0,
			heightPt: 220.0,
			hasContent: true,
			content: body,
			onClose: coord:closeAbout
		);
	}
}
