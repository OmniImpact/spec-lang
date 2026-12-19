#! Package specifide:view:tools
#! Dockable `Lint` [SuitView] showing filterable `speclint` diagnostics with click-to-open navigation.

## Pure declarative CIMV [SuitView] rendering background Spec Lint analysis results.
Class of SuitView is LintView{
	replace [String] is namespace: ['specifide', 'view', 'tools'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'scrap', Bar],
		['base', 'suit', 'layout', [Align, Column, Node]],
		['base', 'stitch', [Button, Label, SuitView]],
		['base', 'wardrobe', TableView],
		['specifide', 'coordinator', 'interfaces', ILintCoordinator],
		['specifide', 'model', LintFilterMode]
	];

	ILintCoordinator is lintCoord;

	## Initializes [LintView] with hoisted [lintCoord].
	replace Function is init(ILintCoordinator is lintCoord){
		:lintCoord: lintCoord;
	}

	replace Function of Node is onCreate(){
		local Bar is headerBar: (
			drawTopBorder: false,
			drawBottomBorder: true,
			leftWidgets: Array([
				Button(
					label: 'Run Lint',
					compact: true,
					tooltip: 'Run speclint across the active project',
					onClick: lintCoord:runLint
				) as Node,
				Button(
					label: 'Clear',
					compact: true,
					tooltip: 'Clear lint results',
					onClick: lintCoord:clearResults
				) as Node,
				Button(
					label: 'All',
					compact: true,
					selected: lintCoord:filterAllSelected(),
					onClick: local Function(){ lintCoord:setFilterMode(mode: LintFilterMode:ALL); }
				) as Node,
				Button(
					label: 'Warnings',
					compact: true,
					selected: lintCoord:filterWarnSelected(),
					onClick: local Function(){ lintCoord:setFilterMode(mode: LintFilterMode:WARNINGS); }
				) as Node,
				Button(
					label: 'Notices',
					compact: true,
					selected: lintCoord:filterNoticeSelected(),
					onClick: local Function(){ lintCoord:setFilterMode(mode: LintFilterMode:NOTICES); }
				) as Node,
				Button(
					label: 'Errors',
					compact: true,
					selected: lintCoord:filterErrorSelected(),
					onClick: local Function(){ lintCoord:setFilterMode(mode: LintFilterMode:ERRORS); }
				) as Node
			]),
			rightWidgets: Array([
				Label(text: lintCoord:statusText(), muted: true) as Node
			])
		);

		local Node is grid: TableView(
			columns: Array(['Severity', 'Rule', 'Location', 'Message']),
			colWidthsPt: Array([76.0, 150.0, 220.0, 320.0]),
			rowsEmitter: lintCoord:issueRows(),
			sortable: true,
			flexCol: 3,
			emptyText: 'No lint issues.',
			onSelect: lintCoord:openIssueAt,
			onDoubleClick: lintCoord:openIssueAt
		) as Node;

		return Column(
			gapPt: 0.0,
			crossAlign: Align:STRETCH,
			flexFlags: Array([false, true]),
			children: Array([
				headerBar as Node,
				grid
			])
		) as Node;
	}
}
