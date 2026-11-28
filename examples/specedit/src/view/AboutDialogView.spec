#! Package specedit:view
#! About dialog showing SpecEdit icon, version, description, and live process stats.

Class of Dialog is AboutDialogView{
	replace [String] is namespace: ['specedit', 'view'];

	replace [[String]] is using: [
		['base', 'struct', Array],
		['base', 'sew', SewNode],
		['base', 'sew', HAlign],
		['base', 'sew', Center],
		['base', 'sew', Column],
		['base', 'scrap', Dialog],
		['base', 'scrap', 'text', TextScrap],
		['base', 'scrap', 'icon', ImageSvg],
		['specedit', 'viewmodel', EditorViewModel],
		['specedit', 'util', SpecEditNumerics],
		['specedit', 'util', SpecEditStrings]
	];

	replace Function is init(EditorViewModel is vm){
		:title: vm:aboutTitle;
		:open: vm:aboutOpen;
		:widthPt: vm:aboutWidthPt;
		:heightPt: vm:aboutHeightPt;
		:onTick: local Function(Int is nowMs){ vm:stepAboutStats(nowMs: nowMs); };
		:content: Center(
			child: Column(
				gapPt: SpecEditNumerics:ABOUT_GAP_PT,
				padPt: SpecEditNumerics:ABOUT_PAD_PT,
				children: Array([
					Center(
						child: ImageSvg(
							svg: vm:icons:appIcon,
							widthPt: SpecEditNumerics:ABOUT_ICON_SIZE_PT,
							heightPt: SpecEditNumerics:ABOUT_ICON_SIZE_PT
						) as SewNode
					) as SewNode,
					TextScrap(content: SpecEditStrings:VERSION_TEXT, align: HAlign:CENTER) as SewNode,
					TextScrap(content: SpecEditStrings:DESCRIPTION_TEXT, align: HAlign:CENTER, wrap: true, muted: true) as SewNode,
					TextScrap(text: vm:processStatsText, align: HAlign:CENTER, muted: true) as SewNode
				])
			)
		);
	}
}
