#! Package suitshowcase:view
#! Color Pickers showcase view: Circular & Linear ColorSelector variations, ColorSwatchHistory, ColorSwatchDropdown, and an interactive configurator.

Class of SuitView is ColorsView{
	replace [String] is namespace: ['suitshowcase', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', SignalBag],
		['base', 'fabric', Color],
		['base', 'stitch', SuitView],
		['suitshowcase', 'coordinator', 'interfaces', IColorsCoordinator]
	];

	held Function of Node is buildConfiguratorSection(IColorsCoordinator is coord, SignalBag is bag: ()){
		local ColorSelector is sel: (
			color: coord:initialColor(),
			currentColor: coord:initialColor(),
			hasCurrent: coord:hasCurrent(),
			linear: coord:linear(),
			compact: coord:compact(),
			showAlpha: coord:showAlpha(),
			onChange: coord:onSelectorChange,
			onCommit: coord:onSelectorCommit
		);
		local ColorSwatchDropdown is dd: (
			color: coord:selectedColorInt(),
			linearPicker: coord:linear(),
			compactPicker: coord:compact(),
			showAlpha: coord:showAlpha(),
			onChange: coord:onDropdownChange
		);
		local ColorSwatchHistory is hist: (
			colors: coord:initialHistoryColors(),
			maxColors: 10,
			compact: coord:compact(),
			showEmptySlots: true,
			onSelect: coord:onHistorySelect
		);
		bag:track(
			slot: 'colorsSelectorSync',
			emitter: coord:selectedColorInt(),
			collector: coord:selectedColorInt():collect(onEmit: local Function(Int is argb){
				sel:setColor(next: Color:fromArgb(argb: argb));
				sel:invalidate();
			})
		);
		bag:track(
			slot: 'colorsHistorySync',
			emitter: coord:committedColorInt(),
			collector: coord:committedColorInt():collect(onEmit: local Function(Int is argb){
				hist:addColor(c: Color:fromArgb(argb: argb));
				hist:invalidate();
			})
		);
		Column(
			gapPt: 8.0,
			children: Array([
				Label(text: 'Interactive Configurator', bold: true),
				FlowH(
					mainGapPt: 14.0,
					crossGapPt: 6.0,
					children: Array([
						Row(gapPt: 6.0, children: Array([
							Switch(checked: coord:linear(), onChange: coord:setLinear),
							Label(text: 'Linear')
						])),
						Row(gapPt: 6.0, children: Array([
							Switch(checked: coord:compact(), onChange: coord:setCompact),
							Label(text: 'Compact')
						])),
						Row(gapPt: 6.0, children: Array([
							Switch(checked: coord:showAlpha(), onChange: coord:setShowAlpha),
							Label(text: 'Alpha')
						])),
						Row(gapPt: 6.0, children: Array([
							Switch(checked: coord:hasCurrent(), onChange: coord:setHasCurrent),
							Label(text: 'Current Swatch')
						]))
					])
				),
				Row(
					gapPt: 16.0,
					children: Array([
						Panel(child: sel),
						Column(
							gapPt: 8.0,
							children: Array([
								dd,
								Label(text: 'History Strip:', muted: true),
								hist
							])
						)
					])
				),
				Label(text: coord:configStatusText(), muted: true)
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

	held Function of Node is build(IColorsCoordinator is coord, SignalBag is bag: ()){
		ScrollView(
			child: Padding(
				all: 12.0,
				child: Column(
					gapPt: 12.0,
					children: Array([
						Label(text: 'Color Pickers', sizeMultiplier: 1.25, bold: true),
						Label(text: 'Circular HSV ring and linear saturation/value selectors with alpha, current swatch, swatch history, and dropdowns.', muted: true),
						ColorsView:buildConfiguratorSection(coord: coord, bag: bag),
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
