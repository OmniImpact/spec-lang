#! Package suitshowcase:view
#! Surface & Container showcase view (Panel, Padding, Center, Section, Grid, Flow, GridFlex, ZStack, ScrollView, TabContainer, NavStack).

Class of SuitView is SurfaceView{
	replace [String] is namespace: ['suitshowcase', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'fabric', Color],
		['base', 'stitch', SuitView],
		['suitshowcase', 'coordinator', 'interfaces', ISurfaceCoordinator]
	];

	local held Function of Node is makeVerticalScrollDemo(Boolean is compact){
		Panel(
			heightPt: 100.0,
			child: ScrollView(
				compact: compact,
				showEndCaps: true,
				showJumpButtons: true,
				child: Column(
					gapPt: 4.0,
					children: Array([
						Label(text: 'Scrollable row #1'), Label(text: 'Scrollable row #2'),
						Label(text: 'Scrollable row #3'), Label(text: 'Scrollable row #4'),
						Label(text: 'Scrollable row #5'), Label(text: 'Scrollable row #6'),
						Label(text: 'Scrollable row #7'), Label(text: 'Scrollable row #8'),
						Label(text: 'Scrollable row #9'), Label(text: 'Scrollable row #10'),
						Label(text: 'Scrollable row #11'), Label(text: 'Scrollable row #12')
					])
				)
			)
		)
	}

	local held Function of Node is makeHorizontalScrollDemo(Boolean is compact){
		Panel(
			heightPt: 66.0,
			child: ScrollView(
				horizontal: true,
				compact: compact,
				showEndCaps: true,
				showJumpButtons: true,
				child: Padding(
					all: 6.0,
					child: Row(
						gapPt: 8.0,
						children: Array([
							Button(label: 'Item 1'), Button(label: 'Item 2'), Button(label: 'Item 3'),
							Button(label: 'Item 4'), Button(label: 'Item 5'), Button(label: 'Item 6'),
							Button(label: 'Item 7'), Button(label: 'Item 8'), Button(label: 'Item 9'),
							Button(label: 'Item 10'), Button(label: 'Item 11'), Button(label: 'Item 12')
						])
					)
				)
			)
		)
	}

	local held Function of Node is makeBothScrollDemo(Boolean is compact){
		Panel(
			heightPt: 110.0,
			child: ScrollView(
				horizontal: true,
				compact: compact,
				showEndCaps: true,
				showJumpButtons: true,
				child: Padding(
					all: 4.0,
					child: Grid(
						columns: 6,
						colGapPt: 8.0,
						rowGapPt: 4.0,
						children: Array([
							Label(text: 'Cell 1,1'), Label(text: 'Cell 1,2'), Label(text: 'Cell 1,3'), Label(text: 'Cell 1,4'), Label(text: 'Cell 1,5'), Label(text: 'Cell 1,6'),
							Label(text: 'Cell 2,1'), Label(text: 'Cell 2,2'), Label(text: 'Cell 2,3'), Label(text: 'Cell 2,4'), Label(text: 'Cell 2,5'), Label(text: 'Cell 2,6'),
							Label(text: 'Cell 3,1'), Label(text: 'Cell 3,2'), Label(text: 'Cell 3,3'), Label(text: 'Cell 3,4'), Label(text: 'Cell 3,5'), Label(text: 'Cell 3,6'),
							Label(text: 'Cell 4,1'), Label(text: 'Cell 4,2'), Label(text: 'Cell 4,3'), Label(text: 'Cell 4,4'), Label(text: 'Cell 4,5'), Label(text: 'Cell 4,6'),
							Label(text: 'Cell 5,1'), Label(text: 'Cell 5,2'), Label(text: 'Cell 5,3'), Label(text: 'Cell 5,4'), Label(text: 'Cell 5,5'), Label(text: 'Cell 5,6'),
							Label(text: 'Cell 6,1'), Label(text: 'Cell 6,2'), Label(text: 'Cell 6,3'), Label(text: 'Cell 6,4'), Label(text: 'Cell 6,5'), Label(text: 'Cell 6,6'),
							Label(text: 'Cell 7,1'), Label(text: 'Cell 7,2'), Label(text: 'Cell 7,3'), Label(text: 'Cell 7,4'), Label(text: 'Cell 7,5'), Label(text: 'Cell 7,6'),
							Label(text: 'Cell 8,1'), Label(text: 'Cell 8,2'), Label(text: 'Cell 8,3'), Label(text: 'Cell 8,4'), Label(text: 'Cell 8,5'), Label(text: 'Cell 8,6')
						])
					)
				)
			)
		)
	}

	held Function of Node is buildPanelsAndSections(ISurfaceCoordinator is coord){
		Column(
			gapPt: 12.0,
			children: Array([
				Label(text: 'Panel, Padding & Center', bold: true),
				Panel(
					heightPt: 54.0,
					child: Padding(
						all: 8.0,
						child: Row(
							gapPt: 8.0,
							flexFlags: Array([true, false]),
							children: Array([
								Label(text: 'Panel (theme:panel) + Padding'),
								Button(label: 'Action')
							])
						)
					)
				),
				Panel(heightPt: 64.0, child: Center(child: Button(label: 'Centered inside Panel'))),
				Label(text: 'Section, SectionH & SectionV', bold: true),
				SectionH(
					segmented: true,
					options: Array(['Alpha', 'Beta', 'Gamma', 'Delta']),
					selectedIndex: 0,
					onSelect: coord:onSectionChanged
				),
				Row(
					gapPt: 12.0,
					children: Array([
						Section(
							title: 'Titled Section',
							children: Array([Label(text: 'Item A'), Label(text: 'Item B', muted: true)]),
							gapPt: 4.0
						),
						SectionV(
							segmented: true,
							options: Array(['Top', 'Middle', 'Bottom']),
							selectedIndex: 1,
							onSelect: coord:onSectionChanged
						)
					])
				)
			])
		)
	}

	held Function of Node is buildGridsAndSplitsSection(){
		Column(
			gapPt: 12.0,
			children: Array([
				Label(text: 'Row, Column & Grid', bold: true),
				Panel(
					child: Grid(
						columns: 3,
						colGapPt: 6.0,
						rowGapPt: 6.0,
						children: Array([
							Button(label: 'Cell 1'), Button(label: 'Cell 2'), Button(label: 'Cell 3'),
							Button(label: 'Cell 4'), Button(label: 'Cell 5'), Button(label: 'Cell 6')
						])
					)
				),
				Label(text: 'FlowH & FlowV (Wrapping)', bold: true),
				Panel(
					child: FlowH(
						mainGapPt: 6.0,
						crossGapPt: 6.0,
						children: Array([
							Button(label: 'Tag One'), Button(label: 'Tag Two'), Button(label: 'Tag Three'),
							Button(label: 'Tag Four'), Button(label: 'Tag Five'), Button(label: 'Tag Six')
						])
					)
				),
				Panel(
					heightPt: 90.0,
					child: FlowV(
						mainGapPt: 6.0,
						crossGapPt: 8.0,
						children: Array([
							Button(label: 'V1'), Button(label: 'V2'), Button(label: 'V3'),
							Button(label: 'V4'), Button(label: 'V5'), Button(label: 'V6')
						])
					)
				),
				Label(text: 'GridFlexH & GridFlexV (Resizable Splits)', bold: true),
				Panel(
					heightPt: 68.0,
					child: GridFlexH(
						spacingPt: 5.0,
						panels: Array([
							GridFlexPanel(child: Center(child: Label(text: 'Left Pane')), sizePt: 140.0, minSizePt: 70.0, flex: false),
							GridFlexPanel(child: Center(child: Label(text: 'Right Flex Pane')), flex: true)
						])
					)
				),
				Panel(
					heightPt: 100.0,
					child: GridFlexV(
						spacingPt: 5.0,
						panels: Array([
							GridFlexPanel(child: Center(child: Label(text: 'Top Pane')), sizePt: 44.0, minSizePt: 26.0, flex: false),
							GridFlexPanel(child: Center(child: Label(text: 'Bottom Flex Pane')), flex: true)
						])
					)
				),
				Label(text: 'ZStack (Layered Overlay)', bold: true),
				ZStack(children: Array([
					Panel(heightPt: 60.0),
					Center(child: Button(label: 'Layered over Panel via ZStack'))
				]))
			])
		)
	}

	held Function of Node is buildScrollDemosSection(){
		Column(
			gapPt: 10.0,
			children: Array([
				Label(text: 'ScrollView (Standard vs Compact Scrollbars)', bold: true),
				Row(
					children: Array([Label(text: 'Standard', muted: true), Label(text: 'Compact', muted: true)]),
					gapPt: 10.0,
					flexFlags: Array([true, true])
				),
				Label(text: 'Vertical'),
				Row(
					children: Array([SurfaceView:makeVerticalScrollDemo(compact: false), SurfaceView:makeVerticalScrollDemo(compact: true)]),
					gapPt: 10.0,
					flexFlags: Array([true, true])
				),
				Label(text: 'Horizontal'),
				Row(
					children: Array([SurfaceView:makeHorizontalScrollDemo(compact: false), SurfaceView:makeHorizontalScrollDemo(compact: true)]),
					gapPt: 10.0,
					flexFlags: Array([true, true])
				),
				Label(text: 'Both Horizontal & Vertical'),
				Row(
					children: Array([SurfaceView:makeBothScrollDemo(compact: false), SurfaceView:makeBothScrollDemo(compact: true)]),
					gapPt: 10.0,
					flexFlags: Array([true, true])
				)
			])
		)
	}

	held Function of Node is buildTabsNavAndDropdownsSection(ISurfaceCoordinator is coord){
		Column(
			gapPt: 12.0,
			children: Array([
				Label(text: 'TabContainer (Surface + Edge Switcher)', bold: true),
				SectionH(
					segmented: true,
					options: Array(['TOP', 'BOTTOM', 'LEFT', 'RIGHT']),
					selectedIndex: 0,
					onSelect: coord:selectTabEdge
				),
				Panel(
					heightPt: 120.0,
					child: TabContainer(
						titles: Array(['Overview', 'Details', 'Extra']),
						pages: Array([
							Label(text: 'TabContainer content area rendered with theme:surface.'),
							Label(text: 'Active tab seamlessly blends into the surface edge.'),
							Label(text: 'Switch TabEdge below to TOP, BOTTOM, LEFT, or RIGHT.')
						]),
						edge: coord:tabEdge(),
						onTabChange: coord:onTabChanged
					)
				),
				Label(text: 'NavStack (Route Stack)', bold: true),
				Row(
					gapPt: 6.0,
					children: Array([
						Button(label: 'Route 1', onClick: coord:goRouteOne),
						Button(label: 'Route 2', onClick: coord:goRouteTwo),
						Button(label: 'Route 3', onClick: coord:goRouteThree),
						Button(label: 'Pop', onClick: coord:popRoute)
					])
				),
				Panel(
					heightPt: 46.0,
					child: NavStack(
						route: coord:inlineRoute(),
						routes: Array([
							NavRoute(name: 'one', child: Label(text: 'Route 1: Initial view')),
							NavRoute(name: 'two', child: Label(text: 'Route 2: Pushed view')),
							NavRoute(name: 'three', child: Label(text: 'Route 3: Deepest view'))
						])
					)
				),
				Label(text: 'Dropdowns (Select, Color & Menu)', bold: true),
				Row(
					gapPt: 8.0,
					children: Array([
						SelectDropdown(
							options: Array(['Light', 'Dark', 'Marble', 'Slate']),
							selectedIndex: 0,
							onSelect: coord:onSelectDropdown
						),
						ColorSwatchDropdown(
							color: Color(r: 90, g: 150, b: 235, a: 220),
							showAlpha: true,
							onChange: coord:onColorDropdown
						),
						MenuDropdown(
							title: 'Actions',
							items: Array(['Duplicate', 'Rename', 'Export', 'Delete']),
							onSelect: coord:onMenuDropdown
						)
					])
				),
				Label(text: coord:dropdownStatusText(), muted: true)
			])
		)
	}

	held Function of Node is build(ISurfaceCoordinator is coord){
		ScrollView(
			child: Padding(
				all: 12.0,
				child: Column(
					gapPt: 12.0,
					children: Array([
						Label(text: 'Surface & Container', sizeMultiplier: 1.25, bold: true),
						SurfaceView:buildPanelsAndSections(coord: coord),
						SurfaceView:buildGridsAndSplitsSection(),
						SurfaceView:buildScrollDemosSection(),
						SurfaceView:buildTabsNavAndDropdownsSection(coord: coord)
					])
				)
			),
			showEndCaps: true,
			showJumpButtons: true
		)
	}
}
