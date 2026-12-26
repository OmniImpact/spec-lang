#! Package specinstaller:view
#! Pure declarative Results screen (`'results'`) matching [OverviewView]/[ConfirmView]'s 2-column layout.

## Displays completion outcome, destination path, and full-width Launch / Open Folder / Close actions.
Class is ResultsView{
	replace [String] is namespace: ['specinstaller', 'view'];

	merge [[String]] is using: [
		['base', 'stitch', [Badge, Button, ImageSvg, Label, Line, Panel]],
		['base', 'struct', Array],
		['base', 'suit', 'layout', [Align, Center, Column, Node, Padding, Row]],
		['specinstaller', 'coordinator', 'interfaces', IInstallerCoordinator]
	];

	local held Function of Node is buildHeroColumn(IInstallerCoordinator is coord){
		return Padding(
			left: 8.0, right: 10.0, top: 4.0, bottom: 4.0,
			child: Column(
				gapPt: 10.0,
				crossAlign: Align:CENTER,
				children: Array([
					Center(
						child: ImageSvg(
							svg: coord:appIconSvg,
							widthPt: 112.0,
							heightPt: 112.0,
							useTint: false,
							visible: coord:hasAppIcon
						) as Node
					) as Node,
					Badge(text: coord:installerVersionPill) as Node,
					Badge(text: coord:resultBadge) as Node
				])
			) as Node
		);
	}

	local held Function of Node is buildLocationCard(IInstallerCoordinator is coord){
		return Panel(
			visible: coord:hasResultPath,
			paddingPt: 0.0,
			child: Column(
				children: Array([
					Padding(
						left: 12.0, right: 12.0, top: 7.0, bottom: 7.0,
						child: Label(text: 'Location', bold: true, muted: true, sizeMultiplier: 0.84) as Node
					) as Node,
					Line(orientation: 0, thicknessPt: 1.0) as Node,
					Padding(
						left: 12.0, right: 12.0, top: 9.0, bottom: 9.0,
						child: Label(text: coord:resultPath, wrap: true, sizeMultiplier: 0.86) as Node
					) as Node
				])
			) as Node
		);
	}

	local held Function of Node is buildContentColumn(IInstallerCoordinator is coord){
		local Node is titleBlock: Column(
			gapPt: 4.0,
			children: Array([
				Label(text: coord:resultTitle, bold: true, sizeMultiplier: 1.38) as Node,
				Label(text: coord:resultSummary, muted: true, wrap: true, sizeMultiplier: 0.92) as Node
			])
		);
		local Node is actionsStack: Column(
			gapPt: 8.0,
			children: Array([
				Button(
					label: coord:launchButtonLabel,
					selected: true,
					expand: true,
					visible: coord:canLaunch,
					onClick: coord:launchApp
				) as Node,
				Button(
					label: 'Open Folder',
					expand: true,
					visible: coord:canOpenFolder,
					onClick: coord:openExtractedFolder
				) as Node,
				Button(
					label: 'Close',
					expand: true,
					onClick: coord:closeWindow
				) as Node
			])
		);
		return Column(
			gapPt: 12.0,
			children: Array([
				titleBlock,
				ResultsView:buildLocationCard(coord: coord),
				actionsStack
			])
		);
	}

	## Returns the Results [Node] bound declaratively to [coord].
	held Function of Node is build(IInstallerCoordinator is coord){
		local Node is content: Padding(
			left: 24.0, right: 24.0, top: 12.0, bottom: 12.0,
			child: Row(
				gapPt: 24.0,
				crossAlign: Align:CENTER,
				flexFlags: Array([false, true]),
				children: Array([
					ResultsView:buildHeroColumn(coord: coord),
					ResultsView:buildContentColumn(coord: coord)
				])
			) as Node
		);
		return Column(
			flexFlags: Array([true, false, true]),
			children: Array([
				Label(text: '') as Node,
				content,
				Label(text: '') as Node
			])
		);
	}
}
