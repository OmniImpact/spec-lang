#! Package suitshowcase:view
#! Bars, Tabs & Menus showcase view (Bar, MenuBar, TabBar, MenuDropdown, SelectDropdown).

Class is BarsView{
	replace [String] is namespace: ['suitshowcase', 'view'];

	merge [[String]] is using: [
		['base', 'sys', as Conditional()],
		['base', 'struct', Array],
		['base', 'suit', 'layout', [Node, Row, Column, Padding]],
		['base', 'scrap', [Label, Button, Switch, ScrollView, SelectDropdown, MenuDropdown, MenuBar, MenuEntry, MenuEntryKind, Bar, TabBar, Panel, Badge]],
		['suitshowcase', 'util', ShowcaseStrings],
		['suitshowcase', 'viewmodel', ShowcaseViewModel]
	];

	held Function of Node is buildBarsSection(ShowcaseViewModel is vm, Label is statusLbl){
		Column(
			gapPt: 10.0,
			children: Array([
				Label(text: 'Standalone Bar (Left / Center / Right)', bold: true),
				Bar(leftText: 'Document.spec', centerText: 'Ln 42, Col 8', rightText: 'UTF-8'),
				Label(text: 'Bar with Embedded Widgets', bold: true),
				Bar(
					leftWidgets: Array([
						Button(label: 'Run', compact: true, onClick: local Function(){
							statusLbl:setText(next: 'Bar embedded Run clicked');
							vm:requestRedraw();
						}),
						Switch(checked: true, onChange: local Function(Boolean is next){
							statusLbl:setText(next: 'Bar embedded Switch: ' . Conditional:if({ next }, { 'ON' }, { 'OFF' }));
							vm:requestRedraw();
						})
					]),
					centerText: 'Build Target',
					rightWidgets: Array([Badge(text: 'READY', accent: true)])
				)
			])
		)
	}

	held Function of Node is buildMenusSection(ShowcaseViewModel is vm, Label is statusLbl){
		local MenuEntry is mbToggleA: MenuEntry(label: 'Show Grid', kind: MenuEntryKind:TOGGLE, checked: true, shortcut: 'Ctrl+G');
		local MenuEntry is mbToggleB: MenuEntry(label: 'Snap to Guides', kind: MenuEntryKind:TOGGLE, checked: false, shortcut: 'Ctrl+S');
		local MenuEntry is mbUndo: MenuEntry(label: 'Undo', shortcut: 'Ctrl+Z', onSelect: local Function(){
			statusLbl:setText(next: 'MenuBar Action: Undo (Ctrl+Z)');
			vm:requestRedraw();
		});
		mbToggleA:onSelect: local Function(){
			statusLbl:setText(next: 'MenuBar Toggle: Show Grid = ' . Conditional:if({ mbToggleA:checked }, { 'ON' }, { 'OFF' }));
			vm:requestRedraw();
		};
		mbToggleB:onSelect: local Function(){
			statusLbl:setText(next: 'MenuBar Toggle: Snap = ' . Conditional:if({ mbToggleB:checked }, { 'ON' }, { 'OFF' }));
			vm:requestRedraw();
		};
		local MenuEntry is mbRad1: MenuEntry(label: '100% Zoom', kind: MenuEntryKind:RADIO, checked: true);
		local MenuEntry is mbRad2: MenuEntry(label: '150% Zoom', kind: MenuEntryKind:RADIO, checked: false);
		mbRad1:onSelect: local Function(){
			statusLbl:setText(next: 'MenuBar Radio: 100% Zoom');
			vm:requestRedraw();
		};
		mbRad2:onSelect: local Function(){
			mbRad1:checked: false;
			mbRad2:checked: true;
			statusLbl:setText(next: 'MenuBar Radio: 150% Zoom');
			vm:requestRedraw();
		};

		Column(
			gapPt: 10.0,
			children: Array([
				Label(text: 'Compact MenuBar (Radio, Checkbox, Separator, Submenu, Overflow & Trailing)', bold: true),
				MenuBar(
					useOsMenuBar: false,
					menus: Array([
						MenuEntry(label: 'File', shortcut: 'Alt+F', children: Array([
							MenuEntry(label: 'New', shortcut: 'Ctrl+N', onSelect: local Function(){ statusLbl:setText(next: 'Demo Menu: File -> New'); vm:requestRedraw(); }),
							mbUndo,
							MenuEntry(label: 'Disabled Item', enabled: false),
							MenuEntry(kind: MenuEntryKind:SEPARATOR),
							MenuEntry(label: 'Export', children: Array([
								MenuEntry(label: 'PNG', onSelect: local Function(){ statusLbl:setText(next: 'Demo Menu: Export PNG'); vm:requestRedraw(); }),
								MenuEntry(label: 'SVG', onSelect: local Function(){ statusLbl:setText(next: 'Demo Menu: Export SVG'); vm:requestRedraw(); })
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

	held Function of Node is buildTabsAndDropdownsSection(ShowcaseViewModel is vm, Label is statusLbl){
		Column(
			gapPt: 10.0,
			children: Array([
				Label(text: 'Standalone TabBar (not attached to a TabContainer)', bold: true),
				TabBar(
					tabs: Array(['Files', 'Search', 'Git', 'Debug', 'Extensions']),
					selectedIndex: 0,
					onSelect: local Function(Int is idx){
						statusLbl:setText(next: 'Standalone TabBar: Tab ' . (idx as String));
						vm:requestRedraw();
					}
				),
				Label(text: 'Standalone TabBar with Overflow Scroll & Menu', bold: true),
				Panel(
					widthPt: 290.0,
					child: TabBar(
						tabs: Array(['Overview', 'Metrics', 'Logs', 'Traces', 'Profiles', 'Alerts', 'Settings', 'Audit']),
						selectedIndex: 0,
						onSelect: local Function(Int is idx){
							statusLbl:setText(next: 'Overflow TabBar: Tab ' . (idx as String));
							vm:requestRedraw();
						}
					)
				),
				Label(text: 'Dropdowns & Menus', bold: true),
				Row(
					gapPt: 8.0,
					children: Array([
						MenuDropdown(title: 'File', items: Array(['New', 'Open', 'Save', 'Export']), onSelect: local Function(Int is idx){
							statusLbl:setText(next: 'File menu item #' . (idx as String));
							vm:requestRedraw();
						}),
						SelectDropdown(options: Array(['Default', 'Compact', 'Comfortable']), selectedIndex: 0, onSelect: local Function(Int is idx){
							statusLbl:setText(next: 'Density: #' . (idx as String));
							vm:requestRedraw();
						})
					])
				)
			])
		)
	}

	held Function of Node is build(ShowcaseViewModel is vm){
		local Label is statusLbl: Label(text: ShowcaseStrings:DEFAULT_BARS_STATUS, muted: true);
		ScrollView(
			child: Padding(
				all: 12.0,
				child: Column(
					gapPt: 10.0,
					children: Array([
						Label(text: 'Bars, Tabs & Menus', sizeMultiplier: 1.25, bold: true),
						statusLbl,
						BarsView:buildBarsSection(vm: vm, statusLbl: statusLbl),
						BarsView:buildMenusSection(vm: vm, statusLbl: statusLbl),
						BarsView:buildTabsAndDropdownsSection(vm: vm, statusLbl: statusLbl)
					])
				)
			),
			showEndCaps: true,
			showJumpButtons: true
		)
	}
}
