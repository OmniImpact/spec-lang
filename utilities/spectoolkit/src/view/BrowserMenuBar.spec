#! Package spectoolkit:view
#! Pure composable [MenuBar] for [SpecToolkit] with File (Open Project, Open Recent, Exit),
#! View (Theme Light/Dark, Scale, Full Color Emoji), and Help (About).

Class is BrowserMenuBar{
	replace [String] is namespace: ['spectoolkit', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'fabric', ThemePreset],
		['base', 'scrap', [MenuEntry, MenuEntryKind]],
		['base', 'stitch', MenuBar],
		['spectoolkit', 'util', BrowserStrings]
	];

	MenuBar is menuBar: MenuBar();
	MenuEntry is openRecentEntry: MenuEntry();
	MenuEntry is closeProjectEntry: MenuEntry();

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
		if { recentDirs:length() == 0 } then {
			items:add(item: MenuEntry(label: BrowserStrings:MENU_EMPTY, enabled: false));
		} else {
			local Int is i: 0;
			while { i < recentDirs:length() } {
				items:add(item: makeRecentEntry(
					dirPath: recentDirs:get(index: i),
					onPickRecent: onPickRecent
				));
				i: i + 1;
			}
		}
		openRecentEntry:children: items;
		menuBar:markLayoutDirty();
	}

	held local Function of MenuEntry is makeScaleEntry(Int is pct, Int is activePct, Function is onUiScale){
		local Float is scaleVal: (pct as Float) / 100.0;
		return MenuEntry(
			label: "{{pct}}%",
			kind: MenuEntryKind:RADIO,
			checked: pct == activePct,
			onSelect: { onUiScale(scaleVal); }
		);
	}

	## Builds the [BrowserMenuBar] and binds menu action callbacks.
	held Function of BrowserMenuBar is build(
		Function is onOpenProject,
		Function is onCloseProject,
		Function is onExit,
		Function is onThemePreset,
		Function is onUiScale,
		Function is onToggleFullColorEmoji,
		Function is onAbout,
		Boolean is isDark: false,
		Float is uiScale: 1.0,
		Boolean is fullColorEmoji: false
	){
		local BrowserMenuBar is out: BrowserMenuBar();
		local MenuEntry is openProjectItem: MenuEntry(
			label: BrowserStrings:BTN_OPEN_PROJECT,
			shortcut: 'Ctrl+O',
			onSelect: onOpenProject
		);
		out:openRecentEntry: MenuEntry(
			label: BrowserStrings:MENU_OPEN_RECENT,
			children: Array([MenuEntry(label: BrowserStrings:MENU_EMPTY, enabled: false)])
		);
		out:closeProjectEntry: MenuEntry(
			label: BrowserStrings:MENU_CLOSE_PROJECT,
			enabled: false,
			onSelect: onCloseProject
		);
		local MenuEntry is exitItem: MenuEntry(
			label: BrowserStrings:MENU_EXIT,
			shortcut: 'Ctrl+Q',
			onSelect: onExit
		);
		local MenuEntry is lightItem: MenuEntry(
			label: BrowserStrings:MENU_THEME_LIGHT,
			kind: MenuEntryKind:RADIO,
			checked: !isDark,
			shortcut: 'Ctrl+L',
			onSelect: { onThemePreset(ThemePreset:LIGHT); }
		);
		local MenuEntry is darkItem: MenuEntry(
			label: BrowserStrings:MENU_THEME_DARK,
			kind: MenuEntryKind:RADIO,
			checked: isDark,
			shortcut: 'Ctrl+D',
			onSelect: { onThemePreset(ThemePreset:DARK); }
		);
		local Int is activePct: ((uiScale * 100.0) + 0.5) as Int;
		local Array of Int is scalePercents: Array([70, 85, 100, 110, 120, 135, 150]);
		local Array of MenuEntry is scaleItems: Array();
		scalePercents:each(action: local Function(Int is pct){
			scaleItems:add(item: BrowserMenuBar:makeScaleEntry(
				pct: pct,
				activePct: activePct,
				onUiScale: onUiScale
			));
		});
		local MenuEntry is fullColorEmojiItem: MenuEntry(
			label: BrowserStrings:MENU_FULL_COLOR_EMOJI,
			kind: MenuEntryKind:TOGGLE,
			checked: fullColorEmoji,
			onSelect: onToggleFullColorEmoji
		);
		local MenuEntry is aboutItem: MenuEntry(
			label: BrowserStrings:MENU_ABOUT,
			shortcut: 'Ctrl+A',
			onSelect: onAbout
		);

		out:menuBar: MenuBar(menus: Array([
			MenuEntry(label: BrowserStrings:MENU_FILE, shortcut: 'Alt+F', children: Array([openProjectItem, out:openRecentEntry, out:closeProjectEntry, exitItem])),
			MenuEntry(label: BrowserStrings:MENU_VIEW, shortcut: 'Alt+V', children: Array([
				MenuEntry(label: BrowserStrings:MENU_THEME, children: Array([lightItem, darkItem])),
				MenuEntry(label: BrowserStrings:MENU_SCALE, children: scaleItems),
				MenuEntry(kind: MenuEntryKind:SEPARATOR),
				fullColorEmojiItem
			])),
			MenuEntry(label: BrowserStrings:MENU_HELP, shortcut: 'Alt+H', children: Array([aboutItem]))
		]));
		return out;
	}
}
