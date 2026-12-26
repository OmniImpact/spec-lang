#! Package specinstaller:view
#! Pure declarative Confirm screen (`'confirm'`) matching [OverviewView]'s centered 2-column layout.

## Wizard confirmation screen shown before executing Install, Upgrade, Downgrade, Reinstall, or Uninstall.
Class is ConfirmView{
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
					Badge(text: coord:confirmActionLabel) as Node
				])
			) as Node
		);
	}

	local held Function of Node is buildDetailsTable(IInstallerCoordinator is coord){
		local Node is header: Padding(
			left: 12.0, right: 12.0, top: 7.0, bottom: 7.0,
			child: Label(text: 'Summary', bold: true, muted: true, sizeMultiplier: 0.84) as Node
		);
		local Node is keysCol: Column(
			gapPt: 7.0,
			children: Array([
				Label(text: 'Action', muted: true, sizeMultiplier: 0.86) as Node,
				Label(text: 'Scope', muted: true, sizeMultiplier: 0.86) as Node,
				Label(text: 'Version', muted: true, sizeMultiplier: 0.86) as Node,
				Label(text: 'Destination', muted: true, sizeMultiplier: 0.86) as Node
			])
		);
		local Node is valsCol: Column(
			gapPt: 7.0,
			children: Array([
				Label(text: coord:confirmActionLabel, sizeMultiplier: 0.86) as Node,
				Label(text: coord:confirmScopeLabel, sizeMultiplier: 0.86) as Node,
				Label(text: coord:confirmVersionSummary, sizeMultiplier: 0.86) as Node,
				Label(text: coord:confirmTargetPath, wrap: true, sizeMultiplier: 0.86) as Node
			])
		);
		local Node is rowsBody: Padding(
			left: 12.0, right: 12.0, top: 9.0, bottom: 9.0,
			child: Row(
				gapPt: 18.0,
				crossAlign: Align:START,
				flexFlags: Array([false, true]),
				children: Array([keysCol, valsCol])
			) as Node
		);
		return Panel(
			paddingPt: 0.0,
			child: Column(
				children: Array([
					header,
					Line(orientation: 0, thicknessPt: 1.0) as Node,
					rowsBody
				])
			) as Node
		);
	}

	local held Function of Node is buildRunningPrompt(IInstallerCoordinator is coord){
		return Panel(
			visible: coord:closePromptVisible,
			paddingPt: 10.0,
			child: Column(
				gapPt: 6.0,
				children: Array([
					Label(text: coord:closePromptTitle, bold: true, sizeMultiplier: 0.90) as Node,
					Label(text: coord:closePromptMessage, wrap: true, sizeMultiplier: 0.84) as Node,
					Row(
						gapPt: 8.0,
						crossAlign: Align:CENTER,
						flexFlags: Array([true, false, false]),
						children: Array([
							Label(text: '') as Node,
							Button(label: 'Cancel', compact: true, onClick: coord:cancelCloseRunningApp) as Node,
							Button(label: 'Close App & Continue', compact: true, selected: true, onClick: coord:confirmCloseRunningApp) as Node
						])
					) as Node
				])
			) as Node
		);
	}

	local held Function of Node is buildOptionsColumn(IInstallerCoordinator is coord){
		local Node is titleBlock: Column(
			gapPt: 4.0,
			children: Array([
				Label(text: coord:confirmTitle, bold: true, sizeMultiplier: 1.38) as Node,
				Label(text: 'Review the details below before continuing.', muted: true, sizeMultiplier: 0.90) as Node
			])
		);
		local Node is noticeBox: Panel(
			visible: coord:confirmNoticeVisible,
			paddingPt: 8.0,
			child: Label(text: coord:confirmNotice, muted: true, wrap: true, sizeMultiplier: 0.84) as Node
		);
		local Node is actionsStack: Column(
			gapPt: 8.0,
			visible: coord:confirmActionsVisible,
			children: Array([
				Button(
					label: coord:confirmButtonLabel,
					selected: true,
					expand: true,
					onClick: coord:confirmPendingAction
				) as Node,
				Button(
					label: 'Back',
					expand: true,
					onClick: coord:cancelConfirmAction
				) as Node
			])
		);
		return Column(
			gapPt: 12.0,
			children: Array([
				titleBlock,
				ConfirmView:buildDetailsTable(coord: coord),
				noticeBox,
				ConfirmView:buildRunningPrompt(coord: coord),
				actionsStack
			])
		);
	}

	## Returns the Confirm [Node] bound declaratively to [coord].
	held Function of Node is build(IInstallerCoordinator is coord){
		local Node is content: Padding(
			left: 24.0, right: 24.0, top: 12.0, bottom: 12.0,
			child: Row(
				gapPt: 24.0,
				crossAlign: Align:CENTER,
				flexFlags: Array([false, true]),
				children: Array([
					ConfirmView:buildHeroColumn(coord: coord),
					ConfirmView:buildOptionsColumn(coord: coord)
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
