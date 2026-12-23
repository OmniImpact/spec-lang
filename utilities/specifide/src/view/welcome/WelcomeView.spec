#! Package specifide:view:welcome
#! Pure welcome screen with New/Open Project buttons and Recent Projects table powered by [RecentDocumentsView].

## Pure [SuitView] rendering the recent-projects start screen.
Class of SuitView is WelcomeView{
	replace [String] is namespace: ['specifide', 'view', 'welcome'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', 'layout', [Center, Node]],
		['base', 'stitch', SuitView],
		['base', 'wardrobe', [RecentAction, RecentDocumentsView]],
		['specifide', 'coordinator', 'interfaces', IIdeCoordinator],
		['specifide', 'util', [IdeConstants, IdeIcons]]
	];

	IIdeCoordinator is coord;

	## Initializes [WelcomeView] with hoisted [coord].
	replace Function is init(IIdeCoordinator is coord){
		:coord: coord;
	}

	replace Function of Node is onCreate(){
		local Node is card: RecentDocumentsView(
			title: IdeConstants:APP_TITLE,
			subtitle: IdeConstants:APP_SUBTITLE,
			iconSvg: IdeIcons:shared:appIcon,
			recentHeader: IdeConstants:RECENT_HEADER,
			emptyText: IdeConstants:NO_RECENT_TEXT,
			removeLabel: IdeConstants:REMOVE_RECENT_LABEL,
			stringListEmitter: coord:recentProjects(),
			hasStringListEmitter: true,
			statusText: coord:statusText(),
			showStatus: true,
			allowRemove: true,
			onSelect: coord:openRecentAt,
			onRemove: coord:removeRecentAt,
			actions: Array([
				RecentAction(
					label: IdeConstants:BTN_NEW_PROJECT,
					primary: true,
					onClick: coord:requestNewProject
				),
				RecentAction(
					label: IdeConstants:BTN_OPEN_PROJECT,
					onClick: coord:requestOpenProject
				)
			])
		) as Node;
		return Center(child: card) as Node;
	}
}
