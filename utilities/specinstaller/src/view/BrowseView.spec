#! Package specinstaller:view
#! Pure declarative Browse screen (`'browse'`) embedding `base:wardrobe:file:FileBrowserView`.

## Folder picker screen shared by `Extract Standalone` and the optional install-path gear button.
Class is BrowseView{
	replace [String] is namespace: ['specinstaller', 'view'];

	merge [[String]] is using: [
		['base', 'stitch', Label],
		['base', 'struct', Array],
		['base', 'suit', 'layout', [Column, Node, Padding]],
		['base', 'wardrobe', 'file', FileBrowserView],
		['specinstaller', 'coordinator', 'interfaces', IInstallerCoordinator]
	];

	## Returns the Browse [Node] bound declaratively to [coord].
	held Function of Node is build(IInstallerCoordinator is coord){
		local FileBrowserView is browser: (
			initialDir: coord:browseInitialDir:current(),
			directoryMode: true,
			confirmLabel: coord:browseConfirmLabel,
			cancelLabel: 'Back',
			onSelect: coord:onBrowseConfirm,
			onCancel: coord:onBrowseCancel
		);
		return Padding(
			left: 16.0, right: 16.0, top: 14.0, bottom: 14.0,
			child: Column(
				gapPt: 10.0,
				flexFlags: Array([false, true]),
				children: Array([
					Label(text: coord:browseTitle, bold: true, sizeMultiplier: 1.1) as Node,
					browser as Node
				])
			) as Node
		);
	}
}
