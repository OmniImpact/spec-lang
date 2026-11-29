#! Package suitshowcase:view
#! Showcase page exercising ColorSelector (large/compact x circular/linear) and ColorSwatchDropdown (with/without swatches).

Class is ColorPageView{
	replace [String] is namespace: ['suitshowcase', 'view'];

	replace [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', TextEmitter],
		['base', 'sew', SewNode],
		['base', 'sew', FlowH],
		['base', 'fabric', Color],
		['base', 'fabric', TextStyle],
		['base', 'scrap', Frame],
		['base', 'scrap', Label],
		['base', 'scrap', ColorSelector],
		['base', 'scrap', ColorSwatchHistory],
		['base', 'scrap', ColorSwatchDropdown],
		['base', 'scrap', SectionV],
		['base', 'scrap', 'text', TextScrap],
		['suitshowcase', 'viewmodel', ShowcaseViewModel]
	];

	ShowcaseViewModel is vm: ShowcaseViewModel();
	TextEmitter is pickedLabel: TextEmitter(initial: 'Selected: #64B4FF');

	replace Function is init(ShowcaseViewModel is vm){
		:vm: vm;
	}

	local Function of SewNode is styleSection(
		String is sectionTitle,
		Boolean is isLinear,
		Boolean is isCompact,
		Color is initialCol,
		Color is alphaInitCol,
		Color is prevCol
	){
		local ColorSelector is noSwatches: ColorSelector(
			color: initialCol,
			hasCurrent: false,
			linear: isLinear,
			compact: isCompact,
			onChange: local Function(Color is c){
				pickedLabel:emit(value: sectionTitle . ' (No Swatches): ' . c:toHex());
			}
		);
		local ColorSelector is withSwatches: ColorSelector(
			color: initialCol,
			currentColor: prevCol,
			hasCurrent: true,
			linear: isLinear,
			compact: isCompact,
			onChange: local Function(Color is c){
				pickedLabel:emit(value: sectionTitle . ' (Before/After): ' . c:toHex());
			}
		);
		local ColorSelector is withAlpha: ColorSelector(
			color: alphaInitCol,
			currentColor: prevCol:withAlphaByte(a: 200),
			hasCurrent: true,
			linear: isLinear,
			compact: isCompact,
			showAlpha: true,
			onChange: local Function(Color is c){
				pickedLabel:emit(value: sectionTitle . ' (+Alpha): ' . c:toHexAlpha());
			}
		);
		local ColorSwatchDropdown is ddSwatches: ColorSwatchDropdown(
			color: initialCol,
			showPicker: true,
			showHistory: true,
			linearPicker: isLinear,
			compactPicker: isCompact,
			tooltip: sectionTitle . ' dropdown with swatches',
			onChange: local Function(Color is c){
				pickedLabel:emit(value: sectionTitle . ' Dropdown (Swatches): ' . c:toHex());
			}
		);
		local ColorSwatchDropdown is ddNoSwatches: ColorSwatchDropdown(
			color: initialCol,
			showPicker: true,
			showHistory: false,
			linearPicker: isLinear,
			compactPicker: isCompact,
			tooltip: sectionTitle . ' dropdown without swatches',
			onChange: local Function(Color is c){
				pickedLabel:emit(value: sectionTitle . ' Dropdown (No Swatches): ' . c:toHex());
			}
		);
		return Frame(
			title: sectionTitle,
			child: SectionV(
				children: Array([
					FlowH(
						gapPt: 8.0,
						lineGapPt: 8.0,
						children: Array([
							Frame(title: 'Without Swatches', child: noSwatches),
							Frame(title: 'With Before / After', child: withSwatches),
							Frame(title: 'With Alpha', child: withAlpha)
						])
					),
					FlowH(
						gapPt: 8.0,
						lineGapPt: 8.0,
						children: Array([
							SectionV(title: 'Dropdown (With Swatches)', children: Array([ddSwatches])),
							SectionV(title: 'Dropdown (Without Swatches)', children: Array([ddNoSwatches]))
						])
					)
				])
			)
		);
	}

	Function of SewNode is build(){
		local Color is initialCol: Color(r: 100, g: 180, b: 255);
		local Color is alphaInitCol: Color(r: 100, g: 180, b: 255, a: 180);
		local Color is prevCol: Color(r: 239, g: 83, b: 80);

		local ColorSwatchHistory is standaloneHist: ColorSwatchHistory(
			colors: Array([
				Color(r: 239, g: 83, b: 80),
				Color(r: 255, g: 167, b: 38),
				Color(r: 255, g: 238, b: 88),
				Color(r: 102, g: 187, b: 106),
				Color(r: 66, g: 165, b: 245),
				Color(r: 171, g: 71, b: 188)
			]),
			onSelect: local Function(Color is c){
				pickedLabel:emit(value: 'Swatch clicked: ' . c:toHex());
			}
		);

		local ColorSwatchHistory is compactHist: ColorSwatchHistory(
			colors: Array([
				Color(r: 239, g: 83, b: 80),
				Color(r: 255, g: 167, b: 38),
				Color(r: 255, g: 238, b: 88),
				Color(r: 102, g: 187, b: 106),
				Color(r: 66, g: 165, b: 245),
				Color(r: 171, g: 71, b: 188)
			]),
			compact: true,
			onSelect: local Function(Color is c){
				pickedLabel:emit(value: 'Compact Swatch clicked: ' . c:toHex());
			}
		);

		return SectionV(
			children: Array([
				Label(text: 'Color Selector', style: TextStyle:H1),
				TextScrap(text: pickedLabel, muted: true),
				:styleSection(sectionTitle: 'Large Circular', isLinear: false, isCompact: false, initialCol: initialCol, alphaInitCol: alphaInitCol, prevCol: prevCol),
				:styleSection(sectionTitle: 'Compact Circular', isLinear: false, isCompact: true, initialCol: initialCol, alphaInitCol: alphaInitCol, prevCol: prevCol),
				:styleSection(sectionTitle: 'Large Linear', isLinear: true, isCompact: false, initialCol: initialCol, alphaInitCol: alphaInitCol, prevCol: prevCol),
				:styleSection(sectionTitle: 'Compact Linear', isLinear: true, isCompact: true, initialCol: initialCol, alphaInitCol: alphaInitCol, prevCol: prevCol),
				Frame(
					title: 'Standalone ColorSwatchHistory (Standard & Compact)',
					child: FlowH(
						gapPt: 12.0,
						lineGapPt: 8.0,
						children: Array([
							SectionV(title: 'Standard', children: Array([standaloneHist])),
							SectionV(title: 'Compact', children: Array([compactHist]))
						])
					)
				)
			])
		);
	}
}
