#! Package specmedia:view
#! Pure declarative CIMV view for SpecMedia.

## Root [SuitView] hoisting [ISpecMediaCoordinator].
Class of SuitView is SpecMediaView{
	replace [String] is namespace: ['specmedia', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', [FloatEmitter, SignalBag, TextEmitter]],
		['base', 'suit', [ISuitDialog, SuitApp]],
		['base', 'suit', 'layout', [Align, Center, Column, Node, Padding, Row, ZStack]],
		['base', 'stitch', [Button, Label, MenuBar, Panel, Slider, SuitView]],
		['base', 'scrap', [MenuEntry, MenuEntryKind, TabContainer]],
		['base', 'wardrobe', TreeView],
		['base', 'wardrobe', 'file', FileDialog],
		['specmedia', 'coordinator', 'interfaces', [IMediaPlayer, ISpecMediaCoordinator]],
		['specmedia', 'util', MediaTreeMapper],
		['specmedia', 'view', [MediaImageScrap, MediaTickerScrap, MediaVideoScrap]]
	];

	ISpecMediaCoordinator is coord;
	local SuitApp is attachedApp: ();
	local SignalBag is bag: ();
	local Node is rootNode: ();

	## Initializes [SpecMediaView] with [coord].
	replace Function is init(ISpecMediaCoordinator is coord){
		:coord: coord;
	}

	replace Function is onAttach(SuitApp is app){
		attachedApp: app;
	}

	replace Function is onDestroy(){
		coord:closeFile();
		bag:clear();
		rootNode:dispose();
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

	local Function of Node is buildImageEffectControls(
		FloatEmitter is brightVal,
		TextEmitter is brightLabel,
		Function(Float) is onBright,
		FloatEmitter is contrastVal,
		TextEmitter is contrastLabel,
		Function(Float) is onContrast,
		FloatEmitter is blurVal,
		TextEmitter is blurLabel,
		Function(Float) is onBlur
	){
		return Row(
			gapPt: 8.0,
			flexFlags: Array([false, true, false, true, false, true]),
			children: Array([
				Label(text: brightLabel) as Node,
				Slider(
					minVal: 0.0,
					maxVal: 100.0,
					value: brightVal,
					onChange: onBright
				) as Node,
				Label(text: contrastLabel) as Node,
				Slider(
					minVal: 0.0,
					maxVal: 100.0,
					value: contrastVal,
					onChange: onContrast
				) as Node,
				Label(text: blurLabel) as Node,
				Slider(
					minVal: 0.0,
					maxVal: 100.0,
					value: blurVal,
					onChange: onBlur
				) as Node
			])
		);
	}

	local Function of Node is buildMediaControls(IMediaPlayer is player, Boolean is includeVideoEffects: false){
		local Array of Node is rows: Array([
			Row(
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
			) as Node,
			Row(
				gapPt: 8.0,
				flexFlags: Array([false, true, false, true]),
				children: Array([
					Label(text: player:pitchTextEm()) as Node,
					Slider(
						minVal: 0.0,
						maxVal: 100.0,
						value: player:pitchPctEm(),
						onChange: player:setPitchPercent
					) as Node,
					Label(text: player:speedTextEm()) as Node,
					Slider(
						minVal: -100.0,
						maxVal: 200.0,
						value: player:speedPctEm(),
						onChange: player:setSpeedPercent
					) as Node
				])
			) as Node
		]);
		if { includeVideoEffects } then {
			rows:add(item: buildImageEffectControls(
				brightVal: player:brightnessPctEm(),
				brightLabel: player:brightnessTextEm(),
				onBright: player:setBrightnessPercent,
				contrastVal: player:contrastPctEm(),
				contrastLabel: player:contrastTextEm(),
				onContrast: player:setContrastPercent,
				blurVal: player:blurPctEm(),
				blurLabel: player:blurTextEm(),
				onBlur: player:setBlurPercent
			));
		}
		return Padding(
			all: 8.0,
			child: Column(
				gapPt: 6.0,
				children: rows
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

	replace Function of Node is onCreate(){
		local MenuBar is topBar: (
			menus: Array([
				MenuEntry(label: 'File', children: Array([
					MenuEntry(label: 'Open...', shortcut: 'Ctrl+O', onSelect: coord:requestOpen),
					MenuEntry(label: 'Close', shortcut: 'Ctrl+W', onSelect: coord:closeFile),
					MenuEntry(kind: MenuEntryKind:SEPARATOR),
					MenuEntry(label: 'Quit', shortcut: 'Ctrl+Q', onSelect: coord:requestQuit)
				]))
			]),
			useOsMenuBar: true,
			drawChrome: true
		);
		attachedApp:setMenuBar(menuBar: topBar);

		local IMediaPlayer is player: coord:activePlayer();
		local Node is codecsPage: Padding(
			all: 0.0,
			visible: coord:codecsVisible(),
			child: TreeView(roots: MediaTreeMapper:toTreeNodes(items: coord:codecTreeItems()))
		);
		local Node is imagePage: Column(
			gapPt: 6.0,
			visible: coord:imageVisible(),
			flexFlags: Array([true, false]),
			children: Array([
				MediaImageScrap(image: coord:activeImage()) as Node,
				Padding(
					all: 8.0,
					child: buildImageEffectControls(
						brightVal: coord:imageBrightnessPctEm(),
						brightLabel: coord:imageBrightnessTextEm(),
						onBright: coord:setImageBrightnessPercent,
						contrastVal: coord:imageContrastPctEm(),
						contrastLabel: coord:imageContrastTextEm(),
						onContrast: coord:setImageContrastPercent,
						blurVal: coord:imageBlurPctEm(),
						blurLabel: coord:imageBlurTextEm(),
						onBlur: coord:setImageBlurPercent
					)
				) as Node
			])
		);
		local Node is videoPage: Column(
			gapPt: 6.0,
			visible: coord:videoVisible(),
			flexFlags: Array([true, false]),
			children: Array([
				ZStack(children: Array([
					MediaVideoScrap(player: player) as Node,
					buildStatsOverlay(player: player)
				])) as Node,
				buildMediaControls(player: player, includeVideoEffects: true)
			])
		);
		local Node is audioPage: Column(
			gapPt: 8.0,
			visible: coord:audioVisible(),
			flexFlags: Array([true, false]),
			children: Array([
				ZStack(children: Array([
					Center(child: Label(text: 'Audio Stream')) as Node,
					MediaTickerScrap(player: player) as Node
				])) as Node,
				buildMediaControls(player: player)
			])
		);

		local TabContainer is rootTabs: (
			titles: coord:tabTitles(),
			pages: Array([ZStack(children: Array([codecsPage, imagePage, videoPage, audioPage])) as Node]),
			selectedIndex: coord:activeTabIndex():current(),
			closable: false,
			onTabChange: coord:selectTab
		);

		bag:track(slot: 'tabsRev', emitter: coord:tabsRevision(), collector: coord:tabsRevision():collect(
			onEmit: local Function(Int is _rev){
				rootTabs:setTabs(titles: coord:tabTitles(), selectedIndex: coord:activeTabIndex():current());
				rootTabs:invalidate();
			}
		));
		bag:track(slot: 'activeTab', emitter: coord:activeTabIndex(), collector: coord:activeTabIndex():collect(
			onEmit: local Function(Int is idx){
				rootTabs:setSelectedIndex(idx: idx);
				rootTabs:invalidate();
			}
		));

		rootNode: Column(
			flexFlags: Array([false, true]),
			children: Array([
				topBar as Node,
				Panel(
					paddingPt: 6.0,
					child: rootTabs as Node
				) as Node
			])
		);
		return rootNode;
	}
}
