#! Package suitshowcase:view
#! Color Pickers showcase view: Circular & Linear ColorSelector variations, ColorSwatchHistory, ColorSwatchDropdown, and an interactive configurator.

Class is ColorsView{
	replace [String] is namespace: ['suitshowcase', 'view'];

	merge [[String]] is using: [
		['base', 'sys', as Conditional()],
		['base', 'struct', Array],
		['base', 'fabric', Color],
		['base', 'suit', 'layout', [Node, Row, Column, FlowH, Padding, NavRoute, NavStack]],
		['base', 'scrap', [Label, Switch, Panel, ScrollView, ColorSelector, ColorSwatchHistory, ColorSwatchDropdown]],
		['suitshowcase', 'viewmodel', ShowcaseViewModel]
	];

	held Function of Node is buildConfiguratorSection(ShowcaseViewModel is vm){
		local Label is configStatus: Label(text: 'Selected: #64B4FFDC', muted: true);
		local Boolean is cfgLinear: false;
		local Boolean is cfgCompact: false;
		local Boolean is cfgAlpha: true;
		local Boolean is cfgCurrent: true;
		local Color is cfgColor: Color(r: 100, g: 180, b: 255, a: 220);

		local Column is previewHost: Column(gapPt: 8.0);
		local ColorSwatchHistory is cfgHistory: ColorSwatchHistory(
			colors: Array([
				Color(r: 20, g: 23, b: 33),
				Color(r: 66, g: 133, b: 244),
				Color(r: 76, g: 175, b: 80),
				Color(r: 239, g: 83, b: 80),
				Color(r: 255, g: 193, b: 7)
			]),
			maxColors: 10,
			compact: cfgCompact,
			showEmptySlots: true
		);

		local Function is rebuildConfigurable: local Function(){
			previewHost:clearChildren();
			local ColorSelector is sel: ColorSelector(
				color: cfgColor,
				currentColor: Color(r: 100, g: 180, b: 255, a: 220),
				hasCurrent: cfgCurrent,
				linear: cfgLinear,
				compact: cfgCompact,
				showAlpha: cfgAlpha,
				onChange: local Function(Color is next){
					cfgColor: next;
					configStatus:setText(next: 'Selected: ' . Conditional:if({ cfgAlpha }, { next:toHexAlpha() }, { next:toHex() }));
					vm:requestRedraw();
				},
				onCommit: local Function(Color is next){
					cfgHistory:addColor(c: next);
					vm:requestRedraw();
				}
			);
			local ColorSwatchDropdown is dd: ColorSwatchDropdown(
				color: cfgColor,
				linearPicker: cfgLinear,
				compactPicker: cfgCompact,
				showAlpha: cfgAlpha,
				onChange: local Function(Color is next){
					cfgColor: next;
					sel:setColor(next: next);
					configStatus:setText(next: 'Dropdown: ' . Conditional:if({ cfgAlpha }, { next:toHexAlpha() }, { next:toHex() }));
					vm:requestRedraw();
				}
			);
			cfgHistory:compact: cfgCompact;
			cfgHistory:onSelect: local Function(Color is next){
				cfgColor: next;
				sel:setColor(next: next);
				dd:setColor(next: next);
				configStatus:setText(next: 'History: ' . Conditional:if({ cfgAlpha }, { next:toHexAlpha() }, { next:toHex() }));
				vm:requestRedraw();
			};
			previewHost:addChild(child: Row(children: Array([
				Panel(child: sel),
				Column(gapPt: 8.0, children: Array([
					dd,
					Label(text: 'History Strip:', muted: true),
					cfgHistory
				]))
			]), gapPt: 16.0));
			previewHost:applyTheme(theme: vm:theme);
		};

		rebuildConfigurable();

		Column(
			gapPt: 8.0,
			children: Array([
				Label(text: 'Interactive Configurator', bold: true),
				FlowH(
					mainGapPt: 14.0,
					crossGapPt: 6.0,
					children: Array([
						Row(gapPt: 6.0, children: Array([
							Switch(checked: cfgLinear, onChange: local Function(Boolean is next){ cfgLinear: next; rebuildConfigurable(); vm:requestRedraw(); }),
							Label(text: 'Linear')
						])),
						Row(gapPt: 6.0, children: Array([
							Switch(checked: cfgCompact, onChange: local Function(Boolean is next){ cfgCompact: next; rebuildConfigurable(); vm:requestRedraw(); }),
							Label(text: 'Compact')
						])),
						Row(gapPt: 6.0, children: Array([
							Switch(checked: cfgAlpha, onChange: local Function(Boolean is next){ cfgAlpha: next; rebuildConfigurable(); vm:requestRedraw(); }),
							Label(text: 'Alpha')
						])),
						Row(gapPt: 6.0, children: Array([
							Switch(checked: cfgCurrent, onChange: local Function(Boolean is next){ cfgCurrent: next; rebuildConfigurable(); vm:requestRedraw(); }),
							Label(text: 'Current Swatch')
						]))
					])
				),
				previewHost,
				configStatus
			])
		)
	}

	held Function of Node is buildVariationsSection(){
		Column(
			gapPt: 8.0,
			children: Array([
				Label(text: 'Circular & Linear Variations', bold: true),
				FlowH(
					mainGapPt: 12.0,
					crossGapPt: 12.0,
					children: Array([
						Panel(child: Column(gapPt: 6.0, children: Array([
							Label(text: 'Circular (Default)', bold: true),
							ColorSelector(color: Color(r: 66, g: 133, b: 244), hasCurrent: true)
						]))),
						Panel(child: Column(gapPt: 6.0, children: Array([
							Label(text: 'Circular + Alpha', bold: true),
							ColorSelector(color: Color(r: 239, g: 83, b: 80, a: 190), hasCurrent: true, showAlpha: true)
						]))),
						Panel(child: Column(gapPt: 6.0, children: Array([
							Label(text: 'Circular (Compact)', bold: true),
							ColorSelector(color: Color(r: 76, g: 175, b: 80), compact: true, hasCurrent: true),
							Label(text: 'Circular Compact + Alpha', muted: true),
							ColorSelector(color: Color(r: 171, g: 71, b: 188, a: 180), compact: true, showAlpha: true, hasCurrent: true)
						]))),
						Panel(child: Column(gapPt: 6.0, children: Array([
							Label(text: 'Linear (Default & Alpha)', bold: true),
							ColorSelector(color: Color(r: 255, g: 167, b: 38), linear: true, hasCurrent: true),
							ColorSelector(color: Color(r: 38, g: 166, b: 154, a: 200), linear: true, showAlpha: true, hasCurrent: true)
						]))),
						Panel(child: Column(gapPt: 6.0, children: Array([
							Label(text: 'Linear (Compact)', bold: true),
							ColorSelector(color: Color(r: 92, g: 107, b: 192), linear: true, compact: true, hasCurrent: true),
							ColorSelector(color: Color(r: 236, g: 64, b: 122, a: 175), linear: true, compact: true, showAlpha: true, hasCurrent: true)
						])))
					])
				)
			])
		)
	}

	held Function of Node is buildDropdownsSection(){
		Column(
			gapPt: 8.0,
			children: Array([
				Label(text: 'Dropdown & Swatch History Variations', bold: true),
				FlowH(
					mainGapPt: 12.0,
					crossGapPt: 8.0,
					children: Array([
						Column(gapPt: 4.0, children: Array([
							Label(text: 'Ring + History', muted: true),
							ColorSwatchDropdown(color: Color(r: 66, g: 133, b: 244))
						])),
						Column(gapPt: 4.0, children: Array([
							Label(text: 'Ring + Alpha', muted: true),
							ColorSwatchDropdown(color: Color(r: 239, g: 83, b: 80, a: 185), showAlpha: true)
						])),
						Column(gapPt: 4.0, children: Array([
							Label(text: 'Linear + Alpha', muted: true),
							ColorSwatchDropdown(color: Color(r: 76, g: 175, b: 80, a: 210), linearPicker: true, showAlpha: true)
						])),
						Column(gapPt: 4.0, children: Array([
							Label(text: 'Compact Linear', muted: true),
							ColorSwatchDropdown(color: Color(r: 255, g: 193, b: 7), linearPicker: true, compactPicker: true)
						])),
						Column(gapPt: 4.0, children: Array([
							Label(text: 'History Only', muted: true),
							ColorSwatchDropdown(color: Color(r: 156, g: 39, b: 176), showPicker: false, showHistory: true)
						]))
					])
				)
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
						Label(text: 'Color Pickers', sizeMultiplier: 1.25, bold: true),
						Label(text: 'Circular & linear ColorSelector, ColorSwatchHistory, and ColorSwatchDropdown using theme:button border, corner radius, and shadow.', muted: true),
						ColorsView:buildConfiguratorSection(vm: vm),
						ColorsView:buildVariationsSection(),
						ColorsView:buildDropdownsSection()
					])
				)
			),
			showEndCaps: true,
			showJumpButtons: true
		)
	}
}
