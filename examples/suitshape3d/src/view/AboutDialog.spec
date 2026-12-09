#! Package suitshape3d:view
#! Pure composable About dialog bound to [IShape3DCoordinator].

## Builds the modal About dialog for SuitShape3D.
Class of SuitView is AboutDialog{
	replace [String] is namespace: ['suitshape3d', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', Theme],
		['base', 'stitch', SuitView],
		['base', 'scrap', Dialog],
		['suitshape3d', 'coordinator', 'interfaces', IShape3DCoordinator],
		['suitshape3d', 'util', Shape3DConstants]
	];

	## Constructs the About [Dialog] bound to [coord] and styled with [theme].
	##
	## @param coord: Coordinator interface supplying app metadata and [aboutOpen] emitter.
	## @param theme: Active [Theme].
	## @return: Configured [Dialog] instance.
	held Function of Dialog is build(IShape3DCoordinator is coord, Theme is theme){
		Dialog(
			title: "About {{coord:appName()}}",
			open: coord:aboutOpen(),
			theme: theme,
			widthPt: Shape3DConstants:ABOUT_WIDTH_PT,
			heightPt: Shape3DConstants:ABOUT_HEIGHT_PT,
			content: Padding(
				all: Shape3DConstants:ABOUT_PAD_PT,
				child: Center(
					child: Column(
						gapPt: Shape3DConstants:ABOUT_GAP_PT,
						children: Array([
							Center(child: Label(text: coord:versionLabel(), sizeMultiplier: Shape3DConstants:ABOUT_TITLE_SCALE, bold: true)),
							Center(child: Label(text: coord:appDescription(), wrap: true, maxWidthPt: Shape3DConstants:ABOUT_DESC_MAX_WIDTH_PT, muted: true))
						])
					)
				)
			)
		)
	}
}
