#! Package suitshowcase:view
#! Pure composable About dialog showing Suit2 Showcase icon, version, description, live process stats, and an OK button.

Class of SuitView is AboutDialogView{
	replace [String] is namespace: ['suitshowcase', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', Theme],
		['base', 'stitch', SuitView],
		['base', 'scrap', Dialog],
		['suitshowcase', 'util', [ShowcaseIcons, ShowcaseStrings]],
		['suitshowcase', 'viewmodel', AboutViewModel]
	];

	held Function of Dialog is build(AboutViewModel is vm, Theme is theme){
		Dialog(
			title: 'About ' . ShowcaseStrings:APP_TITLE,
			open: vm:open,
			theme: theme,
			widthPt: 0.0,
			heightPt: 0.0,
			minWidthPt: 340.0,
			minHeightPt: 220.0,
			content: Padding(
				all: 20.0,
				child: Column(
					gapPt: 10.0,
					flexFlags: Array([false, false, false, true, false]),
					children: Array([
						Center(
							child: ImageSvg(
								svg: ShowcaseIcons:APP_ICON_SVG,
								widthPt: 64.0,
								heightPt: 64.0
							)
						),
						Center(
							child: Label(text: ShowcaseStrings:APP_TITLE . ' v0.1.0', sizeMultiplier: 1.15, bold: true)
						),
						Center(
							child: Label(
								text: 'Suit2 3-layer multi-threaded showcase with Fabric materials, procedural fills, FocusNav, and offscreen Vulkan 3D.',
								wrap: true,
								maxWidthPt: 360.0,
								muted: true
							)
						),
						Center(child: Label(text: vm:processStatsText, muted: true)),
						Row(
							children: Array([
								Node(),
								Button(
									label: 'OK',
									selected: true,
									padXPt: 18.0,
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
