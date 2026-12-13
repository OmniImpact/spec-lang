#! Package specmedia:coordinator
#! Coordinator inspecting [base:media:MediaRegistry] and managing opened media decoder tabs.

## Implementation of [ISpecMediaCoordinator].
Class of ISpecMediaCoordinator is SpecMediaCoordinator{
	replace [String] is namespace: ['specmedia', 'coordinator'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', [BoolEmitter, IntEmitter]],
		['base', 'scrap', [MenuEntry, MenuEntryKind]],
		['base', 'media', [MediaImage, MediaRegistry, MediaStream]],
		['base', 'wardrobe', TreeNode],
		['specmedia', 'coordinator', [MediaPlayerController, MediaTabEntry]],
		['specmedia', 'coordinator', 'interfaces', ISpecMediaCoordinator]
	];

	Function is onRequestExit: local Function(){};

	local BoolEmitter is openDlgEm: (initial: false);
	local IntEmitter is tabsRevEm: (initial: 0);
	local IntEmitter is activeTabEm: (initial: 0);
	local Array of MediaTabEntry is tabs: Array();

	replace Function is init(Function is onRequestExit: local Function(){}){
		:onRequestExit: onRequestExit;
	}

	replace Function of String is windowTitle(){
		return 'SpecMedia';
	}

	replace Function of BoolEmitter is fileOpenEm(){ return openDlgEm; }
	replace Function of IntEmitter is tabsRevision(){ return tabsRevEm; }
	replace Function of Array of MediaTabEntry is mediaTabs(){ return tabs; }
	replace Function of IntEmitter is activeTabIndex(){ return activeTabEm; }
	replace Function is selectTab(Int is index){ activeTabEm:emit(value: index); }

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
		local Int is i: 0;
		while { i < tabs:length() } {
			local MediaTabEntry is e: tabs:get(index: i);
			if { e:hasPlayer } then { e:player:close(); }
			if { e:image:valid } then { e:image:dispose(); }
			i: i + 1;
		}
		tabs:clear();
		activeTabEm:emit(value: 0);
		tabsRevEm:emit(value: tabsRevEm:current() + 1);
	}

	replace Function is openPath(String is path){
		openDlgEm:emit(value: false);
		if { path:trim() == '' } then { return; }
		closeFile();

		local Array of String is pathParts: path:replaceAll(search: '\\', replacement: '/'):split(delimiter: '/');
		local String is baseName: if({ pathParts:length() > 0 }, { pathParts:get(index: pathParts:length() - 1, default: path) }, { path });
		if { baseName == '' } then { baseName: path; }

		local Array of String is libs: MediaRegistry:shared:loadedLibraries(appName: 'specmedia');
		local Int is i: 0;
		while { i < libs:length() } {
			local String is lib: libs:get(index: i);
			local Int is mask: MediaRegistry:shared:supportsFile(lib: lib, path: path, appName: 'specmedia');
			if { (mask & 4) != 0 } then {
				local MediaStream is st: MediaStream:open(lib: lib, path: path, appName: 'specmedia');
				if { st:isOpen() } then {
					local MediaPlayerController is ctrl: (stream: st, lib: lib);
					tabs:add(item: MediaTabEntry(
						title: "{{baseName}} ({{lib}})",
						kind: 'video',
						hasPlayer: true,
						player: ctrl
					));
				}
			} else {
				if { (mask & 2) != 0 } then {
					local MediaStream is st: MediaStream:open(lib: lib, path: path, appName: 'specmedia');
					if { st:isOpen() } then {
						local MediaPlayerController is ctrl: (stream: st, lib: lib);
						tabs:add(item: MediaTabEntry(
							title: "{{baseName}} ({{lib}})",
							kind: 'audio',
							hasPlayer: true,
							player: ctrl
						));
					}
				} else {
					if { (mask & 1) != 0 } then {
						local MediaImage is img: MediaImage:decode(lib: lib, path: path, appName: 'specmedia');
						if { img:valid } then {
							tabs:add(item: MediaTabEntry(
								title: "{{baseName}} ({{lib}})",
								kind: 'image',
								image: img
							));
						}
					}
				}
			}
			i: i + 1;
		}
		if { tabs:length() > 0 } then {
			activeTabEm:emit(value: 1);
		}
		tabsRevEm:emit(value: tabsRevEm:current() + 1);
	}

	local Function of TreeNode is buildKindNode(String is lib, String is kind, String is label){
		local Array of String is codecs: MediaRegistry:shared:supportedCodecs(lib: lib, kind: kind, appName: 'specmedia');
		local Array of TreeNode is children: Array();
		local Int is i: 0;
		while { i < codecs:length() } {
			local String is c: codecs:get(index: i);
			children:add(item: TreeNode(id: "{{lib}}/{{kind}}/{{c}}", label: c));
			i: i + 1;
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
		local Int is i: 0;
		while { i < libs:length() } {
			local String is lib: libs:get(index: i);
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
			i: i + 1;
		}
		if { roots:length() == 0 } then {
			roots:add(item: TreeNode(id: 'none', label: 'No third-party media libraries linked'));
		}
		return roots;
	}
}
