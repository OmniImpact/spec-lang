#! Package suitshowcase:view
#! Bars, Tabs & Menus showcase view (Bar, MenuBar, TabBar, MenuDropdown, SelectDropdown).

Class of SuitView is BarsView{
	replace [String] is namespace: ['suitshowcase', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'stitch', SuitView],
		['base', 'scrap', [MenuEntry, MenuEntryKind]],
		['suitshowcase', 'coordinator', 'interfaces', IBarsCoordinator]
	];

	held Function of Node is buildBarsSection(IBarsCoordinator is coord){
		Column(
			gapPt: 10.0,
			children: Array([
				Label(text: 'Standalone Bar (Left / Center / Right)', bold: true),
				Bar(leftText: 'Document.spec', centerText: 'Ln 42, Col 8', rightText: 'UTF-8'),
				Label(text: 'Bar with Embedded Widgets', bold: true),
				Bar(
					leftWidgets: Array([
						Button(label: 'Run', compact: true, onClick: coord:onRunClick),
						Switch(checked: true, onChange: coord:onEmbeddedSwitch)
					]),
					centerText: 'Build Target',
					rightWidgets: Array([Badge(text: 'READY', accent: true)])
				)
			])
		)
	}

	held Function of Node is buildMenusSection(IBarsCoordinator is coord){
		Column(
			gapPt: 10.0,
			children: Array([
				Label(text: 'Compact MenuBar (Radio, Checkbox, Separator, Submenu, Overflow & Trailing)', bold: true),
				MenuBar(
					useOsMenuBar: false,
					menus: Array([
						MenuEntry(label: 'File', shortcut: 'Alt+F', children: Array([
							MenuEntry(label: 'New', shortcut: 'Ctrl+N', onSelect: coord:onFileNew),
							MenuEntry(label: 'Undo', shortcut: 'Ctrl+Z', onSelect: coord:onUndo),
							MenuEntry(label: 'Disabled Item', enabled: false),
							MenuEntry(kind: MenuEntryKind:SEPARATOR),
							MenuEntry(label: 'Export', children: Array([
								MenuEntry(label: 'PNG', onSelect: coord:onExportPng),
								MenuEntry(label: 'SVG', onSelect: coord:onExportSvg)
							]))
						])),
						MenuEntry(label: 'View', shortcut: 'Alt+V', children: Array([
							MenuEntry(label: 'Show Grid', kind: MenuEntryKind:TOGGLE, checked: true, shortcut: 'Ctrl+G', onSelect: coord:onToggleGrid),
							MenuEntry(label: 'Snap to Guides', kind: MenuEntryKind:TOGGLE, checked: false, shortcut: 'Ctrl+S', onSelect: coord:onToggleSnap),
							MenuEntry(kind: MenuEntryKind:SEPARATOR),
							MenuEntry(label: '100% Zoom', kind: MenuEntryKind:RADIO, checked: true, onSelect: coord:onZoom100),
							MenuEntry(label: '150% Zoom', kind: MenuEntryKind:RADIO, checked: false, onSelect: coord:onZoom150)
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

	held Function of Node is buildTabsAndDropdownsSection(IBarsCoordinator is coord){
		Column(
			gapPt: 10.0,
			children: Array([
				Label(text: 'Standalone TabBar (not attached to a TabContainer)', bold: true),
				TabBar(
					tabs: Array(['Files', 'Search', 'Git', 'Debug', 'Extensions']),
					selectedIndex: 0,
					onSelect: coord:onTabSelect
				),
				Label(text: 'Standalone TabBar with Overflow Scroll & Menu', bold: true),
				Panel(
					widthPt: 290.0,
					child: TabBar(
						tabs: Array(['Overview', 'Metrics', 'Logs', 'Traces', 'Profiles', 'Alerts', 'Settings', 'Audit']),
						selectedIndex: 0,
						onSelect: coord:onOverflowTabSelect
					)
				),
				Label(text: 'Dropdowns & Menus', bold: true),
				Row(
					gapPt: 8.0,
					children: Array([
						MenuDropdown(title: 'File', items: Array(['New', 'Open', 'Save', 'Export']), onSelect: coord:onFileMenuSelect),
						SelectDropdown(options: Array(['Default', 'Compact', 'Comfortable']), selectedIndex: 0, onSelect: coord:onDensitySelect)
					])
				)
			])
		)
	}

	held Function of Node is build(IBarsCoordinator is coord){
		ScrollView(
			child: Padding(
				all: 12.0,
				child: Column(
					gapPt: 10.0,
					children: Array([
						Label(text: 'Bars, Tabs & Menus', sizeMultiplier: 1.25, bold: true),
						Label(text: coord:statusText(), muted: true),
						BarsView:buildBarsSection(coord: coord),
						BarsView:buildMenusSection(coord: coord),
						BarsView:buildTabsAndDropdownsSection(coord: coord)
					])
				)
			),
			showEndCaps: true,
			showJumpButtons: true
		)
	}
}
