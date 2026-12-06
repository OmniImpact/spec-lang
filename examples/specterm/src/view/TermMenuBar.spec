#! Package specterm:view
#! Top [MenuBar] for [SpecTerm] providing File -> Exit, View -> Theme/Scale/Text Size, and Help -> About.

Class is TermMenuBar{
	replace [String] is namespace: ['specterm', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'fabric', ThemePreset],
		['base', 'scrap', [MenuBar, MenuEntry, MenuEntryKind]],
		['specterm', 'util', TermStrings]
	];

	MenuBar is menuBar: MenuBar();

	held local Function of MenuEntry is makeScaleEntry(Int is pct, Float is scaleVal, Int is activePct, Function is onUiScale){
		return MenuEntry(
			label: "{{pct}}%",
			kind: MenuEntryKind:RADIO,
			checked: pct == activePct,
			onSelect: { onUiScale(scaleVal); }
		);
	}

	held local Function of MenuEntry is makeFontEntry(Int is ptInt, Float is ptVal, Int is activePt, Function is onFontPt){
		return MenuEntry(
			label: "{{ptInt}}pt",
			kind: MenuEntryKind:RADIO,
			checked: ptInt == activePt,
			onSelect: { onFontPt(ptVal); }
		);
	}

	## Builds the [TermMenuBar] wired to new-shell, theme, scale, text size, about, and exit callbacks.
	held Function of TermMenuBar is build(
		Function is onNewShell,
		Function is onExit,
		Function is onThemePreset,
		Function is onUiScale,
		Function is onFontPt,
		Function is onFontDelta,
		Function is onAbout,
		Boolean is isDark: true,
		Float is uiScale: 1.0,
		Float is fontPt: 13.0
	){
		local TermMenuBar is out: TermMenuBar();

		local MenuEntry is newShellItem: MenuEntry(
			label: TermStrings:MENU_NEW_SHELL,
			onSelect: onNewShell
		);
		local MenuEntry is exitItem: MenuEntry(
			label: TermStrings:MENU_EXIT,
			onSelect: onExit
		);

		local MenuEntry is lightItem: MenuEntry(
			label: TermStrings:MENU_THEME_LIGHT,
			kind: MenuEntryKind:RADIO,
			checked: !isDark,
			onSelect: { onThemePreset(ThemePreset:LIGHT); }
		);
		local MenuEntry is darkItem: MenuEntry(
			label: TermStrings:MENU_THEME_DARK,
			kind: MenuEntryKind:RADIO,
			checked: isDark,
			onSelect: { onThemePreset(ThemePreset:DARK); }
		);

		local Int is activePct: ((uiScale * 100.0) + 0.5) as Int;
		local Array of MenuEntry is scaleItems: Array([
			TermMenuBar:makeScaleEntry(pct: 75, scaleVal: 0.75, activePct: activePct, onUiScale: onUiScale),
			TermMenuBar:makeScaleEntry(pct: 100, scaleVal: 1.0, activePct: activePct, onUiScale: onUiScale),
			TermMenuBar:makeScaleEntry(pct: 125, scaleVal: 1.25, activePct: activePct, onUiScale: onUiScale),
			TermMenuBar:makeScaleEntry(pct: 150, scaleVal: 1.5, activePct: activePct, onUiScale: onUiScale),
			TermMenuBar:makeScaleEntry(pct: 175, scaleVal: 1.75, activePct: activePct, onUiScale: onUiScale),
			TermMenuBar:makeScaleEntry(pct: 200, scaleVal: 2.0, activePct: activePct, onUiScale: onUiScale)
		]);

		local Int is activePt: (fontPt + 0.5) as Int;
		local Array of MenuEntry is fontItems: Array([
			MenuEntry(label: TermStrings:MENU_TEXT_LARGER, shortcut: 'Ctrl+=', onSelect: { onFontDelta(1.0); }),
			MenuEntry(label: TermStrings:MENU_TEXT_SMALLER, shortcut: 'Ctrl+-', onSelect: { onFontDelta(-1.0); }),
			MenuEntry(label: TermStrings:MENU_TEXT_RESET, shortcut: 'Ctrl+0', onSelect: { onFontPt(13.0); }),
			MenuEntry(kind: MenuEntryKind:SEPARATOR),
			TermMenuBar:makeFontEntry(ptInt: 10, ptVal: 10.0, activePt: activePt, onFontPt: onFontPt),
			TermMenuBar:makeFontEntry(ptInt: 12, ptVal: 12.0, activePt: activePt, onFontPt: onFontPt),
			TermMenuBar:makeFontEntry(ptInt: 13, ptVal: 13.0, activePt: activePt, onFontPt: onFontPt),
			TermMenuBar:makeFontEntry(ptInt: 14, ptVal: 14.0, activePt: activePt, onFontPt: onFontPt),
			TermMenuBar:makeFontEntry(ptInt: 16, ptVal: 16.0, activePt: activePt, onFontPt: onFontPt),
			TermMenuBar:makeFontEntry(ptInt: 18, ptVal: 18.0, activePt: activePt, onFontPt: onFontPt),
			TermMenuBar:makeFontEntry(ptInt: 20, ptVal: 20.0, activePt: activePt, onFontPt: onFontPt),
			TermMenuBar:makeFontEntry(ptInt: 24, ptVal: 24.0, activePt: activePt, onFontPt: onFontPt)
		]);

		local MenuEntry is aboutItem: MenuEntry(
			label: TermStrings:MENU_ABOUT,
			onSelect: onAbout
		);

		out:menuBar: MenuBar(menus: Array([
			MenuEntry(label: TermStrings:MENU_FILE, shortcut: 'Alt+F', children: Array([
				newShellItem,
				MenuEntry(kind: MenuEntryKind:SEPARATOR),
				exitItem
			])),
			MenuEntry(label: TermStrings:MENU_VIEW, shortcut: 'Alt+V', children: Array([
				MenuEntry(label: TermStrings:MENU_THEME, children: Array([lightItem, darkItem])),
				MenuEntry(label: TermStrings:MENU_SCALE, children: scaleItems),
				MenuEntry(label: TermStrings:MENU_TEXT_SIZE, children: fontItems)
			])),
			MenuEntry(label: TermStrings:MENU_HELP, shortcut: 'Alt+H', children: Array([aboutItem]))
		]));
		return out;
	}
}
