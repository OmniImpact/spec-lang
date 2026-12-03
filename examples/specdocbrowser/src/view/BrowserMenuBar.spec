#! Package specdocbrowser:view
#! Pure composable [MenuBar] for [SpecDocBrowser] with File (Open Project, Open Recent, Exit),
#! View (Theme Light/Dark), and Help (About).

Class is BrowserMenuBar{
	replace [String] is namespace: ['specdocbrowser', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'fabric', ThemePreset],
		['base', 'scrap', [MenuBar, MenuEntry, MenuEntryKind]]
	];

	MenuBar is menuBar: MenuBar();
	MenuEntry is openRecentEntry: MenuEntry();

	local Function of MenuEntry is makeRecentEntry(String is dirPath, Function is onPickRecent){
		return MenuEntry(
			label: dirPath,
			onSelect: {
				onPickRecent(dirPath);
			}
		);
	}

	## Updates the `File -> Open Recent` submenu from [recentDirs].
	Function is syncRecent(Array of String is recentDirs, Function is onPickRecent){
		local Array of MenuEntry is items: Array();
		if({ recentDirs:length() == 0 }, {
			items:add(item: MenuEntry(label: '(Empty)', enabled: false));
		}, {
			local Int is i: 0;
			while({ i < recentDirs:length() }, {
				items:add(item: :makeRecentEntry(
					dirPath: recentDirs:get(index: i),
					onPickRecent: onPickRecent
				));
				i: i + 1;
			});
		});
		:openRecentEntry:children: items;
		:menuBar:markLayoutDirty();
	}

	## Builds the [BrowserMenuBar] and binds menu action callbacks.
	held Function of BrowserMenuBar is build(
		Function is onOpenProject,
		Function is onExit,
		Function is onThemePreset,
		Function is onAbout
	){
		local BrowserMenuBar is out: BrowserMenuBar();
		local MenuEntry is openProjectItem: MenuEntry(
			label: 'Open Project...',
			shortcut: 'Ctrl+O',
			onSelect: onOpenProject
		);
		out:openRecentEntry: MenuEntry(
			label: 'Open Recent',
			children: Array([MenuEntry(label: '(Empty)', enabled: false)])
		);
		local MenuEntry is exitItem: MenuEntry(
			label: 'Exit',
			shortcut: 'Ctrl+Q',
			onSelect: onExit
		);
		local MenuEntry is lightItem: MenuEntry(
			label: 'Light',
			kind: MenuEntryKind:RADIO,
			checked: true,
			shortcut: 'Ctrl+L',
			onSelect: { onThemePreset(ThemePreset:LIGHT); }
		);
		local MenuEntry is darkItem: MenuEntry(
			label: 'Dark',
			kind: MenuEntryKind:RADIO,
			checked: false,
			shortcut: 'Ctrl+D',
			onSelect: { onThemePreset(ThemePreset:DARK); }
		);
		local MenuEntry is aboutItem: MenuEntry(
			label: 'About',
			shortcut: 'Ctrl+A',
			onSelect: onAbout
		);

		out:menuBar: MenuBar(menus: Array([
			MenuEntry(label: 'File', shortcut: 'Alt+F', children: Array([openProjectItem, out:openRecentEntry, exitItem])),
			MenuEntry(label: 'View', shortcut: 'Alt+V', children: Array([
				MenuEntry(label: 'Theme', children: Array([lightItem, darkItem]))
			])),
			MenuEntry(label: 'Help', shortcut: 'Alt+H', children: Array([aboutItem]))
		]));
		return out;
	}
}
