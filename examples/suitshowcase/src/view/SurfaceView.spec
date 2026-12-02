#! Package suitshowcase:view
#! Surface & Container showcase view (Panel, Padding, Center, Section, Grid, Flow, GridFlex, ZStack, ScrollView, TabContainer, NavStack).

Class is SurfaceView{
	replace [String] is namespace: ['suitshowcase', 'view'];

	merge [[String]] is using: [
		['base', 'sys', as Conditional()],
		['base', 'sys', as Loops()],
		['base', 'struct', Array],
		['base', 'signal', TextEmitter],
		['base', 'fabric', Color],
		['base', 'suit', 'layout', [Node, Row, Column, Center, Padding, Grid, FlowH, FlowV, ZStack, NavRoute, NavStack, GridFlexPanel, GridFlexH, GridFlexV]],
		['base', 'scrap', [Label, Button, ScrollView, SelectDropdown, ColorSwatchDropdown, MenuDropdown, TabEdge, TabContainer, Section, SectionH, SectionV, Panel]],
		['suitshowcase', 'viewmodel', ShowcaseViewModel]
	];

	local held Function of Node is makeVerticalScrollDemo(Boolean is compact){
		local Column is inner: Column(gapPt: 4.0);
		local Int is i: 0;
		Loops:while({ i < 12 }, {
			inner:addChild(child: Label(text: 'Scrollable row #' . ((i + 1) as String)));
			i: i + 1;
		});
		Panel(
			child: ScrollView(child: inner, compact: compact, showEndCaps: true, showJumpButtons: true),
			heightPt: 100.0
		)
	}

	local held Function of Node is makeHorizontalScrollDemo(Boolean is compact){
		local Row is inner: Row(gapPt: 8.0);
		local Int is i: 0;
		Loops:while({ i < 14 }, {
			inner:addChild(child: Button(label: 'Item ' . ((i + 1) as String)));
			i: i + 1;
		});
		Panel(
			child: ScrollView(child: Padding(all: 6.0, child: inner), horizontal: true, compact: compact, showEndCaps: true, showJumpButtons: true),
			heightPt: 66.0
		)
	}

	local held Function of Node is makeBothScrollDemo(Boolean is compact){
		local Column is inner: Column(gapPt: 4.0);
		local Int is r: 0;
		Loops:while({ r < 14 }, {
			local Row is row: Row(gapPt: 8.0);
			local Int is c: 0;
			Loops:while({ c < 10 }, {
				row:addChild(child: Label(text: 'Cell ' . ((r + 1) as String) . ',' . ((c + 1) as String)));
				c: c + 1;
			});
			inner:addChild(child: row);
			r: r + 1;
		});
		Panel(
			child: ScrollView(child: Padding(all: 4.0, child: inner), horizontal: true, compact: compact, showEndCaps: true, showJumpButtons: true),
			heightPt: 110.0
		)
	}

	held Function of Node is buildPanelsAndSections(ShowcaseViewModel is vm){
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
					onSelect: local Function(Int is _idx){ vm:requestRedraw(); }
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
							onSelect: local Function(Int is _idx){ vm:requestRedraw(); }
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

	held Function of Node is buildTabsNavAndDropdownsSection(ShowcaseViewModel is vm){
		local TabContainer is demoTabs: TabContainer(
			titles: Array(['Overview', 'Details', 'Extra']),
			pages: Array([
				Label(text: 'TabContainer content area rendered with theme:surface.'),
				Label(text: 'Active tab seamlessly blends into the surface edge.'),
				Label(text: 'Switch TabEdge below to TOP, BOTTOM, LEFT, or RIGHT.')
			]),
			edge: TabEdge:TOP,
			onTabChange: local Function(Int is _idx){ vm:requestRedraw(); }
		);
		local Array of TabEdge is tabEdges: Array([TabEdge:TOP, TabEdge:BOTTOM, TabEdge:LEFT, TabEdge:RIGHT]);

		local TextEmitter is inlineRoute: TextEmitter(initial: 'one');
		local NavStack is inlineNav: NavStack(
			route: inlineRoute,
			routes: Array([
				NavRoute(name: 'one', child: Label(text: 'Route 1: Initial view')),
				NavRoute(name: 'two', child: Label(text: 'Route 2: Pushed view')),
				NavRoute(name: 'three', child: Label(text: 'Route 3: Deepest view'))
			])
		);

		local Label is ddStatus: Label(text: 'Select an option, color, or menu item', muted: true);

		Column(
			gapPt: 12.0,
			children: Array([
				Label(text: 'TabContainer (Surface + Edge Switcher)', bold: true),
				SectionH(
					segmented: true,
					options: Array(['TOP', 'BOTTOM', 'LEFT', 'RIGHT']),
					selectedIndex: 0,
					onSelect: local Function(Int is idx){
						Conditional:if({ idx >= 0 && idx < tabEdges:length() }, {
							demoTabs:setEdge(edge: tabEdges:get(index: idx));
							vm:requestRedraw();
						});
					}
				),
				Panel(child: demoTabs, heightPt: 120.0),
				Label(text: 'NavStack (Route Stack)', bold: true),
				Row(
					gapPt: 6.0,
					children: Array([
						Button(label: 'Route 1', onClick: local Function(){ inlineNav:replaceRoute(name: 'one'); vm:requestRedraw(); }),
						Button(label: 'Route 2', onClick: local Function(){ inlineNav:push(name: 'two'); vm:requestRedraw(); }),
						Button(label: 'Route 3', onClick: local Function(){ inlineNav:push(name: 'three'); vm:requestRedraw(); }),
						Button(label: 'Pop', onClick: local Function(){ inlineNav:pop(); vm:requestRedraw(); })
					])
				),
				Panel(child: inlineNav, heightPt: 46.0),
				Label(text: 'Dropdowns (Select, Color & Menu)', bold: true),
				Row(
					gapPt: 8.0,
					children: Array([
						SelectDropdown(
							options: Array(['Light', 'Dark', 'Marble', 'Slate']),
							selectedIndex: 0,
							onSelect: local Function(Int is idx){
								ddStatus:setText(next: 'Selected option #' . (idx as String));
								vm:requestRedraw();
							}
						),
						ColorSwatchDropdown(
							color: Color(r: 90, g: 150, b: 235, a: 220),
							showAlpha: true,
							onChange: local Function(Color is nextCol){
								ddStatus:setText(next: 'Picked color: ' . nextCol:toHexAlpha());
								vm:requestRedraw();
							}
						),
						MenuDropdown(
							title: 'Actions',
							items: Array(['Duplicate', 'Rename', 'Export', 'Delete']),
							onSelect: local Function(Int is idx){
								ddStatus:setText(next: 'Menu action #' . (idx as String));
								vm:requestRedraw();
							}
						)
					])
				),
				ddStatus
			])
		)
	}

	held Function of Node is build(ShowcaseViewModel is vm){
		ScrollView(
			child: Padding(
				all: 12.0,
				child: Column(
					gapPt: 12.0,
					children: Array([
						Label(text: 'Surface & Container', sizeMultiplier: 1.25, bold: true),
						SurfaceView:buildPanelsAndSections(vm: vm),
						SurfaceView:buildGridsAndSplitsSection(),
						SurfaceView:buildScrollDemosSection(),
						SurfaceView:buildTabsNavAndDropdownsSection(vm: vm)
					])
				)
			),
			showEndCaps: true,
			showJumpButtons: true
		)
	}
}
