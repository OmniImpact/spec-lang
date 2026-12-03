#! Package specdocbrowser:view
#! Pure composable About dialog for [SpecDocBrowser].

Class is AboutDialogView{
	replace [String] is namespace: ['specdocbrowser', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', BoolEmitter],
		['base', 'suit', Theme],
		['base', 'suit', 'layout', [Node, Column, Center, Padding]],
		['base', 'scrap', [Dialog, Label, Button, ImageSvg]],
		['specdocbrowser', 'util', [BrowserIcons, BrowserStrings]]
	];

	## Builds the About [Dialog] bound to [open] and [theme].
	held Function of Dialog is build(BoolEmitter is open, Theme is theme, Function is onClose){
		local Button is okBtn: Button(
			label: 'OK',
			selected: true,
			padXPt: 18.0,
			onClick: {
				open:emit(value: false);
				onClose();
			}
		);
		return Dialog(
			title: 'About ' . BrowserStrings:APP_TITLE,
			open: open,
			theme: theme,
			widthPt: 0.0,
			heightPt: 0.0,
			minWidthPt: 340.0,
			minHeightPt: 220.0,
			content: Padding(
				all: 20.0,
				child: Column(
					gapPt: 10.0,
					flexFlags: Array([false, false, false, false]),
					children: Array([
						Center(
							child: ImageSvg(
								svg: BrowserIcons:shared:appIcon,
								widthPt: 64.0,
								heightPt: 64.0
							)
						),
						Center(
							child: Label(
								text: BrowserStrings:APP_TITLE . ' v' . BrowserStrings:APP_VERSION,
								sizeMultiplier: 1.15,
								bold: true
							)
						),
						Center(
							child: Label(
								text: 'Spec documentation browser built with Suit2, Wardrobe MarkdownView, TreeView, BinaryWriter/Reader, and FileWatcher.',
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
