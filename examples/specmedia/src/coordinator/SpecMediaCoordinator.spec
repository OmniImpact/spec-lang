#! Package specmedia:coordinator
#! Coordinator inspecting [base:media:MediaRegistry] and managing opened media decoder tabs.

## Implementation of [ISpecMediaCoordinator].
Class of ISpecMediaCoordinator is SpecMediaCoordinator{
	replace [String] is namespace: ['specmedia', 'coordinator'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', [BoolEmitter, EnumEmitter, IntEmitter]],
		['base', 'scrap', [MenuEntry, MenuEntryKind]],
		['base', 'media', [MediaImage, MediaRegistry, MediaStream]],
		['base', 'wardrobe', TreeNode],
		['specmedia', 'model', MediaKind],
		['specmedia', 'coordinator', [ActiveMediaPlayerProxy, MediaPlayerController]],
		['specmedia', 'coordinator', 'interfaces', [IMediaPlayer, ISpecMediaCoordinator, MediaTabEntry, NoOpMediaPlayer]]
	];

	Function() is onRequestExit: local Function(){};

	local BoolEmitter is openDlgEm: (initial: false);
	local IntEmitter is tabsRevEm: (initial: 0);
	local IntEmitter is activeTabEm: (initial: 0);
	local BoolEmitter is codecsVisibleEm: (initial: true);
	local BoolEmitter is imageVisibleEm: (initial: false);
	local BoolEmitter is videoVisibleEm: (initial: false);
	local BoolEmitter is audioVisibleEm: (initial: false);
	local EnumEmitter of MediaImage is activeImageEm: (initial: MediaImage());
	local ActiveMediaPlayerProxy is playerProxy: ();
	local Array of MediaTabEntry is tabs: Array();

	## Initializes the coordinator with an optional [onRequestExit] callback.
	replace Function is init(Function() is onRequestExit: local Function(){}){
		:onRequestExit: onRequestExit;
	}

	replace Function of String is windowTitle(){
		return 'SpecMedia';
	}

	replace Function of BoolEmitter is fileOpenEm(){ return openDlgEm; }
	replace Function of IntEmitter is tabsRevision(){ return tabsRevEm; }
	Function of Array of MediaTabEntry is mediaTabs(){ return tabs; }
	replace Function of Array of String is tabTitles(){
		local Array of String is titles: Array(['Codecs']);
		each tabs { (MediaTabEntry is entry)
			titles:add(item: entry:title);
		}
		titles;
	}
	replace Function of IntEmitter is activeTabIndex(){ return activeTabEm; }
	replace Function of BoolEmitter is codecsVisible(){ return codecsVisibleEm; }
	replace Function of BoolEmitter is imageVisible(){ return imageVisibleEm; }
	replace Function of BoolEmitter is videoVisible(){ return videoVisibleEm; }
	replace Function of BoolEmitter is audioVisible(){ return audioVisibleEm; }
	replace Function of EnumEmitter of MediaImage is activeImage(){ return activeImageEm; }
	replace Function of IMediaPlayer is activePlayer(){ return playerProxy; }

	local Function is syncActiveTab(){
		local Int is idx: activeTabEm:current();
		if { idx <= 0 || idx > tabs:length() } then {
			codecsVisibleEm:emit(value: true);
			imageVisibleEm:emit(value: false);
			videoVisibleEm:emit(value: false);
			audioVisibleEm:emit(value: false);
			playerProxy:setDelegate(next: NoOpMediaPlayer());
			return;
		}
		local MediaTabEntry is entry: tabs:get(index: idx - 1);
		codecsVisibleEm:emit(value: false);
		imageVisibleEm:emit(value: entry:kind == MediaKind:IMAGE);
		videoVisibleEm:emit(value: entry:kind == MediaKind:VIDEO);
		audioVisibleEm:emit(value: entry:kind == MediaKind:AUDIO);
		if { entry:kind == MediaKind:IMAGE } then {
			activeImageEm:emit(value: entry:image);
			playerProxy:setDelegate(next: NoOpMediaPlayer());
		} else {
			playerProxy:setDelegate(next: entry:player);
		}
	}

	replace Function is selectTab(Int is index){
		activeTabEm:emit(value: index);
		syncActiveTab();
	}

	replace Function of Array of MenuEntry is topMenuBarMenus(){
		local Array of MenuEntry is fileItems: Array([
			MenuEntry(label: 'Open...', shortcut: 'Ctrl+O', onSelect: local Function(){
				openDlgEm:emit(value: true);
			}),
			MenuEntry(label: 'Close', shortcut: 'Ctrl+W', onSelect: local Function(){
				closeFile();
			}),
			MenuEntry(kind: MenuEntryKind:SEPARATOR),
			MenuEntry(label: 'Quit', shortcut: 'Ctrl+Q', onSelect: local Function(){
				closeFile();
				onRequestExit();
			})
		]);
		return Array([
			MenuEntry(label: 'File', children: fileItems)
		]);
	}

	replace Function is cancelOpen(){
		openDlgEm:emit(value: false);
	}

	replace Function is closeFile(){
		each tabs { (MediaTabEntry is e)
			if { e:hasPlayer } then { e:player:close(); }
			if { e:image:valid } then { e:image:dispose(); }
		}
		tabs:clear();
		playerProxy:setDelegate(next: NoOpMediaPlayer());
		activeImageEm:emit(value: MediaImage());
		activeTabEm:emit(value: 0);
		syncActiveTab();
		tabsRevEm:emit(value: tabsRevEm:current() + 1);
	}

	local Function of String is baseFileName(String is path){
		local Array of String is parts: path:replaceAll(search: '\\', replacement: '/'):split(delimiter: '/');
		if { parts:length() == 0 } then { return path; }
		local String is name: parts:get(index: parts:length() - 1, default: path);
		return if({ name == '' }, { path }, { name });
	}

	local Function of MediaTabEntry is openStreamTab(String is baseName, String is lib, String is path, MediaKind is kind){
		local MediaStream is st: MediaStream:open(lib: lib, path: path, appName: 'specmedia');
		if { !st:isOpen() } then { return MediaTabEntry(); }
		local MediaPlayerController is ctrl: (stream: st);
		return MediaTabEntry(
			title: "{{baseName}} ({{lib}})",
			kind: kind,
			hasPlayer: true,
			player: ctrl as IMediaPlayer
		);
	}

	replace Function is openPaths(Array of String is paths){
		if { paths:length() > 0 } then {
			openPath(path: paths:get(index: 0));
		} else {
			cancelOpen();
		}
	}

	replace Function is openPath(String is path){
		openDlgEm:emit(value: false);
		if { path:trim() == '' } then { return; }

		local String is baseName: baseFileName(path: path);
		local Array of String is libs: MediaRegistry:shared:loadedLibraries(appName: 'specmedia');
		local Array of MediaTabEntry is opened: Array();
		each libs { (String is lib)
			local Int is mask: MediaRegistry:shared:supportsFile(lib: lib, path: path, appName: 'specmedia');
			if { (mask & 4) != 0 } then {
				local MediaTabEntry is entry: openStreamTab(baseName: baseName, lib: lib, path: path, kind: MediaKind:VIDEO);
				if { entry:hasPlayer } then { opened:add(item: entry); }
			} else if { (mask & 2) != 0 } then {
				local MediaTabEntry is entry: openStreamTab(baseName: baseName, lib: lib, path: path, kind: MediaKind:AUDIO);
				if { entry:hasPlayer } then { opened:add(item: entry); }
			} else if { (mask & 1) != 0 } then {
				local MediaImage is img: MediaImage:decode(lib: lib, path: path, appName: 'specmedia');
				if { img:valid } then {
					opened:add(item: MediaTabEntry(
						title: "{{baseName}} ({{lib}})",
						kind: MediaKind:IMAGE,
						image: img
					));
				}
			}
		}
		if { opened:length() == 0 } then { return; }
		closeFile();
		each opened { (MediaTabEntry is entry)
			tabs:add(item: entry);
		}
		activeTabEm:emit(value: 1);
		syncActiveTab();
		tabsRevEm:emit(value: tabsRevEm:current() + 1);
	}

	local Function of TreeNode is buildKindNode(String is lib, String is kind, String is label){
		local Array of String is codecs: MediaRegistry:shared:supportedCodecs(lib: lib, kind: kind, appName: 'specmedia');
		local Array of TreeNode is children: Array();
		each codecs { (String is c)
			children:add(item: TreeNode(id: "{{lib}}/{{kind}}/{{c}}", label: c));
		}
		if { children:length() == 0 } then {
			children:add(item: TreeNode(id: "{{lib}}/{{kind}}/none", label: '(none)'));
		}
		return TreeNode(
			id: "{{lib}}/{{kind}}",
			label: "{{label}} ({{codecs:length()}})",
			expanded: false,
			children: children
		);
	}

	replace Function of Array of TreeNode is codecTreeRoots(){
		local Array of String is libs: MediaRegistry:shared:loadedLibraries(appName: 'specmedia');
		local Array of TreeNode is roots: Array();
		each libs { (String is lib)
			local Array of TreeNode is kinds: Array([
				buildKindNode(lib: lib, kind: 'audio', label: 'Audio'),
				buildKindNode(lib: lib, kind: 'video', label: 'Video'),
				buildKindNode(lib: lib, kind: 'image', label: 'Image')
			]);
			roots:add(item: TreeNode(
				id: lib,
				label: lib,
				expanded: true,
				children: kinds
			));
		}
		if { roots:length() == 0 } then {
			roots:add(item: TreeNode(id: 'none', label: 'No third-party media libraries linked'));
		}
		return roots;
	}
}
