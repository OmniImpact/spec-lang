#! Package specedit:view
#! About dialog showing SpecEdit icon, version, description, and live process stats.

Class of Dialog is AboutDialogView{
	replace [String] is namespace: ['specedit', 'view'];

	merge [[String]] is using: [
		['base', 'sew', HAlign],
		['base', 'sew', Center],
		['base', 'scrap', 'text', TextScrap],
		['base', 'scrap', 'icon', ImageSvg],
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
			child: Column(
				gapPt: SpecEditNumerics:ABOUT_GAP_PT,
				padPt: SpecEditNumerics:ABOUT_PAD_PT,
				children: Array([
					Center(
						child: ImageSvg(
							svg: icons:appIcon,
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
