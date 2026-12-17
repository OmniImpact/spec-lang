#! Package specedit:view
#! Pure CIMV About dialog driven by [IAboutCoordinator].

Class of Dialog is AboutDialogView{
	replace [String] is namespace: ['specedit', 'view'];

	merge [[String]] is using: [
		['base', 'suit', 'layout', [Column, Center, Node, Padding]],
		['base', 'stitch', [Dialog, Label, ImageSvg]],
		['specedit', 'coordinator', 'interfaces', IAboutCoordinator],
		['specedit', 'util', [EditorIcon, EditorIcons, SpecEditNumerics, SpecEditStrings]]
	];

	merge Function is init(IAboutCoordinator is coord){
		local Node is body: Center(
			child: Padding(
				all: SpecEditNumerics:ABOUT_PAD_PT,
				child: Column(
					gapPt: SpecEditNumerics:ABOUT_GAP_PT,
					children: Array([
						Center(
							child: ImageSvg(
								svg: EditorIcons:get(icon: EditorIcon:APP_ICON),
								widthPt: SpecEditNumerics:ABOUT_ICON_SIZE_PT,
								heightPt: SpecEditNumerics:ABOUT_ICON_SIZE_PT
							)
						),
						Center(child: Label(text: SpecEditStrings:VERSION_TEXT, bold: true)),
						Center(child: Label(text: SpecEditStrings:DESCRIPTION_TEXT, wrap: true, muted: true)),
						Center(child: Label(text: coord:getProcessStatsText(), muted: true))
					])
				)
			)
		);
		(
			title: coord:getTitle(),
			open: coord:getOpen(),
			widthPt: coord:getWidthPt(),
			heightPt: coord:getHeightPt(),
			hasContent: true,
			onTick: coord:stepStats,
			content: body
		);
	}
}
