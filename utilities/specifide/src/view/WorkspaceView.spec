#! Package specifide:view
#! Empty workspace frame with File/Help menu bar and empty bottom status bar.

## Pure [SuitView] rendering the empty IDE workspace frame.
Class of SuitView is WorkspaceView{
	replace [String] is namespace: ['specifide', 'view'];

	merge [[String]] is using: [
		['base', 'signal', SignalBag],
		['base', 'struct', Array],
		['base', 'suit', 'layout', [Align, Column, Node]],
		['base', 'scrap', [Bar, MenuBar, MenuEntry, MenuEntryKind]],
		['base', 'stitch', SuitView],
		['specifide', 'coordinator', 'interfaces', IIdeCoordinator],
		['specifide', 'util', RecentTableMapper]
	];

	IIdeCoordinator is coord;
	local SignalBag is bag: ();
	local MenuBar is topBar: ();
	local MenuEntry is openRecentMenu: ();

	## Initializes [WorkspaceView] with hoisted [coord].
	replace Function is init(IIdeCoordinator is coord){
		:coord: coord;
	}

	## Returns the workspace [MenuBar] for host registration.
	Function of MenuBar is getMenuBar(){
		return topBar;
	}

	replace Function is onDestroy(){
		bag:clear();
	}

	replace Function of Node is onCreate(){
		openRecentMenu: MenuEntry(
			label: 'Open Recent',
			children: Array()
		);

		topBar: MenuBar(
			useOsMenuBar: true,
			drawChrome: true,
			menus: Array([
				MenuEntry(label: 'File', shortcut: 'Alt+F', children: Array([
					MenuEntry(label: 'Open...', shortcut: 'Ctrl+O', onSelect: coord:requestOpenProject),
					openRecentMenu,
					MenuEntry(label: 'Close Project', shortcut: 'Ctrl+W', onSelect: coord:closeProject),
					MenuEntry(kind: MenuEntryKind:SEPARATOR),
					MenuEntry(label: 'Quit', shortcut: 'Ctrl+Q', onSelect: coord:requestQuit)
				])),
				MenuEntry(label: 'Help', shortcut: 'Alt+H', children: Array([
					MenuEntry(label: 'About Specified', onSelect: coord:openAbout)
				]))
			])
		);

		bag:track(
			slot: 'recentMenu',
			emitter: coord:recentProjects(),
			collector: coord:recentProjects():collect(onEmit: local Function([String] is next){
				openRecentMenu:children: RecentTableMapper:buildOpenRecentMenuItems(paths: next, coord: coord);
				topBar:invalidate();
			})
		);

		local Bar is bottomBar: (
			drawTopBorder: true,
			drawBottomBorder: false
		);

		return Column(
			gapPt: 0.0,
			crossAlign: Align:STRETCH,
			flexFlags: Array([false, true, false]),
			children: Array([
				topBar as Node,
				Node(),
				bottomBar as Node
			])
		) as Node;
	}
}
