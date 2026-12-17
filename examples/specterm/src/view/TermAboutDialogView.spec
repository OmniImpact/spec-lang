#! Package specterm:view
#! Pure composable About dialog for [SpecTerm] bound to [ISpecTermCoordinator].

Class of SuitView is TermAboutDialogView{
	replace [String] is namespace: ['specterm', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', Theme],
		['base', 'stitch', SuitView],
		['base', 'scrap', [Dialog, ImageSvg]],
		['specterm', 'coordinator', 'interfaces', ISpecTermCoordinator],
		['specterm', 'util', [TermIcons, TermStrings]]
	];

	## Builds the About [Dialog] bound to [coord] and [theme].
	held Function of Dialog is build(ISpecTermCoordinator is coord, Theme is theme){
		local Button is okBtn: (
			label: TermStrings:BTN_OK,
			selected: true,
			padXPt: 18.0,
			onClick: coord:closeAbout
		);
		return Dialog(
			title: TermStrings:formatAboutTitle(),
			open: coord:aboutOpen(),
			theme: theme,
			widthPt: 0.0,
			heightPt: 0.0,
			minWidthPt: 340.0,
			minHeightPt: 180.0,
			content: Padding(
				all: 20.0,
				child: Column(
					gapPt: 10.0,
					flexFlags: Array([false, false, false, false]),
					children: Array([
						Center(
							child: ImageSvg(
								svg: TermIcons:shared:appIcon,
								widthPt: 48.0,
								heightPt: 48.0
							)
						),
						Center(
							child: Label(
								text: "{{TermStrings:APP_TITLE}} v{{TermStrings:APP_VERSION}}",
								sizeMultiplier: 1.2,
								bold: true
							)
						),
						Center(
							child: Label(
								text: TermStrings:ABOUT_DESCRIPTION,
								wrap: true,
								maxWidthPt: 340.0,
								muted: true
							)
						),
						Center(
							child: Padding(
								top: 6.0,
								child: okBtn
							)
						)
					])
				)
			)
		);
	}
}
