#! Package specmedia:view
#! Pure declarative CIMV view for SpecMedia.

## Root [SuitView] hoisting [ISpecMediaCoordinator].
Class of SuitView is SpecMediaView{
	replace [String] is namespace: ['specmedia', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', [BoolEmitter, SignalBag, TextEmitter]],
		['base', 'suit', [ISuitDialog, SuitApp]],
		['base', 'suit', 'layout', [Align, Column, Node, Padding, Row, ZStack]],
		['base', 'scrap', TabContainer],
		['base', 'stitch', [Button, Label, MenuBar, Panel, Slider, SuitView]],
		['base', 'wardrobe', TreeView],
		['base', 'wardrobe', 'file', FileDialog],
		['specmedia', 'coordinator', [MediaPlayerController, MediaTabEntry]],
		['specmedia', 'coordinator', 'interfaces', ISpecMediaCoordinator],
		['specmedia', 'view', [MediaImageScrap, MediaVideoScrap]]
	];

	ISpecMediaCoordinator is coord;
	SuitApp is attachedApp: ();
	local SignalBag is bag: ();
	local TabContainer is rootTabs: ();
	local Node is codecsPage: ();

	## Initializes [SpecMediaView] with [coord] and [attachedApp].
	replace Function is init(ISpecMediaCoordinator is coord, SuitApp is attachedApp: ()){
		:coord: coord;
		:attachedApp: attachedApp;
	}

	replace Function is onDestroy(){
		bag:clear();
	}

	local BoolEmitter is dlgSaveEm: (initial: false);
	local TextEmitter is dlgTitleEm: (initial: 'Open Media File');

	replace Function of Array of ISuitDialog is dialogs(){
		return Array([
			FileDialog(
				open: coord:fileOpenEm(),
				saveMode: dlgSaveEm,
				dialogTitle: dlgTitleEm,
				filters: Array(['*']),
				onSelect: local Function(Array of String is paths){
					if { paths:length() > 0 } then {
						coord:openPath(path: paths:get(index: 0));
					} else {
						coord:cancelOpen();
					}
				},
				onCancel: coord:cancelOpen
			) as ISuitDialog
		]);
	}

	local Function of Node is buildMediaControls(MediaPlayerController is player){
		return Padding(
			all: 8.0,
			child: Row(
				gapPt: 8.0,
				flexFlags: Array([false, true, false]),
				children: Array([
					Button(
						label: player:playLabelEm,
						compact: true,
						onClick: player:togglePlay
					) as Node,
					Slider(
						minVal: 0.0,
						maxVal: player:durationSecEm,
						value: player:positionSecEm,
						onChange: player:seekSeconds
					) as Node,
					Label(text: player:timeTextEm) as Node
				])
			)
		);
	}

	local Function of Node is buildTabPage(MediaTabEntry is entry){
		if { entry:kind == 'image' } then {
			return MediaImageScrap(image: entry:image);
		}
		local Node is controls: buildMediaControls(player: entry:player);
		if { entry:kind == 'video' } then {
			local Node is statsOverlay: Padding(
				all: 8.0,
				child: Column(
					crossAlign: Align:START,
					children: Array([
						Panel(
							paddingPt: 6.0,
							child: Column(
								gapPt: 2.0,
								children: Array([
									Label(text: entry:player:hwAccelTextEm) as Node,
									Label(text: entry:player:fpsTextEm) as Node
								])
							)
						) as Node
					])
				)
			);
			return Column(
				gapPt: 6.0,
				flexFlags: Array([true, false]),
				children: Array([
					ZStack(
						children: Array([
							MediaVideoScrap(player: entry:player) as Node,
							statsOverlay
						])
					) as Node,
					controls
				])
			);
		}
		return Column(
			gapPt: 8.0,
			flexFlags: Array([true, false]),
			children: Array([
				MediaVideoScrap(player: entry:player) as Node,
				controls
			])
		);
	}

	local Function is syncTabs(){
		local Array of String is titles: Array(['Codecs']);
		local Array of Node is pages: Array([codecsPage]);
		local Array of MediaTabEntry is mediaList: coord:mediaTabs();
		local Int is i: 0;
		while { i < mediaList:length() } {
			local MediaTabEntry is entry: mediaList:get(index: i);
			titles:add(item: entry:title);
			pages:add(item: buildTabPage(entry: entry));
			i: i + 1;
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
