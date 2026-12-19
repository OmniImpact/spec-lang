#! Package specifide:view:welcome
#! Pure welcome screen with Open Project button and Recent Projects table (inline centered-x + right-click removal).

## Pure [SuitView] rendering the recent-projects start screen.
Class of SuitView is WelcomeView{
	replace [String] is namespace: ['specifide', 'view', 'welcome'];

	merge [[String]] is using: [
		['base', 'signal', SignalBag],
		['base', 'struct', Array],
		['base', 'suit', 'layout', [Align, Center, Column, Node, Row]],
		['base', 'scrap', [ImageSvg, MenuContext, MenuEntry]],
		['base', 'stitch', [Button, Label, Panel, SuitView]],
		['base', 'wardrobe', TableView],
		['specifide', 'coordinator', 'interfaces', IIdeCoordinator],
		['specifide', 'util', [IdeConstants, IdeIcons]],
		['specifide', 'view', 'welcome', RecentTableMapper]
	];

	IIdeCoordinator is coord;
	local SignalBag is bag: ();
	local MenuContext is ctxMenu: ();

	## Initializes [WelcomeView] with hoisted [coord].
	replace Function is init(IIdeCoordinator is coord){
		:coord: coord;
	}

	replace Function is onDestroy(){
		bag:clear();
		ctxMenu:dispose();
	}

	replace Function of Node is onCreate(){
		ctxMenu:registerShared();

		local TableView is recentTable: (
			columns: Array([IdeConstants:RECENT_HEADER, '']),
			colWidthsPt: Array([380.0, 34.0]),
			flexCol: 0,
			sortable: false,
			expand: true,
			rowHeightPt: 26.0,
			emptyText: IdeConstants:NO_RECENT_TEXT,
			onSelect: coord:openRecentAt,
			onRightClickRow: local Function(Int is idx, Int is x, Int is y){
				ctxMenu:open(
					x: x,
					y: y,
					items: Array([
						MenuEntry(
							label: IdeConstants:REMOVE_RECENT_LABEL,
							onSelect: local Function(){
								coord:removeRecentAt(idx: idx);
							}
						)
					])
				);
			}
		);

		bag:track(
			slot: 'recent',
			emitter: coord:recentProjects(),
			collector: coord:recentProjects():collect(onEmit: local Function([String] is next){
				RecentTableMapper:syncRecentTable(table: recentTable, paths: next, coord: coord);
			})
		);

		local Node is card: Panel(
			paddingPt: 24.0,
			widthPt: 500.0,
			heightPt: 420.0,
			child: Column(
				gapPt: 12.0,
				crossAlign: Align:STRETCH,
				flexFlags: Array([false, false, false, false, false, true, false]),
				children: Array([
					Center(
						child: ImageSvg(
							svg: IdeIcons:shared:appIcon,
							widthPt: 64.0,
							heightPt: 64.0
						)
					) as Node,
					Center(
						child: Label(text: IdeConstants:APP_TITLE, sizeMultiplier: 1.5, bold: true)
					) as Node,
					Center(
						child: Label(text: IdeConstants:APP_SUBTITLE, muted: true)
					) as Node,
					Center(
						child: Row(
							gapPt: 12.0,
							children: Array([
								Button(
									label: IdeConstants:BTN_NEW_PROJECT,
									selected: true,
									padXPt: 18.0,
									padYPt: 6.0,
									onClick: coord:requestNewProject
								) as Node,
								Button(
									label: IdeConstants:BTN_OPEN_PROJECT,
									padXPt: 18.0,
									padYPt: 6.0,
									onClick: coord:requestOpenProject
								) as Node
							])
						) as Node
					) as Node,
					Label(
						text: coord:statusText(),
						muted: true
					) as Node,
					recentTable as Node,
					ctxMenu as Node
				])
			)
		) as Node;

		return Center(child: card) as Node;
	}
}
