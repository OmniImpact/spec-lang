#! Package specedit:view
#! About dialog showing SpecEdit icon, version, description, and live process stats.

Class of Dialog is AboutDialogView{
	replace [String] is namespace: ['specedit', 'view'];

	merge [[String]] is using: [
		['base', 'suit', 'layout', [Column, Center, Padding]],
		['base', 'scrap', Dialog],
		['base', 'stitch', [Label, ImageSvg]],
		['specedit', 'viewmodel', AboutViewModel],
		['specedit', 'util', EditorIcons],
		['specedit', 'util', SpecEditNumerics],
		['specedit', 'util', SpecEditStrings]
	];

	replace Function is init(AboutViewModel is vm, EditorIcons is icons){
		:title: vm:title;
		:open: vm:open;
		:widthPt: vm:widthPt;
		:heightPt: vm:heightPt;
		:hasContent: true;
		:onTick: local Function(Int is nowMs){ vm:stepStats(nowMs: nowMs); };
		:content: Center(
			child: Padding(
				all: SpecEditNumerics:ABOUT_PAD_PT,
				child: Column(
					gapPt: SpecEditNumerics:ABOUT_GAP_PT,
					children: Array([
						Center(
							child: ImageSvg(
								svg: icons:appIcon,
								widthPt: SpecEditNumerics:ABOUT_ICON_SIZE_PT,
								heightPt: SpecEditNumerics:ABOUT_ICON_SIZE_PT
							)
						),
						Center(child: Label(text: SpecEditStrings:VERSION_TEXT, bold: true)),
						Center(child: Label(text: SpecEditStrings:DESCRIPTION_TEXT, wrap: true, muted: true)),
						Center(child: Label(text: vm:processStatsText, muted: true))
					])
				)
			)
		);
	}
}
