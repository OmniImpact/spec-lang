#! Package suitshowcase:view
#! Bars, Tabs & Menus showcase view (Bar, MenuBar, TabBar, MenuDropdown, SelectDropdown).

Class of SuitView is BarsView{
	replace [String] is namespace: ['suitshowcase', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', TextEmitter],
		['base', 'stitch', SuitView],
		['base', 'scrap', [MenuEntry, MenuEntryKind]],
		['suitshowcase', 'util', ShowcaseStrings],
		['suitshowcase', 'viewmodel', ShowcaseViewModel]
	];

	held Function of Node is buildBarsSection(TextEmitter is statusEm){
		Column(
			gapPt: 10.0,
			children: Array([
				Label(text: 'Standalone Bar (Left / Center / Right)', bold: true),
				Bar(leftText: 'Document.spec', centerText: 'Ln 42, Col 8', rightText: 'UTF-8'),
				Label(text: 'Bar with Embedded Widgets', bold: true),
				Bar(
					leftWidgets: Array([
						Button(label: 'Run', compact: true, onClick: { statusEm:emit(value: 'Bar embedded Run clicked'); }),
						Switch(checked: true, onChange: local Function(Boolean is next){
							local String is state: Conditional:if({ next }, { 'ON' }, { 'OFF' });
							statusEm:emit(value: "Bar embedded Switch: {{state}}");
						})
					]),
					centerText: 'Build Target',
					rightWidgets: Array([Badge(text: 'READY', accent: true)])
				)
			])
		)
	}

	held Function of Node is buildMenusSection(TextEmitter is statusEm){
		local MenuEntry is mbToggleA: MenuEntry(label: 'Show Grid', kind: MenuEntryKind:TOGGLE, checked: true, shortcut: 'Ctrl+G');
		local MenuEntry is mbToggleB: MenuEntry(label: 'Snap to Guides', kind: MenuEntryKind:TOGGLE, checked: false, shortcut: 'Ctrl+S');
		local MenuEntry is mbUndo: MenuEntry(label: 'Undo', shortcut: 'Ctrl+Z', onSelect: { statusEm:emit(value: 'MenuBar Action: Undo (Ctrl+Z)'); });
		mbToggleA:onSelect: {
			local String is state: Conditional:if({ mbToggleA:checked }, { 'ON' }, { 'OFF' });
			statusEm:emit(value: "MenuBar Toggle: Show Grid = {{state}}");
		};
		mbToggleB:onSelect: {
			local String is state: Conditional:if({ mbToggleB:checked }, { 'ON' }, { 'OFF' });
			statusEm:emit(value: "MenuBar Toggle: Snap = {{state}}");
		};
		local MenuEntry is mbRad1: MenuEntry(label: '100% Zoom', kind: MenuEntryKind:RADIO, checked: true);
		local MenuEntry is mbRad2: MenuEntry(label: '150% Zoom', kind: MenuEntryKind:RADIO, checked: false);
		mbRad1:onSelect: { statusEm:emit(value: 'MenuBar Radio: 100% Zoom'); };
		mbRad2:onSelect: {
			mbRad1:checked: false;
			mbRad2:checked: true;
			statusEm:emit(value: 'MenuBar Radio: 150% Zoom');
		};

		Column(
			gapPt: 10.0,
			children: Array([
				Label(text: 'Compact MenuBar (Radio, Checkbox, Separator, Submenu, Overflow & Trailing)', bold: true),
				MenuBar(
					useOsMenuBar: false,
					menus: Array([
						MenuEntry(label: 'File', shortcut: 'Alt+F', children: Array([
							MenuEntry(label: 'New', shortcut: 'Ctrl+N', onSelect: { statusEm:emit(value: 'Demo Menu: File -> New'); }),
							mbUndo,
							MenuEntry(label: 'Disabled Item', enabled: false),
							MenuEntry(kind: MenuEntryKind:SEPARATOR),
							MenuEntry(label: 'Export', children: Array([
								MenuEntry(label: 'PNG', onSelect: { statusEm:emit(value: 'Demo Menu: Export PNG'); }),
								MenuEntry(label: 'SVG', onSelect: { statusEm:emit(value: 'Demo Menu: Export SVG'); })
							]))
						])),
						MenuEntry(label: 'View', shortcut: 'Alt+V', children: Array([
							mbToggleA,
							mbToggleB,
							MenuEntry(kind: MenuEntryKind:SEPARATOR),
							mbRad1,
							mbRad2
						])),
						MenuEntry(label: 'Edit', children: Array([MenuEntry(label: 'Undo')])),
						MenuEntry(label: 'Tools', children: Array([MenuEntry(label: 'Inspect')])),
						MenuEntry(label: 'Window', children: Array([MenuEntry(label: 'Reset Layout')]))
					]),
					trailing: Array([Badge(text: 'v2')]),
					drawChrome: true
				),
				Label(text: 'Compact MenuBar with Overflow ("...")', bold: true),
				MenuBar(
					menus: Array([
						MenuEntry(label: 'File', children: Array([MenuEntry(label: 'New')])),
						MenuEntry(label: 'Edit', children: Array([MenuEntry(label: 'Undo')])),
						MenuEntry(label: 'View', children: Array([MenuEntry(label: 'Zoom')])),
						MenuEntry(label: 'Tools', children: Array([MenuEntry(label: 'Inspect')])),
						MenuEntry(label: 'Window', children: Array([MenuEntry(label: 'Reset')])),
						MenuEntry(label: 'Help', children: Array([MenuEntry(label: 'Docs')]))
					]),
					trailing: Array([Badge(text: 'OV')]),
					drawChrome: true,
					widthPt: 260.0
				)
			])
		)
	}

	held Function of Node is buildTabsAndDropdownsSection(TextEmitter is statusEm){
		Column(
			gapPt: 10.0,
			children: Array([
				Label(text: 'Standalone TabBar (not attached to a TabContainer)', bold: true),
				TabBar(
					tabs: Array(['Files', 'Search', 'Git', 'Debug', 'Extensions']),
					selectedIndex: 0,
					onSelect: local Function(Int is idx){ statusEm:emit(value: "Standalone TabBar: Tab {{idx}}"); }
				),
				Label(text: 'Standalone TabBar with Overflow Scroll & Menu', bold: true),
				Panel(
					widthPt: 290.0,
					child: TabBar(
						tabs: Array(['Overview', 'Metrics', 'Logs', 'Traces', 'Profiles', 'Alerts', 'Settings', 'Audit']),
						selectedIndex: 0,
						onSelect: local Function(Int is idx){ statusEm:emit(value: "Overflow TabBar: Tab {{idx}}"); }
					)
				),
				Label(text: 'Dropdowns & Menus', bold: true),
				Row(
					gapPt: 8.0,
					children: Array([
						MenuDropdown(title: 'File', items: Array(['New', 'Open', 'Save', 'Export']), onSelect: local Function(Int is idx){
							statusEm:emit(value: "File menu item #{{idx}}");
						}),
						SelectDropdown(options: Array(['Default', 'Compact', 'Comfortable']), selectedIndex: 0, onSelect: local Function(Int is idx){
							statusEm:emit(value: "Density: #{{idx}}");
						})
					])
				)
			])
		)
	}

	held Function of Node is build(ShowcaseViewModel is _vm){
		local TextEmitter is statusEm: TextEmitter(initial: ShowcaseStrings:DEFAULT_BARS_STATUS);
		ScrollView(
			child: Padding(
				all: 12.0,
				child: Column(
					gapPt: 10.0,
					children: Array([
						Label(text: 'Bars, Tabs & Menus', sizeMultiplier: 1.25, bold: true),
						Label(text: statusEm, muted: true),
						BarsView:buildBarsSection(statusEm: statusEm),
						BarsView:buildMenusSection(statusEm: statusEm),
						BarsView:buildTabsAndDropdownsSection(statusEm: statusEm)
					])
				)
			),
			showEndCaps: true,
			showJumpButtons: true
		)
	}
}
