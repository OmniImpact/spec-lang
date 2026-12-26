#! Package specinstaller:view
#! Root declarative [SuitView] pairing a persistent breadcrumb header [Bar] with a 5-route [NavStack].

## Wizard shell displaying breadcrumbs above [OverviewView], [ConfirmView], [BrowseView], [ProgressView], and [ResultsView].
Class of SuitView is InstallerView{
	replace [String] is namespace: ['specinstaller', 'view'];

	merge [[String]] is using: [
		['base', 'stitch', [Bar, Clickable, ImageSvg, Label, SuitView, Tooltip]],
		['base', 'struct', Array],
		['base', 'suit', 'layout', [Align, Column, NavRoute, NavStack, Node, Row, ZStack]],
		['specinstaller', 'coordinator', 'interfaces', IInstallerCoordinator],
		['specinstaller', 'view', [BrowseView, ConfirmView, OverviewView, ProgressView, ResultsView]]
	];

	local IInstallerCoordinator is coord;

	## Initializes [InstallerView] bound to [coord].
	replace Function is init(IInstallerCoordinator is coord){
		:coord: coord;
	}

	local held Function of Node is buildBreadcrumbBar(IInstallerCoordinator is c){
		local Node is crumbs: Row(
			gapPt: 8.0,
			crossAlign: Align:CENTER,
			children: Array([
				Label(text: c:crumb1, bold: c:crumb1Active, muted: c:crumb1Muted, sizeMultiplier: 0.88) as Node,
				Label(text: '›', muted: true, sizeMultiplier: 0.88) as Node,
				Label(text: c:crumb2, bold: c:crumb2Active, muted: c:crumb2Muted, sizeMultiplier: 0.88) as Node,
				Label(text: '›', muted: true, sizeMultiplier: 0.88) as Node,
				Label(text: c:crumb3, bold: c:crumb3Active, muted: c:crumb3Muted, sizeMultiplier: 0.88) as Node,
				Label(text: '›', muted: true, sizeMultiplier: 0.88) as Node,
				Label(text: c:crumb4, bold: c:crumb4Active, muted: c:crumb4Muted, sizeMultiplier: 0.88) as Node
			])
		);
		return Bar(
			leftWidgets: Array([crumbs]),
			drawTopBorder: false,
			drawBottomBorder: true
		);
	}

	local held Function of Node is buildFooterBar(IInstallerCoordinator is c){
		local Node is themeIcon: ZStack(
			children: Array([
				ImageSvg(svg: c:sunIcon(), widthPt: 13.0, heightPt: 13.0, useTint: true, visible: c:isLightTheme) as Node,
				ImageSvg(svg: c:moonIcon(), widthPt: 13.0, heightPt: 13.0, useTint: true, visible: c:isDarkTheme) as Node
			])
		);
		local Node is themeBtn: Clickable(
			compact: true,
			tooltip: 'Toggle Light / Dark theme',
			onClick: c:toggleTheme,
			child: themeIcon
		);
		return Bar(
			leftWidgets: Array([
				Label(text: c:footerAppLabel, muted: true, sizeMultiplier: 0.86) as Node
			]),
			rightWidgets: Array([themeBtn]),
			drawTopBorder: true,
			drawBottomBorder: false
		);
	}

	## Builds the breadcrumb header, 5-route [NavStack], and persistent footer [Bar] wrapped in a [Tooltip] overlay.
	replace Function of Node is onCreate(){
		local IInstallerCoordinator is c: coord;
		local NavStack is nav: (
			route: c:activeRoute,
			routes: Array([
				NavRoute(name: 'overview', builder: local Function of Node(){ return OverviewView:build(coord: c); }, keepAlive: true),
				NavRoute(name: 'confirm', builder: local Function of Node(){ return ConfirmView:build(coord: c); }, keepAlive: true),
				NavRoute(name: 'browse', builder: local Function of Node(){ return BrowseView:build(coord: c); }, keepAlive: false),
				NavRoute(name: 'progress', builder: local Function of Node(){ return ProgressView:build(coord: c); }, keepAlive: true),
				NavRoute(name: 'results', builder: local Function of Node(){ return ResultsView:build(coord: c); }, keepAlive: true)
			])
		);
		local Node is shell: Column(
			flexFlags: Array([false, true, false]),
			children: Array([
				InstallerView:buildBreadcrumbBar(c: c),
				nav as Node,
				InstallerView:buildFooterBar(c: c)
			])
		);
		local Tooltip is tips: ();
		tips:setTarget(root: shell);
		return ZStack(children: Array([shell, tips as Node]));
	}
}
