#! Package specterm:view
#! Top [MenuBar] for [SpecTerm] bound to hoisted [ISpecTermCoordinator].

Class is TermMenuBar{
	replace [String] is namespace: ['specterm', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'scrap', [MenuBar, MenuEntry, MenuEntryKind]],
		['specterm', 'coordinator', 'interfaces', ISpecTermCoordinator],
		['specterm', 'util', TermStrings]
	];

	MenuBar is menuBar: ();

	held local Function of MenuEntry is makeScaleEntry(
		ISpecTermCoordinator is coord,
		Int is pct,
		Float is scaleVal,
		Int is activePct
	){
		return MenuEntry(
			label: "{{pct}}%",
			kind: MenuEntryKind:RADIO,
			checked: pct == activePct,
			onSelect: { coord:applyUiScale(scale: scaleVal); }
		);
	}

	held local Function of MenuEntry is makeFontEntry(
		ISpecTermCoordinator is coord,
		Int is ptInt,
		Float is ptVal,
		Int is activePt
	){
		return MenuEntry(
			label: "{{ptInt}}pt",
			kind: MenuEntryKind:RADIO,
			checked: ptInt == activePt,
			onSelect: { coord:applyFontPt(pt: ptVal); }
		);
	}

	## Builds the [TermMenuBar] bound to [coord].
	held Function of TermMenuBar is build(ISpecTermCoordinator is coord){
		local Boolean is isDark: coord:isDarkTheme();
		local Int is activePct: ((coord:activeUiScale() * 100.0) + 0.5) as Int;
		local Int is activePt: (coord:activeFontPt() + 0.5) as Int;
		local Array of MenuEntry is scaleItems: Array([
			TermMenuBar:makeScaleEntry(coord: coord, pct: 75, scaleVal: 0.75, activePct: activePct),
			TermMenuBar:makeScaleEntry(coord: coord, pct: 100, scaleVal: 1.0, activePct: activePct),
			TermMenuBar:makeScaleEntry(coord: coord, pct: 125, scaleVal: 1.25, activePct: activePct),
			TermMenuBar:makeScaleEntry(coord: coord, pct: 150, scaleVal: 1.5, activePct: activePct),
			TermMenuBar:makeScaleEntry(coord: coord, pct: 175, scaleVal: 1.75, activePct: activePct),
			TermMenuBar:makeScaleEntry(coord: coord, pct: 200, scaleVal: 2.0, activePct: activePct)
		]);
		local Array of MenuEntry is fontItems: Array([
			MenuEntry(label: TermStrings:MENU_TEXT_LARGER, shortcut: 'Ctrl+=', onSelect: coord:increaseFontPt),
			MenuEntry(label: TermStrings:MENU_TEXT_SMALLER, shortcut: 'Ctrl+-', onSelect: coord:decreaseFontPt),
			MenuEntry(label: TermStrings:MENU_TEXT_RESET, shortcut: 'Ctrl+0', onSelect: coord:resetFontPt),
			MenuEntry(kind: MenuEntryKind:SEPARATOR),
			TermMenuBar:makeFontEntry(coord: coord, ptInt: 10, ptVal: 10.0, activePt: activePt),
			TermMenuBar:makeFontEntry(coord: coord, ptInt: 12, ptVal: 12.0, activePt: activePt),
			TermMenuBar:makeFontEntry(coord: coord, ptInt: 13, ptVal: 13.0, activePt: activePt),
			TermMenuBar:makeFontEntry(coord: coord, ptInt: 14, ptVal: 14.0, activePt: activePt),
			TermMenuBar:makeFontEntry(coord: coord, ptInt: 16, ptVal: 16.0, activePt: activePt),
			TermMenuBar:makeFontEntry(coord: coord, ptInt: 18, ptVal: 18.0, activePt: activePt),
			TermMenuBar:makeFontEntry(coord: coord, ptInt: 20, ptVal: 20.0, activePt: activePt),
			TermMenuBar:makeFontEntry(coord: coord, ptInt: 24, ptVal: 24.0, activePt: activePt)
		]);
		local TermMenuBar is out: ();
		out:menuBar: MenuBar(menus: Array([
			MenuEntry(label: TermStrings:MENU_FILE, shortcut: 'Alt+F', children: Array([
				MenuEntry(label: TermStrings:MENU_NEW_SHELL, onSelect: coord:spawnNewShellTab),
				MenuEntry(kind: MenuEntryKind:SEPARATOR),
				MenuEntry(label: TermStrings:MENU_EXIT, onSelect: coord:requestExit)
			])),
			MenuEntry(label: TermStrings:MENU_VIEW, shortcut: 'Alt+V', children: Array([
				MenuEntry(label: TermStrings:MENU_THEME, children: Array([
					MenuEntry(label: TermStrings:MENU_THEME_LIGHT, kind: MenuEntryKind:RADIO, checked: !isDark, onSelect: coord:selectLightTheme),
					MenuEntry(label: TermStrings:MENU_THEME_DARK, kind: MenuEntryKind:RADIO, checked: isDark, onSelect: coord:selectDarkTheme)
				])),
				MenuEntry(label: TermStrings:MENU_SCALE, children: scaleItems),
				MenuEntry(label: TermStrings:MENU_TEXT_SIZE, children: fontItems)
			])),
			MenuEntry(label: TermStrings:MENU_HELP, shortcut: 'Alt+H', children: Array([
				MenuEntry(label: TermStrings:MENU_ABOUT, onSelect: coord:openAbout)
			]))
		]));
		return out;
	}
}
