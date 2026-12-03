#! Package suitshape3d:view
#! App-specific About dialog composed purely from Scrap/Sew widgets bound to `Shape3DViewModel`.

Class is AboutDialog{
	replace [String] is namespace: ['suitshape3d', 'view'];

	merge [[String]] is using: [
		['base', 'sew', [SewNode, HAlign, Center, Column]],
		['base', 'scrap', Dialog],
		['base', 'scrap', 'text', TextScrap],
		['suitshape3d', 'viewmodel', Shape3DViewModel]
	];

	Function of Dialog is build(Shape3DViewModel is vm){
		Dialog(
			title: 'About SuitShape3D',
			open: vm:aboutOpen,
			widthPt: 480.0,
			heightPt: 180.0,
			content: Center(
				child: Column(
					gapPt: 10.0,
					children: Array([
						TextScrap(text: vm:versionText, align: HAlign:CENTER) as SewNode,
						TextScrap(text: vm:descriptionText, align: HAlign:CENTER, wrap: true, muted: true) as SewNode
					])
				)
			)
		)
	}
}
