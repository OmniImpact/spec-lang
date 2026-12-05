#! Package suitshowcase:view
#! Pure composable About dialog showing Suit2 Showcase icon, version, description, live process stats, and an OK button.

Class of SuitView is AboutDialogView{
	replace [String] is namespace: ['suitshowcase', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', Theme],
		['base', 'stitch', SuitView],
		['base', 'scrap', Dialog],
		['suitshowcase', 'util', [ShowcaseIcons, ShowcaseNumerics, ShowcaseStrings]],
		['suitshowcase', 'viewmodel', AboutViewModel]
	];

	held Function of Dialog is build(AboutViewModel is vm, Theme is theme){
		Dialog(
			title: ShowcaseStrings:ABOUT_TITLE_PREFIX . ShowcaseStrings:APP_TITLE,
			open: vm:open,
			theme: theme,
			widthPt: 0.0,
			heightPt: 0.0,
			minWidthPt: ShowcaseNumerics:ABOUT_MIN_WIDTH_PT,
			minHeightPt: ShowcaseNumerics:ABOUT_MIN_HEIGHT_PT,
			content: Padding(
				all: ShowcaseNumerics:ABOUT_PAD_PT,
				child: Column(
					gapPt: ShowcaseNumerics:ABOUT_GAP_PT,
					flexFlags: Array([false, false, false, true, false]),
					children: Array([
						Center(
							child: ImageSvg(
								svg: ShowcaseIcons:APP_ICON_SVG,
								widthPt: ShowcaseNumerics:ABOUT_ICON_SIZE_PT,
								heightPt: ShowcaseNumerics:ABOUT_ICON_SIZE_PT
							)
						),
						Center(
							child: Label(text: "{{ShowcaseStrings:APP_TITLE}} {{ShowcaseStrings:APP_VERSION}}", sizeMultiplier: ShowcaseNumerics:ABOUT_TITLE_MULT, bold: true)
						),
						Center(
							child: Label(
								text: ShowcaseStrings:ABOUT_DESCRIPTION,
								wrap: true,
								maxWidthPt: ShowcaseNumerics:ABOUT_DESC_MAX_WIDTH_PT,
								muted: true
							)
						),
						Center(child: Label(text: vm:processStatsText, muted: true)),
						Row(
							children: Array([
								Node(),
								Button(
									label: ShowcaseStrings:BTN_OK,
									selected: true,
									padXPt: ShowcaseNumerics:ABOUT_OK_PAD_X_PT,
									onClick: { vm:requestClose(); }
								)
							]),
							flexFlags: Array([true, false])
						)
					])
				)
			),
			onTick: local Function(Int is nowMs){
				vm:stepStats(nowMs: nowMs);
			}
		)
	}
}
