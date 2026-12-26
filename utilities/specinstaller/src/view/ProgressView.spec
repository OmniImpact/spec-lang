#! Package specinstaller:view
#! Pure declarative Progress screen (`'progress'`) matching [OverviewView]/[ConfirmView]'s 2-column layout.

## Displays a faded checklist of steps that light up with vector checkboxes as they complete, above a [ProgressBar].
Class is ProgressView{
	replace [String] is namespace: ['specinstaller', 'view'];

	merge [[String]] is using: [
		['base', 'stitch', [Badge, Button, ImageSvg, Label, Line, ListColumn, Panel, ProgressBar]],
		['base', 'struct', Array],
		['base', 'suit', 'layout', [Align, Center, Column, Node, Padding, Row, ZStack]],
		['specinstaller', 'coordinator', 'interfaces', IInstallerCoordinator],
		['specinstaller', 'model', StepRow]
	];

	held String is BOX_EMPTY_SVG: '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16" width="16" height="16"><rect x="2" y="2" width="12" height="12" rx="3" fill="none" stroke="#ffffff" stroke-width="1.4" opacity="0.45"/></svg>';
	held String is BOX_ACTIVE_SVG: '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16" width="16" height="16"><rect x="2" y="2" width="12" height="12" rx="3" fill="none" stroke="#ffffff" stroke-width="1.6"/><circle cx="8" cy="8" r="2.6" fill="#ffffff"/></svg>';
	held String is BOX_DONE_SVG: '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16" width="16" height="16"><rect x="2" y="2" width="12" height="12" rx="3" fill="none" stroke="#ffffff" stroke-width="1.6"/><path d="M4.8 8.3L7 10.5L11.4 5.8" fill="none" stroke="#ffffff" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>';
	held String is BOX_FAIL_SVG: '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16" width="16" height="16"><rect x="2" y="2" width="12" height="12" rx="3" fill="none" stroke="#ffffff" stroke-width="1.6"/><path d="M5.4 5.4L10.6 10.6M10.6 5.4L5.4 10.6" fill="none" stroke="#ffffff" stroke-width="1.8" stroke-linecap="round"/></svg>';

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
					Badge(text: coord:crumb3) as Node
				])
			) as Node
		);
	}

	local held Function of Node is buildStepRow(StepRow is row){
		local Node is checkIcon: ZStack(
			children: Array([
				ImageSvg(svg: ProgressView:BOX_EMPTY_SVG, widthPt: 14.0, heightPt: 14.0, useTint: true, visible: row:pending) as Node,
				ImageSvg(svg: ProgressView:BOX_ACTIVE_SVG, widthPt: 14.0, heightPt: 14.0, useTint: true, visible: row:active) as Node,
				ImageSvg(svg: ProgressView:BOX_DONE_SVG, widthPt: 14.0, heightPt: 14.0, useTint: true, visible: row:done) as Node,
				ImageSvg(svg: ProgressView:BOX_FAIL_SVG, widthPt: 14.0, heightPt: 14.0, useTint: true, visible: row:failed) as Node
			])
		);
		return Row(
			gapPt: 10.0,
			crossAlign: Align:START,
			flexFlags: Array([false, true]),
			children: Array([
				checkIcon,
				Column(
					gapPt: 2.0,
					children: Array([
						Label(text: row:label, bold: row:active, muted: row:pending, sizeMultiplier: 0.90) as Node,
						Label(text: row:detail, muted: true, sizeMultiplier: 0.80, wrap: true, visible: row:hasDetail) as Node
					])
				) as Node
			])
		);
	}

	local held Function of Node is buildProgressColumn(IInstallerCoordinator is coord){
		local ListColumn of StepRow is stepsList: (
			items: coord:stepRows,
			gapPt: 9.0,
			itemBuilder: local Function of Node(StepRow is row){
				return ProgressView:buildStepRow(row: row);
			}
		);
		local Node is stepsCard: Panel(
			paddingPt: 0.0,
			child: Column(
				children: Array([
					Padding(
						left: 12.0, right: 12.0, top: 7.0, bottom: 7.0,
						child: Label(text: 'Steps', bold: true, muted: true, sizeMultiplier: 0.84) as Node
					) as Node,
					Line(orientation: 0, thicknessPt: 1.0) as Node,
					Padding(
						left: 12.0, right: 12.0, top: 10.0, bottom: 10.0,
						child: stepsList as Node
					) as Node
				])
			) as Node
		);
		local Node is titleBlock: Column(
			gapPt: 4.0,
			children: Array([
				Label(text: coord:progressHeader, bold: true, sizeMultiplier: 1.24, wrap: true) as Node,
				Label(text: coord:progressSubtitle, muted: true, sizeMultiplier: 0.90) as Node
			])
		);
		return Column(
			gapPt: 12.0,
			children: Array([
				titleBlock,
				stepsCard,
				ProgressBar(value: coord:progressValue, showPercent: true, heightPt: 14.0) as Node,
				Button(
					label: 'Finish',
					enabled: coord:progressFinished,
					selected: coord:progressFinished,
					expand: true,
					onClick: coord:openResultsScreen
				) as Node
			])
		);
	}

	## Returns the Progress [Node] bound declaratively to [coord].
	held Function of Node is build(IInstallerCoordinator is coord){
		local Node is content: Padding(
			left: 24.0, right: 24.0, top: 12.0, bottom: 12.0,
			child: Row(
				gapPt: 24.0,
				crossAlign: Align:CENTER,
				flexFlags: Array([false, true]),
				children: Array([
					ProgressView:buildHeroColumn(coord: coord),
					ProgressView:buildProgressColumn(coord: coord)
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
