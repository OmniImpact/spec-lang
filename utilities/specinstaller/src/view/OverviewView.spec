#! Package specinstaller:view
#! Pure declarative Overview screen (`'overview'`) with vertically centered hero icon column,
#! comparison table, full-width stacked actions, and de-emphasized scope selector.

## Modern 2-column wizard Overview screen bound declaratively to [IInstallerCoordinator].
Class is OverviewView{
	replace [String] is namespace: ['specinstaller', 'view'];

	merge [[String]] is using: [
		['base', 'signal', TextEmitter],
		['base', 'stitch', [Badge, Button, ImageSvg, Label, Line, Panel, SelectDropdown]],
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
					Badge(text: coord:installedBadge) as Node
				])
			) as Node
		);
	}

	local held Function of Node is tableHeaderRow(){
		return Padding(
			left: 12.0, right: 12.0, top: 7.0, bottom: 7.0,
			child: Row(
				gapPt: 10.0,
				crossAlign: Align:CENTER,
				flexFlags: Array([false, true, true]),
				children: Array([
					Label(text: '       ', muted: true, sizeMultiplier: 0.82) as Node,
					Label(text: 'Installed', bold: true, muted: true, sizeMultiplier: 0.84) as Node,
					Label(text: 'Installer', bold: true, muted: true, sizeMultiplier: 0.84) as Node
				])
			) as Node
		);
	}

	local held Function of Node is tableDataRow(String is label, TextEmitter is instVal, TextEmitter is pkgVal, Float is sizeMult){
		return Padding(
			left: 12.0, right: 12.0, top: 7.0, bottom: 7.0,
			child: Row(
				gapPt: 10.0,
				crossAlign: Align:CENTER,
				flexFlags: Array([false, true, true]),
				children: Array([
					Label(text: label, muted: true, sizeMultiplier: 0.86) as Node,
					Label(text: instVal, sizeMultiplier: sizeMult) as Node,
					Label(text: pkgVal, sizeMultiplier: sizeMult) as Node
				])
			) as Node
		);
	}

	local held Function of Node is buildComparisonTable(IInstallerCoordinator is coord){
		local Node is tableBox: Panel(
			paddingPt: 0.0,
			child: Column(
				children: Array([
					OverviewView:tableHeaderRow(),
					Line(orientation: 0, thicknessPt: 1.0) as Node,
					OverviewView:tableDataRow(label: 'Version', instVal: coord:installedVersion, pkgVal: coord:installerVersion, sizeMult: 0.90),
					Line(orientation: 0, thicknessPt: 1.0) as Node,
					OverviewView:tableDataRow(label: 'Built  ', instVal: coord:installedBuildDate, pkgVal: coord:installerBuildDate, sizeMult: 0.84)
				])
			) as Node
		);
		return Column(
			gapPt: 4.0,
			children: Array([
				tableBox,
				Label(text: coord:buildComparison, muted: true, sizeMultiplier: 0.82) as Node
			])
		);
	}

	local held Function of Node is buildOptionsColumn(IInstallerCoordinator is coord){
		local Node is titleBlock: Column(
			gapPt: 4.0,
			children: Array([
				Label(text: coord:appTitle, bold: true, sizeMultiplier: 1.38) as Node,
				Label(text: coord:appDescription, muted: true, wrap: true, sizeMultiplier: 0.92) as Node
			])
		);
		local Node is actionsStack: Column(
			gapPt: 8.0,
			children: Array([
				Button(
					label: coord:primaryActionLabel,
					selected: true,
					expand: true,
					onClick: coord:runPrimaryAction
				) as Node,
				Button(
					label: 'Extract Standalone',
					expand: true,
					onClick: coord:openExtractStandalone
				) as Node,
				Button(
					label: 'Uninstall',
					expand: true,
					visible: coord:showUninstall,
					onClick: coord:runUninstall
				) as Node
			])
		);
		local Node is scopeRow: Row(
			gapPt: 6.0,
			crossAlign: Align:CENTER,
			flexFlags: Array([false, false, false, true]),
			children: Array([
				Label(text: 'Install for:', muted: true, sizeMultiplier: 0.84) as Node,
				SelectDropdown(
					optionsEmitter: coord:scopeOptions,
					selectedIndex: coord:scopeIndex,
					compact: true,
					tooltip: 'Install for current user or all users (prompts for admin)',
					onSelect: coord:onScopeChange
				) as Node,
				Button(
					label: '⚙',
					compact: true,
					tooltip: 'Change installation folder',
					visible: coord:showConfigButton,
					onClick: coord:openInstallDirConfig
				) as Node,
				Label(text: coord:customDirLabel, muted: true, sizeMultiplier: 0.80) as Node
			])
		);
		return Column(
			gapPt: 12.0,
			children: Array([
				titleBlock,
				OverviewView:buildComparisonTable(coord: coord),
				actionsStack,
				scopeRow
			])
		);
	}

	## Returns the Overview [Node] bound declaratively to [coord].
	held Function of Node is build(IInstallerCoordinator is coord){
		local Node is content: Padding(
			left: 24.0, right: 24.0, top: 12.0, bottom: 12.0,
			child: Row(
				gapPt: 24.0,
				crossAlign: Align:CENTER,
				flexFlags: Array([false, true]),
				children: Array([
					OverviewView:buildHeroColumn(coord: coord),
					OverviewView:buildOptionsColumn(coord: coord)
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
