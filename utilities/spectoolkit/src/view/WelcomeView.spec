#! Package spectoolkit:view
#! Pure empty-state welcome screen with Open Project button and Recent Projects table powered by [RecentDocumentsView].

Class of SuitView is WelcomeView{
	replace [String] is namespace: ['spectoolkit', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'stitch', SuitView],
		['base', 'wardrobe', [RecentAction, RecentDocumentsView]],
		['spectoolkit', 'util', [BrowserIcons, BrowserStrings]]
	];

	Node is rootNode: ();
	local RecentDocumentsView is recentView: ();
	local Array of String is curRecentDirs: Array();
	local Function is curPickCb: local Function(String is _p){};

	## Updates the Recent Projects list from [recentDirs].
	Function is syncRecent(Array of String is recentDirs, Function is onPickRecent){
		curRecentDirs: recentDirs;
		curPickCb: onPickRecent;
		recentView:setItems(next: recentDirs);
	}

	local Function is selectRecentAt(Int is idx){
		if { idx >= 0 && idx < curRecentDirs:length() } then {
			curPickCb(curRecentDirs:get(index: idx));
		}
	}

	## Builds a [WelcomeView] bound to [onOpenProject], [onPickRecent], and [onRemoveRecent].
	held Function of WelcomeView is build(
		Array of String is recentDirs,
		Function is onOpenProject,
		Function is onPickRecent,
		Function is onRemoveRecent: local Function(Int is _idx){}
	){
		local WelcomeView is out: ();
		out:curRecentDirs: recentDirs;
		out:curPickCb: onPickRecent;
		out:recentView: RecentDocumentsView(
			title: BrowserStrings:APP_TITLE,
			subtitle: BrowserStrings:WELCOME_SUBTITLE,
			iconSvg: BrowserIcons:shared:appIcon,
			recentHeader: BrowserStrings:RECENT_PROJECTS_HEADER,
			emptyText: BrowserStrings:NO_RECENT_PROJECTS,
			widthPt: 480.0,
			heightPt: 420.0,
			items: recentDirs,
			allowRemove: true,
			onSelect: out:selectRecentAt,
			onRemove: onRemoveRecent,
			actions: Array([
				RecentAction(
					label: BrowserStrings:BTN_OPEN_PROJECT,
					primary: true,
					onClick: onOpenProject
				)
			])
		);
		out:rootNode: Center(child: out:recentView as Node) as Node;
		return out;
	}
}
