#! Package specmedia:view
#! Pure declarative CIMV view for SpecMedia.

## Root [SuitView] hoisting [ISpecMediaCoordinator].
Class of SuitView is SpecMediaView{
	replace [String] is namespace: ['specmedia', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', SignalBag],
		['base', 'suit', [ISuitDialog, SuitApp]],
		['base', 'suit', 'layout', [Align, Center, Column, Node, Padding, Row, ZStack]],
		['base', 'scrap', TabContainer],
		['base', 'stitch', [Button, Label, MenuBar, Panel, Slider, SuitView]],
		['base', 'wardrobe', TreeView],
		['base', 'wardrobe', 'file', FileDialog],
		['specmedia', 'model', MediaKind],
		['specmedia', 'coordinator', 'interfaces', [IMediaPlayer, ISpecMediaCoordinator, MediaTabEntry]],
		['specmedia', 'view', [MediaImageScrap, MediaVideoScrap]]
	];

	ISpecMediaCoordinator is coord;
	local SuitApp is attachedApp: ();
	local SignalBag is bag: ();
	local TabContainer is rootTabs: ();
	local Node is codecsPage: ();

	## Initializes [SpecMediaView] with [coord].
	replace Function is init(ISpecMediaCoordinator is coord){
		:coord: coord;
	}

	replace Function is onAttach(SuitApp is app){
		attachedApp: app;
	}

	replace Function is onDestroy(){
		bag:clear();
	}

	replace Function of Array of ISuitDialog is dialogs(){
		return Array([
			FileDialog(
				open: coord:fileOpenEm(),
				title: 'Open Media File',
				filters: Array(['*']),
				onSelect: coord:openPaths,
				onCancel: coord:cancelOpen
			) as ISuitDialog
		]);
	}

	local Function of Node is buildMediaControls(IMediaPlayer is player){
		return Padding(
			all: 8.0,
			child: Row(
				gapPt: 8.0,
				flexFlags: Array([false, true, false]),
				children: Array([
					Button(
						label: player:playLabelEm(),
						compact: true,
						onClick: player:togglePlay
					) as Node,
					Slider(
						minVal: 0.0,
						maxVal: player:durationSecEm(),
						value: player:positionSecEm(),
						onChange: player:seekSeconds
					) as Node,
					Label(text: player:timeTextEm()) as Node
				])
			)
		);
	}

	local Function of Node is buildStatsOverlay(IMediaPlayer is player){
		return Padding(
			all: 8.0,
			child: Column(
				crossAlign: Align:START,
				children: Array([
					Panel(
						paddingPt: 6.0,
						child: Column(
							gapPt: 2.0,
							children: Array([
								Label(text: player:hwAccelTextEm()) as Node,
								Label(text: player:fpsTextEm()) as Node
							])
						)
					) as Node
				])
			)
		);
	}

	local Function of Node is buildTabPage(MediaTabEntry is entry){
		if { entry:kind == MediaKind:IMAGE } then {
			return MediaImageScrap(image: entry:image);
		}
		local Node is controls: buildMediaControls(player: entry:player);
		if { entry:kind == MediaKind:VIDEO } then {
			return Column(
				gapPt: 6.0,
				flexFlags: Array([true, false]),
				children: Array([
					ZStack(children: Array([
						MediaVideoScrap(player: entry:player) as Node,
						buildStatsOverlay(player: entry:player)
					])) as Node,
					controls
				])
			);
		}
		return Column(
			gapPt: 8.0,
			flexFlags: Array([true, false]),
			children: Array([
				Center(child: Label(text: 'Audio Stream')) as Node,
				controls
			])
		);
	}

	local Function is syncTabs(){
		local Array of String is titles: Array(['Codecs']);
		local Array of Node is pages: Array([codecsPage]);
		each coord:mediaTabs() { (MediaTabEntry is entry)
			titles:add(item: entry:title);
			pages:add(item: buildTabPage(entry: entry));
		}
		rootTabs:setPages(titles: titles, pages: pages, selectedIndex: coord:activeTabIndex():current());
	}

	replace Function of Node is onCreate(){
		local MenuBar is topBar: (menus: coord:topMenuBarMenus(), useOsMenuBar: true, drawChrome: true);
		attachedApp:setMenuBar(menuBar: topBar);

		codecsPage: TreeView(roots: coord:codecTreeRoots());
		rootTabs: TabContainer(
			titles: Array(['Codecs']),
			pages: Array([codecsPage]),
			closable: false,
			onTabChange: coord:selectTab
		);
		syncTabs();

		bag:track(slot: 'tabsRev', emitter: coord:tabsRevision(), collector: coord:tabsRevision():collect(
			onEmit: local Function(Int is _rev){
				syncTabs();
			}
		));
		bag:track(slot: 'activeTab', emitter: coord:activeTabIndex(), collector: coord:activeTabIndex():collect(
			onEmit: local Function(Int is idx){
				if { rootTabs:selectedIndex != idx } then {
					rootTabs:setSelectedIndex(idx: idx);
				}
			}
		));

		return Column(
			flexFlags: Array([false, true]),
			children: Array([
				topBar as Node,
				Panel(
					paddingPt: 6.0,
					child: rootTabs
				) as Node
			])
		);
	}
}
